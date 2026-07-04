import json
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from uuid import UUID
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.chat import ChatSession, ChatMessage
from app.schemas.chat import ChatSessionCreate, ChatSessionOut, ChatMessageCreate, ChatMessageOut
from app.services.llm_service import llm_service
from app.prompts.chat_templates import get_role_system_prompt

router = APIRouter()

@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
def start_chat_session(
    session_in: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Starts a new user-AI chat thread with specific role guidelines."""
    session = ChatSession(
        user_id=current_user.id,
        role=session_in.role
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

@router.get("/sessions", response_model=list[ChatSessionOut])
def list_chat_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists all active chat sessions of the current learner."""
    return db.query(ChatSession).filter(ChatSession.user_id == current_user.id).all()

@router.get("/sessions/{session_id}", response_model=ChatSessionOut)
def get_chat_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves session details and dialog histories."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    return session

@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a chat session (and its messages) owned by the current learner."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete(synchronize_session=False)
    db.delete(session)
    db.commit()
    return None

@router.post("/sessions/{session_id}/message", response_model=ChatMessageOut)
def send_chat_message(
    session_id: UUID,
    message_in: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Sends a new prompt and returns Gemini's contextual response."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
        
    # Save User message
    user_msg = ChatMessage(
        session_id=session_id,
        sender="user",
        content=message_in.content
    )
    db.add(user_msg)
    db.commit()

    # Load history
    history = []
    # Query previous messages excluding current user message
    db_messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id,
        ChatMessage.id != user_msg.id
    ).order_by(ChatMessage.created_at).all()
    
    for msg in db_messages:
        history.append({"sender": msg.sender, "content": msg.content})

    # Query Gemini
    system_prompt = get_role_system_prompt(session.role)
    ai_content = llm_service.chat_response(
        system_prompt=system_prompt,
        user_message=message_in.content,
        history_messages=history
    )

    # Save AI message
    ai_msg = ChatMessage(
        session_id=session_id,
        sender="ai",
        content=ai_content
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    return ai_msg


@router.post("/sessions/{session_id}/message/stream")
def stream_chat_message(
    session_id: UUID,
    message_in: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Streaming (SSE) variant: emits the AI reply token-by-token, then persists it."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    user_msg = ChatMessage(session_id=session_id, sender="user", content=message_in.content)
    db.add(user_msg)
    db.commit()

    history = [
        {"sender": m.sender, "content": m.content}
        for m in db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id, ChatMessage.id != user_msg.id)
        .order_by(ChatMessage.created_at).all()
    ]
    messages = llm_service.build_chat_messages(
        get_role_system_prompt(session.role), history, message_in.content,
    )

    def gen():
        acc = []
        for tok in llm_service.stream_chat(messages):
            acc.append(tok)
            yield f"data: {json.dumps({'t': tok})}\n\n"
        db.add(ChatMessage(session_id=session_id, sender="ai", content="".join(acc) or "(no response)"))
        db.commit()
        yield "data: [DONE]\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
