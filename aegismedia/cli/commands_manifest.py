from __future__ import annotations

import json

from aegismedia.core.config_loader import load_config
from aegismedia.privacy.manifest_generator import (
    generate_ai_policy_prompt,
    generate_data_inventory_csv,
    generate_privacy_manifest,
    write_privacy_files,
)


def manifest_command(args: object) -> int:
    config = load_config(args.config)
    if args.manifest_action == "generate":
        files = write_privacy_files(config, args.output_dir)
        for name, path in files.items():
            print(f"{name}: {path}")
    elif args.manifest_action == "ai-prompt":
        print(generate_ai_policy_prompt(config))
    elif args.manifest_action == "inventory":
        print(generate_data_inventory_csv(config))
    else:
        print(json.dumps(generate_privacy_manifest(config), indent=2, sort_keys=True))
    return 0
