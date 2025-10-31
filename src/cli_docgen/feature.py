"""Reusable helpers for generating manifests from Typer/Click CLIs."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple, Union

import click

try:
    from typer import Typer  # type: ignore
    from typer.main import get_command as typer_get_command  # type: ignore
except ImportError:  # pragma: no cover - Typer optional
    Typer = None  # type: ignore
    typer_get_command = None  # type: ignore


CommandLike = Union["Typer", click.Command]


@dataclass
class ManifestParam:
    """Representation of a CLI parameter for manifest purposes."""

    name: str
    opts: Sequence[str]
    secondary_opts: Sequence[str]
    param_type_name: str
    required: bool
    nargs: Any
    help: str

    @classmethod
    def from_click(cls, param: click.Parameter) -> "ManifestParam":
        return cls(
            name=param.name or "",
            opts=list(getattr(param, "opts", []) or []),
            secondary_opts=list(getattr(param, "secondary_opts", []) or []),
            param_type_name=param.param_type_name,
            required=getattr(param, "required", False),
            nargs=getattr(param, "nargs", None),
            help=getattr(param, "help", "") or "",
        )

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "opts": list(self.opts),
            "secondary_opts": list(self.secondary_opts),
            "param_type_name": self.param_type_name,
            "required": self.required,
            "nargs": self.nargs,
            "help": self.help,
        }


def _resolve_command(app: CommandLike) -> click.Command:
    """Return a Click command from a Typer app or Click command."""

    if isinstance(app, click.Command):
        return app

    if Typer is not None and isinstance(app, Typer):
        if typer_get_command is None:  # pragma: no cover
            raise RuntimeError("Typer detected but typer_get_command is unavailable.")
        return typer_get_command(app)

    raise TypeError("Unsupported CLI application type; expected Typer or Click command.")


def build_manifest(
    app: CommandLike,
    *,
    root_command_name: str = "cli",
) -> Dict[str, Any]:
    """Build a recursive manifest for the given Typer/Click application."""

    command = _resolve_command(app)

    def serialize(cmd: click.Command, path: Tuple[str, ...]) -> Dict[str, Any]:
        ctx = click.Context(cmd)
        help_text = (cmd.help or "").strip() or cmd.get_help(ctx).strip()

        entry = {
            "command": " ".join((root_command_name, *path)).strip(),
            "help": help_text,
            "params": [ManifestParam.from_click(p).as_dict() for p in getattr(cmd, "params", [])],
            "children": [],
        }

        if hasattr(cmd, "list_commands"):
            for name in cmd.list_commands(ctx):
                sub = cmd.get_command(ctx, name)
                if sub is not None:
                    entry["children"].append(serialize(sub, (*path, name)))

        return entry

    return serialize(command, ())


def write_manifest(
    app: CommandLike,
    output_path: Union[str, Path],
    *,
    root_command_name: str = "cli",
    indent: int = 2,
) -> Path:
    """Generate a manifest and write it to ``output_path``."""

    manifest = build_manifest(app, root_command_name=root_command_name)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=indent), encoding="utf-8")
    return path


def render_manifest_list(manifest: Dict[str, Any]) -> str:
    """Render the manifest as a nested Markdown bullet list."""

    lines: List[str] = []

    def render(entry: Dict[str, Any], depth: int = 0) -> None:
        indent = "  " * depth
        first_line = (entry.get("help") or "").splitlines()[0]
        lines.append(f"{indent}- `{entry['command']}`: {first_line}")

        for param in entry.get("params", []):
            opts = param.get("opts", []) + param.get("secondary_opts", [])
            if not opts:
                continue
            help_text = param.get("help") or ""
            lines.append(f"{indent}  - *{', '.join(opts)}*: {help_text}")

        for child in entry.get("children", []):
            render(child, depth + 1)

    render(manifest)
    return "\n".join(lines)


def render_manifest_table(manifest: Dict[str, Any]) -> str:
    """Render the manifest as a Markdown table (command/param overview)."""

    rows: List[str] = ["Command | Type | Details", "--- | --- | ---"]

    def walk(entry: Dict[str, Any]) -> None:
        command = entry["command"]
        entry_type = "group" if entry.get("children") else "command"
        summary = (entry.get("help") or "").splitlines()[0]
        rows.append(f"`{command}` | {entry_type} | {summary}")

        for param in entry.get("params", []):
            opts = param.get("opts", []) + param.get("secondary_opts", [])
            if not opts:
                continue
            rows.append(
                f"`{command}` | option | **{', '.join(opts)}** — {param.get('help') or ''}"
            )

        for child in entry.get("children", []):
            walk(child)

    walk(manifest)
    return "\n".join(rows)
