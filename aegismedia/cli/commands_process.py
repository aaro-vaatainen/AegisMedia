from __future__ import annotations

import json
from pathlib import Path

from aegismedia.api.dependencies import get_runtime


def process_command(args: object) -> int:
    runtime = get_runtime()
    result = runtime.engine.process_file(
        Path(args.file),
        original_filename=Path(args.file).name,
        flow_id=args.flow,
        user_id=args.user_id,
        username=args.username,
        claimed_country=args.claimed_country,
        claimed_region=args.claimed_region,
        consent_flags={},
        upstream_context={},
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0
