import time

from fbcli.farmbot import FarmBot
from fbcli.globals import SAFE_Z, DEFAULT_SPEED, CONSOLE
from fbcli.helper.util import check_limits, clamp_speed, known_position, run_rpc
from fbcli.helper.cs_node import node, coordinate
from fbcli.helper.formatter import fmt_position


def move_body(x: float, y: float, z: float, speed: float) -> list[dict]:
    return [node(
        "move_absolute",
        location=coordinate(x, y, z),
        offset=coordinate(0, 0, 0),
        speed=clamp_speed(speed),
    )]


def move_to(bot: FarmBot, x: float, y: float, z: float, speed: float) -> None:
    """Checked, direct move to an absolute position."""
    if not check_limits(x, y, z):
        CONSOLE.print("[red]Move cancelled.[/red]")
        return
    run_rpc(bot, move_body(x, y, z, speed), f"Moving to X {x:g}  Y {y:g}  Z {z:g} ...")
    time.sleep(0.3)  # give the status message a moment to update
    CONSOLE.print(f"[green]Arrived:[/green] {fmt_position(bot.position)}")


def travel_to(bot: FarmBot, x: float, y: float, z: float, speed: float = DEFAULT_SPEED) -> None:
    """Safe move: lift to travel height, move over the target, then lower.

    This avoids dragging a tool through plants or the soil on the way.
    """
    if not check_limits(x, y, z):
        CONSOLE.print("[red]Move cancelled.[/red]")
        return
    travel_z = max(SAFE_Z, z)
    cx, cy, cz = known_position(bot)
    with CONSOLE.status("[bold green]Travelling ...[/bold green]"):
        if cz < travel_z:                                   # 1) lift up where we are
            bot.rpc(move_body(cx, cy, travel_z, speed))
        bot.rpc(move_body(x, y, travel_z, speed))           # 2) move over the target
        if z != travel_z:                                   # 3) lower down
            bot.rpc(move_body(x, y, z, speed))
    time.sleep(0.3)
    CONSOLE.print(f"[green]Arrived:[/green] {fmt_position(bot.position)}")