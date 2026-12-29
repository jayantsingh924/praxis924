# Praxis924 — live end-to-end smoke test of the direct-messaging pipeline.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Drives the REAL stack (REST + WebSocket + Redis backplane) the way two browsers
# would, and fails loudly on the first broken link in the chain:
#
#   register two users -> mutual follow -> direct conversation -> two live sockets:
#     1. ping -> pong               (client heartbeat / half-open-socket detection)
#     2. join, join                 (presence both ways, incl. the snapshot for the
#                                    second joiner — who is already viewing)
#     3. typing                     (room-scoped fan-out)
#     4. message over REST          (persist + live event on BOTH sockets)
#     5. mark-read over REST        (read receipt event + unread count drops)
#
# Run against a local stack (from backend/):
#   uv run python -m app.scripts.messaging_smoke_test
# Or inside the container / on the server (checks the full nginx path with --base):
#   docker compose exec -T backend python -m app.scripts.messaging_smoke_test
#   python -m app.scripts.messaging_smoke_test --base https://YOUR_DOMAIN/api/v1
#
# NOTE: creates two throwaway users (ws-e2e-*@example.com) each run — fine in dev;
# on prod, run deliberately and expect those rows.

import argparse
import asyncio
import json
import sys
import time

import httpx
import websockets

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))


async def recv_until(ws, want_type: str, timeout: float = 5.0) -> dict | None:
    """Read frames until one of the wanted type arrives (skipping others)."""
    deadline = asyncio.get_event_loop().time() + timeout
    while True:
        remaining = deadline - asyncio.get_event_loop().time()
        if remaining <= 0:
            return None
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=remaining)
        except asyncio.TimeoutError:
            return None
        try:
            frame = json.loads(raw)
        except Exception:  # noqa: BLE001
            continue
        if frame.get("type") == want_type:
            return frame


async def run(base: str) -> int:
    ws_base = base.replace("http", "ws", 1) + "/messaging/ws"
    stamp = str(int(time.time()))

    async with httpx.AsyncClient(base_url=base, timeout=20) as api:
        # --- users ---
        users: dict[str, dict] = {}
        for tag in ("a", "b"):
            email = f"ws-e2e-{tag}-{stamp}@example.com"
            r = await api.post("/auth/register", json={
                "email": email, "password": "test-password-123",
                "full_name": f"WS Test {tag.upper()}",
            })
            assert r.status_code == 201, f"register {tag}: {r.status_code} {r.text}"
            r = await api.post("/auth/token", json={"email": email, "password": "test-password-123"})
            assert r.status_code == 200, f"login {tag}: {r.status_code} {r.text}"
            token = r.json()["access_token"]
            # /register deliberately returns no id (it would reveal whether the address exists).
            r = await api.get("/users/me", headers={"Authorization": f"Bearer {token}"})
            users[tag] = {"id": r.json()["id"], "token": token}
        ha = {"Authorization": f"Bearer {users['a']['token']}"}
        hb = {"Authorization": f"Bearer {users['b']['token']}"}
        check("register + login two users", True)

        # --- mutual follow (messaging is gated on it) ---
        r1 = await api.post(f"/social/{users['b']['id']}/follow", headers=ha)
        r2 = await api.post(f"/social/{users['a']['id']}/follow", headers=hb)
        check("mutual follow", r1.status_code == 200 and r2.status_code == 200,
              f"{r1.status_code}/{r2.status_code}")

        # --- direct conversation ---
        r = await api.post("/messaging/conversations/direct",
                           json={"user_id": users["b"]["id"]}, headers=ha)
        check("start direct conversation", r.status_code == 201, str(r.status_code))
        cid = r.json()["id"]

        # --- live sockets ---
        async with websockets.connect(ws_base, subprotocols=["praxis924.v1", f"bearer.{users['a']['token']}"]) as wa, \
                   websockets.connect(ws_base, subprotocols=["praxis924.v1", f"bearer.{users['b']['token']}"]) as wb:

            # 1. heartbeat
            await wa.send(json.dumps({"type": "ping"}))
            pong = await recv_until(wa, "pong")
            check("ping -> pong heartbeat", pong is not None)

            # 2. join order: A first, then B
            await wa.send(json.dumps({"type": "join", "conversation_id": cid}))
            await asyncio.sleep(0.5)  # let A's join land in the Redis room set
            await wb.send(json.dumps({"type": "join", "conversation_id": cid}))

            pa = await recv_until(wa, "presence")  # A learns B came online
            check("presence: first joiner sees second join",
                  pa is not None and pa.get("user_id") == users["b"]["id"] and pa.get("online") is True,
                  json.dumps(pa))
            pb = await recv_until(wb, "presence")  # B gets a snapshot of A
            check("presence snapshot: second joiner sees who is already viewing",
                  pb is not None and pb.get("user_id") == users["a"]["id"] and pb.get("online") is True,
                  json.dumps(pb))

            # 3. typing
            await wb.send(json.dumps({"type": "typing", "conversation_id": cid, "state": "start"}))
            ta = await recv_until(wa, "typing")
            check("typing indicator delivered", ta is not None and ta.get("user_id") == users["b"]["id"])

            # 4. message over REST -> both sockets get the live event
            r = await api.post(f"/messaging/conversations/{cid}/messages",
                               json={"content": "hello from B"}, headers=hb)
            check("send message (REST)", r.status_code == 201, str(r.status_code))
            ma = await recv_until(wa, "message")
            mb = await recv_until(wb, "message")
            check("live message event -> recipient socket",
                  ma is not None and ma["message"]["content"] == "hello from B")
            check("live message event -> sender socket (echo)",
                  mb is not None and mb["message"]["content"] == "hello from B")

            r = await api.get("/messaging/unread-count", headers=ha)
            check("unread count = 1 for recipient", r.json().get("total_unread") == 1, r.text)

            # 5. A marks read via REST -> B gets the read event; A's unread drops to 0
            r = await api.post(f"/messaging/conversations/{cid}/read", headers=ha)
            check("mark read (REST)", r.status_code == 204, str(r.status_code))
            rb = await recv_until(wb, "read")
            check("read receipt delivered to other participant",
                  rb is not None and rb.get("user_id") == users["a"]["id"], json.dumps(rb))
            r = await api.get("/messaging/unread-count", headers=ha)
            check("unread count back to 0 after read", r.json().get("total_unread") == 0, r.text)

    failed = [n for n, ok, _ in results if not ok]
    print("\n" + ("ALL CHECKS PASSED" if not failed else f"FAILED: {failed}"))
    return 1 if failed else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Live messaging pipeline smoke test.")
    parser.add_argument("--base", default="http://localhost:8000/api/v1",
                        help="API base URL (default: http://localhost:8000/api/v1; "
                             "use https://YOUR_DOMAIN/api/v1 to test through nginx)")
    args = parser.parse_args()
    sys.exit(asyncio.run(run(args.base)))


if __name__ == "__main__":
    main()
