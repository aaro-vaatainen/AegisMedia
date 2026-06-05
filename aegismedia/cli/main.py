from __future__ import annotations

import argparse
import os
from typing import Sequence

from aegismedia.api.dependencies import reset_runtime
from aegismedia.cli.commands_delete import request_delete_command, restore_command
from aegismedia.cli.commands_export import export_command
from aegismedia.cli.commands_manifest import manifest_command
from aegismedia.cli.commands_process import process_command


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aegismedia")
    parser.add_argument("--config", default="config/aegismedia.example.yaml", help="Path to AegisMedia YAML config.")
    subcommands = parser.add_subparsers(dest="command", required=True)

    def add_late_config(command_parser: argparse.ArgumentParser) -> None:
        command_parser.add_argument("--config", default=argparse.SUPPRESS, help="Path to AegisMedia YAML config.")

    process = subcommands.add_parser("process", help="Process a local media file.")
    add_late_config(process)
    process.add_argument("file")
    process.add_argument("--flow", default="post_image")
    process.add_argument("--user-id", required=True)
    process.add_argument("--username")
    process.add_argument("--claimed-country")
    process.add_argument("--claimed-region")
    process.set_defaults(func=process_command)

    manifest = subcommands.add_parser("manifest", help="Generate privacy manifests.")
    manifest_sub = manifest.add_subparsers(dest="manifest_action", required=True)
    for action in ("generate", "ai-prompt", "inventory", "json"):
        action_parser = manifest_sub.add_parser(action)
        add_late_config(action_parser)
        action_parser.add_argument("--output-dir", default="./generated/privacy")
        action_parser.set_defaults(func=manifest_command)

    export = subcommands.add_parser("export-user-data", help="Create a user data export ZIP.")
    add_late_config(export)
    export.add_argument("--user-id", required=True)
    export.set_defaults(func=export_command)

    delete = subcommands.add_parser("request-delete-user", help="Mark a user for deletion pending.")
    add_late_config(delete)
    delete.add_argument("--user-id", required=True)
    delete.add_argument("--deletion-pending-days", type=int, default=14)
    delete.set_defaults(func=request_delete_command)

    restore = subcommands.add_parser("restore-user-data", help="Restore a deletion-pending user in the demo DB.")
    add_late_config(restore)
    restore.add_argument("--user-id", required=True)
    restore.add_argument("--recovery-bundle")
    restore.set_defaults(func=restore_command)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    os.environ["AEGISMEDIA_CONFIG"] = args.config
    reset_runtime()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
