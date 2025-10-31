"""
Generate CLI manifest artifacts for the agents-pub Typer application.

This script leverages the reusable ``cprima_cli_manifest`` package so it can
serve as an example and a local tooling entry point at the same time.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional

from agents_pub.cli import app as agents_cli
from cli_docgen import (
    build_manifest,
    render_manifest_list,
    render_manifest_table,
    write_manifest,
)


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Dump CLI manifest for agents-pub")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("src/agents_pub/_generated/cli_manifest.json"),
        help="Output file path for the CLI manifest JSON",
    )
    parser.add_argument(
        "--list-output",
        type=Path,
        default=None,
        help="Optional Markdown bullet list output path",
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=None,
        help="Optional Markdown table output path",
    )
    parser.add_argument(
        "--root-name",
        type=str,
        default="agents-pub",
        help="Display name for the root command in the manifest",
    )
    args = parser.parse_args(argv)

    manifest = build_manifest(agents_cli, root_command_name=args.root_name)
    json_path = write_manifest(
        agents_cli,
        args.output,
        root_command_name=args.root_name,
        indent=2,
    )
    print(f"Wrote CLI manifest JSON to {json_path.resolve()}")

    if args.list_output:
        args.list_output.parent.mkdir(parents=True, exist_ok=True)
        args.list_output.write_text(render_manifest_list(manifest), encoding="utf-8")
        print(f"Wrote CLI manifest list to {args.list_output.resolve()}")

    if args.table_output:
        args.table_output.parent.mkdir(parents=True, exist_ok=True)
        args.table_output.write_text(render_manifest_table(manifest), encoding="utf-8")
        print(f"Wrote CLI manifest table to {args.table_output.resolve()}")


if __name__ == "__main__":
    main()
