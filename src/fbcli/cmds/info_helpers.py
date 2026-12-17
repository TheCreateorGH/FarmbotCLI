from rich.panel import Panel

from fbcli.farmbot import FarmBot
from fbcli.helper.formatter import fmt_position


def h_position_panel(bot: FarmBot) -> Panel:
    busy = "[yellow]busy[/yellow]" if bot.info.get("busy") else "[green]idle[/green]"
    return Panel(
        f"{fmt_position(bot.position)}\n{busy}", title="Live position (Ctrl+C to stop)"
    )
