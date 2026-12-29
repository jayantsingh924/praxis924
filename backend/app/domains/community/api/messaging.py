# Praxis924 — REST endpoints for direct messaging (conversations, history, send).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# History + management over plain REST; live delivery (typing/read/new message)
# is pushed over the WebSocket endpoint in `ws_messaging.py`.

import asyncio
import json
import logging
import uuid as uuidlib
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, WebSocket, WebSocketDisconnect, status
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import SessionLocal, get_db
from app.core.exceptions import AppException, AuthorizationError
from app.core.security import token_is_revoked
from app.domains.community.models.messaging import Conversation
from app.domains.identity.models.user import User
from app.domains.community.repositories.messaging_repository import messaging_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.community.schemas.messaging import AddMemberRequest, ConversationListResponse, ConversationOut, CreateGroupRequest, MessageListResponse, MessageOut, ParticipantOut, SendMessageRequest, StartDirectRequest
from app.domains.community.services import messaging_events
from app.domains.community.services.messaging_service import messaging_service
from app.domains.community.services.ws_manager import ws_manager

logger = logging.getLogger("Praxis924.Messaging")
router = APIRouter()


def _to_conversation_out(db: Session, conversation: Conversation, user_id: UUID) -> ConversationOut:
    last = messaging_repository.last_message(db, conversation.id)
    participants = []
    for p in conversation.participants:
        u = user_repository.get(db, p.user_id)
        participants.append(ParticipantOut(
            user_id=p.user_id,
            role=p.role,
            last_read_at=p.last_read_at,
            full_name=u.full_name if u else None,
            avatar_url=u.avatar_url if u else None,
        ))
    return ConversationOut(
        id=conversation.id,
        is_group=conversation.is_group,
        title=conversation.title,
        participants=participants,
        last_message=MessageOut.model_validate(last) if last else None,
        unread_count=messaging_repository.unread_count(db, conversation.id, user_id),
        updated_at=conversation.updated_at,
    )


@router.get("/unread-count")
def unread_count(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Lightweight single-query total unread — for the header Messages badge, so it
    doesn't have to fetch the whole conversation list just to sum unread."""
    return {"total_unread": messaging_repository.aggregate_unread(db, current_user.id)}


@router.get("/conversations", response_model=ConversationListResponse)
def list_conversations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    conversations = messaging_repository.list_conversations_for_user(db, current_user.id)
    items = [_to_conversation_out(db, c, current_user.id) for c in conversations]
    return ConversationListResponse(
        items=items,
        total_unread=sum(i.unread_count for i in items),
    )


@router.post("/conversations/direct", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def start_direct(
    body: StartDirectRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    conversation = messaging_service.start_direct(db, actor=current_user, other_user_id=body.user_id)
    return _to_conversation_out(db, conversation, current_user.id)


@router.post("/conversations/group", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_group(
    body: CreateGroupRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    conversation = messaging_service.create_group(
        db, actor=current_user, title=body.title, member_ids=body.member_ids,
    )
    return _to_conversation_out(db, conversation, current_user.id)


@router.post("/conversations/{conversation_id}/members", status_code=status.HTTP_204_NO_CONTENT)
def add_member(
    conversation_id: UUID, body: AddMemberRequest,
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    messaging_service.add_member(db, actor=current_user, conversation_id=conversation_id, user_id=body.user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/conversations/{conversation_id}/messages", response_model=MessageListResponse)
def list_messages(
    conversation_id: UUID,
    before: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    if not messaging_repository.is_participant(db, conversation_id, current_user.id):
        raise AuthorizationError("You're not a participant of this conversation.")
    messages = messaging_repository.list_messages(db, conversation_id, before=before, limit=limit)
    return MessageListResponse(
        items=[MessageOut.model_validate(m) for m in messages],
        next_before=messages[0].created_at if messages else None,
    )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageOut, status_code=status.HTTP_201_CREATED,
)
def send_message(
    conversation_id: UUID, body: SendMessageRequest,
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    message = messaging_service.send_message(
        db, actor=current_user, conversation_id=conversation_id, content=body.content,
    )
    return MessageOut.model_validate(message)


@router.post("/conversations/{conversation_id}/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_read(
    conversation_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    messaging_service.mark_read(db, actor=current_user, conversation_id=conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ============================== WebSocket ==============================
# Live channel: clients offer two subprotocols on connect — WS_PROTOCOL and
# "bearer.<JWT>" — then exchange small JSON frames. The token must never go in the
# URL: uvicorn logs the full WebSocket URL, query string included.
# Inbound: {type: join|leave|typing|message|read, conversation_id, ...}.
# Outbound (pushed by the backplane): {type: message|read|typing|presence, ...}.

WS_PROTOCOL = "praxis924.v1"
_WS_BEARER_PREFIX = "bearer."


def _ws_token(websocket: WebSocket) -> str | None:
    """The JWT offered in Sec-WebSocket-Protocol, or None. Both entries are required:
    the server echoes WS_PROTOCOL back, so the token never appears in a response."""
    offered = websocket.scope.get("subprotocols") or []
    if WS_PROTOCOL not in offered:
        return None
    return next(
        (p[len(_WS_BEARER_PREFIX):] for p in offered if p.startswith(_WS_BEARER_PREFIX)), None,
    )


def _authenticate_ws(token: str) -> tuple[UUID, int] | None:
    """Verify the JWT offered on a WebSocket handshake.
    Returns the user id and token version, or None if invalid, inactive, or revoked."""
    db = SessionLocal()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != "access":
            return None
        sub = payload.get("sub")
        if not sub:
            return None
        user = user_repository.get(db, uuidlib.UUID(sub))
        if not user or not user.is_active or token_is_revoked(payload, user.token_version):
            return None
        return user.id, int(user.token_version or 0)
    except (JWTError, ValueError):
        return None
    finally:
        db.close()


def _ws_token_is_current(user_id: UUID, token_version: int) -> bool:
    """Re-check revocation on each frame so an open socket cannot outlive a password change."""
    db = SessionLocal()
    try:
        user = user_repository.get(db, user_id)
        return bool(
            user
            and user.is_active
            and int(user.token_version or 0) == token_version
        )
    finally:
        db.close()


def _is_participant(user_id: UUID, conversation_id: str) -> bool:
    db = SessionLocal()
    try:
        return messaging_repository.is_participant(db, uuidlib.UUID(conversation_id), user_id)
    except Exception:  # noqa: BLE001 - invalid uuid / db error → treat as not a participant
        return False
    finally:
        db.close()


def _ws_send_message(user_id: UUID, conversation_id: str, content: str) -> None:
    db = SessionLocal()
    try:
        user = user_repository.get(db, user_id)
        if user:
            messaging_service.send_message(
                db, actor=user, conversation_id=uuidlib.UUID(conversation_id), content=content,
            )
    except AppException:
        pass  # empty/too-long/not-participant — silently ignore on the WS path
    except Exception as e:  # noqa: BLE001
        db.rollback()
        logger.warning("WS send_message failed: %s", e)
    finally:
        db.close()


def _ws_mark_read(user_id: UUID, conversation_id: str) -> None:
    db = SessionLocal()
    try:
        user = user_repository.get(db, user_id)
        if user:
            messaging_service.mark_read(db, actor=user, conversation_id=uuidlib.UUID(conversation_id))
    except AppException:
        pass
    except Exception as e:  # noqa: BLE001
        db.rollback()
        logger.warning("WS mark_read failed: %s", e)
    finally:
        db.close()


@router.websocket("/ws")
async def messaging_ws(websocket: WebSocket):
    token = _ws_token(websocket)
    authenticated = await run_in_threadpool(_authenticate_ws, token) if token else None
    if authenticated is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    user_id, token_version = authenticated
    uid = str(user_id)
    await ws_manager.connect(uid, websocket, subprotocol=WS_PROTOCOL)
    joined: set[str] = set()  # conversation rooms this socket is viewing (for cleanup)
    try:
        while True:
            try:
                # A quiet socket can still receive messages, so checking only
                # after inbound frames leaves a revoked session subscribed.
                raw = await asyncio.wait_for(websocket.receive_text(), timeout=15)
            except asyncio.TimeoutError:
                if not await run_in_threadpool(_ws_token_is_current, user_id, token_version):
                    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                    break
                continue
            if not await run_in_threadpool(_ws_token_is_current, user_id, token_version):
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                break
            try:
                data = json.loads(raw)
            except Exception:  # noqa: BLE001
                continue
            etype = data.get("type")
            cid = data.get("conversation_id")
            if etype == "ping":
                # App-level heartbeat: lets the client detect a half-open socket
                # (it force-reconnects if pongs stop) and keeps traffic flowing so
                # proxies/NATs never see the connection as idle.
                await websocket.send_text('{"type": "pong"}')
            elif etype == "join" and cid:
                if await run_in_threadpool(_is_participant, user_id, cid):
                    joined.add(cid)
                    ws_manager.join_room(cid, uid)
                    already_viewing = await run_in_threadpool(messaging_events.room_members, cid)
                    messaging_events.mark_in_room(cid, uid)
                    messaging_events.publish_event(
                        {"type": "presence", "conversation_id": cid, "user_id": uid, "online": True}
                    )
                    # Presence snapshot for the JOINER: the publish above only tells
                    # people already in the room about us — without this, "Online"
                    # only ever shows for whoever opened the thread second.
                    for member in already_viewing:
                        if member != uid:
                            await websocket.send_text(json.dumps(
                                {"type": "presence", "conversation_id": cid, "user_id": member, "online": True}
                            ))
            elif etype == "leave" and cid:
                joined.discard(cid)
                ws_manager.leave_room(cid, uid)
                messaging_events.clear_from_room(cid, uid)
                messaging_events.publish_event(
                    {"type": "presence", "conversation_id": cid, "user_id": uid, "online": False}
                )
            elif etype == "typing" and cid and cid in joined:
                # Gate on room membership (already participant-checked on join) so a
                # user can't broadcast typing into a conversation they haven't opened.
                messaging_events.publish_event(
                    {"type": "typing", "conversation_id": cid, "user_id": uid, "state": data.get("state", "start")}
                )
            elif etype == "message" and cid:
                await run_in_threadpool(_ws_send_message, user_id, cid, data.get("content", ""))
            elif etype == "read" and cid:
                await run_in_threadpool(_ws_mark_read, user_id, cid)
    except WebSocketDisconnect:
        pass
    except Exception as e:  # noqa: BLE001
        logger.warning("Messaging WS connection error: %s", e)
    finally:
        for cid in joined:
            ws_manager.leave_room(cid, uid)
            messaging_events.clear_from_room(cid, uid)
            messaging_events.publish_event(
                {"type": "presence", "conversation_id": cid, "user_id": uid, "online": False}
            )
        ws_manager.disconnect(uid, websocket)
