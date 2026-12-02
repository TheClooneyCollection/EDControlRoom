from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from rich.markup import escape
from rich.text import Text

from edcr.cargo_manifest import read_cargo_inventory as read_cargo_inventory_with_retry
from edcr.control_room.models import ShipState
from edcr.haul_history import HaulSummary
from edcr.journal_trade_ledger import JournalTradeLedger

if TYPE_CHECKING:
    pass


def fmt_cr(n: int) -> str:
    abs_n = abs(n)
    prefix = "-" if n < 0 else ""
    if abs_n >= 1_000_000_000:
        billions = abs_n // 1_000_000_000
        millions = (abs_n % 1_000_000_000) / 1_000_000
        return f"{prefix}{billions}b {millions:06.2f}M CR"
    if abs_n >= 1_000_000:
        return f"{prefix}{abs_n / 1_000_000:.2f}M CR"
    if abs_n >= 1_000:
        return f"{prefix}{abs_n / 1_000:.1f}K CR"
    return f"{n:,} CR"


def fuel_bar(level: float, capacity: float) -> str:
    pct = level / capacity
    filled = round(pct * 10)
    return f"{'█' * filled}{'░' * (10 - filled)}  {round(pct * 100)}%"


def loc(item: dict[str, Any], key: str) -> str:
    return item.get(f"{key}_Localised") or item.get(key, "")


def hhmmss(timestamp: str) -> str:
    if not timestamp:
        raise ValueError("Activity log entries must include a timestamp.")
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid activity log timestamp: {timestamp}") from exc
    return parsed.astimezone(UTC).strftime("%H:%M:%S")


def is_recent(ev: dict[str, Any], threshold_s: float = 120.0) -> bool:
    ts = ev.get("timestamp", "")
    if not ts:
        return True
    try:
        ev_time = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
        return (
            datetime.now(UTC).replace(tzinfo=None) - ev_time
        ).total_seconds() < threshold_s
    except ValueError:
        return True


def fmt_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def build_log_text(msg: str, *, timestamp: str) -> Text:
    line = Text.from_markup(f"[dim]{hhmmss(timestamp)}[/]  {msg}")
    line.no_wrap = False
    line.overflow = "fold"
    return line


def read_cargo_inventory(journal_dir: Path) -> list[dict[str, Any]]:
    return read_cargo_inventory_with_retry(journal_dir)


def cargo_summary_lines(
    inventory: list[dict[str, Any]], *, limit: int = 3
) -> list[str]:
    rows = [item for item in inventory if int(item.get("Count", 0) or 0) > 0]
    rows.sort(
        key=lambda item: (
            -int(item.get("Count", 0) or 0),
            str(item.get("Name_Localised") or item.get("Name") or "").lower(),
        )
    )
    result: list[str] = []
    for item in rows[:limit]:
        name = str(item.get("Name_Localised") or item.get("Name") or "?")
        count = int(item.get("Count", 0) or 0)
        result.append(f"{count}t {escape(name)}")
    return result


def destination_summary(ship: ShipState) -> str | None:
    parts = [
        ship.destination_system or None,
        ship.destination_body or None,
        ship.destination_name or None,
    ]
    filtered = [escape(str(part)) for part in parts if part]
    if not filtered:
        return None
    return " / ".join(filtered)


def activity_line(ev: dict[str, Any]) -> str | None:
    if not is_recent(ev):
        return None
    event = ev.get("event", "")
    if event == "FSDJump":
        return f"Jumped to [bold]{escape(ev.get('StarSystem', '?'))}[/]"
    if event == "StartJump" and ev.get("JumpType") == "Hyperspace":
        return f"Jumping to [bold]{escape(ev.get('StarSystem', '?'))}[/]"
    if event == "SupercruiseEntry":
        return "Entered supercruise"
    if event == "SupercruiseExit":
        body = ev.get("Body", "")
        return f"Exited supercruise{f' near {escape(body)}' if body else ''}"
    if event == "Docked":
        return f"Docked at [bold cyan]{escape(ev.get('StationName', '?'))}[/]"
    if event == "Undocked":
        return f"Undocked from {escape(ev.get('StationName', '?'))}"
    if event == "DockingGranted":
        return "[dim]Docking granted[/]"
    if event == "DockingDenied":
        reason = ev.get("Reason", "")
        return f"[yellow]Docking denied[/]{f': {escape(reason)}' if reason else ''}"
    if event == "DockingCancelled":
        return "[dim]Docking cancelled[/]"
    if event == "MarketBuy":
        name = escape(ev.get("Type_Localised") or ev.get("Type", "?"))
        return f"Bought [cyan]{ev.get('Count')}t {name}[/]  [dim]{fmt_cr(ev.get('TotalCost', 0))}[/]"
    if event == "MarketSell":
        name = escape(ev.get("Type_Localised") or ev.get("Type", "?"))
        return f"Sold [cyan]{ev.get('Count')}t {name}[/]  →  [green]{fmt_cr(ev.get('TotalSale', 0))}[/]"
    if event == "Refuelled":
        return f"Refuelled {ev.get('Amount', 0):.1f}t"
    if event == "MissionCompleted":
        label = escape(ev.get("LocalisedName") or ev.get("Name", "mission"))
        return f"Mission: {label}  →  [green]{fmt_cr(ev.get('Reward', 0))}[/]"
    return None


def haul_history_summary_lines(summary: HaulSummary, label: str) -> list[str]:
    """Compact query output shared by the control-room log and CLI."""
    completed = summary.completed
    rate = (
        fmt_cr(round(completed.profit_per_hour)) + "/h"
        if completed.profit_per_hour is not None
        else "n/a"
    )
    mean = (
        fmt_cr(round(completed.mean_profit))
        if completed.mean_profit is not None
        else "n/a"
    )
    best = fmt_cr(completed.best_profit) if completed.best_profit is not None else "n/a"
    total_rate = (
        fmt_cr(round(summary.all_in_profit_per_hour)) + "/h"
        if summary.all_in_profit_per_hour is not None
        else "n/a"
    )
    lines = [
        f"[bold]Haul stats: {escape(label)}[/]",
        f"[bold]Total: profit {fmt_cr(summary.all_in.profit)}[/] | {summary.all_in.count} runs | "
        f"{fmt_duration(summary.all_in_duration_s)} | {total_rate}",
        f"Completed: {completed.count} runs | profit {fmt_cr(completed.profit)} | "
        f"revenue {fmt_cr(completed.revenue)} | cost {fmt_cr(completed.cost)}",
        f"Completed time: {fmt_duration(completed.duration_s)} | {rate} | mean {mean} | best {best}",
        f"Routine failures: {summary.routine_failures.count} runs | realized profit {fmt_cr(summary.routine_failures.profit)}",
        f"Operator aborts: {summary.operator_aborts.count} runs | realized profit {fmt_cr(summary.operator_aborts.profit)}",
        f"All-in: profit {fmt_cr(summary.all_in.profit)} | revenue {fmt_cr(summary.all_in.revenue)} | "
        f"cost {fmt_cr(summary.all_in.cost)}",
    ]
    for category, reasons in (
        ("Routine failure", summary.routine_failure_reasons),
        ("Operator abort", summary.operator_abort_reasons),
    ):
        for reason, count in reasons.items():
            lines.append(f"{category} reason: {escape(reason)} ({count})")
    if completed.expected_count:
        lines.append(
            f"Expected vs actual ({completed.expected_count} completed runs): "
            f"{fmt_cr(completed.expected_profit)} vs {fmt_cr(completed.expected_actual_profit)} | "
            f"delta {fmt_cr(completed.profit_delta)}"
        )
    for route in summary.routes:
        lines.append(
            f"Route {escape(route.station_1)} ↔ {escape(route.station_2)}: "
            f"{route.completed.count} completed / {route.routine_failures.count} failures / "
            f"{route.operator_aborts.count} operator aborts | "
            f"profit {fmt_cr(route.all_in.profit)}"
        )
    for item in summary.commodities:
        trade = item.all_in
        lines.append(
            f"{escape(item.commodity)}: bought {trade.tons_bought}t / sold {trade.tons_sold}t | "
            f"cost {fmt_cr(trade.cost)} | revenue {fmt_cr(trade.revenue)}"
        )
    if summary.skipped_lines:
        lines.append(
            f"[yellow]Skipped {summary.skipped_lines} invalid haul history lines.[/]"
        )
    return lines


def journal_ledger_lines(ledger: JournalTradeLedger) -> list[str]:
    if not ledger.available:
        return [
            f"[dim]All trading (journal): unavailable ({escape(ledger.reason or 'no journal directory')}).[/]"
        ]
    margin = (
        fmt_cr(ledger.sell_margin)
        if ledger.sell_margin is not None
        else "unknown purchase basis"
    )
    change = (
        fmt_cr(ledger.net_balance_change)
        if ledger.net_balance_change is not None
        else "unknown"
    )
    lines = [
        "[bold]All trading (journal)[/]",
        f"{ledger.buys} buys / {ledger.sells} sells | cost {fmt_cr(ledger.cost)} | "
        f"revenue {fmt_cr(ledger.revenue)} | trade profit {fmt_cr(ledger.profit)} | sell margin {margin}",
        f"Net balance change (observed snapshots): {change}",
    ]
    top = sorted(
        ledger.commodities,
        key=lambda item: (
            item.sell_margin is None,
            -(item.sell_margin or 0),
            item.commodity,
        ),
    )[:5]
    if top:
        lines.append(
            "Top commodities by sell margin: "
            + "; ".join(
                f"{escape(item.commodity)} {fmt_cr(item.sell_margin) if item.sell_margin is not None else 'unknown'}"
                for item in top
            )
        )
    coverage = ledger.coverage
    warning = (
        " | window starts before oldest journal"
        if coverage.window_start_before_oldest_journal
        else ""
    )
    lines.append(
        f"[dim]Coverage: {coverage.files} files | {coverage.first_event_at or 'unknown'} to "
        f"{coverage.last_event_at or 'unknown'} | {coverage.skipped_lines} skipped lines | "
        f"{coverage.unreadable_files} unreadable files{warning}[/]"
    )
    return lines
