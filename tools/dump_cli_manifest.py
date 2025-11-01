"""
Generate CLI manifest artifacts for the agents-pub Typer application.

This script leverages the vendored ``cli-manifest`` package so it can
serve as an example and a local tooling entry point at the same time.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from agents_pub.cli import app as agents_cli

try:
    from cli_manifest import build_manifest, render_manifest_list, write_manifest
except ImportError:  # pragma: no cover - allow running without editable install
    vendor_path = Path(__file__).resolve().parent.parent / "vendor" / "cprima-forge" / "cli-manifest"
    src_path = vendor_path / "src"
    if src_path.exists():
        sys.path.insert(0, str(src_path))
        from cli_manifest import build_manifest, render_manifest_list, write_manifest
    else:  # pragma: no cover
        raise

try:  # optional, only available when Typer is installed
    from typer import Typer  # type: ignore
    from typer.main import get_command as typer_get_command  # type: ignore
except ImportError:  # pragma: no cover
    Typer = None  # type: ignore
    typer_get_command = None  # type: ignore


def _render_manifest_table_fallback(manifest: Dict[str, Any]) -> str:
    rows: List[str] = ["Command Path | Help", "--- | ---"]

    def walk(commands: List[Dict[str, Any]]) -> None:
        for cmd in commands:
            path = cmd.get("path") or cmd.get("name", "command")
            help_text = (cmd.get("help") or "").replace("|", "\\|")
            rows.append(f"{path} | {help_text}")
            if cmd.get("commands"):
                walk(cmd["commands"])

    walk(manifest.get("commands", []))
    return "\n".join(rows)


try:  # try to use richer table renderer if package provides it
    from cli_manifest import render_manifest_table  # type: ignore
except ImportError:  # pragma: no cover
    render_manifest_table = _render_manifest_table_fallback


def _coerce_to_click_command(app: Any) -> Any:
    if Typer is not None and typer_get_command is not None and isinstance(app, Typer):
        return typer_get_command(app)
    return app


def _safe_build_manifest(app: Any, root_command_name: Optional[str]) -> Dict[str, Any]:
    click_app = _coerce_to_click_command(app)
    return build_manifest(click_app, root_command_name=root_command_name)


def _write_json(path: Path, data: Dict[str, Any]) -> Path:
    def _default(obj: Any) -> Any:
        if isinstance(obj, Path):
            return str(obj)
        return str(obj)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=_default), encoding="utf-8")
    return path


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

    manifest = _safe_build_manifest(agents_cli, root_command_name=args.root_name)
    _write_json(args.output, manifest)
    print(f"Wrote CLI manifest JSON to {args.output.resolve()}")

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
