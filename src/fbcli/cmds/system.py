from rich.prompt import Confirm

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE
from fbcli.helper.cs_node import node
from fbcli.helper.util import run_rpc


def cmd_lock(bot: FarmBot, args: list[str]) -> None:
    """Emergency stop - do not wait long, the bot stops immediately."""
    try:
        bot.rpc([node("emergency_lock")], timeout=10)
    except FarmBotError:
        pass
    CONSOLE.print(
        "[bold red]⛔ Emergency stop sent. Bot is LOCKED. Use 'unlock' to continue.[/bold red]"
    )


def cmd_unlock(bot: FarmBot, args: list[str]) -> None:
    run_rpc(bot, [node("emergency_unlock")], "Unlocking ...", 15)
    CONSOLE.print("[green]Bot unlocked.[/green]")


def cmd_sync(bot: FarmBot, args: list[str]) -> None:
    run_rpc(bot, [node("sync")], "Syncing ...", 60)
    CONSOLE.print("[green]Sync requested.[/green]")


def cmd_update(bot: FarmBot, args: list[str]) -> None:
    run_rpc(
        bot,
        [node("check_updates", package="farmbot_os")],
        "Checking for FarmBot OS updates ...",
        30,
    )
    CONSOLE.print("[green]Update check requested (the bot logs the result).[/green]")


def cmd_reboot(bot: FarmBot, args: list[str]) -> None:
    if Confirm.ask("Reboot FarmBot OS?", default=False):
        try:
            bot.rpc([node("reboot", package="farmbot_os")], timeout=10)
        except FarmBotError:
            pass  # the bot may go offline before it answers
        CONSOLE.print("[yellow]Reboot requested.[/yellow]")


def cmd_shutdown(bot: FarmBot, args: list[str]) -> None:
    if Confirm.ask(
        "Shut FarmBot down? You will need to power-cycle it to turn it on again.",
        default=False,
    ):
        try:
            bot.rpc([node("power_off")], timeout=10)
        except FarmBotError:
            pass
        CONSOLE.print("[yellow]Shutdown requested.[/yellow]")
