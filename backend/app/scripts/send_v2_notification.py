# Praxis924 — one-time V2 baseline migration notice sender.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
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
from app.domains.identity.models.user import User
from app.scripts.reset_content import snapshot_founding_testers
from app.integrations.email import email_service
from app.integrations.email.email_service import send_v2_reset_notification

CONFIRM_TOKEN = "SEND_V2_NOTIFICATION"
LEDGER_NAME = "v2_notification_sent.json"

# Accounts that are not people. Skipped rather than filtered out silently — the
# report lists them with a reason, because "22 accounts, 19 emails" invites the
# question "who were the other three?" and the answer should not require reading
# the source.
SYSTEM_ACCOUNTS = frozenset({
    "admin@practiceai.com",  # seeded platform admin; no human monitors this mailbox
})

# RFC 2606 reserved domains — guaranteed never to resolve, so anything here is a
# test fixture by construction. Matched by domain rather than by account name so
# that future test accounts are excluded automatically; the current WebSocket
# E2E fixtures (`ws-e2e-*@example.com`) are deliberately NOT named here, because
# naming them would mean editing this list every time a test seeds a new one.
RESERVED_TEST_DOMAINS = ("example.com", "example.net", "example.org")
RESERVED_TEST_TLDS = (".test", ".invalid", ".example", ".localhost")


def classify(email: str) -> tuple[bool, str]:
    """(is_human, reason). Reason is empty for real recipients."""
    addr = (email or "").strip().lower()
    if addr in SYSTEM_ACCOUNTS:
        return False, "system account"
    domain = addr.rpartition("@")[2]
    if domain in RESERVED_TEST_DOMAINS or domain.endswith(RESERVED_TEST_TLDS):
        return False, "reserved test domain"
    return True, ""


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


def build_recipients(db) -> tuple[list, list]:
    """(human_recipients, skipped). Every registered account, classified.

    Founding testers come from the SAME snapshot the reset uses, not a second
    hardcoded list — otherwise the people told "a badge is waiting" and the
    people who actually receive one can drift apart.
    """
    eligible, _excluded = snapshot_founding_testers(db)
    founding = {r["email"] for r in eligible}

    users = db.query(User.email, User.full_name).order_by(User.email).all()
    humans, skipped = [], []
    for email, full_name in users:
        if not email:
            continue
        is_human, reason = classify(email)
        record = {
            "email": email,
            "full_name": full_name or "",
            "variant": "B" if email in founding else "A",
        }
        if is_human:
            humans.append(record)
        else:
            skipped.append({**record, "reason": reason})
    return humans, skipped


def run(*, execute: bool) -> int:
    db = SessionLocal()
    try:
        recipients, skipped = build_recipients(db)
        ledger = _load_ledger()
        already = set(ledger["sent"])

        pending = [r for r in recipients if r["email"] not in already]
        variant_a = [r for r in recipients if r["variant"] == "A"]
        variant_b = [r for r in recipients if r["variant"] == "B"]

        print("=" * 72)
        print("  Praxis924 — V2 baseline migration notice")
        print(f"  mode       : {'EXECUTE (sending)' if execute else 'DRY RUN (nothing sent)'}")
        print(f"  ledger     : {_ledger_path()}")
        print(f"  accounts   : {len(recipients) + len(skipped)} total"
              f"  |  {len(recipients)} human  |  {len(skipped)} system/test")
        print(f"  variants   : A={len(variant_a)}  B={len(variant_b)}")
        print(f"  already sent: {len(already)}  |  pending: {len(pending)}")
        print("=" * 72)

        if execute and not settings.can_send_email:
            # send_email() degrades to logging when SMTP is unconfigured, and
            # returns successfully. Without this guard the script would record 22
            # "successes", send nothing, and then be idempotently blocked from
            # ever retrying — the worst possible outcome.
            print(
                "\nREFUSING TO SEND: SMTP_HOST is not configured, or email is off (EMAIL_ENABLED).\n"
                "  send_email() falls back to logging when SMTP is unset and returns success,\n"
                "  so this run would mark every recipient as sent without delivering anything —\n"
                "  and idempotency would then prevent a retry.",
                file=sys.stderr,
            )
            return 2

        print("\n--- HUMAN RECIPIENTS ---")
        for r in recipients:
            state = "SENT" if r["email"] in already else "pending"
            print(f"  [{r['variant']}] {r['email']:<32} {state:<8} {r['full_name']}")

        print("\n--- SKIPPED (not people — no email will be sent) ---")
        if not skipped:
            print("  (none)")
        for r in skipped:
            print(f"      {r['email']:<32} {r['reason']}")

        print("\n  Variant A — the notice")
        print("  Variant B — the notice plus the Founding Tester badge paragraph:")
        for r in variant_b:
            print(f"      {r['email']}")

        if not execute:
            print("\n" + "=" * 72)
            print(f"    total accounts      : {len(recipients) + len(skipped)}")
            print(f"    human recipients    : {len(recipients)}")
            print(f"    skipped system/test : {len(skipped)}")
            print(f"    variant A           : {len(variant_a)}")
            print(f"    variant B           : {len(variant_b)}")
            print(f"    would send          : {len(pending)}")
            print("    actually sent       : 0 (dry-run)")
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
        print(f"    total accounts       : {len(recipients) + len(skipped)}")
        print(f"    human recipients     : {len(recipients)}")
        print(f"    skipped system/test  : {len(skipped)}")
        print(f"    variant A            : {len(variant_a)}")
        print(f"    variant B            : {len(variant_b)}")
        print(f"    already sent         : {len(already)}")
        print(f"    attempted            : {len(pending)}")
        print(f"    successful           : {len(succeeded)}")
        print(f"    failed               : {len(failed)}")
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


def send_test(address: str, *, variant: str) -> int:
    """Send ONE email to a chosen address through the production path.

    Deliberately calls the same `send_v2_reset_notification` the bulk run uses —
    a simplified "test template" would verify a thing that never ships. It does
    not touch the ledger, so the recipient still receives the real notice later
    if they are on the list.
    """
    if not settings.can_send_email:
        print("REFUSING: SMTP_HOST is not configured, or email is off (EMAIL_ENABLED) — nothing would actually be sent.",
              file=sys.stderr)
        return 2

    print("=" * 72)
    print("  V2 notice — PRODUCTION TEST SEND (one recipient, ledger untouched)")
    print(f"  to        : {address}")
    print(f"  variant   : {variant}  ({'with' if variant == 'B' else 'without'} the badge paragraph)")
    print(f"  From      : {email_service.V2_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>")
    print(f"  Reply-To  : {email_service.V2_REPLY_TO}")
    print(f"  links to  : {settings.FRONTEND_URL}")
    print("=" * 72)

    send_v2_reset_notification(address, "Jayant Singh", founding_tester=(variant == "B"))

    print("\n  Sent. Check the received message for:")
    print("    - sender DISPLAY NAME and the actual From address Gmail delivered")
    print("      (Gmail rewrites From to the authenticated account unless the")
    print("       address is a verified alias — this send is the only way to know)")
    print("    - Reply-To: press Reply and confirm it addresses "
          f"{email_service.V2_REPLY_TO}, then send it and confirm it ARRIVES")
    print("    - subject line, HTML rendering, and the plain-text fallback")
    print("    - the CTA link resolving to a real page")
    print("    - SPF / DKIM / DMARC in 'Show original'")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(
        description="One-time V2 migration notice. Dry run unless --execute is given."
    )
    p.add_argument("--execute", action="store_true", help="actually send to everyone")
    p.add_argument("--confirm", default="", help=f"type {CONFIRM_TOKEN} to confirm sending")
    p.add_argument("--test-to", default=None, metavar="EMAIL",
                   help="send ONE production-identical email here and stop (ledger untouched)")
    p.add_argument("--test-variant", choices=("A", "B"), default="B",
                   help="which variant to test; defaults to B so the badge paragraph is seen too")
    args = p.parse_args()

    if args.test_to:
        if args.execute:
            print("--test-to and --execute are mutually exclusive; run the test first.",
                  file=sys.stderr)
            return 2
        return send_test(args.test_to, variant=args.test_variant)

    if args.execute and args.confirm != CONFIRM_TOKEN:
        print(f"--execute requires --confirm {CONFIRM_TOKEN}", file=sys.stderr)
        return 2
    return run(execute=args.execute)


if __name__ == "__main__":
    raise SystemExit(main())
