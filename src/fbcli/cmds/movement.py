import time

from rich.markup import escape
from rich.progress import (
    BarColumn,
    Progress,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.prompt import Confirm

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, DEFAULT_SPEED, MAX_GRID_POINTS, SAFE_Z, FBCliCommand
from fbcli.helper.cs_node import node
from fbcli.helper.formatter import fmt_position
from fbcli.helper.places import load_places
from fbcli.helper.travel import move_body, move_to, travel_to
from fbcli.helper.util import (
    check_limits,
    clamp_speed,
    known_position,
    parse_numbers,
    run_rpc,
)


def cmd_move(bot: FarmBot, args: list[str]) -> None:
    vals = parse_numbers(args, 3, 4, "move <x> <y> <z> [speed%]")
    speed = vals[3] if len(vals) == 4 else DEFAULT_SPEED
    move_to(bot, vals[0], vals[1], vals[2], speed)


def cmd_rel(bot: FarmBot, args: list[str]) -> None:
    dx, dy, dz, *rest = parse_numbers(args, 3, 4, "rel <dx> <dy> <dz> [speed%]")
    speed = rest[0] if rest else DEFAULT_SPEED
    pos = bot.position
    if all(isinstance(pos.get(a), (int, float)) for a in "xyz"):
        if not check_limits(pos["x"] + dx, pos["y"] + dy, pos["z"] + dz):
            CONSOLE.print("[red]Move cancelled.[/red]")
            return
    run_rpc(
        bot,
        [node("move_relative", x=dx, y=dy, z=dz, speed=clamp_speed(speed))],
        "Moving relative ...",
    )
    time.sleep(0.3)
    CONSOLE.print(f"[green]Now at:[/green] {fmt_position(bot.position)}")


def cmd_jog(bot: FarmBot, args: list[str]) -> None:
    """Shortcut for single-axis relative moves: 'x 100', 'z -20', 'jog y 50 60'."""
    usage = "jog <x|y|z> <distance> [speed%]   (or simply: x 100)"
    if len(args) not in (2, 3) or args[0].lower() not in ("x", "y", "z"):
        raise FarmBotError(f"Usage: {usage}")
    axis = args[0].lower()
    vals = parse_numbers(args[1:], 1, 2, usage)
    delta = {"x": 0.0, "y": 0.0, "z": 0.0}
    delta[axis] = vals[0]
    cmd_rel(
        bot,
        [str(delta["x"]), str(delta["y"]), str(delta["z"])]
        + ([str(vals[1])] if len(vals) == 2 else []),
    )


def cmd_lift(bot: FarmBot, args: list[str]) -> None:
    """Raise Z to the safe travel height without changing X/Y."""
    x, y, _ = known_position(bot)
    move_to(bot, x, y, SAFE_Z, DEFAULT_SPEED)


def cmd_home(bot: FarmBot, args: list[str]) -> None:
    axis = args[0].lower() if args else "all"
    if axis not in ("x", "y", "z", "all"):
        raise FarmBotError("Usage: home [x|y|z|all]")
    run_rpc(bot, [node("home", axis=axis, speed=DEFAULT_SPEED)], f"Homing {axis} ...")
    CONSOLE.print(f"[green]Home done:[/green] {fmt_position(bot.position)}")


def cmd_findhome(bot: FarmBot, args: list[str]) -> None:
    axis = args[0].lower() if args else "all"
    if axis not in ("x", "y", "z", "all"):
        raise FarmBotError("Usage: findhome [x|y|z|all]")
    run_rpc(
        bot,
        [node("find_home", axis=axis, speed=DEFAULT_SPEED)],
        f"Finding home ({axis}) ...",
        300,
    )
    CONSOLE.print(f"[green]Home found:[/green] {fmt_position(bot.position)}")


def cmd_goto(bot: FarmBot, args: list[str]) -> None:
    if len(args) != 1:
        raise FarmBotError("Usage: goto <point id>   (IDs from the 'points' command)")
    point = next((p for p in bot.api_get("points") if str(p["id"]) == args[0]), None)
    if not point:
        if args[0] in load_places():
            raise FarmBotError(
                f"Point {args[0]} not found, but there exists a place, called '{args[0]}'. Use the go <name> [direct] command to travel to that place."
            )
        raise FarmBotError(f"Point {args[0]} not found.")
    CONSOLE.print(
        f"Going to [bold]{escape(str(point.get('name', point['id'])))}[/bold] at safe Z {SAFE_Z:g}"
    )
    travel_to(bot, point["x"], point["y"], SAFE_Z)


def cmd_grid(bot: FarmBot, args: list[str]) -> None:
    """Visit every point of a rectangular grid in a snake pattern, optionally taking photos."""
    usage = "grid <x0> <y0> <x1> <y1> <step> [z] [photo]"
    photo = bool(args) and args[-1].lower() == "photo"
    vals = parse_numbers(args[:-1] if photo else args, 5, 6, usage)
    x0, y0, x1, y1, step = vals[:5]
    z = vals[5] if len(vals) == 6 else SAFE_Z
    if step <= 0:
        raise FarmBotError("Step must be greater than 0.")

    def frange(lo: float, hi: float) -> list[float]:
        count = int((hi - lo) / step + 1e-9)
        return [lo + i * step for i in range(count + 1)]

    xs, ys = frange(min(x0, x1), max(x0, x1)), frange(min(y0, y1), max(y0, y1))
    # Snake pattern: every second row runs backwards, so the bot never jumps back.
    points = [
        (x, y) for j, y in enumerate(ys) for x in (xs if j % 2 == 0 else reversed(xs))
    ]
    if len(points) > MAX_GRID_POINTS:
        raise FarmBotError(
            f"{len(points)} points is more than the safety cap ({MAX_GRID_POINTS})."
        )
    if not (check_limits(xs[0], ys[0], z) and check_limits(xs[-1], ys[-1], z)):
        CONSOLE.print("[red]Grid cancelled.[/red]")
        return
    if not Confirm.ask(
        f"Visit {len(points)} points{' and take a photo at each' if photo else ''}?",
        default=False,
    ):
        return

    progress = Progress(
        TextColumn("[bold green]Grid[/bold green]"),
        BarColumn(),
        TaskProgressColumn(),
        TextColumn("{task.fields[where]}"),
        TimeElapsedColumn(),
        console=CONSOLE,
    )
    with progress:
        task = progress.add_task("grid", total=len(points), where="")
        for x, y in points:
            progress.update(task, where=f"X {x:g} Y {y:g}")
            bot.rpc(move_body(x, y, z, DEFAULT_SPEED))
            if photo:
                bot.rpc([node("take_photo")], timeout=120)
            progress.advance(task)
    CONSOLE.print("[green]Grid finished.[/green]")

CMDS = [
    FBCliCommand(
        func=cmd_move,
        name="move",
        usage="move <x> <y> <z> [speed%]",
        description="Move to an absolute position",
        group="Movement",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_rel,
        name="rel",
        usage="rel <dx> <dy> <dz> [speed%]",
        description="Move relative to the current position",
        group="Movement",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_jog,
        name="jog",
        usage="jog <x|y|z> <distance> [speed%]",
        description="Shortcut for single-axis relative moves",
        group="Movement",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_lift,
        name="lift",
        usage="lift",
        description="Raise Z to the safe travel height without changing X/Y",
        group="Movement",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_home,
        name="home",
        usage="home [x|y|z|all]",
        description="Home the bot (move to the endstops)",
        group="Movement",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_findhome,
        name="findhome",
        usage="findhome [x|y|z|all]",
        description="Find home (move to the endstops and set position to 0)",
        group="Movement",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_goto,
        name="goto",
        usage="goto <point id>",
        description="Travel to a point by ID (IDs from the 'points' command)",
        group="Movement",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_grid,
        name="grid",
        usage="grid <x0> <y0> <x1> <y1> <step> [z] [photo]",
        description="Visit every point of a rectangular grid in a snake pattern, optionally taking photos",
        group="Movement",
        needsConnection=True,
    ),
]