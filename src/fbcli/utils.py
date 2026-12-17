import shlex

from rich.markup import escape

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE


def execute(bot: FarmBot, line: str) -> bool:
    """Run one command line. Raises FarmBotError; returns False when the shell should exit."""
    from fbcli.cmds.DEFENITIONS import ALIASES, COMMANDS

    try:
        tokens = shlex.split(line)
    except ValueError as exc:
        raise FarmBotError(str(exc)) from exc
    if not tokens:
        return True
    name, args = tokens[0].lower(), tokens[1:]
    if name in ("exit", "quit", "q"):
        return False
    if name in ("x", "y", "z"):  # 'x 100' == 'jog x 100'
        name, args = "jog", [name] + args
    name = ALIASES.get(name, name)
    if name == "plants":
        name, args = "points", ["plants"]
    entry = next((c for c in COMMANDS if c.name == name), None)
    if not entry:
        raise FarmBotError(f"Unknown command '{name}'. Type 'help'.")
    entry.func(bot, args)
    return True


def run_command(bot: FarmBot, line: str) -> bool:
    """execute() with friendly error handling for the interactive shell."""
    try:
        return execute(bot, line)
    except FarmBotError as exc:
        # escape(): usage texts contain brackets like [speed%] which Rich would treat as markup
        CONSOLE.print(f"[red]{escape(str(exc))}[/red]")
    except KeyboardInterrupt:
        CONSOLE.print(
            "[yellow]Interrupted. The bot may still be moving - use 'lock' to stop it.[/yellow]"
        )
    return True
