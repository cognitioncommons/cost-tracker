"""
Command-line interface for Cost Tracker.
"""

import click
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .tracker import CostTracker, AlertLevel
from .pricing import get_pricing, list_models, Provider, PRICING_DATABASE


console = Console()


def get_tracker(db_path: Optional[str] = None) -> CostTracker:
    """Get a CostTracker instance."""
    if db_path:
        return CostTracker(db_path=Path(db_path))
    return CostTracker()


@click.group()
@click.option("--db", "db_path", help="Path to database file", envvar="COST_TRACKER_DB")
@click.pass_context
def cli(ctx, db_path: Optional[str]):
    """Track LLM API costs across providers with budget alerts."""
    ctx.ensure_object(dict)
    ctx.obj["db_path"] = db_path


@cli.command()
@click.argument("model")
@click.argument("input_tokens", type=int)
@click.argument("output_tokens", type=int)
@click.option("-p", "--project", help="Project name for grouping")
@click.option("-t", "--tag", "tags", multiple=True, help="Tags for the call")
@click.option("--cost", type=float, help="Override calculated cost")
@click.pass_context
def log(ctx, model: str, input_tokens: int, output_tokens: int, project: Optional[str], tags: tuple, cost: Optional[float]):
    """Log an API call.

    Example: cost-tracker log gpt-4o 1000 500 --project myproject
    """
    tracker = get_tracker(ctx.obj.get("db_path"))

    call = tracker.log_call(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        project=project,
        tags=list(tags) if tags else None,
        cost=cost,
    )

    pricing = get_pricing(model)

    console.print(Panel(
        f"[green]Logged API call[/green]\n\n"
        f"[bold]Model:[/bold] {model}\n"
        f"[bold]Input tokens:[/bold] {input_tokens:,}\n"
        f"[bold]Output tokens:[/bold] {output_tokens:,}\n"
        f"[bold]Cost:[/bold] ${call.cost:.6f}\n"
        f"[bold]Project:[/bold] {project or '(none)'}\n"
        f"[bold]ID:[/bold] {call.id}",
        title="API Call Logged",
        border_style="green",
    ))

    if not pricing:
        console.print(f"[yellow]Warning: Unknown model '{model}'. Cost set to $0.00 or override value.[/yellow]")

    # Check budget status
    status = tracker.get_budget_status()
    if status:
        if status.alert_level == AlertLevel.CRITICAL:
            console.print(f"\n[red bold]BUDGET ALERT: You have exceeded your {status.budget.period}ly budget![/red bold]")
            console.print(f"[red]Spent: ${status.spent:.2f} / ${status.budget.amount:.2f} ({status.percentage*100:.1f}%)[/red]")
        elif status.alert_level == AlertLevel.WARNING:
            console.print(f"\n[yellow bold]BUDGET WARNING: Approaching {status.budget.period}ly budget limit.[/yellow bold]")
            console.print(f"[yellow]Spent: ${status.spent:.2f} / ${status.budget.amount:.2f} ({status.percentage*100:.1f}%)[/yellow]")


@cli.command()
@click.option("--period", type=click.Choice(["day", "week", "month"]), default="month", help="Report period")
@click.option("--group-by", type=click.Choice(["model", "project", "day"]), default="model", help="Group results by")
@click.pass_context
def report(ctx, period: str, group_by: str):
    """Show cost report.

    Example: cost-tracker report --period week --group-by project
    """
    tracker = get_tracker(ctx.obj.get("db_path"))
    report_data = tracker.get_report(period=period, group_by=group_by)

    # Summary panel
    console.print(Panel(
        f"[bold]Period:[/bold] {period.capitalize()}\n"
        f"[bold]From:[/bold] {report_data['start_date'][:10]}\n"
        f"[bold]To:[/bold] {report_data['end_date'][:10]}\n\n"
        f"[bold green]Total Cost:[/bold green] ${report_data['total_cost']:.4f}\n"
        f"[bold]Total Calls:[/bold] {report_data['total_calls']:,}\n"
        f"[bold]Input Tokens:[/bold] {report_data['total_input_tokens']:,}\n"
        f"[bold]Output Tokens:[/bold] {report_data['total_output_tokens']:,}",
        title=f"Cost Report - {period.capitalize()}",
        border_style="blue",
    ))

    # Breakdown table
    if report_data["breakdown"]:
        table = Table(title=f"Breakdown by {group_by.capitalize()}")
        table.add_column(group_by.capitalize(), style="cyan")
        table.add_column("Cost", justify="right", style="green")
        table.add_column("Calls", justify="right")
        table.add_column("Input Tokens", justify="right")
        table.add_column("Output Tokens", justify="right")

        # Sort by cost descending
        sorted_breakdown = sorted(
            report_data["breakdown"].items(),
            key=lambda x: x[1]["cost"],
            reverse=True,
        )

        for key, data in sorted_breakdown:
            table.add_row(
                key,
                f"${data['cost']:.4f}",
                f"{data['calls']:,}",
                f"{data['input_tokens']:,}",
                f"{data['output_tokens']:,}",
            )

        console.print(table)
    else:
        console.print("[dim]No data for this period.[/dim]")


@cli.group()
def budget():
    """Manage cost budgets."""
    pass


@budget.command("set")
@click.argument("amount", type=float)
@click.option("--period", type=click.Choice(["day", "week", "month"]), default="month", help="Budget period")
@click.option("--warning", type=float, default=0.8, help="Warning threshold (0-1)")
@click.option("--critical", type=float, default=1.0, help="Critical threshold (0-1)")
@click.pass_context
def budget_set(ctx, amount: float, period: str, warning: float, critical: float):
    """Set a budget amount.

    Example: cost-tracker budget set 100 --period month
    """
    tracker = get_tracker(ctx.obj.get("db_path"))

    budget = tracker.set_budget(
        amount=amount,
        period=period,
        warning_threshold=warning,
        critical_threshold=critical,
    )

    console.print(Panel(
        f"[green]Budget set successfully[/green]\n\n"
        f"[bold]Amount:[/bold] ${amount:.2f}\n"
        f"[bold]Period:[/bold] {period}\n"
        f"[bold]Warning at:[/bold] {warning*100:.0f}%\n"
        f"[bold]Critical at:[/bold] {critical*100:.0f}%",
        title="Budget Configured",
        border_style="green",
    ))


@budget.command("status")
@click.pass_context
def budget_status(ctx):
    """Check current budget status."""
    tracker = get_tracker(ctx.obj.get("db_path"))

    status = tracker.get_budget_status()

    if not status:
        console.print("[yellow]No budget configured. Use 'cost-tracker budget set <amount>' to set one.[/yellow]")
        return

    # Determine color based on alert level
    if status.alert_level == AlertLevel.CRITICAL:
        color = "red"
        status_text = "EXCEEDED"
    elif status.alert_level == AlertLevel.WARNING:
        color = "yellow"
        status_text = "WARNING"
    else:
        color = "green"
        status_text = "OK"

    # Progress bar
    bar_width = 40
    filled = int(min(status.percentage, 1.0) * bar_width)
    bar = "[" + "=" * filled + " " * (bar_width - filled) + "]"

    console.print(Panel(
        f"[bold]Period:[/bold] {status.budget.period.capitalize()}\n"
        f"[bold]Range:[/bold] {status.period_start.strftime('%Y-%m-%d')} to {status.period_end.strftime('%Y-%m-%d')}\n\n"
        f"[bold]Budget:[/bold] ${status.budget.amount:.2f}\n"
        f"[bold]Spent:[/bold] ${status.spent:.2f}\n"
        f"[bold]Remaining:[/bold] ${status.remaining:.2f}\n\n"
        f"[bold {color}]{bar} {status.percentage*100:.1f}%[/bold {color}]\n"
        f"[bold]Status:[/bold] [{color}]{status_text}[/{color}]",
        title="Budget Status",
        border_style=color,
    ))


@cli.command()
@click.option("--format", "fmt", type=click.Choice(["csv", "json"]), default="json", help="Export format")
@click.option("--output", "-o", type=click.Path(), help="Output file (default: stdout)")
@click.option("--project", "-p", help="Filter by project")
@click.option("--start-date", help="Start date (YYYY-MM-DD)")
@click.option("--end-date", help="End date (YYYY-MM-DD)")
@click.pass_context
def export(ctx, fmt: str, output: Optional[str], project: Optional[str], start_date: Optional[str], end_date: Optional[str]):
    """Export cost data to CSV or JSON.

    Example: cost-tracker export --format csv -o costs.csv
    """
    tracker = get_tracker(ctx.obj.get("db_path"))

    start = datetime.fromisoformat(start_date) if start_date else None
    end = datetime.fromisoformat(end_date) if end_date else None

    data = tracker.export_data(
        format=fmt,
        start_date=start,
        end_date=end,
        project=project,
    )

    if output:
        Path(output).write_text(data)
        console.print(f"[green]Exported to {output}[/green]")
    else:
        console.print(data)


@cli.command()
@click.option("--provider", type=click.Choice([p.value for p in Provider]), help="Filter by provider")
def models(provider: Optional[str]):
    """List available models and their pricing."""
    prov = Provider(provider) if provider else None
    models_dict = list_models(prov)

    table = Table(title="Model Pricing (per 1M tokens)")
    table.add_column("Model", style="cyan")
    table.add_column("Provider", style="magenta")
    table.add_column("Input Price", justify="right", style="green")
    table.add_column("Output Price", justify="right", style="green")
    table.add_column("Context", justify="right")

    # Sort by provider then model
    sorted_models = sorted(models_dict.items(), key=lambda x: (x[1].provider.value, x[0]))

    for model_id, pricing in sorted_models:
        context = f"{pricing.context_window:,}" if pricing.context_window else "-"
        table.add_row(
            pricing.display_name or model_id,
            pricing.provider.value.capitalize(),
            f"${pricing.input_price_per_million:.2f}",
            f"${pricing.output_price_per_million:.2f}",
            context,
        )

    console.print(table)


@cli.command()
@click.option("--limit", "-n", type=int, default=20, help="Number of entries to show")
@click.option("--project", "-p", help="Filter by project")
@click.pass_context
def history(ctx, limit: int, project: Optional[str]):
    """Show recent API calls."""
    tracker = get_tracker(ctx.obj.get("db_path"))

    calls = tracker.get_calls(limit=limit, project=project)

    if not calls:
        console.print("[dim]No API calls logged yet.[/dim]")
        return

    table = Table(title=f"Recent API Calls (last {limit})")
    table.add_column("Time", style="dim")
    table.add_column("Model", style="cyan")
    table.add_column("Input", justify="right")
    table.add_column("Output", justify="right")
    table.add_column("Cost", justify="right", style="green")
    table.add_column("Project")

    for call in calls:
        table.add_row(
            call.timestamp.strftime("%Y-%m-%d %H:%M"),
            call.model,
            f"{call.input_tokens:,}",
            f"{call.output_tokens:,}",
            f"${call.cost:.6f}",
            call.project or "-",
        )

    console.print(table)


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
