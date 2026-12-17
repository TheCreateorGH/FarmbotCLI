from rich.markup import escape
from rich.table import Table

from fbcli.cmds.camera import CMDS as CCMDS
from fbcli.cmds.data import CMDS as  DCMDS
from fbcli.cmds.info import CMDS as ICMDS
from fbcli.cmds.movement import CMDS as MCMDS
from fbcli.cmds.pins import CMDS as PCMDS
from fbcli.cmds.places import CMDS as PLCMDS
from fbcli.cmds.script import CMDS as SCMDS
from fbcli.cmds.system import CMDS as SYCMDS

from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, FBCliCommand


def cmd_help(bot: FarmBot, args: list[str]) -> None:
    table = Table(title="Commands", border_style="green")
    table.add_column("Command", style="bold cyan")
    table.add_column("Usage", style="dim")
    table.add_column("Description")
    table.add_column("Needs Connection", style="dim", justify="center")
    last_group = None

    for cmd in sorted(COMMANDS, key=lambda c: c.group + c.name):
        if last_group != cmd.group:
            table.add_section()
            table.add_row(f"[dim]{cmd.group}[/dim]", "", "", "")
            last_group = cmd.group
        table.add_row(cmd.name, cmd.usage, cmd.description, "[green]Yes[/green]" if cmd.needsConnection else "[red]No [/red]")

    table.add_section()
    table.add_row("x|y|z", "x|y|z <distance>", "Shortcut for jog, e.g. 'x 100' or 'z -20'", "[green]Yes[/green]")
    table.add_row("exit", "exit", "Leave the shell", "[red]No [/red]")
    CONSOLE.print(table)


COMMANDS: list = [
    *CCMDS,
    *DCMDS,
    *ICMDS,
    *MCMDS,
    *PCMDS,
    *PLCMDS,
    *SCMDS,
    *SYCMDS,
    FBCliCommand(cmd_help, "help", "help", "Show this help text", group="System", needsConnection=False),
]

ALIASES = {
    "stop": "lock",
    "estop": "lock",
    "where": "pos",
    "seq": "sequences",
    "plant": "points",
    "cls": "clear",
}

