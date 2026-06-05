from __future__ import annotations

from aegismedia.api.dependencies import get_runtime
from aegismedia.crypto.export_bundle import create_user_export_bundle


def export_command(args: object) -> int:
    runtime = get_runtime()
    bundle = create_user_export_bundle(runtime.db, runtime.key_manager, args.user_id)
    print(bundle)
    return 0
