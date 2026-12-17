from rich.markup import escape
from rich.table import Table

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, DEFAULT_SPEED, FBCliCommand
from fbcli.helper.places import load_places, save_places
from fbcli.helper.travel import move_to, travel_to
from fbcli.helper.util import known_position


def cmd_save(bot: FarmBot, args: list[str]) -> None:
    if not args:
        raise FarmBotError("Usage: save <name>   (stores the current position)")
    x, y, z = known_position(bot)
    places = load_places()
    places[" ".join(args)] = {"x": x, "y": y, "z": z}
    save_places(places)
    CONSOLE.print(
        f"[green]Saved '{escape(' '.join(args))}':[/green] X {x:.1f} Y {y:.1f} Z {z:.1f}"
    )


def cmd_go(bot: FarmBot, args: list[str]) -> None:
    usage = "go <name> [direct]   (default: safe travel via lift / move / lower)"
    direct = bool(args) and args[-1].lower() == "direct"
    name = " ".join(args[:-1] if direct else args)
    if not name:
        raise FarmBotError(f"Usage: {usage}")
    spot = load_places().get(name)
    if not spot:
        raise FarmBotError(f"No saved place '{name}'. Use 'places' to list them.")
    if direct:
        move_to(bot, spot["x"], spot["y"], spot["z"], DEFAULT_SPEED)
    else:
        travel_to(bot, spot["x"], spot["y"], spot["z"])


def cmd_places(bot: FarmBot, args: list[str]) -> None:
    places = load_places()
    if not places:
        CONSOLE.print(
            "No saved places yet. Move the bot somewhere and use [bold]save <name>[/bold]."
        )
        return
    table = Table(title="Saved places", border_style="green")
    for col in ("Name", "X", "Y", "Z"):
        table.add_column(col, justify="left" if col == "Name" else "right")
    for name, p in sorted(places.items()):
        table.add_row(escape(name), f"{p['x']:g}", f"{p['y']:g}", f"{p['z']:g}")
    CONSOLE.print(table)


def cmd_forget(bot: FarmBot, args: list[str]) -> None:
    name = " ".join(args)
    places = load_places()
    if name not in places:
        raise FarmBotError(f"No saved place '{name}'.")
    del places[name]
    save_places(places)
    CONSOLE.print(f"[green]Forgot '{escape(name)}'.[/green]")

CMDS = [
    FBCliCommand(
        func=cmd_save,
        name="save",
        usage="save <name>",
        description="Save the current position as a named place",
        group="Places",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_go,
        name="go",
        usage="go <name> [direct]",
        description="Go to a saved place by name",
        group="Places",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_places,
        name="places",
        usage="places",
        description="List all saved places",
        group="Places",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_forget,
        name="forget",
        usage="forget <name>",
        description="Forget a saved place by name",
        group="Places",
        needsConnection=False,
    ),
]