"""Rich console output for composarr."""

from __future__ import annotations

from contextlib import contextmanager

from rich.console import Console

console = Console()


def print_phase(title: str) -> None:
    """Section header for a phase."""
    console.print()
    console.print(f"[bold]{title}[/bold]")
    console.print()


@contextmanager
def service_spinner(name: str):
    """Spinner shown while waiting for a service to become ready."""
    with console.status(f"Waiting for {name}..."):
        yield


def print_not_ready(service_name: str) -> None:
    """Service not responding."""
    console.print(f"  [yellow]WARNING: {service_name} not responding[/yellow]")


def print_service_header(display_name: str) -> None:
    """Service group header before its patches."""
    console.print(f"\n  [bold cyan]{display_name}[/bold cyan]")


@contextmanager
def patch_spinner(description: str):
    """Spinner shown while a patch is being checked/applied."""
    with console.status(f"   {description}...", spinner_style="dim"):
        yield


def print_patch_applied(description: str) -> None:
    console.print(f"    [green]\u2713[/green] {description}")


def print_patch_skipped(description: str) -> None:
    console.print(f"    [dim]\u00b7 {description} (already applied)[/dim]")


def print_patch_error(description: str, error: str) -> None:
    console.print(f"    [red]\u2717[/red] {description} \u2014 [red]{error}[/red]")


def print_docker_status(running: bool) -> None:
    if running:
        console.print("[green]Containers are running.[/green]")
    else:
        console.print("[yellow]Starting containers...[/yellow]")


def print_docker_not_found() -> None:
    console.print("[red]ERROR: docker compose not found.[/red]")


def print_docker_output(text: str) -> None:
    if text.strip():
        console.print(f"[dim]{text.strip()}[/dim]")


def print_docker_error(text: str) -> None:
    if text.strip():
        console.print(f"[red]{text.strip()}[/red]")


def print_summary(applied: int, skipped: int, errors: int) -> None:
    """Final summary line after all patches."""
    parts = []
    if applied:
        parts.append(f"[green]{applied} applied[/green]")
    if skipped:
        parts.append(f"[dim]{skipped} already applied[/dim]")
    if errors:
        parts.append(f"[red]{errors} failed[/red]")
    console.print(f"\n  {', '.join(parts)}")


def print_service_skipped(service_name: str, reason: str) -> None:
    """Service skipped (unreachable or auth failed)."""
    console.print(f"\n  [bold cyan]{service_name}[/bold cyan]")
    console.print(f"    [yellow]Skipped: {reason}[/yellow]")


def print_abort(message: str) -> None:
    """Fatal error, wizard cannot continue."""
    console.print(f"\n[red bold]ABORT:[/red bold] {message}")


def print_service_urls(services: list[tuple[str, int]]) -> None:
    """Print a list of service URLs after apply phase."""
    from rich.table import Table

    table = Table(show_header=False, show_edge=False, box=None, padding=(0, 2))
    table.add_column(style="cyan")
    table.add_column(style="dim")
    for display_name, port in services:
        table.add_row(display_name, f"http://localhost:{port}")
    console.print("\n[bold]Services[/bold]\n")
    console.print(table)
