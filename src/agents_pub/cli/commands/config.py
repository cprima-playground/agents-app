"""
Config command - Configuration validation and management.

Planned functionality:
- Validate persona configurations
- Show current configuration
- List available personas
- Check environment variables
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Configuration validation and management")
console = Console()


@app.command()
def validate(
    config_file: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Persona config file to validate (default: bundled)",
    ),
    schema: bool = typer.Option(
        True,
        "--schema/--no-schema",
        help="Validate against JSON Schema",
    ),
):
    """
    Validate persona configuration.

    Checks persona configuration for:
    - JSON Schema compliance
    - Required fields
    - Inheritance chains
    - Circular references

    Example:
        agents-pub config validate
        agents-pub config validate --config custom-personas.json
    """
    console.print("[yellow]Validating configuration...[/yellow]")
    if config_file:
        console.print(f"[dim]Config file: {config_file}[/dim]")
    console.print("[dim]Command coming soon...[/dim]")
    raise NotImplementedError("Config validate command not yet implemented")


@app.command()
def show(
    show_all: bool = typer.Option(
        False,
        "--all",
        "-a",
        help="Show all personas including disabled",
    ),
):
    """
    Show current configuration.

    Displays loaded persona configurations with their settings.

    Example:
        agents-pub config show
        agents-pub config show --all
    """
    console.print("[yellow]Current configuration:[/yellow]")
    console.print("[dim]Command coming soon...[/dim]")
    raise NotImplementedError("Config show command not yet implemented")


@app.command()
def personas():
    """
    List available personas.

    Shows all available persona IDs, names, and enabled status.

    Example:
        agents-pub config personas
    """
    console.print("[yellow]Available personas:[/yellow]")
    console.print("[dim]Command coming soon...[/dim]")
    raise NotImplementedError("Config personas command not yet implemented")


@app.command()
def check():
    """
    Check environment and dependencies.

    Verifies:
    - Required environment variables (OPENROUTER_API_KEY)
    - Python version
    - Package dependencies
    - Configuration file accessibility

    Example:
        agents-pub config check
    """
    console.print("[yellow]Checking environment...[/yellow]")
    console.print("[dim]Command coming soon...[/dim]")
    raise NotImplementedError("Config check command not yet implemented")


@app.command()
def channels(
    show_all: bool = typer.Option(
        False,
        "--all",
        "-a",
        help="Show all channels including disabled",
    ),
):
    """
    List available publication channels.

    Shows all channels defined in data/channels/catalog.yaml with their
    type, owner, and metadata (repo, branch, staging directory).

    Example:
        agents-pub config channels
        agents-pub config channels --all
    """
    from agents_pub.channels import load_catalog

    try:
        catalog = load_catalog()
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        console.print("[dim]Run from project root or create data/channels/catalog.yaml[/dim]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Failed to load channel catalog:[/red] {e}")
        raise typer.Exit(1)

    # Filter channels
    channels_to_show = catalog.channels if show_all else catalog.list_enabled_channels()

    if not channels_to_show:
        console.print("[yellow]No channels found[/yellow]")
        return

    # Create table
    table = Table(title="Publication Channels", show_header=True, header_style="bold cyan")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Label", style="white")
    table.add_column("Type", style="magenta")
    table.add_column("Owner", style="blue")
    table.add_column("Repo", style="green")
    table.add_column("Branch", style="yellow")
    table.add_column("Staging", style="dim")
    table.add_column("Status", justify="center")

    for channel in channels_to_show:
        status = "✓" if channel.enabled else "✗"
        status_style = "green" if channel.enabled else "red"

        table.add_row(
            channel.id,
            channel.label,
            channel.type,
            channel.owner,
            channel.metadata.repo or "-",
            channel.metadata.branch or "-",
            channel.metadata.staging_dir or "-",
            f"[{status_style}]{status}[/{status_style}]",
        )

    console.print(table)
    console.print(f"\n[dim]Total: {len(channels_to_show)} channel(s)[/dim]")

    if not show_all and len(channels_to_show) < len(catalog.channels):
        disabled_count = len(catalog.channels) - len(channels_to_show)
        console.print(f"[dim]({disabled_count} disabled channel(s) hidden, use --all to show)[/dim]")
