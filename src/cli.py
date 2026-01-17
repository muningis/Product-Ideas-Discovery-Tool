"""CLI interface for Product Ideas Discovery Tool."""

from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .config import (
    BUILTIN_PRESETS,
    ConfigError,
    get_db_path,
    get_output_dir,
    load_config,
    resolve_focus,
    validate_credentials,
    validate_perplexity_templates,
    validate_preset_names,
)
from .storage.database import Database

# Initialize Typer app
app = typer.Typer(
    name="product-ideas",
    help="CLI tool to discover product ideas by analyzing market gaps from ProductHunt, Reddit, Twitter/X, and HackerNews",
    add_completion=False,
)

# Rich console for styled output
console = Console()
error_console = Console(stderr=True)

# Global state
class State:
    """Global CLI state."""

    config_path: Optional[str] = None
    json_output: bool = False
    verbose: bool = False
    quiet: bool = False


state = State()


# Callback for global options
@app.callback()
def main(
    config: Annotated[
        Optional[str],
        typer.Option(
            "--config",
            "-c",
            help="Path to configuration file",
        ),
    ] = None,
    json_output: Annotated[
        bool,
        typer.Option(
            "--json",
            help="Output in JSON format",
        ),
    ] = False,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            "-v",
            help="Enable verbose logging",
        ),
    ] = False,
    quiet: Annotated[
        bool,
        typer.Option(
            "--quiet",
            "-q",
            help="Suppress non-error output",
        ),
    ] = False,
) -> None:
    """Product Ideas Discovery Tool - Find market gaps and generate product proposals."""
    state.config_path = config
    state.json_output = json_output
    state.verbose = verbose
    state.quiet = quiet


@app.command()
def version() -> None:
    """Show version information."""
    if state.json_output:
        console.print_json(data={"version": __version__})
    else:
        console.print(f"Product Ideas Discovery Tool v{__version__}")


@app.command()
def presets() -> None:
    """List all available focus presets."""
    try:
        app_config, _ = load_config(state.config_path)

        # Collect all presets
        all_presets = []

        # Built-in presets
        for name, preset in BUILTIN_PRESETS.items():
            all_presets.append({
                "name": name,
                "description": preset.description,
                "source": "built-in",
                "focus_context": preset.focus_context,
            })

        # User-defined presets from config
        for name, preset in app_config.analysis.presets.items():
            all_presets.append({
                "name": name,
                "description": preset.description,
                "source": "config",
                "focus_context": preset.focus_context,
            })

        if state.json_output:
            console.print_json(data={"presets": all_presets})
        else:
            table = Table(title="Available Focus Presets")
            table.add_column("Name", style="cyan")
            table.add_column("Description")
            table.add_column("Source", style="dim")

            for preset in all_presets:
                table.add_row(
                    preset["name"],
                    preset["description"],
                    preset["source"],
                )

            console.print(table)

    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


# ============================================================================
# Cache subcommand group
# ============================================================================
cache_app = typer.Typer(help="Manage analysis cache")
app.add_typer(cache_app, name="cache")


@cache_app.command("clear")
def cache_clear(
    stage: Annotated[
        Optional[str],
        typer.Option(
            "--stage",
            "-s",
            help="Clear specific stage only: summarize, cross_reference, validate, gaps, proposal",
        ),
    ] = None,
) -> None:
    """Clear analysis cache."""
    from .storage.models import AnalysisStage

    try:
        app_config, _ = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        stage_enum = None
        if stage:
            try:
                stage_enum = AnalysisStage(stage)
            except ValueError:
                error_console.print(f"[red]Invalid stage: {stage}[/red]")
                error_console.print(
                    "Valid stages: summarize, cross_reference, validate, gaps, proposal"
                )
                raise typer.Exit(1)

        deleted = db.clear_cache(stage_enum)

        if state.json_output:
            console.print_json(data={"cleared": deleted, "stage": stage})
        else:
            if not state.quiet:
                console.print("[green]Cache cleared successfully.[/green]")
                console.print(f"  Removed: {deleted} cached entries")

    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@cache_app.command("stats")
def cache_stats() -> None:
    """Show cache statistics."""
    try:
        app_config, _ = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        stats = db.get_cache_stats()

        if state.json_output:
            console.print_json(data=stats)
        else:
            if not stats:
                console.print("Cache is empty.")
                return

            table = Table(title="Cache Statistics")
            table.add_column("Stage", style="cyan")
            table.add_column("Entries", justify="right")
            table.add_column("Size", justify="right")

            total_count = 0
            total_size = 0

            for stage_name, data in stats.items():
                count = data["count"]
                size = data["size"]
                total_count += count
                total_size += size
                table.add_row(
                    stage_name,
                    str(count),
                    f"{size / 1024:.1f} KB" if size > 0 else "0 KB",
                )

            table.add_row(
                "─" * 15,
                "─" * 5,
                "─" * 10,
            )
            table.add_row(
                "[bold]Total[/bold]",
                f"[bold]{total_count}[/bold]",
                f"[bold]{total_size / 1024:.1f} KB[/bold]",
            )

            console.print(table)

    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


# ============================================================================
# Status command
# ============================================================================
@app.command()
def status() -> None:
    """Show current state of database and cache."""
    try:
        app_config, _ = load_config(state.config_path)
        db_path = get_db_path(app_config)
        db = Database(db_path)
        db.init_db()

        # Gather stats
        db_size = db.get_database_size()

        from .storage.models import Source

        source_stats = {}
        for source in Source:
            count = db.get_raw_post_count(source)
            last_scrape = db.get_last_scrape_date(source)
            source_stats[source.value] = {
                "count": count,
                "last_scrape": last_scrape.isoformat() if last_scrape else None,
            }

        cache_stats = db.get_cache_stats()
        recent_runs = db.get_recent_runs(5)
        api_usage = db.get_api_usage_summary()

        # Resolve current focus
        current_focus = resolve_focus(config=app_config)
        focus_source = "default"
        focus_preset_name = None

        # Determine source of focus
        if app_config.analysis.focus:
            focus_source = "config"
        elif app_config.analysis.focus_preset:
            focus_source = "preset"
            focus_preset_name = app_config.analysis.focus_preset
        else:
            focus_source = "default"
            focus_preset_name = "dev-tools"

        if state.json_output:
            console.print_json(
                data={
                    "database": {
                        "path": db_path,
                        "size_bytes": db_size,
                    },
                    "scraped_data": source_stats,
                    "cache": cache_stats,
                    "api_usage": api_usage,
                    "focus": {
                        "description": current_focus,
                        "source": focus_source,
                        "preset_name": focus_preset_name,
                    },
                    "recent_runs": [
                        {
                            "run_id": r.run_id,
                            "status": r.status.value,
                            "created_at": r.created_at.isoformat(),
                            "output": r.final_output_path,
                            "focus_description": r.focus_description,
                        }
                        for r in recent_runs
                    ],
                }
            )
        else:
            console.print("\n[bold]Product Idea Discovery Tool - Status[/bold]")
            console.print("━" * 40)

            # Database info
            console.print(f"\n[cyan]Database:[/cyan] {db_path}")
            console.print(f"  Size: {db_size / 1024 / 1024:.2f} MB")

            # Scraped data
            console.print("\n[cyan]Scraped Data:[/cyan]")
            for source, data in source_stats.items():
                last = data["last_scrape"][:10] if data["last_scrape"] else "never"
                console.print(f"  {source:12} {data['count']:>5} items (last: {last})")

            # Cache
            console.print("\n[cyan]Analysis Cache:[/cyan]")
            if cache_stats:
                total_cached = sum(s["count"] for s in cache_stats.values())
                total_size = sum(s["size"] for s in cache_stats.values())
                console.print(f"  Cached stages: {len(cache_stats)}")
                console.print(f"  Total entries: {total_cached}")
                console.print(f"  Cache size: {total_size / 1024:.1f} KB")
            else:
                console.print("  No cached data")

            # Active Focus
            console.print("\n[cyan]Active Focus:[/cyan]")
            if focus_preset_name:
                console.print(f"  {focus_preset_name} ({focus_source})")
            else:
                # Show truncated custom focus
                focus_display = current_focus[:50] + "..." if len(current_focus) > 50 else current_focus
                console.print(f"  \"{focus_display}\" ({focus_source})")

            # API Usage
            console.print("\n[cyan]API Usage:[/cyan]")
            if api_usage:
                for api_name, usage in api_usage.items():
                    calls = usage.get("total_calls", 0)
                    tokens = usage.get("total_tokens", 0)
                    if api_name == "perplexity":
                        console.print(f"  Perplexity: {calls:>5} queries")
                    elif api_name == "anthropic":
                        console.print(f"  Claude:     {calls:>5} calls, {tokens:,} tokens")
                    else:
                        console.print(f"  {api_name}: {calls:>5} calls")
            else:
                console.print("  No API usage recorded")

            # Recent runs
            console.print("\n[cyan]Recent Runs:[/cyan]")
            if recent_runs:
                for run in recent_runs[:3]:
                    status_color = (
                        "green" if run.status.value == "completed" else "yellow"
                    )
                    console.print(
                        f"  {run.run_id[:8]}... | {run.created_at.strftime('%Y-%m-%d')} | "
                        f"[{status_color}]{run.status.value}[/{status_color}]"
                    )
            else:
                console.print("  No runs yet")

            console.print()

    except FileNotFoundError:
        error_console.print("[red]Database not found.[/red]")
        raise typer.Exit(1)
    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


# ============================================================================
# Export command
# ============================================================================
@app.command()
def export(
    format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format: json, csv",
        ),
    ] = "json",
    output: Annotated[
        Optional[str],
        typer.Option(
            "--output",
            "-o",
            help="Output file path",
        ),
    ] = None,
    sources: Annotated[
        Optional[str],
        typer.Option(
            "--sources",
            "-s",
            help="Filter by sources (comma-separated)",
        ),
    ] = None,
    content_type: Annotated[
        Optional[str],
        typer.Option(
            "--type",
            "-t",
            help="Filter by content type",
        ),
    ] = None,
) -> None:
    """Export scraped data to file."""
    import csv
    import json
    from datetime import datetime

    from .storage.models import ContentType, Source

    try:
        app_config, _ = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        # Parse filters
        source_filter = None
        if sources:
            source_list = [s.strip() for s in sources.split(",")]
            # Map short names to Source enum
            source_map = {
                "ph": Source.PRODUCTHUNT,
                "producthunt": Source.PRODUCTHUNT,
                "reddit": Source.REDDIT,
                "twitter": Source.TWITTER,
                "hn": Source.HACKERNEWS,
                "hackernews": Source.HACKERNEWS,
            }
            source_filter = [source_map.get(s.lower()) for s in source_list if s.lower() in source_map]

        type_filter = None
        if content_type:
            try:
                type_filter = ContentType(content_type)
            except ValueError:
                error_console.print(f"[red]Invalid content type: {content_type}[/red]")
                raise typer.Exit(1)

        # Get data
        if source_filter:
            all_content = []
            for src in source_filter:
                all_content.extend(db.get_normalized_content(source=src, content_type=type_filter))
        else:
            all_content = db.get_normalized_content(content_type=type_filter)

        # Determine output path
        if output is None:
            timestamp = datetime.now().strftime("%Y-%m-%d")
            output = f"export-{timestamp}.{format}"

        output_path = Path(output)

        # Export
        if format == "json":
            data = [
                {
                    "id": c.id,
                    "source": c.source.value,
                    "content_type": c.content_type.value,
                    "title": c.title,
                    "body": c.body,
                    "engagement_score": c.engagement_score,
                    "external_url": c.external_url,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                }
                for c in all_content
            ]
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2)

        elif format == "csv":
            with open(output_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        "id",
                        "source",
                        "content_type",
                        "title",
                        "body",
                        "engagement_score",
                        "external_url",
                        "created_at",
                    ]
                )
                for c in all_content:
                    writer.writerow(
                        [
                            c.id,
                            c.source.value,
                            c.content_type.value,
                            c.title,
                            c.body,
                            c.engagement_score,
                            c.external_url,
                            c.created_at.isoformat() if c.created_at else "",
                        ]
                    )
        else:
            error_console.print(f"[red]Unsupported format: {format}[/red]")
            raise typer.Exit(1)

        if state.json_output:
            console.print_json(
                data={
                    "format": format,
                    "records": len(all_content),
                    "output": str(output_path),
                }
            )
        else:
            if not state.quiet:
                console.print(f"[green]Exported {len(all_content)} records to {output_path}[/green]")

    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


# ============================================================================
# Scrape command
# ============================================================================
@app.command()
def scrape(
    sources: Annotated[
        Optional[str],
        typer.Option(
            "--sources",
            "-s",
            help="Sources to scrape (comma-separated): producthunt,reddit,twitter,hackernews,perplexity or 'all'",
        ),
    ] = "all",
    days: Annotated[
        int,
        typer.Option(
            "--days",
            "-d",
            help="Number of days to look back",
        ),
    ] = 90,
    limit: Annotated[
        Optional[int],
        typer.Option(
            "--limit",
            "-l",
            help="Maximum items to scrape per source",
        ),
    ] = None,
    focus: Annotated[
        Optional[str],
        typer.Option(
            "--focus",
            help="Custom focus description for Perplexity queries",
        ),
    ] = None,
    focus_preset: Annotated[
        Optional[str],
        typer.Option(
            "--focus-preset",
            help="Preset focus category for Perplexity queries",
        ),
    ] = None,
) -> None:
    """Scrape data from specified sources."""
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

    from .scrapers import get_all_scrapers, get_scraper, parse_sources

    try:
        app_config, env = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        # Validate mutual exclusivity of focus options
        if focus and focus_preset:
            error_console.print("[red]Error: --focus and --focus-preset are mutually exclusive. Use one or the other.[/red]")
            raise typer.Exit(2)

        # Validate Perplexity query templates if configured
        template_errors = validate_perplexity_templates(app_config)
        if template_errors:
            for err in template_errors:
                error_console.print(f"[red]{err}[/red]")
            raise typer.Exit(2)

        # Resolve focus context for Perplexity
        resolved_focus = None
        try:
            resolved_focus = resolve_focus(focus, focus_preset, app_config)
        except ConfigError as e:
            error_console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(2)

        # Validate credentials
        cred_errors = validate_credentials(env)
        if cred_errors and not state.quiet:
            for err in cred_errors:
                console.print(f"[yellow]Warning: {err}[/yellow]")

        # Parse sources
        source_names = parse_sources(sources) if sources else ["all"]

        if "all" in source_names:
            scrapers = get_all_scrapers(app_config.scraping, db, focus_context=resolved_focus)
        else:
            scrapers = {}
            for name in source_names:
                try:
                    scrapers[name] = get_scraper(name, app_config.scraping, db, focus_context=resolved_focus)
                except ValueError as e:
                    error_console.print(f"[red]Error: {e}[/red]")
                    raise typer.Exit(1)

        results = {}

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            console=console,
            disable=state.quiet,
        ) as progress:
            overall_task = progress.add_task("Scraping sources...", total=len(scrapers))

            for name, scraper in scrapers.items():
                progress.update(overall_task, description=f"Scraping {name}...")

                try:
                    total, new_count = scraper.scrape_and_store(days_back=days, max_items=limit)
                    results[name] = {"success": True, "count": total, "new": new_count}
                except Exception as e:
                    results[name] = {"success": False, "error": str(e)}
                    if state.verbose:
                        error_console.print(f"[red]Error scraping {name}: {e}[/red]")

                progress.advance(overall_task)

        # Output results
        if state.json_output:
            console.print_json(data={"results": results})
        else:
            if not state.quiet:
                console.print("\n[bold]Scraping Results[/bold]")
                for name, result in results.items():
                    if result["success"]:
                        new_str = f" ({result.get('new', 0)} new)" if result.get('new', 0) > 0 else ""
                        console.print(f"  [green]✓[/green] {name}: {result['count']} items{new_str}")
                    else:
                        console.print(f"  [red]✗[/red] {name}: {result['error']}")

        # Check for failures
        failures = [n for n, r in results.items() if not r["success"]]
        if len(failures) == len(results):
            raise typer.Exit(3)

    except ConfigError as e:
        error_console.print(f"[red]Configuration error: {e}[/red]")
        raise typer.Exit(2)
    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(3)


# ============================================================================
# Analyze command
# ============================================================================
@app.command()
def analyze(
    sources: Annotated[
        Optional[str],
        typer.Option(
            "--sources",
            "-s",
            help="Sources to analyze (comma-separated), defaults to all available",
        ),
    ] = None,
    no_cache: Annotated[
        bool,
        typer.Option(
            "--no-cache",
            help="Disable cache for this run",
        ),
    ] = False,
    stage: Annotated[
        Optional[str],
        typer.Option(
            "--stage",
            help="Run specific stage only: summarize, cross_reference, validate, gaps",
        ),
    ] = None,
    focus: Annotated[
        Optional[str],
        typer.Option(
            "--focus",
            help="Custom focus description for analysis",
        ),
    ] = None,
    focus_preset: Annotated[
        Optional[str],
        typer.Option(
            "--focus-preset",
            help="Preset focus category to use",
        ),
    ] = None,
) -> None:
    """Run analysis pipeline on scraped data."""
    from rich.progress import Progress, SpinnerColumn, TextColumn

    from .analysis.pipeline import AnalysisPipeline, PipelineError
    from .scrapers import parse_sources
    from .storage.models import Source

    try:
        app_config, env = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        # Validate mutual exclusivity of focus options
        if focus and focus_preset:
            error_console.print("[red]Error: --focus and --focus-preset are mutually exclusive. Use one or the other.[/red]")
            raise typer.Exit(2)

        # Validate preset names (no conflicts with built-in)
        preset_errors = validate_preset_names(app_config)
        if preset_errors:
            for err in preset_errors:
                error_console.print(f"[red]{err}[/red]")
            raise typer.Exit(2)

        # Resolve focus context
        resolved_focus = None
        try:
            resolved_focus = resolve_focus(focus, focus_preset, app_config)
            # Handle empty focus warning
            if focus and not focus.strip():
                console.print("[yellow]Warning: Empty focus description provided. Using default 'dev-tools' preset.[/yellow]")
            # Handle truncation warning
            elif focus and len(focus) > 1000:
                console.print("[yellow]Warning: Focus description truncated to 1000 characters.[/yellow]")
        except ConfigError as e:
            error_console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(2)

        # Validate API key
        cred_errors = validate_credentials(env)
        api_key_missing = any("ANTHROPIC_API_KEY" in e for e in cred_errors)
        if api_key_missing:
            error_console.print("[red]Error: ANTHROPIC_API_KEY is required for analysis[/red]")
            raise typer.Exit(2)

        # Parse sources
        source_list = None
        if sources:
            source_names = parse_sources(sources)
            source_map = {
                "producthunt": Source.PRODUCTHUNT,
                "reddit": Source.REDDIT,
                "twitter": Source.TWITTER,
                "hackernews": Source.HACKERNEWS,
            }
            source_list = [source_map[n] for n in source_names if n in source_map]

        pipeline = AnalysisPipeline(app_config, env, db, focus_context=resolved_focus)
        use_cache = not no_cache

        if stage:
            # Run specific stage
            if not state.quiet:
                console.print(f"Running stage: {stage}")

            result = pipeline.run_stage(stage, source_list, use_cache)

            if state.json_output:
                console.print_json(data=result)
            else:
                console.print(f"[green]Stage '{stage}' completed[/green]")
                if state.verbose:
                    console.print_json(data=result)
        else:
            # Run full pipeline (without proposals)
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                disable=state.quiet,
            ) as progress:
                task = progress.add_task("Analyzing...", total=100)

                def update_progress(msg: str, pct: int) -> None:
                    progress.update(task, description=msg, completed=pct)

                run, gaps, _ = pipeline.run(
                    sources=source_list,
                    use_cache=use_cache,
                    top_n=0,  # Don't generate proposals
                    progress_callback=update_progress,
                )

            if state.json_output:
                console.print_json(data={
                    "run_id": run.run_id,
                    "status": run.status.value,
                    "gaps_found": len(gaps),
                    "tokens_used": pipeline.get_tokens_used(),
                })
            else:
                if not state.quiet:
                    console.print("\n[green]Analysis complete![/green]")
                    console.print(f"  Run ID: {run.run_id}")
                    console.print(f"  Gaps found: {len(gaps)}")
                    console.print(f"  Tokens used: {pipeline.get_tokens_used():,}")

    except PipelineError as e:
        error_console.print(f"[red]Analysis error: {e}[/red]")
        raise typer.Exit(4)
    except ConfigError as e:
        error_console.print(f"[red]Configuration error: {e}[/red]")
        raise typer.Exit(2)
    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(4)


# ============================================================================
# Run command (full pipeline)
# ============================================================================
@app.command()
def run(
    sources: Annotated[
        Optional[str],
        typer.Option(
            "--sources",
            "-s",
            help="Sources to use (comma-separated): producthunt,reddit,twitter,hackernews or 'all'",
        ),
    ] = "all",
    days: Annotated[
        int,
        typer.Option(
            "--days",
            "-d",
            help="Days of data to consider",
        ),
    ] = 90,
    template: Annotated[
        Optional[str],
        typer.Option(
            "--template",
            "-t",
            help="Path to custom proposal template",
        ),
    ] = None,
    output: Annotated[
        Optional[str],
        typer.Option(
            "--output",
            "-o",
            help="Output file path (defaults to reports/report-{date}.md)",
        ),
    ] = None,
    top_n: Annotated[
        int,
        typer.Option(
            "--top-n",
            "-n",
            help="Number of proposals to generate",
        ),
    ] = 3,
    skip_scrape: Annotated[
        bool,
        typer.Option(
            "--skip-scrape",
            help="Skip scraping, use existing data",
        ),
    ] = False,
    no_cache: Annotated[
        bool,
        typer.Option(
            "--no-cache",
            help="Disable cache for this run",
        ),
    ] = False,
    focus: Annotated[
        Optional[str],
        typer.Option(
            "--focus",
            help="Custom focus description for analysis",
        ),
    ] = None,
    focus_preset: Annotated[
        Optional[str],
        typer.Option(
            "--focus-preset",
            help="Preset focus category to use",
        ),
    ] = None,
) -> None:
    """Run full pipeline: scrape → analyze → generate report."""
    from pathlib import Path

    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

    from .analysis.pipeline import AnalysisPipeline, PipelineError
    from .output.renderer import ReportRenderer, validate_template
    from .scrapers import get_all_scrapers, get_scraper, parse_sources
    from .storage.models import Source

    try:
        app_config, env = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        # Validate mutual exclusivity of focus options
        if focus and focus_preset:
            error_console.print("[red]Error: --focus and --focus-preset are mutually exclusive. Use one or the other.[/red]")
            raise typer.Exit(2)

        # Validate preset names (no conflicts with built-in)
        preset_errors = validate_preset_names(app_config)
        if preset_errors:
            for err in preset_errors:
                error_console.print(f"[red]{err}[/red]")
            raise typer.Exit(2)

        # Resolve focus context
        resolved_focus = None
        focus_display = None
        try:
            resolved_focus = resolve_focus(focus, focus_preset, app_config)
            # Handle empty focus warning
            if focus and not focus.strip():
                console.print("[yellow]Warning: Empty focus description provided. Using default 'dev-tools' preset.[/yellow]")
                focus_display = "dev-tools (default)"
            # Handle truncation warning
            elif focus and len(focus) > 1000:
                console.print("[yellow]Warning: Focus description truncated to 1000 characters.[/yellow]")
                focus_display = f"\"{resolved_focus[:50]}...\" (custom, truncated)"
            elif focus:
                focus_display = f"\"{resolved_focus[:50]}...\"" if len(resolved_focus) > 50 else f"\"{resolved_focus}\""
            elif focus_preset:
                focus_display = f"{focus_preset} (preset)"
            else:
                # From config or default
                if app_config.analysis.focus:
                    focus_display = f"\"{resolved_focus[:50]}...\" (config)" if len(resolved_focus) > 50 else f"\"{resolved_focus}\" (config)"
                elif app_config.analysis.focus_preset:
                    focus_display = f"{app_config.analysis.focus_preset} (config preset)"
                else:
                    focus_display = "dev-tools (default)"
        except ConfigError as e:
            error_console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(2)

        # Validate credentials
        cred_errors = validate_credentials(env)
        api_key_missing = any("ANTHROPIC_API_KEY" in e for e in cred_errors)
        if api_key_missing:
            error_console.print("[red]Error: ANTHROPIC_API_KEY is required[/red]")
            raise typer.Exit(2)

        # Validate template if provided
        template_path = Path(template) if template else Path(app_config.output.template_path)
        if template_path.exists():
            errors = validate_template(template_path)
            if errors:
                for err in errors:
                    error_console.print(f"[red]Template error: {err}[/red]")
                raise typer.Exit(2)

        # Parse sources
        source_names = parse_sources(sources) if sources else ["all"]
        source_map = {
            "producthunt": Source.PRODUCTHUNT,
            "reddit": Source.REDDIT,
            "twitter": Source.TWITTER,
            "hackernews": Source.HACKERNEWS,
        }

        if not state.quiet:
            console.print("\n[bold]Product Idea Discovery Tool[/bold]")
            console.print("━" * 40)
            console.print(f"[cyan]Active Focus:[/cyan] {focus_display}")

        # Phase 1: Scrape (unless skipped)
        if not skip_scrape:
            if not state.quiet:
                console.print("\n[cyan]Phase 1: Scraping data...[/cyan]")

            if "all" in source_names:
                scrapers = get_all_scrapers(app_config.scraping, db, focus_context=resolved_focus)
            else:
                scrapers = {}
                for name in source_names:
                    try:
                        scrapers[name] = get_scraper(name, app_config.scraping, db, focus_context=resolved_focus)
                    except ValueError as e:
                        if state.verbose:
                            console.print(f"[yellow]Skipping {name}: {e}[/yellow]")

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                console=console,
                disable=state.quiet,
            ) as progress:
                task = progress.add_task("Scraping...", total=len(scrapers))

                for name, scraper in scrapers.items():
                    progress.update(task, description=f"Scraping {name}...")
                    try:
                        scraper.scrape_and_store(days_back=days)
                    except Exception as e:
                        if state.verbose:
                            error_console.print(f"[yellow]Warning: {name} scrape failed: {e}[/yellow]")
                    progress.advance(task)

        # Phase 2: Analysis
        if not state.quiet:
            console.print("\n[cyan]Phase 2: Analyzing data...[/cyan]")

        # Map source names to enums
        if "all" in source_names:
            source_list = None  # Use all available
        else:
            source_list = [source_map[n] for n in source_names if n in source_map]

        pipeline = AnalysisPipeline(app_config, env, db, focus_context=resolved_focus)
        use_cache = not no_cache

        from rich.text import Text
        from .storage.models import ProgressEvent, ProgressStatus

        # Create rich progress display
        class RichProgressDisplay:
            """Rich console progress display with nested source/item progress."""

            def __init__(self, console: Console, verbose: bool = False):
                self.console = console
                self.verbose = verbose
                self.current_stage = ""
                self.current_source = ""
                self.stats: dict[str, int] = {}

            def _format_status(self, event: ProgressEvent) -> Text:
                """Format progress event for display."""
                text = Text()

                # Stage indicator
                stage_icons = {
                    "summarize": "📝",
                    "cross_reference": "🔗",
                    "validate": "✓",
                    "gaps": "🔍",
                    "proposal": "💡",
                    "complete": "✅",
                    "error": "❌",
                }
                icon = stage_icons.get(event.stage, "⏳")
                text.append(f"{icon} ", style="bold")

                # Status color
                status_colors = {
                    ProgressStatus.STARTED: "cyan",
                    ProgressStatus.IN_PROGRESS: "yellow",
                    ProgressStatus.COMPLETED: "green",
                    ProgressStatus.FAILED: "red",
                }
                color = status_colors.get(event.status, "white")

                # Main message
                text.append(event.message, style=color)

                # Progress counter
                if event.total > 0 and event.stage != "complete":
                    text.append(f" [{event.current}/{event.total}]", style="dim")

                # Item title for verbose mode
                if self.verbose and event.item_title:
                    text.append(f"\n  └─ {event.item_title}", style="dim italic")

                return text

            def on_progress(self, event: ProgressEvent) -> None:
                """Handle progress event."""
                self.current_stage = event.stage
                if event.source:
                    self.current_source = event.source.value

                # Track statistics
                if event.status == ProgressStatus.COMPLETED:
                    key = f"{event.stage}_{event.source.value if event.source else 'all'}"
                    self.stats[key] = self.stats.get(key, 0) + 1

                # Display progress
                status_text = self._format_status(event)
                self.console.print(status_text)

            def print_summary(self) -> None:
                """Print summary after completion."""
                if self.stats:
                    self.console.print("\n[dim]Stage Summary:[/dim]")
                    for key, count in self.stats.items():
                        self.console.print(f"  [dim]{key}: {count}[/dim]")

        progress_display = RichProgressDisplay(console, verbose=state.verbose)

        if not state.quiet:
            analysis_run, gaps, proposals = pipeline.run(
                sources=source_list,
                use_cache=use_cache,
                top_n=top_n,
                on_progress=progress_display.on_progress,
            )
        else:
            # Quiet mode - no progress display
            analysis_run, gaps, proposals = pipeline.run(
                sources=source_list,
                use_cache=use_cache,
                top_n=top_n,
            )

        # Phase 3: Generate Report
        if not state.quiet:
            console.print("\n[cyan]Phase 3: Generating report...[/cyan]")

        output_dir = get_output_dir(app_config)
        renderer = ReportRenderer(db, output_dir)

        report_path = renderer.render(
            analysis_run,
            gaps,
            proposals,
            filename=Path(output).name if output else None,
        )

        # Update run with output path
        db.update_analysis_run(analysis_run.run_id, final_output_path=str(report_path))

        # Output results
        if state.json_output:
            json_result = renderer.render_json(analysis_run, gaps, proposals)
            json_result["report_path"] = str(report_path)
            json_result["tokens_used"] = pipeline.get_tokens_used()
            console.print_json(data=json_result)
        else:
            if not state.quiet:
                console.print("\n[green]✓ Pipeline complete![/green]")
                console.print("\n[bold]Results:[/bold]")
                console.print(f"  Market gaps identified: {len(gaps)}")
                console.print(f"  Proposals generated: {len(proposals)}")
                console.print(f"  Tokens used: {pipeline.get_tokens_used():,}")
                console.print(f"\n  Report saved to: [cyan]{report_path}[/cyan]")

                # Show top proposal summary
                if proposals:
                    console.print("\n[bold]Top Opportunity:[/bold]")
                    top = proposals[0]
                    console.print(f"  {top.problem_statement[:100]}...")

    except PipelineError as e:
        error_console.print(f"[red]Pipeline error: {e}[/red]")
        raise typer.Exit(4)
    except ConfigError as e:
        error_console.print(f"[red]Configuration error: {e}[/red]")
        raise typer.Exit(2)
    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        if state.verbose:
            import traceback
            error_console.print(traceback.format_exc())
        raise typer.Exit(1)


# ============================================================================
# Generate command (proposals from existing analysis)
# ============================================================================
@app.command()
def generate(
    template: Annotated[
        Optional[str],
        typer.Option(
            "--template",
            "-t",
            help="Path to custom proposal template",
        ),
    ] = None,
    top_n: Annotated[
        int,
        typer.Option(
            "--top-n",
            "-n",
            help="Number of proposals to generate",
        ),
    ] = 3,
    output: Annotated[
        Optional[str],
        typer.Option(
            "--output",
            "-o",
            help="Output file path",
        ),
    ] = None,
    no_cache: Annotated[
        bool,
        typer.Option(
            "--no-cache",
            help="Disable cache",
        ),
    ] = False,
    focus: Annotated[
        Optional[str],
        typer.Option(
            "--focus",
            help="Custom focus description for analysis",
        ),
    ] = None,
    focus_preset: Annotated[
        Optional[str],
        typer.Option(
            "--focus-preset",
            help="Preset focus category to use",
        ),
    ] = None,
    from_report: Annotated[
        Optional[str],
        typer.Option(
            "--from-report",
            help="Path to existing report to load gaps from",
        ),
    ] = None,
    gap: Annotated[
        Optional[str],
        typer.Option(
            "--gap",
            "-g",
            help="Gap number(s) to generate proposals for (comma-separated, e.g., '1,3,5')",
        ),
    ] = None,
) -> None:
    """Generate proposals from existing analysis data or a specific gap from a report."""
    from pathlib import Path

    from .analysis.pipeline import AnalysisPipeline, PipelineError
    from .analysis.proposal_generator import ProposalGenerator
    from .output.renderer import ReportRenderer, load_gaps_from_report, validate_template

    try:
        app_config, env = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        # Validate mutual exclusivity of focus options
        if focus and focus_preset:
            error_console.print("[red]Error: --focus and --focus-preset are mutually exclusive. Use one or the other.[/red]")
            raise typer.Exit(2)

        # Validate --gap requires --from-report
        if gap and not from_report:
            error_console.print("[red]Error: --gap requires --from-report to specify which report to load gaps from.[/red]")
            raise typer.Exit(2)

        # Validate preset names (no conflicts with built-in)
        preset_errors = validate_preset_names(app_config)
        if preset_errors:
            for err in preset_errors:
                error_console.print(f"[red]{err}[/red]")
            raise typer.Exit(2)

        # Resolve focus context
        resolved_focus = None
        try:
            resolved_focus = resolve_focus(focus, focus_preset, app_config)
            # Handle empty focus warning
            if focus and not focus.strip():
                console.print("[yellow]Warning: Empty focus description provided. Using default 'dev-tools' preset.[/yellow]")
            # Handle truncation warning
            elif focus and len(focus) > 1000:
                console.print("[yellow]Warning: Focus description truncated to 1000 characters.[/yellow]")
        except ConfigError as e:
            error_console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(2)

        # Validate API key
        cred_errors = validate_credentials(env)
        api_key_missing = any("ANTHROPIC_API_KEY" in e for e in cred_errors)
        if api_key_missing:
            error_console.print("[red]Error: ANTHROPIC_API_KEY is required[/red]")
            raise typer.Exit(2)

        # Validate template if provided
        template_path = Path(template) if template else Path(app_config.output.template_path)
        if template_path.exists():
            errors = validate_template(template_path)
            if errors:
                for err in errors:
                    error_console.print(f"[red]Template error: {err}[/red]")
                raise typer.Exit(2)

        output_dir = get_output_dir(app_config)

        # Mode 1: Generate from existing report with specific gap(s)
        if from_report:
            report_path = Path(from_report)
            if not report_path.exists():
                error_console.print(f"[red]Error: Report file not found: {report_path}[/red]")
                raise typer.Exit(2)

            try:
                all_gaps = load_gaps_from_report(report_path)
            except (FileNotFoundError, ValueError) as e:
                error_console.print(f"[red]Error loading report: {e}[/red]")
                raise typer.Exit(2)

            if not all_gaps:
                error_console.print("[red]Error: No gaps found in the report.[/red]")
                raise typer.Exit(2)

            # Select specific gaps if --gap is provided
            if gap:
                try:
                    gap_indices = [int(g.strip()) for g in gap.split(",")]
                except ValueError:
                    error_console.print("[red]Error: --gap must be comma-separated numbers (e.g., '1,3,5')[/red]")
                    raise typer.Exit(2)

                selected_gaps = []
                for idx in gap_indices:
                    if idx < 1 or idx > len(all_gaps):
                        error_console.print(f"[yellow]Warning: Gap {idx} not found (report has {len(all_gaps)} gaps). Skipping.[/yellow]")
                    else:
                        selected_gaps.append(all_gaps[idx - 1])

                if not selected_gaps:
                    error_console.print("[red]Error: No valid gaps selected.[/red]")
                    raise typer.Exit(2)

                gaps_to_process = selected_gaps
            else:
                # Use all gaps from report, limited by top_n
                gaps_to_process = all_gaps[:top_n]

            if not state.quiet:
                console.print(f"Loaded {len(all_gaps)} gaps from report")
                console.print(f"Generating proposals for {len(gaps_to_process)} gap(s)...")

            # Initialize AI client and proposal generator
            from .ai.client import AIClient

            ai_client = AIClient(env, app_config.analysis, db)
            proposal_generator = ProposalGenerator(
                ai_client,
                template_path if template_path.exists() else None,
                resolved_focus,
            )

            # Generate proposals
            proposals = proposal_generator.generate_proposals(
                gaps_to_process,
                top_n=len(gaps_to_process),
                use_cache=not no_cache,
            )

            # Create a minimal run record for the report
            from datetime import datetime
            from .storage.models import AnalysisRun, RunStatus

            analysis_run = AnalysisRun(
                run_id=f"gap-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                sources_used=[],
                status=RunStatus.COMPLETED,
                focus_description=resolved_focus,
            )

            # Render output
            renderer = ReportRenderer(db, output_dir)
            new_report_path = renderer.render(
                analysis_run,
                gaps_to_process,
                proposals,
                filename=Path(output).name if output else None,
            )

            if state.json_output:
                json_result = renderer.render_json(analysis_run, gaps_to_process, proposals)
                json_result["report_path"] = str(new_report_path)
                json_result["source_report"] = str(report_path)
                console.print_json(data=json_result)
            else:
                if not state.quiet:
                    console.print(f"[green]Generated {len(proposals)} proposal(s) from gap(s)[/green]")
                    console.print(f"Report saved to: {new_report_path}")

        # Mode 2: Run full pipeline (original behavior)
        else:
            pipeline = AnalysisPipeline(app_config, env, db, focus_context=resolved_focus)
            use_cache = not no_cache

            if not state.quiet:
                console.print("Generating proposals from cached analysis...")

            # Run full pipeline (will use cache for earlier stages)
            analysis_run, gaps, proposals = pipeline.run(
                use_cache=use_cache,
                top_n=top_n,
            )

            # Render output
            renderer = ReportRenderer(db, output_dir)

            report_path = renderer.render(
                analysis_run,
                gaps,
                proposals,
                filename=Path(output).name if output else None,
            )

            if state.json_output:
                json_result = renderer.render_json(analysis_run, gaps, proposals)
                json_result["report_path"] = str(report_path)
                console.print_json(data=json_result)
            else:
                if not state.quiet:
                    console.print(f"[green]Generated {len(proposals)} proposals[/green]")
                    console.print(f"Report saved to: {report_path}")

    except PipelineError as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(4)
    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


# ============================================================================
# Refine command (proposal refinement with web search)
# ============================================================================
@app.command()
def refine(
    from_report: Annotated[
        Optional[str],
        typer.Option(
            "--from-report",
            help="Path to existing report (md or json)",
        ),
    ] = None,
    proposal: Annotated[
        Optional[int],
        typer.Option(
            "--proposal",
            "-p",
            help="Proposal number to refine (1-indexed)",
        ),
    ] = None,
    output: Annotated[
        Optional[str],
        typer.Option(
            "--output",
            "-o",
            help="Custom output path (default: auto-generated)",
        ),
    ] = None,
    queries: Annotated[
        int,
        typer.Option(
            "--queries",
            "-q",
            help="Number of web search queries (default: 3, max: 5)",
        ),
    ] = 3,
    idea: Annotated[
        Optional[str],
        typer.Option(
            "--idea",
            help="User's specific product idea direction (max 500 chars)",
        ),
    ] = None,
    quick: Annotated[
        bool,
        typer.Option(
            "--quick",
            help="Skip Analyze and Verify stages for faster results",
        ),
    ] = False,
    resume: Annotated[
        Optional[str],
        typer.Option(
            "--resume",
            help="Resume from saved state file",
        ),
    ] = None,
) -> None:
    """Refine an existing proposal with web search research.

    Loads a proposal from an existing report and enhances it with
    additional market research from Perplexity web search.

    Supports an enhanced 5-stage pipeline: Research -> Analyze -> Conclude -> Verify -> Output.
    Use --idea to provide a specific product idea direction for the refinement.
    Use --quick to skip Analyze and Verify stages for faster results.
    Use --resume to continue from a previously interrupted refinement.
    """
    from pathlib import Path

    from rich.progress import Progress, SpinnerColumn, TextColumn

    from .ai.client import AIClient
    from .analysis.refiner import (
        ProposalRefiner,
        RefinerError,
        load_proposals_from_report,
        write_refined_output,
    )
    from .scrapers.perplexity import PerplexityClient, PerplexityError
    from .storage.models import ProgressEvent

    try:
        app_config, env = load_config(state.config_path)
        db = Database(get_db_path(app_config))
        db.init_db()

        # Handle --resume mode
        if resume:
            return _handle_resume_refinement(resume, output, app_config, env, db)

        # Validate required parameters when not resuming
        if not from_report:
            error_console.print("[red]Error: --from-report is required (unless using --resume)[/red]")
            raise typer.Exit(2)

        if not proposal:
            error_console.print("[red]Error: --proposal is required (unless using --resume)[/red]")
            raise typer.Exit(2)

        # Validate Perplexity API key
        if not env.perplexity_api_key:
            error_console.print(
                "[red]Error: PERPLEXITY_API_KEY environment variable is not set.[/red]"
            )
            error_console.print(
                'Set it with: export PERPLEXITY_API_KEY="your_key_here"'
            )
            error_console.print("Get a key at: https://www.perplexity.ai/api-platform")
            raise typer.Exit(2)

        # Validate Anthropic API key
        cred_errors = validate_credentials(env)
        if cred_errors:
            for err in cred_errors:
                error_console.print(f"[red]Error: {err}[/red]")
            raise typer.Exit(2)

        # Validate queries parameter
        if queries < 1 or queries > 5:
            error_console.print("[red]Error: --queries must be between 1 and 5[/red]")
            raise typer.Exit(2)

        # Validate --idea parameter
        if idea is not None:
            if len(idea) == 0:
                error_console.print("[red]Error: --idea cannot be empty[/red]")
                raise typer.Exit(2)
            if len(idea) > 500:
                error_console.print("[red]Error: --idea cannot exceed 500 characters[/red]")
                raise typer.Exit(2)

        report_path = Path(from_report)

        if not state.quiet:
            console.print(f"\nLoading proposal #{proposal} from report...")

        # Load proposals from report
        try:
            proposals = load_proposals_from_report(report_path)
        except RefinerError as e:
            error_console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(3)

        # Validate proposal number
        if proposal < 1 or proposal > len(proposals):
            error_console.print(
                f"[red]Error: Proposal #{proposal} not found in report. "
                f"Report contains {len(proposals)} proposals.[/red]"
            )
            if state.json_output:
                console.print_json(data={
                    "status": "error",
                    "error": {
                        "code": "PROPOSAL_NOT_FOUND",
                        "message": f"Proposal #{proposal} not found in report.",
                        "details": {
                            "report_path": str(report_path),
                            "requested_proposal": proposal,
                            "available_proposals": len(proposals),
                        },
                    },
                })
            raise typer.Exit(3)

        original_proposal = proposals[proposal - 1]  # Convert to 0-indexed

        if not state.quiet:
            # Get product name from template content or problem statement
            product_name = original_proposal.problem_statement[:50]
            console.print(f'[green]✓[/green] Loaded: "{product_name}..."')

        # Initialize clients
        try:
            ai_client = AIClient(env, app_config.analysis, db)
            perplexity_client = PerplexityClient(env)
        except PerplexityError as e:
            error_console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(2)

        # Check if we should use the enhanced pipeline
        use_enhanced_pipeline = idea is not None or quick

        if use_enhanced_pipeline:
            # Use the enhanced 5-stage pipeline
            from .analysis.pipeline_stages import (
                create_initial_state,
            )

            # Show idea direction if provided
            if idea and not state.quiet:
                console.print(f"\n[cyan]Idea direction:[/cyan] {idea[:100]}{'...' if len(idea) > 100 else ''}")

            # Create pipeline state
            pipeline_state = create_initial_state(
                original_proposal,
                user_idea=idea,
                is_quick_mode=quick,
                original_report_path=str(report_path),
            )

            output_dir = get_output_dir(app_config)

            # Run the enhanced pipeline
            result = _run_enhanced_pipeline(
                pipeline_state,
                original_proposal,
                ai_client,
                perplexity_client,
                output_dir,
                queries,
                quick,
                state.quiet,
                state.verbose,
                console,
            )
        else:
            # Use the original refiner for backwards compatibility
            refiner = ProposalRefiner(
                ai_client=ai_client,
                perplexity_client=perplexity_client,
            )

            # Progress display
            progress_events = []

            def on_progress(event: ProgressEvent) -> None:
                progress_events.append(event)
                if not state.quiet:
                    if event.item_title:
                        console.print(f"  → {event.message}")

            # Run refinement
            if not state.quiet:
                console.print("\nSearching for market validation...")

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                disable=state.quiet,
            ) as progress:
                task = progress.add_task("Refining proposal...", total=100)

                def update_display(event: ProgressEvent) -> None:
                    on_progress(event)
                    pct = int((event.current / max(event.total, 1)) * 100)
                    progress.update(task, description=event.message, completed=pct)

                result = refiner.refine(
                    original_proposal,
                    num_queries=queries,
                    on_progress=update_display,
                )

        # Set the original report path
        result.original_report_path = str(report_path)

        # Write output
        output_dir = get_output_dir(app_config)
        if output:
            # Custom output path
            output_path = Path(output)
            if output_path.is_dir():
                output_path = write_refined_output(result, output_path)
            else:
                # Write to specific file
                output_dir = output_path.parent
                output_dir.mkdir(parents=True, exist_ok=True)
                output_path = write_refined_output(result, output_dir)
        else:
            output_path = write_refined_output(result, output_dir)

        result.output_path = str(output_path)

        # Output results
        if state.json_output:
            console.print_json(data={
                "status": "success",
                "refinement": {
                    "refinement_id": result.refinement_id,
                    "original_proposal_id": result.original_proposal_id,
                    "output_path": str(output_path),
                    "web_searches_performed": len(result.web_search_queries),
                    "sources_found": sum(
                        len(r.citations) for r in result.web_search_results
                    ),
                    "new_evidence_count": len(
                        result.refined_proposal.web_search_evidence
                        if result.refined_proposal else []
                    ),
                },
            })
        else:
            if not state.quiet:
                console.print("\n[green]✓ Analysis complete[/green]")
                console.print("\nWriting refined proposal...")
                console.print(f"[green]✓[/green] Saved: {output_path}")
                console.print("\n[bold]Refined proposal ready![/bold]")
                console.print(f"  Original: {result.original_proposal_id}")
                console.print(
                    f"  New evidence: "
                    f"{len(result.refined_proposal.web_search_evidence if result.refined_proposal else [])} "
                    f"additional data points"
                )
                console.print(f"  File: [cyan]{output_path}[/cyan]")

    except RefinerError as e:
        error_console.print(f"[red]Refinement error: {e}[/red]")
        raise typer.Exit(4)
    except ConfigError as e:
        error_console.print(f"[red]Configuration error: {e}[/red]")
        raise typer.Exit(2)
    except Exception as e:
        error_console.print(f"[red]Error: {e}[/red]")
        if state.verbose:
            import traceback
            error_console.print(traceback.format_exc())
        raise typer.Exit(1)


def _run_enhanced_pipeline(
    pipeline_state,
    original_proposal,
    ai_client,
    perplexity_client,
    output_dir,
    num_queries: int,
    quick_mode: bool,
    quiet: bool,
    verbose: bool,
    console_obj,
):
    """Run the enhanced 5-stage refinement pipeline.

    Returns RefinementResult compatible with existing output handling.
    """
    from datetime import datetime
    import uuid

    from .analysis.pipeline_stages import (
        ResearchStage,
        AnalyzeStage,
        ConcludeStage,
        VerifyStage,
        OutputStage,
        save_state,
    )
    from .storage.models import (
        PipelineStage,
        RefinementResult,
        ProgressEvent,
        ProgressStatus,
    )

    def display_progress(event: ProgressEvent) -> None:
        """Display progress for enhanced pipeline."""
        if quiet:
            return

        stage_icons = {
            PipelineStage.RESEARCH.value: "[Research]",
            PipelineStage.ANALYZE.value: "[Analyze]",
            PipelineStage.CONCLUDE.value: "[Conclude]",
            PipelineStage.VERIFY.value: "[Verify]",
            PipelineStage.OUTPUT.value: "[Output]",
        }

        stage_label = stage_icons.get(event.stage, f"[{event.stage}]")

        if event.status == ProgressStatus.STARTED:
            console_obj.print(f"\n{stage_label} {event.message}")
        elif event.status == ProgressStatus.IN_PROGRESS:
            console_obj.print(f"  → {event.message}")
        elif event.status == ProgressStatus.COMPLETED:
            console_obj.print(f"  [green]✓[/green] {event.message}")

    # Stage 1: Research
    research_stage = ResearchStage(perplexity_client, ai_client)
    pipeline_state = research_stage.execute(
        pipeline_state, original_proposal, num_queries, display_progress
    )
    save_state(pipeline_state, output_dir)

    # Stage 2: Analyze (skip in quick mode)
    if not quick_mode:
        analyze_stage = AnalyzeStage(ai_client)
        pipeline_state = analyze_stage.execute(pipeline_state, display_progress)
        save_state(pipeline_state, output_dir)
    else:
        if not quiet:
            console_obj.print("\n[Analyze] [dim]Skipped (quick mode)[/dim]")
        pipeline_state.completed_stages.append(PipelineStage.ANALYZE)
        pipeline_state.current_stage = PipelineStage.CONCLUDE

    # Stage 3: Conclude
    conclude_stage = ConcludeStage(ai_client)
    pipeline_state = conclude_stage.execute(
        pipeline_state, original_proposal, display_progress
    )
    save_state(pipeline_state, output_dir)

    # Stage 4: Verify (skip in quick mode)
    if not quick_mode:
        verify_stage = VerifyStage(perplexity_client, ai_client)
        pipeline_state = verify_stage.execute(pipeline_state, display_progress)
        save_state(pipeline_state, output_dir)
    else:
        if not quiet:
            console_obj.print("\n[Verify] [dim]Skipped (quick mode)[/dim]")
        pipeline_state.completed_stages.append(PipelineStage.VERIFY)
        pipeline_state.current_stage = PipelineStage.OUTPUT

    # Stage 5: Output
    output_stage = OutputStage(ai_client)
    refined_proposal = output_stage.execute(
        pipeline_state, original_proposal, display_progress
    )
    save_state(pipeline_state, output_dir)

    # Build RefinementResult for compatibility
    result = RefinementResult(
        refinement_id=f"ref_{uuid.uuid4().hex[:8]}",
        original_proposal_id=original_proposal.proposal_id,
        original_report_path=pipeline_state.original_report_path or "",
        web_search_queries=[r.query for r in pipeline_state.research_results],
        web_search_results=pipeline_state.research_results,
        enhanced_evidence=pipeline_state.analysis_themes,
        refined_proposal=refined_proposal,
        created_at=datetime.utcnow(),
        pipeline_state_path=str(output_dir / f"refined-{original_proposal.proposal_id}.state.json"),
        stages_completed=pipeline_state.completed_stages,
        stages_skipped=pipeline_state.skipped_stages,
        was_resumed=False,
        conclusions=pipeline_state.conclusions,
    )

    # Print summary
    if not quiet:
        console_obj.print("\n[bold]Summary:[/bold]")
        completed_count = len([s for s in pipeline_state.completed_stages if s not in pipeline_state.skipped_stages])
        console_obj.print(f"  Stages: {completed_count}/5 completed")

        high_count = sum(1 for c in pipeline_state.conclusions if c.confidence.value == "high")
        med_count = sum(1 for c in pipeline_state.conclusions if c.confidence.value == "medium")
        low_count = sum(1 for c in pipeline_state.conclusions if c.confidence.value == "low")
        console_obj.print(f"  Conclusions: {len(pipeline_state.conclusions)} ({high_count} HIGH, {med_count} MEDIUM, {low_count} LOW)")

        if refined_proposal.idea_alignment_score is not None:
            console_obj.print(f"  Idea alignment: {refined_proposal.idea_alignment_score:.0%}")

    return result


def _handle_resume_refinement(
    resume_path: str,
    output: Optional[str],
    app_config,
    env,
    db,
):
    """Handle --resume mode for refinement."""
    from pathlib import Path

    from .ai.client import AIClient
    from .analysis.pipeline_stages import load_state, PipelineStageError
    from .analysis.refiner import load_proposals_from_report, write_refined_output
    from .scrapers.perplexity import PerplexityClient

    state_path = Path(resume_path)

    if not state_path.exists():
        error_console.print(f"[red]Error: State file not found: {state_path}[/red]")
        raise typer.Exit(5)

    try:
        pipeline_state = load_state(state_path)
    except PipelineStageError as e:
        error_console.print(f"[red]Error loading state: {e}[/red]")
        raise typer.Exit(5)

    if not state.quiet:
        console.print(f"\nResuming from: {state_path}")
        console.print(f"  State ID: {pipeline_state.state_id}")
        console.print(f"  Current stage: {pipeline_state.current_stage.value}")
        console.print(f"  Completed: {', '.join(s.value for s in pipeline_state.completed_stages)}")

    # Load original proposal
    if not pipeline_state.original_report_path:
        error_console.print("[red]Error: State file missing original report path[/red]")
        raise typer.Exit(5)

    try:
        proposals = load_proposals_from_report(Path(pipeline_state.original_report_path))
        original_proposal = next(
            (p for p in proposals if p.proposal_id == pipeline_state.original_proposal_id),
            None
        )
        if not original_proposal:
            error_console.print(f"[red]Error: Original proposal {pipeline_state.original_proposal_id} not found[/red]")
            raise typer.Exit(5)
    except Exception as e:
        error_console.print(f"[red]Error loading original proposal: {e}[/red]")
        raise typer.Exit(5)

    # Initialize clients
    ai_client = AIClient(env, app_config.analysis, db)
    perplexity_client = PerplexityClient(env)

    output_dir = get_output_dir(app_config)

    # Mark as resumed
    pipeline_state.was_resumed = True

    # Continue pipeline from current stage
    result = _run_enhanced_pipeline(
        pipeline_state,
        original_proposal,
        ai_client,
        perplexity_client,
        output_dir,
        num_queries=3,  # Default
        quick_mode=pipeline_state.is_quick_mode,
        quiet=state.quiet,
        verbose=state.verbose,
        console_obj=console,
    )

    result.was_resumed = True

    # Write output
    if output:
        output_path = Path(output)
        if output_path.is_dir():
            output_path = write_refined_output(result, output_path)
        else:
            output_dir = output_path.parent
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = write_refined_output(result, output_dir)
    else:
        output_path = write_refined_output(result, output_dir)

    result.output_path = str(output_path)

    # Output results
    if state.json_output:
        console.print_json(data={
            "status": "success",
            "refinement": {
                "refinement_id": result.refinement_id,
                "original_proposal_id": result.original_proposal_id,
                "output_path": str(output_path),
                "was_resumed": True,
                "stages_completed": [s.value for s in result.stages_completed],
            },
        })
    else:
        if not state.quiet:
            console.print("\n[green]✓ Refinement complete (resumed)[/green]")
            console.print(f"  File: [cyan]{output_path}[/cyan]")

    return result


if __name__ == "__main__":
    app()
