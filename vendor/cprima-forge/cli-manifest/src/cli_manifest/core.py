from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import click

try:  # pragma: no cover - Typer optional
    from typer import Typer  # type: ignore
except ImportError:  # pragma: no cover
    Typer = None  # type: ignore


def _as_click_command(app: Any) -> click.Command:
    if isinstance(app, click.Command):
        return app
    if Typer is not None and isinstance(app, Typer):
        # Calling the Typer instance returns the underlying Click command.
        return app()  # type: ignore[operator]
    raise TypeError("Unsupported CLI application type; expected Click command or Typer app.")


def _serialize_command(command: click.Command, path: List[str]) -> Dict[str, Any]:
    entry = {
        "name": path[-1],
        "path": " ".join(path),
        "help": (command.help or "").strip(),
        "params": [],
        "commands": [],
    }

    for param in command.params:
        entry["params"].append(
            {
                "name": param.name,
                "opts": list(getattr(param, "opts", []) or []),
                "help": (getattr(param, "help", "") or "").strip(),
                "required": getattr(param, "required", False),
                "default": getattr(param, "default", None),
                "type": param.param_type_name,
            }
        )

    if isinstance(command, click.MultiCommand):
        ctx = click.Context(command)
        sub_commands = command.list_commands(ctx) or []
        for sub_name in sub_commands:
            sub_cmd = command.get_command(ctx, sub_name)
            if sub_cmd is None:
                continue
            entry["commands"].append(_serialize_command(sub_cmd, path + [sub_name]))

    return entry


def build_manifest(app: Any, root_command_name: Optional[str] = None) -> Dict[str, Any]:
    """Introspect a Click or Typer app and return a structured manifest."""
    click_command = _as_click_command(app)
    root_name = root_command_name or getattr(click_command, "name", None) or getattr(app, "name", "cli")

    manifest = {"name": root_name, "commands": []}

    if isinstance(click_command, click.MultiCommand):
        ctx = click.Context(click_command)
        for name in click_command.list_commands(ctx) or []:
            sub = click_command.get_command(ctx, name)
            if sub is None:
                continue
            manifest["commands"].append(_serialize_command(sub, [root_name, name]))
    else:
        manifest["commands"].append(_serialize_command(click_command, [root_name]))

    return manifest


def write_manifest(app: Any, path: str, root_command_name: Optional[str] = None) -> None:
    data = build_manifest(app, root_command_name=root_command_name)
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")


def render_manifest_list(manifest: Dict[str, Any]) -> str:
    """Return a Markdown bullet list of commands."""
    lines: List[str] = [f"# {manifest.get('name', 'cli')} commands"]

    def walk(commands: List[Dict[str, Any]], depth: int = 0) -> None:
        indent = "  " * depth
        for cmd in commands:
            line = f"{indent}- {cmd.get('path', cmd.get('name', 'command'))}"
            help_text = cmd.get("help")
            if help_text:
                line += f": {help_text}"
            lines.append(line)
            if cmd.get("commands"):
                walk(cmd["commands"], depth + 1)

    walk(manifest.get("commands", []))
    return "\n".join(lines)
