from __future__ import annotations

from cli_docgen import (
    build_manifest,
    render_manifest_list,
    render_manifest_table,
)

import click


def make_sample_app():
    @click.group(help="Sample CLI for testing manifest extraction.")
    def app():
        pass

    @app.command()
    @click.argument("name")
    @click.option("--verbose", is_flag=True, help="Enable verbose greeting.")
    def greet(name: str, verbose: bool) -> None:
        """Say hello to a user."""

    @app.command()
    def bye() -> None:
        """Say goodbye."""

    return app


def test_build_manifest_basic_structure() -> None:
    app = make_sample_app()

    manifest = build_manifest(app, root_command_name="sample")

    assert manifest["command"] == "sample"
    # Two child commands registered on the app
    child_commands = [child["command"] for child in manifest["children"]]
    assert "sample greet" in child_commands
    assert "sample bye" in child_commands

    greet_entry = next(child for child in manifest["children"] if child["command"] == "sample greet")
    param_names = [param["name"] for param in greet_entry["params"]]
    assert "name" in param_names
    assert "verbose" in param_names


def test_render_helpers_include_commands() -> None:
    app = make_sample_app()
    manifest = build_manifest(app, root_command_name="sample")

    list_output = render_manifest_list(manifest)
    assert "sample greet" in list_output

    table_output = render_manifest_table(manifest)
    assert "`sample bye`" in table_output
