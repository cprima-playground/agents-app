"""
Summarize command - Generate persona-based summaries from transcripts.

Uses PersonaSummarizer with OpenRouter API to generate persona-specific
summaries from transcript files using a two-pass hierarchical approach.
"""

import json
import logging
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from ...personas import (
    PersonaLoader,
    PersonaSummarizer,
    SummaryValidator,
    load_personas,
)
from ...transcript_utils import build_llm_input, get_adapter

app = typer.Typer(help="Generate persona-based summaries from transcripts")
console = Console()
logger = logging.getLogger(__name__)


@app.command()
def generate(
    transcript: Path = typer.Argument(
        ...,
        help="Path to transcript JSON file",
        exists=True,
    ),
    personas: Optional[List[str]] = typer.Option(
        None,
        "--persona",
        "-p",
        help="Specific personas to generate (default: all enabled)",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path (default: next to transcript as summaries.json)",
    ),
    validate_summaries: bool = typer.Option(
        True,
        "--validate/--no-validate",
        help="Run quality validation on generated summaries",
    ),
    model: Optional[str] = typer.Option(
        None,
        "--model",
        "-m",
        help="Override OpenRouter model (default: from .env)",
    ),
    max_tokens: int = typer.Option(
        2000,
        "--max-tokens",
        help="Maximum tokens per summary",
    ),
    temperature: float = typer.Option(
        0.3,
        "--temperature",
        help="LLM temperature (0.0-1.0)",
    ),
):
    """
    Generate persona-based summaries from a transcript.

    Uses OpenRouter API to generate summaries tailored to different personas
    (Developer, Architect, Manager, etc.) using a two-pass hierarchical approach.

    Example:
        agents-pub summarize generate transcript.json
        agents-pub summarize generate transcript.json --persona developer --persona architect
        agents-pub summarize generate transcript.json --model anthropic/claude-3-opus
    """
    try:
        # Load transcript
        console.print(f"[cyan]Loading transcript:[/cyan] {transcript}")
        with open(transcript, "r", encoding="utf-8") as f:
            transcript_data = json.load(f)

        # Get appropriate adapter and extract metadata
        adapter = get_adapter(transcript_data)

        # Extract structured metadata using the adapter
        try:
            work = adapter.extract_work(transcript_data)
            console.print(f"[dim]Title:[/dim] {work.title}")

            # Get video ID from identifiers
            video_id = "unknown"
            for identifier in work.identifiers:
                if identifier.scheme == "youtube_id":
                    video_id = identifier.value
                    break
            console.print(f"[dim]Video ID:[/dim] {video_id}")

            # Prepare metadata dict for downstream use
            metadata = {
                "title": work.title,
                "id": video_id,
                "uploader": work.creators[0].name if work.creators else None,
                "duration": work.duration,
            }
        except (AttributeError, ValueError) as e:
            # Fallback to simple extraction if adapter doesn't support extract_work()
            logger.warning(f"Could not extract structured metadata: {e}")
            meta = transcript_data.get("metadata", {})
            metadata = {
                "title": meta.get("title", "Unknown"),
                "id": meta.get("id", "unknown"),
                "uploader": meta.get("uploader"),
                "duration": meta.get("duration"),
            }
            console.print(f"[dim]Title:[/dim] {metadata['title']}")
            console.print(f"[dim]Video ID:[/dim] {metadata['id']}")

        # Convert transcript to LLM input format
        logger.info("Converting transcript to LLM input format")
        transcript_text = build_llm_input(transcript_data)
        logger.debug(f"Transcript length: {len(transcript_text)} characters")

        # Load personas
        console.print("[cyan]Loading persona configurations...[/cyan]")
        all_personas = load_personas()

        # Filter personas if specified
        if personas:
            persona_ids = set(personas)
            selected_personas = [p for p in all_personas if p.id in persona_ids]

            # Check for unknown personas
            found_ids = {p.id for p in selected_personas}
            unknown = persona_ids - found_ids
            if unknown:
                console.print(f"[yellow]Warning: Unknown personas: {', '.join(unknown)}[/yellow]")

            if not selected_personas:
                console.print("[red]Error: No valid personas selected[/red]")
                raise typer.Exit(code=1)
        else:
            # Use all enabled personas
            selected_personas = [p for p in all_personas if p.enabled]

        console.print(f"[dim]Selected personas:[/dim] {', '.join(p.name for p in selected_personas)}")

        # Initialize summarizer
        from ...llm import get_client, OpenRouterConfig

        if model:
            # Custom model specified
            from dataclasses import replace
            config = OpenRouterConfig.from_env()
            config = replace(config, model=model)
            llm_client = get_client(config)
        else:
            # Use default from env
            llm_client = get_client()

        console.print(f"[dim]Using model:[/dim] {llm_client.model_name}")

        summarizer = PersonaSummarizer(client=llm_client)

        # Generate summaries with progress
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(
                f"Generating summaries for {len(selected_personas)} personas...",
                total=None,
            )

            collection = summarizer.generate_summaries(
                transcript_text=transcript_text,
                personas=selected_personas,
                metadata=metadata,
                video_id=metadata["id"],
            )

            progress.update(task, completed=True)

        # Report results
        console.print(f"[green]✓ Generated {len(collection.personas)} summaries[/green]")
        total_tokens = sum(p.token_count for p in collection.personas)
        console.print(f"[dim]Total tokens used:[/dim] {total_tokens:,}")

        for persona_summary in collection.personas:
            console.print(
                f"  [dim]•[/dim] {persona_summary.persona_name}: "
                f"{persona_summary.token_count:,} tokens"
            )

        # Validate if requested
        if validate_summaries:
            console.print("[cyan]Running quality validation...[/cyan]")
            validator = SummaryValidator()
            validation_results = validator.validate_collection(
                collection, selected_personas, transcript_text
            )

            for persona_id, result in validation_results.items():
                if result.errors:
                    console.print(f"[yellow]  ⚠ {persona_id}: {len(result.errors)} errors[/yellow]")
                    for error in result.errors[:3]:  # Show first 3
                        console.print(f"    [dim]• {error}[/dim]")
                elif result.warnings:
                    console.print(f"[dim]  • {persona_id}: {len(result.warnings)} warnings[/dim]")
                else:
                    console.print(f"[green]  ✓ {persona_id}: valid[/green]")

        # Determine output path
        if output is None:
            output = transcript.parent / "summaries.json"

        # Save summaries
        console.print(f"[cyan]Saving summaries to:[/cyan] {output}")
        output.parent.mkdir(parents=True, exist_ok=True)

        with open(output, "w", encoding="utf-8") as f:
            json.dump(collection.to_dict(), f, indent=2, ensure_ascii=False)

        console.print(f"[green]✓ Summaries saved successfully[/green]")
        console.print(f"[dim]Output:[/dim] {output}")

    except FileNotFoundError as e:
        console.print(f"[red]Error: File not found: {e}[/red]")
        raise typer.Exit(code=1)
    except json.JSONDecodeError as e:
        console.print(f"[red]Error: Invalid JSON in transcript file: {e}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("Unexpected error during summarization")
        raise typer.Exit(code=2)


@app.command()
def validate(
    summary_file: Path = typer.Argument(
        ...,
        help="Path to summaries JSON file",
        exists=True,
    ),
    transcript: Optional[Path] = typer.Option(
        None,
        "--transcript",
        "-t",
        help="Original transcript for grounding validation",
    ),
):
    """
    Validate existing summaries for quality.

    Runs validation checks: length, structure, grounding, citations.

    Example:
        agents-pub summarize validate summaries.json --transcript transcript.json
    """
    try:
        # Load summaries
        console.print(f"[cyan]Loading summaries:[/cyan] {summary_file}")
        with open(summary_file, "r", encoding="utf-8") as f:
            summaries_data = json.load(f)

        from ...personas import SummaryCollection
        collection = SummaryCollection.from_dict(summaries_data)

        console.print(f"[dim]Video:[/dim] {collection.video_title}")
        console.print(f"[dim]Personas:[/dim] {len(collection.personas)}")

        # Load transcript if provided
        transcript_text = None
        if transcript:
            console.print(f"[cyan]Loading transcript:[/cyan] {transcript}")
            with open(transcript, "r", encoding="utf-8") as f:
                transcript_data = json.load(f)
            from ...transcript_utils import build_llm_input
            transcript_text = build_llm_input(transcript_data)

        # Load personas for validation rules
        all_personas = load_personas()
        persona_configs = {p.id: p for p in all_personas}

        # Validate
        console.print("[cyan]Running validation checks...[/cyan]")
        validator = SummaryValidator()

        has_errors = False
        has_warnings = False

        for persona_summary in collection.personas:
            persona_config = persona_configs.get(persona_summary.persona_id)
            if not persona_config:
                console.print(f"[yellow]Warning: No config for persona '{persona_summary.persona_id}'[/yellow]")
                continue

            result = validator.validate_summary(
                persona_summary, persona_config, transcript_text
            )

            if result.errors:
                has_errors = True
                console.print(f"\n[red]{persona_summary.persona_name} - {len(result.errors)} errors:[/red]")
                for error in result.errors:
                    console.print(f"  [red]✗ {error}[/red]")

            if result.warnings:
                has_warnings = True
                console.print(f"\n[yellow]{persona_summary.persona_name} - {len(result.warnings)} warnings:[/yellow]")
                for warning in result.warnings:
                    console.print(f"  [yellow]⚠ {warning}[/yellow]")

            if not result.errors and not result.warnings:
                console.print(f"[green]✓ {persona_summary.persona_name}: Valid[/green]")

        # Summary
        console.print()
        if has_errors:
            console.print("[red]Validation failed with errors[/red]")
            raise typer.Exit(code=1)
        elif has_warnings:
            console.print("[yellow]Validation passed with warnings[/yellow]")
        else:
            console.print("[green]✓ All summaries valid[/green]")

    except FileNotFoundError as e:
        console.print(f"[red]Error: File not found: {e}[/red]")
        raise typer.Exit(code=1)
    except json.JSONDecodeError as e:
        console.print(f"[red]Error: Invalid JSON: {e}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("Unexpected error during validation")
        raise typer.Exit(code=2)
