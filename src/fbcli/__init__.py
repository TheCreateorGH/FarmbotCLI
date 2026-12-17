"""
Main Entry File of FBCli
"""

import os
import shlex
import sys
from getpass import getpass

from dotenv import load_dotenv
from rich.markup import escape
from rich.panel import Panel
from rich.text import Text
from rich.style import Style

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, DEFAULT_SERVER
from fbcli.helper.formatter import fmt_position
from fbcli.interactive_shell import interactive
from fbcli.utils import run_command

load_dotenv()


def main() -> int:
    server = os.environ.get("FARMBOT_SERVER", DEFAULT_SERVER)
    email = os.environ.get("FARMBOT_EMAIL") or CONSOLE.input("FarmBot e-mail: ").strip()
    password = os.environ.get("FARMBOT_PASSWORD") or getpass("FarmBot password: ")

    bot = FarmBot(server)
    try:
        with CONSOLE.status("[bold green]Logging in and connecting ...[/bold green]"):
            bot.login(email, password)
            bot.connect()
    except FarmBotError as exc:
        CONSOLE.print(f"[red]{escape(str(exc))}[/red]")
        return 1

    CONSOLE.print(
        Panel.fit(
            f"Connected to [bold]{escape(str(bot.device))}[/bold]\n"
            f"Position: {fmt_position(bot.position)}\nType [bold]help[/bold] for commands, Tab completes.",
            title="FarmBot CLI",
            border_style="green",
        )
    )
        # recommended screen size 40 height 194 witdh
    if os.get_terminal_size().columns < 194 or os.get_terminal_size().lines < 40:
            yellow_blink = Style(color="yellow", blink=True, bold=False)
            yellow_bold = Style(color="yellow", blink=False, bold=True)
            normal = Style(color="white", blink=False, bold=False)
            CONSOLE.print("\n")
            CONSOLE.print(
                Panel.fit(
                    Text(" ▲ ", style=yellow_blink) + Text("Warning", style=yellow_bold) + Text(" ▲\n\n", style=yellow_blink) +
                    Text("Your terminal window is smaller than the recommended size of 194x40.\n", style=normal) +
                    Text("Some tables may not display correctly. Please resize your terminal window.", style=normal),
                    title="Terminal Size Warning",
                    border_style="yellow",
                )
            )

    try:
        if len(sys.argv) > 1:
            # One-shot mode: farmbot_cli.py move 100 200 0
            run_command(bot, shlex.join(sys.argv[1:]))
        else:
            interactive(bot)
    finally:
        bot.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
