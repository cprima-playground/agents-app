"""
Publish command - Publication scheduling and execution.

Manages publication schedules and executes publishing to configured channels.
"""

from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Publication scheduling and execution")
console = Console()


@app.command()
def status(
    channel: Optional[str] = typer.Option(
        None,
        "--channel",
        "-c",
        help="Filter by channel ID",
    ),
    status_filter: Optional[str] = typer.Option(
        None,
        "--status",
        "-s",
        help="Filter by status (planned, in-progress, shipped, cancelled)",
    ),
):
    """
    Show publication schedule status.

    Displays all scheduled publications with their status, channels,
    and timestamps. Use filters to narrow down results.

    Example:
        agents-pub publish status
        agents-pub publish status --channel my-gh-pages
        agents-pub publish status --status shipped
    """
    from agents_pub.channels import load_schedule, load_catalog

    try:
        schedule = load_schedule()
        catalog = load_catalog()
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        console.print("[dim]Run from project root or create data/channels/schedule.yaml[/dim]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Failed to load schedule:[/red] {e}")
        raise typer.Exit(1)

    # Apply filters
    entries = schedule.entries
    if channel:
        entries = [e for e in entries if e.channel == channel]
    if status_filter:
        entries = [e for e in entries if e.status == status_filter]

    if not entries:
        console.print("[yellow]No schedule entries found[/yellow]")
        if channel or status_filter:
            console.print("[dim]Try removing filters or adding entries to schedule[/dim]")
        return

    # Create table
    table = Table(title="Publication Schedule", show_header=True, header_style="bold cyan")
    table.add_column("Channel", style="cyan", no_wrap=True)
    table.add_column("Status", justify="center")
    table.add_column("Publication ID", style="white")
    table.add_column("Source", style="dim")
    table.add_column("Published At", style="green")
    table.add_column("Notes", style="dim", max_width=40)

    for entry in entries:
        # Color status based on value
        status_colors = {
            "planned": "yellow",
            "in-progress": "blue",
            "shipped": "green",
            "cancelled": "red",
        }
        status_color = status_colors.get(entry.status, "white")
        status_text = f"[{status_color}]{entry.status}[/{status_color}]"

        # Get channel label
        channel_obj = catalog.get_channel(entry.channel)
        channel_display = f"{entry.channel}\n[dim]{channel_obj.label if channel_obj else 'Unknown'}[/dim]"

        # Format source
        source = entry.summary_path or entry.transcript_source or "-"
        if entry.persona_ids:
            source += f"\n[dim]Personas: {', '.join(entry.persona_ids[:3])}[/dim]"

        table.add_row(
            channel_display,
            status_text,
            entry.publication_id or "-",
            source,
            entry.published_at or entry.window_start or "-",
            entry.notes or "",
        )

    console.print(table)
    console.print(f"\n[dim]Total: {len(entries)} entry/entries[/dim]")

    # Show statistics
    shipped = len([e for e in entries if e.status == "shipped"])
    planned = len([e for e in entries if e.status == "planned"])
    in_progress = len([e for e in entries if e.status == "in-progress"])

    if shipped or planned or in_progress:
        console.print(f"[dim]Shipped: {shipped} | Planned: {planned} | In Progress: {in_progress}[/dim]")


@app.command()
def schedule(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel ID to publish to"),
    publication_id: Optional[str] = typer.Option(
        None,
        "--id",
        help="Publication identifier",
    ),
    summary_path: Optional[Path] = typer.Option(
        None,
        "--summary",
        help="Path to summaries.json file",
    ),
    transcript_source: Optional[Path] = typer.Option(
        None,
        "--transcript",
        help="Path to transcript source directory",
    ),
    persona_ids: Optional[str] = typer.Option(
        None,
        "--personas",
        help="Comma-separated persona IDs",
    ),
    window_start: Optional[str] = typer.Option(
        None,
        "--start",
        help="Publication window start (ISO format: 2025-01-01T09:00:00Z)",
    ),
    window_end: Optional[str] = typer.Option(
        None,
        "--end",
        help="Publication window end (ISO format: 2025-01-01T17:00:00Z)",
    ),
    notes: Optional[str] = typer.Option(
        None,
        "--notes",
        help="Notes about this publication",
    ),
):
    """
    Schedule a new publication.

    Adds a planned publication entry to the schedule. The entry will have
    'planned' status and can be updated later.

    Example:
        agents-pub publish schedule \\
            --channel my-gh-pages \\
            --summary workspace/transcripts/video/summaries.json \\
            --start 2025-02-01T09:00:00Z \\
            --notes "Monthly video summary"
    """
    from agents_pub.channels import load_channel, add_schedule_entry, ChannelSchedule

    # Validate channel exists
    try:
        channel_obj = load_channel(channel)
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    # Parse persona IDs
    persona_list = []
    if persona_ids:
        persona_list = [p.strip() for p in persona_ids.split(",")]

    # Create schedule entry
    entry = ChannelSchedule(
        channel=channel,
        status="planned",
        publication_id=publication_id,
        summary_path=str(summary_path) if summary_path else None,
        transcript_source=str(transcript_source) if transcript_source else None,
        persona_ids=persona_list,
        window_start=window_start,
        window_end=window_end,
        notes=notes,
    )

    # Add to schedule
    try:
        add_schedule_entry(entry)
    except Exception as e:
        console.print(f"[red]Failed to add schedule entry:[/red] {e}")
        raise typer.Exit(1)

    console.print("[green]✓[/green] Publication scheduled successfully")
    console.print(f"\n[bold]Channel:[/bold] {channel_obj.label} ({channel})")
    console.print(f"[bold]Status:[/bold] planned")
    if publication_id:
        console.print(f"[bold]ID:[/bold] {publication_id}")
    if window_start:
        console.print(f"[bold]Window:[/bold] {window_start} to {window_end or 'not specified'}")
    if summary_path:
        console.print(f"[bold]Summary:[/bold] {summary_path}")
    if persona_list:
        console.print(f"[bold]Personas:[/bold] {', '.join(persona_list)}")

    console.print("\n[dim]Use 'agents-pub publish status' to view all scheduled publications[/dim]")


@app.command()
def execute(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel ID to publish to"),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview actions without executing",
    ),
):
    """
    Execute publication to a channel.

    Runs the publishing script for the specified channel. For GitHub Pages
    channels, this will push staged content to the configured repository.

    Example:
        agents-pub publish execute --channel my-gh-pages --dry-run
        agents-pub publish execute --channel my-gh-pages
    """
    from agents_pub.channels import load_channel

    # Validate channel exists
    try:
        channel_obj = load_channel(channel)
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    console.print(f"[yellow]Publishing to channel:[/yellow] {channel_obj.label}")
    console.print(f"[dim]Type: {channel_obj.type}[/dim]")
    console.print(f"[dim]Owner: {channel_obj.owner}[/dim]")

    if dry_run:
        console.print("\n[yellow]DRY RUN MODE - No changes will be made[/yellow]")

    if channel_obj.type == "github-pages":
        console.print(f"\n[bold]GitHub Pages Configuration:[/bold]")
        console.print(f"  Repo: {channel_obj.metadata.repo}")
        console.print(f"  Branch: {channel_obj.metadata.branch}")
        console.print(f"  Pages Dir: {channel_obj.metadata.pages_dir}")
        console.print(f"  Staging Dir: {channel_obj.metadata.staging_dir}")

        console.print("\n[dim]Use tools/publish/github_pages.py to execute GitHub Pages publishing[/dim]")
        console.print(f"[dim]Example: uv run python tools/publish/github_pages.py --channel {channel}[/dim]")
    else:
        console.print(f"\n[yellow]Publishing for type '{channel_obj.type}' not yet implemented[/yellow]")

    raise typer.Exit(0)
