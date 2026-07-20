# Praxis924 — one-time V2 baseline migration notice sender.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
#   python -m app.scripts.send_v2_notification                       # dry run (default)
#   python -m app.scripts.send_v2_notification --execute \
#       --confirm SEND_V2_NOTIFICATION
#
# ONE-TIME, NOT A NEWSLETTER SYSTEM. This exists for a single operational event
# (openspec/changes/content-reset-to-v2-baseline) and should be deleted with the
# change. If a second bulk email is ever wanted, that is a design conversation —
# delivery tracking, unsubscribe handling and send-rate limits are all absent
# here on purpose, because a 22-recipient one-off does not need them and
# pretending otherwise builds a system nobody asked for.
#
# IDEMPOTENCY: every successful send is appended to a ledger file BEFORE moving
# to the next recipient, so an interrupted run resumes instead of restarting. The
# ledger lives on the `uploads` Docker volume, which survives container recreation
# — /tmp does not, and a ledger that vanishes on the next deploy would let the
# whole list be mailed twice.

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.user import User
from app.scripts.reset_content import snapshot_founding_testers
from app.services.email_service import send_v2_reset_notification

CONFIRM_TOKEN = "SEND_V2_NOTIFICATION"
LEDGER_NAME = "v2_notification_sent.json"


def _ledger_path() -> Path:
    return Path(settings.UPLOAD_DIR) / LEDGER_NAME


def _load_ledger() -> dict:
    path = _ledger_path()
    if not path.exists():
        return {"sent": {}}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        # Refuse rather than start from scratch: an unreadable ledger looks
        # identical to "nobody has been emailed", and guessing wrong means
        # mailing everyone a second time.
        raise SystemExit(
            f"Ledger at {path} exists but could not be read ({exc}). Refusing to continue — "
            "starting fresh would risk re-sending to everyone. Inspect or move it deliberately."
        )


def _record_sent(ledger: dict, email: str) -> None:
    """Persist immediately, one recipient at a time. Batching the writes would
    mean a crash loses the record of mails that were genuinely delivered."""
    ledger["sent"][email] = datetime.now(timezone.utc).isoformat()
    path = _ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")


def build_recipients(db) -> list:
    """Every registered account, tagged with its variant.

    Founding testers come from the SAME snapshot the reset uses, not a second
    hardcoded list — otherwise the people told "a badge is waiting" and the
    people who actually receive one can drift apart.
    """
    eligible, _excluded = snapshot_founding_testers(db)
    founding = {r["email"] for r in eligible}

    users = db.query(User.email, User.full_name).order_by(User.email).all()
    return [
        {
            "email": email,
            "full_name": full_name or "",
            "variant": "B" if email in founding else "A",
        }
        for email, full_name in users
        if email
    ]


def run(*, execute: bool) -> int:
    db = SessionLocal()
    try:
        recipients = build_recipients(db)
        ledger = _load_ledger()
        already = set(ledger["sent"])

        pending = [r for r in recipients if r["email"] not in already]
        variant_b = [r for r in recipients if r["variant"] == "B"]

        print("=" * 72)
        print("  Praxis924 — V2 baseline migration notice")
        print(f"  mode       : {'EXECUTE (sending)' if execute else 'DRY RUN (nothing sent)'}")
        print(f"  ledger     : {_ledger_path()}")
        print(f"  recipients : {len(recipients)} total | {len(variant_b)} founding testers")
        print(f"  already sent: {len(already)}  |  pending: {len(pending)}")
        print("=" * 72)

        if execute and not settings.SMTP_HOST:
            # send_email() degrades to logging when SMTP is unconfigured, and
            # returns successfully. Without this guard the script would record 22
            # "successes", send nothing, and then be idempotently blocked from
            # ever retrying — the worst possible outcome.
            print(
                "\nREFUSING TO SEND: SMTP_HOST is not configured.\n"
                "  send_email() falls back to logging when SMTP is unset and returns success,\n"
                "  so this run would mark every recipient as sent without delivering anything —\n"
                "  and idempotency would then prevent a retry.",
                file=sys.stderr,
            )
            return 2

        print("\n--- RECIPIENTS ---")
        for r in recipients:
            state = "SENT" if r["email"] in already else "pending"
            print(f"  [{r['variant']}] {r['email']:<32} {state:<8} {r['full_name']}")

        print("\n  Variant A — the notice")
        print("  Variant B — the notice plus the Founding Tester badge paragraph:")
        for r in variant_b:
            print(f"      {r['email']}")

        if not execute:
            print("\n" + "=" * 72)
            print(f"  Would send : {len(pending)}")
            print("  Actually sent: 0 (dry-run)")
            print("=" * 72)
            return 0

        succeeded, failed = [], []
        for r in pending:
            print(f"\n  -> sending [{r['variant']}] to {r['email']} ...", flush=True)
            try:
                send_v2_reset_notification(
                    r["email"], r["full_name"], founding_tester=(r["variant"] == "B")
                )
            except Exception as exc:  # noqa: BLE001 - one bad address must not stop the rest
                # Continue deliberately: stopping here would leave the remaining
                # recipients with no warning at all before their data is deleted.
                failed.append((r["email"], str(exc)))
                print(f"     FAILED: {exc}", file=sys.stderr, flush=True)
                continue
            _record_sent(ledger, r["email"])  # persist per-send, not at the end
            succeeded.append(r["email"])
            print("     ok", flush=True)

        print("\n" + "=" * 72)
        print("  SUMMARY")
        print(f"    total recipients : {len(recipients)}")
        print(f"    already sent     : {len(already)}")
        print(f"    attempted        : {len(pending)}")
        print(f"    successful       : {len(succeeded)}")
        print(f"    failed           : {len(failed)}")
        if failed:
            print("\n    FAILED ADDRESSES — these people have NOT been warned:")
            for email, err in failed:
                print(f"      {email}  ({err})")
            print("\n    Re-running the script retries only these; the successful ones are")
            print("    recorded in the ledger and will be skipped.")
        print("=" * 72)
        return 1 if failed else 0
    finally:
        db.close()


def main() -> int:
    p = argparse.ArgumentParser(
        description="One-time V2 migration notice. Dry run unless --execute is given."
    )
    p.add_argument("--execute", action="store_true", help="actually send")
    p.add_argument("--confirm", default="", help=f"type {CONFIRM_TOKEN} to confirm sending")
    args = p.parse_args()

    if args.execute and args.confirm != CONFIRM_TOKEN:
        print(f"--execute requires --confirm {CONFIRM_TOKEN}", file=sys.stderr)
        return 2
    return run(execute=args.execute)


if __name__ == "__main__":
    raise SystemExit(main())
