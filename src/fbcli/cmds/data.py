from rich.markup import escape
from rich.table import Table

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, FBCliCommand
from fbcli.helper.cs_node import node
from fbcli.helper.util import run_rpc


def cmd_sequences(bot: FarmBot, args: list[str]) -> None:
    table = Table(title="Sequences", border_style="green")
    table.add_column("ID", justify="right")
    table.add_column("Name")
    for seq in sorted(
        bot.api_get("sequences"), key=lambda s: s.get("name", "").lower()
    ):
        table.add_row(str(seq["id"]), escape(seq.get("name", "")))
    CONSOLE.print(table)


def cmd_run(bot: FarmBot, args: list[str]) -> None:
    if not args:
        raise FarmBotError('Usage: run <sequence id | "sequence name">')
    query = " ".join(args)
    sequences = bot.api_get("sequences")
    match = next((s for s in sequences if str(s["id"]) == query), None) or next(
        (s for s in sequences if s.get("name", "").lower() == query.lower()), None
    )
    if not match:
        raise FarmBotError(
            f"No sequence matches '{query}'. Use 'sequences' to list them."
        )
    run_rpc(
        bot,
        [node("execute", sequence_id=match["id"])],
        f"Running '{match['name']}' ...",
        1800,
    )
    CONSOLE.print(f"[green]Sequence '{escape(match['name'])}' finished.[/green]")


def cmd_points(bot: FarmBot, args: list[str]) -> None:
    wanted = args[0].lower() if args else "all"  # all | plants | points | slots
    kinds = {"plants": "Plant", "points": "GenericPointer", "slots": "ToolSlot"}
    points = bot.api_get("points")
    if wanted in kinds:
        points = [p for p in points if p.get("pointer_type") == kinds[wanted]]
    table = Table(title=f"Points ({wanted})", border_style="green")
    for col in ("ID", "Type", "Name", "X", "Y", "Z"):
        table.add_column(
            col, justify="right" if col in ("ID", "X", "Y", "Z") else "left"
        )
    for p in sorted(
        points, key=lambda p: (p.get("pointer_type", ""), p.get("name", ""))
    ):
        table.add_row(
            str(p["id"]),
            p.get("pointer_type", ""),
            escape(p.get("name", "")),
            f"{p['x']:g}",
            f"{p['y']:g}",
            f"{p['z']:g}",
        )
    CONSOLE.print(table)


def cmd_tools(bot: FarmBot, args: list[str]) -> None:
    table = Table(title="Tools", border_style="green")
    table.add_column("ID", justify="right")
    table.add_column("Name")
    for tool in bot.api_get("tools"):
        table.add_row(str(tool["id"]), escape(tool.get("name", "")))
    CONSOLE.print(table)


def cmd_reload(bot: FarmBot, args: list[str]) -> None:
    bot.cache.clear()
    CONSOLE.print(
        "[green]Cached peripherals/sensors cleared; they will be reloaded on next use.[/green]"
    )

CMDS = [
    FBCliCommand(
        func=cmd_sequences,
        name="sequences",
        usage="sequences",
        description="List all sequences",
        group="Data",
        needsConnection=True
    ),
    FBCliCommand(
        func=cmd_run,
        name="run",
        usage="run <sequence id | 'sequence name'>",
        description="Run a sequence by ID or name",
        group="Data",
        needsConnection=True
    ),
    FBCliCommand(
        func=cmd_points,
        name="points",
        usage="points [all|plants|points|slots]",
        description="List points (plants, generic points, or tool slots)",
        group="Data",
        needsConnection=True
    ),
    FBCliCommand(
        func=cmd_tools,
        name="tools",
        usage="tools",
        description="List all tools",
        group="Data",
        needsConnection=True
    ),
    FBCliCommand(
        func=cmd_reload,
        name="reload",
        usage="reload",
        description="Clear cached peripherals/sensors",
        group="Data",
        needsConnection=True
    ),
]