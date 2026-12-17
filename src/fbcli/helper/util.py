from rich.markup import escape
from rich.prompt import Confirm

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, LIMITS


def parse_numbers(args: list[str], low: int, high: int, usage: str) -> list[float]:
    """Parse between `low` and `high` numeric arguments or raise a usage error."""
    if not low <= len(args) <= high:
        raise FarmBotError(f"Usage: {usage}")
    try:
        return [float(a) for a in args]
    except ValueError:
        raise FarmBotError(f"Numbers expected. Usage: {usage}") from None


def clamp_speed(value: float) -> int:
    return int(max(1, min(100, value)))


def known_position(bot: FarmBot) -> tuple[float, float, float]:
    """Current (x, y, z) or an error if the bot has not reported a position yet."""
    pos = bot.position
    if not all(isinstance(pos.get(a), (int, float)) for a in "xyz"):
        raise FarmBotError("Current position is unknown (no status received yet).")
    return pos["x"], pos["y"], pos["z"]


def check_limits(x: float, y: float, z: float) -> bool:
    """Return True if the target is fine, otherwise ask the user to confirm."""
    problems = [
        f"{axis.upper()}={val:g} outside {LIMITS[axis][0]:g}..{LIMITS[axis][1]:g}"
        for axis, val in (("x", x), ("y", y), ("z", z))
        if not LIMITS[axis][0] <= val <= LIMITS[axis][1]
    ]
    if not problems:
        return True
    CONSOLE.print(
        "[yellow]Target is outside the configured limits:[/yellow] "
        + ", ".join(problems)
    )
    return Confirm.ask("Move anyway?", default=False)


def run_rpc(
    bot: FarmBot, body: list[dict], message: str, timeout: float = 180.0
) -> None:
    """RPC with a spinner while the bot works."""
    with CONSOLE.status(f"[bold green]{escape(message)}[/bold green]"):
        bot.rpc(body, timeout=timeout)
