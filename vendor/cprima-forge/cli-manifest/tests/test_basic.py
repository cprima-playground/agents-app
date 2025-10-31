import click

from cli_manifest import build_manifest, render_manifest_list


@click.group()
def cli():
    """Root CLI."""


@cli.command()
def hello():
    """Say hello."""


def test_build_manifest_minimal():
    manifest = build_manifest(cli, root_command_name="cli")
    assert manifest["name"] == "cli"
    assert len(manifest["commands"]) == 1

    hello_cmd = manifest["commands"][0]
    assert hello_cmd["name"] == "hello"
    assert hello_cmd["path"] == "cli hello"
    assert hello_cmd["help"] == "Say hello."
    assert hello_cmd["params"] == []
    assert hello_cmd["commands"] == []


def test_render_manifest_list():
    manifest = build_manifest(cli, root_command_name="cli")
    output = render_manifest_list(manifest)
    assert "- cli hello: Say hello." in output
