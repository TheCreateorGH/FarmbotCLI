from rich.markup import escape
from rich.table import Table

from fbcli.cmds.camera import cmd_photo
from fbcli.cmds.data import cmd_points, cmd_reload, cmd_run, cmd_sequences, cmd_tools
from fbcli.cmds.info import (
    cmd_connstatus,
    cmd_device,
    cmd_limits,
    cmd_logs,
    cmd_logsdump,
    cmd_photos,
    cmd_pos,
    cmd_status,
    cmd_watch,
)
from fbcli.cmds.movement import (
    cmd_findhome,
    cmd_goto,
    cmd_grid,
    cmd_home,
    cmd_jog,
    cmd_lift,
    cmd_move,
    cmd_rel,
)
from fbcli.cmds.pins import (
    cmd_off,
    cmd_on,
    cmd_peripherals,
    cmd_pin,
    cmd_pins,
    cmd_sensors,
    cmd_toggle,
    cmd_water,
)
from fbcli.cmds.places import cmd_forget, cmd_go, cmd_places, cmd_save
from fbcli.cmds.script import cmd_batch, cmd_clear, cmd_wait
from fbcli.cmds.system import (
    cmd_lock,
    cmd_reboot,
    cmd_shutdown,
    cmd_sync,
    cmd_unlock,
    cmd_update,
)
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE


def cmd_help(bot: FarmBot, args: list[str]) -> None:
    table = Table(title="Commands", border_style="green")
    table.add_column("Command", style="bold cyan")
    table.add_column("Description")
    last_group = None
    for name, (_, usage, description, group) in COMMANDS.items():
        if group != last_group and last_group is not None:
            table.add_section()  # visual gap between command groups
        last_group = group
        table.add_row(escape(f"{name} {usage}".strip()), escape(description))
    table.add_section()
    table.add_row("x|y|z <distance>", "Shortcut for jog, e.g. 'x 100' or 'z -20'")
    table.add_row("exit", "Leave the shell")
    CONSOLE.print(table)


COMMANDS: dict = {
    # --- Info
    "status": (
        cmd_status,
        "",
        "Device status (position, busy, versions, resources)",
        "info",
    ),
    "connstatus": (
        cmd_connstatus,
        "",
        "Connection Status to the various Endpoints",
        "info",
    ),
    "pos": (cmd_pos, "", "Print the current position once", "info"),
    "watch": (cmd_watch, "", "Live position display", "info"),
    "device": (cmd_device, "", "Device info from the web app", "info"),
    "limits": (cmd_limits, "", "Show configured soft limits", "info"),
    "logs": (
        cmd_logs,
        "on|off|<count>",
        "Live logs on/off, or show the last <count> logs",
        "info",
    ),
    "logsdump": (cmd_logsdump, "", "Dumps every exsisting Log", "info"),
    "photos": (
        cmd_photos,
        "[count]",
        "List the latest photos with position and URL",
        "info",
    ),
    # --- Movement
    "move": (cmd_move, "<x> <y> <z> [speed%]", "Move to absolute coordinates", "move"),
    "rel": (
        cmd_rel,
        "<dx> <dy> <dz> [speed%]",
        "Move relative to current position",
        "move",
    ),
    "jog": (cmd_jog, "<x|y|z> <dist> [speed%]", "Move a single axis relative", "move"),
    "lift": (cmd_lift, "", "Raise Z to the safe travel height", "move"),
    "home": (cmd_home, "[x|y|z|all]", "Go to home (0) position", "move"),
    "findhome": (
        cmd_findhome,
        "[x|y|z|all]",
        "Find home using endstops/encoders",
        "move",
    ),
    "goto": (cmd_goto, "<point id>", "Safe travel to a saved point/plant", "move"),
    "grid": (
        cmd_grid,
        "<x0> <y0> <x1> <y1> <step> [z] [photo]",
        "Visit a grid in snake order, optionally photo each",
        "move",
    ),
    # --- Places
    "save": (cmd_save, "<name>", "Save the current position locally", "places"),
    "go": (cmd_go, "<name> [direct]", "Safe travel to a saved place", "places"),
    "places": (cmd_places, "", "List saved places", "places"),
    "forget": (cmd_forget, "<name>", "Delete a saved place", "places"),
    # --- Camera
    "photo": (cmd_photo, "", "Take a photo with the camera", "camera"),
    # --- Pins & peripherals
    "pins": (cmd_pins, "", "List all known pins with names and last values", "pins"),
    "peripherals": (
        cmd_peripherals,
        "",
        "Read and list all peripherals (lights, vacuum, ...)",
        "pins",
    ),
    "sensors": (cmd_sensors, "", "Read and list all sensors", "pins"),
    "on": (cmd_on, "<name|pin>", "Switch a peripheral/pin on", "pins"),
    "off": (cmd_off, "<name|pin>", "Switch a peripheral/pin off", "pins"),
    "toggle": (cmd_toggle, "<name|pin>", "Toggle a peripheral/pin", "pins"),
    "pin": (
        cmd_pin,
        "write|read|toggle <n|name> [value]",
        "Low level pin control",
        "pins",
    ),
    "water": (
        cmd_water,
        "on|off|<seconds>",
        f"Water valve on set pin in config",
        "pins",
    ),
    # --- Sequences & data
    "sequences": (cmd_sequences, "", "List sequences", "data"),
    "run": (cmd_run, '<id|"name">', "Execute a sequence", "data"),
    "points": (
        cmd_points,
        "[all|plants|points|slots]",
        "List points from the web app",
        "data",
    ),
    "tools": (cmd_tools, "", "List tools", "data"),
    "reload": (cmd_reload, "", "Forget cached peripherals/sensors", "data"),
    # --- Safety & system
    "lock": (cmd_lock, "", "EMERGENCY STOP", "system"),
    "unlock": (cmd_unlock, "", "Release emergency stop", "system"),
    "sync": (cmd_sync, "", "Sync bot with the web app", "system"),
    "update": (cmd_update, "", "Check for a FarmBot OS update", "system"),
    "reboot": (cmd_reboot, "", "Reboot FarmBot OS", "system"),
    "shutdown": (cmd_shutdown, "", "Power off FarmBot OS", "system"),
    # --- Scripting
    "wait": (cmd_wait, "<seconds>", "Pause (useful in batch files)", "script"),
    "batch": (cmd_batch, "<file>", "Run commands from a text file", "script"),
    "clear": (cmd_clear, "", "Clear the screen (alias: cls)", "script"),
    "help": (cmd_help, "", "Show this help", "script"),
}

ALIASES = {
    "stop": "lock",
    "estop": "lock",
    "where": "pos",
    "seq": "sequences",
    "plant": "points",
    "cls": "clear",
}
