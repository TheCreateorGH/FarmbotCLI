import time
from pathlib import Path

from rich.markup import escape

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, FBCliCommand
from fbcli.helper.util import parse_numbers
from fbcli.utils import execute


def cmd_wait(bot: FarmBot, args: list[str]) -> None:
    (seconds,) = parse_numbers(args, 1, 1, "wait <seconds>")
    with CONSOLE.status(f"[bold green]Waiting {seconds:g} s ...[/bold green]"):
        time.sleep(seconds)


def cmd_batch(bot: FarmBot, args: list[str]) -> None:
    """Run commands from a text file (one per line, '#' starts a comment). Stops on the first error."""
    if len(args) != 1:
        raise FarmBotError("Usage: batch <file>")
    try:
        lines = Path(args[0]).expanduser().read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise FarmBotError(f"Cannot read {args[0]}: {exc}") from exc
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.split()[0].lower() == "batch":
            raise FarmBotError(f"Line {number}: nested 'batch' is not allowed.")
        CONSOLE.print(f"[dim]{number}:[/dim] [bold]{escape(line)}[/bold]")
        try:
            execute(bot, line)
        except FarmBotError as exc:
            raise FarmBotError(f"Batch stopped at line {number}: {exc}") from exc
    CONSOLE.print("[green]Batch finished.[/green]")


def cmd_clear(bot: FarmBot, args: list[str]) -> None:
    """Clear the terminal screen (the connection and all state stay untouched)."""
    CONSOLE.clear()
    # Also wipe the scrollback buffer on terminals that support it, then show a short banner.
    if CONSOLE.is_terminal:
        CONSOLE.file.write("\033[3J")
        CONSOLE.file.flush()
    CONSOLE.print(
        f"[dim]FarmBot {escape(str(bot.device))} - type 'help' for commands[/dim]"
    )


CMDS = [
    FBCliCommand(
        func=cmd_wait,
        name="wait",
        usage="wait <seconds>",
        description="Wait for a specified number of seconds",
        group="Script",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_batch,
        name="batch",
        usage="batch <file>",
        description="Run commands from a text file",
        group="Script",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_clear,
        name="clear",
        usage="clear",
        description="Clear the terminal screen",
        group="Script",
        needsConnection=False,
    ),
]