"""
Build command - Generate HTML pages from summaries.

Generates publication-ready HTML pages from persona summaries using
Jinja2 templates with theme support (Solarized Light, Solarized Dark, DHL).
"""

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from ...rendering import build_html_page, RendererConfig

app = typer.Typer(help="Generate HTML pages from summaries")
console = Console()
logger = logging.getLogger(__name__)


@app.command()
def pages(
    summary_file: Path = typer.Argument(
        ...,
        help="Path to summaries JSON file",
        exists=True,
    ),
    output_dir: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output directory (default: next to summaries.json)",
    ),
    template_dir: Optional[Path] = typer.Option(
        None,
        "--templates",
        "-t",
        help="Custom template directory",
    ),
):
    """
    Generate HTML pages from summary data.

    Creates publication-ready HTML with:
    - Theme switcher (Solarized Light, Solarized Dark, DHL)
    - Tabbed persona summaries
    - Markdown to HTML conversion
    - Copy-to-clipboard functionality
    - Responsive design

    Example:
        agents-pub build pages workspace/transcripts/video/summaries.json
        agents-pub build pages summaries.json --output docs/video/
    """
    try:
        console.print(f"[cyan]Building HTML from:[/cyan] {summary_file}")

        # Find corresponding transcript JSON in same directory
        transcript_file = None
        for pattern in ['transcript*.json', 'transcript-*.json']:
            matches = list(summary_file.parent.glob(pattern))
            if matches:
                transcript_file = matches[0]
                console.print(f"[dim]Found transcript:[/dim] {transcript_file.name}")
                break

        if not transcript_file:
            console.print("[yellow]Warning: No transcript JSON found, using summaries only[/yellow]")

        # Determine output path
        if output_dir:
            output_path = output_dir / "index.html"
        else:
            output_path = summary_file.parent / "index.html"

        console.print(f"[dim]Output:[/dim] {output_path}")

        # Setup renderer config
        config = RendererConfig(template_dir=template_dir)

        # Build HTML with progress indicator
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Generating HTML pages...", total=None)

            index_path, standalone_path = build_html_page(
                summaries_json=summary_file,
                transcript_json=transcript_file,
                output_path=output_path,
                renderer_config=config,
            )

            progress.update(task, completed=True)

        # Report success
        console.print(f"[green]✓ HTML pages generated successfully[/green]")
        console.print(f"\n[cyan]Generated files:[/cyan]")
        console.print(f"  • [bold]index.html[/bold] (with external assets)")
        console.print(f"    {index_path}")
        console.print(f"  • [bold]standalone.html[/bold] (fully self-contained)")
        console.print(f"    {standalone_path}")
        console.print(f"\n[dim]Assets copied to:[/dim] {index_path.parent / 'assets'}")

        # Show how to view
        console.print(f"\n[cyan]To view:[/cyan]")
        console.print(f"  Open {index_path} in your browser")
        console.print(f"  Or share the portable: {standalone_path}")

    except FileNotFoundError as e:
        console.print(f"[red]Error: File not found: {e}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("Unexpected error during HTML generation")
        raise typer.Exit(code=2)


@app.command()
def index(
    docs_dir: Path = typer.Argument(
        Path("docs"),
        help="Documentation directory to index",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output index file (default: docs/data/index.json)",
    ),
):
    """
    Generate search index from built pages.

    Creates searchable index of all transcripts and summaries.

    Example:
        agents-pub build index
        agents-pub build index docs/ --output custom-index.json
    """
    console.print(f"[yellow]Build search index from: {docs_dir}[/yellow]")
    console.print("[dim]Command coming soon...[/dim]")
    raise NotImplementedError("Build index command not yet implemented")
