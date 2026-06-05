from __future__ import annotations

from datetime import UTC, datetime, timedelta

from aegismedia.api.dependencies import get_runtime


def request_delete_command(args: object) -> int:
    runtime = get_runtime()
    pending_until = (datetime.now(UTC) + timedelta(days=args.deletion_pending_days)).isoformat()
    runtime.db.mark_user_deletion_pending(args.user_id, pending_until)
    print(f"{args.user_id}: deletion_pending until {pending_until}")
    return 0


def restore_command(args: object) -> int:
    runtime = get_runtime()
    runtime.db.restore_user_deletion_pending(args.user_id)
    print(f"{args.user_id}: restored")
    return 0
