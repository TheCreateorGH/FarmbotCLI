from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, FBCliCommand
from fbcli.helper.cs_node import node
from fbcli.helper.util import run_rpc


def cmd_photo(bot: FarmBot, args: list[str]) -> None:
    run_rpc(bot, [node("take_photo")], "Taking photo ...", 120)
    CONSOLE.print("[green]Photo taken (check the Photos panel in the web app).[/green]")

CMDS = [
    FBCliCommand(
        func=cmd_photo,
        name="photo",
        usage="photo",
        description="Take a photo with the camera",
        group="Camera",
        needsConnection=True,
    )
]