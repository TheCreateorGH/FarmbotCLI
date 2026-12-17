import time

from rich.markup import escape
from rich.table import Table

from fbcli.cmds.pins_helpers import h_refresh_and_show, h_switch
from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, WATER_PIN, FBCliCommand
from fbcli.helper.cs_node import node
from fbcli.helper.pins import named_pins, pin_label, read_pin_value, resolve_pin
from fbcli.helper.util import run_rpc


def cmd_pins(bot: FarmBot, args: list[str]) -> None:
    """All pins the bot knows about, with names from peripherals/sensors if available."""
    named = named_pins(bot)
    pins = sorted({int(p) for p in bot.pins} | set(named))
    table = Table(
        title="Pins (values are what the bot last reported)", border_style="green"
    )
    for col in ("Pin", "Name", "Kind", "Mode", "Value"):
        table.add_column(col, justify="right" if col in ("Pin", "Value") else "left")
    for pin in pins:
        state = bot.pins.get(str(pin), {})
        mode = {0: "digital", 1: "analog"}.get(state.get("mode"), "?")
        table.add_row(
            str(pin),
            escape(named.get(pin, {}).get("label", "")),
            named.get(pin, {}).get("kind", ""),
            mode,
            str(state.get("value", "?")),
        )
    CONSOLE.print(table)
    CONSOLE.print(
        "[dim]'?' = not read yet. Use 'peripherals', 'sensors' or 'pin read <n>' to refresh.[/dim]"
    )


def cmd_peripherals(bot: FarmBot, args: list[str]) -> None:
    h_refresh_and_show(bot, "peripherals", "peripherals", analog_aware=False)


def cmd_sensors(bot: FarmBot, args: list[str]) -> None:
    h_refresh_and_show(bot, "sensors", "sensors", analog_aware=True)


def cmd_pin(bot: FarmBot, args: list[str]) -> None:
    usage = (
        "pin write <n|name> <value> [analog] | pin read <n|name> | pin toggle <n|name>"
    )
    if len(args) < 2:
        raise FarmBotError(f"Usage: {usage}")
    action = args[0].lower()
    pin = resolve_pin(bot, args[1])

    if action == "write":
        if len(args) < 3:
            raise FarmBotError(f"Usage: {usage}")
        try:
            value = int(float(args[2]))
        except ValueError:
            raise FarmBotError(f"Value must be a number. Usage: {usage}") from None
        mode = 1 if len(args) > 3 and args[3].lower().startswith("a") else 0
        run_rpc(
            bot,
            [node("write_pin", pin_number=pin, pin_value=value, pin_mode=mode)],
            f"Writing pin {pin} = {value} ...",
            30,
        )
        CONSOLE.print(f"[green]Pin {pin} set to {value}[/green]")
    elif action == "read":
        with CONSOLE.status(f"[bold green]Reading pin {pin} ...[/bold green]"):
            value = read_pin_value(bot, pin)
        CONSOLE.print(
            f"Pin {pin} ({escape(pin_label(bot, pin))}) = [bold]{value if value is not None else '?'}[/bold]"
        )
    elif action == "toggle":
        run_rpc(
            bot, [node("toggle_pin", pin_number=pin)], f"Toggling pin {pin} ...", 30
        )
        CONSOLE.print(f"[green]Pin {pin} toggled[/green]")
    else:
        raise FarmBotError(f"Usage: {usage}")


def cmd_on(bot: FarmBot, args: list[str]) -> None:
    h_switch(bot, args, 1)


def cmd_off(bot: FarmBot, args: list[str]) -> None:
    h_switch(bot, args, 0)


def cmd_toggle(bot: FarmBot, args: list[str]) -> None:
    if not args:
        raise FarmBotError("Usage: toggle <peripheral name | pin>")
    pin = resolve_pin(bot, " ".join(args))
    run_rpc(
        bot,
        [node("toggle_pin", pin_number=pin)],
        f"Toggling {pin_label(bot, pin)} ...",
        30,
    )
    CONSOLE.print(f"[green]{escape(pin_label(bot, pin))} (pin {pin}) toggled[/green]")


def cmd_water(bot: FarmBot, args: list[str]) -> None:
    usage = "water on | water off | water <seconds>"
    if len(args) != 1:
        raise FarmBotError(f"Usage: {usage}")
    what = args[0].lower()

    def valve(state: int) -> None:
        bot.rpc(
            [node("write_pin", pin_number=WATER_PIN, pin_value=state, pin_mode=0)],
            timeout=30,
        )

    if what == "on":
        valve(1)
        CONSOLE.print("[cyan]Water valve ON (remember to switch it off!)[/cyan]")
    elif what == "off":
        valve(0)
        CONSOLE.print("[green]Water valve OFF[/green]")
    else:
        try:
            seconds = float(what)
        except ValueError:
            raise FarmBotError(f"Usage: {usage}") from None
        valve(1)
        try:
            with CONSOLE.status(f"[cyan]Watering for {seconds:g} s ...[/cyan]"):
                time.sleep(seconds)
        finally:
            valve(0)  # always close the valve, even on Ctrl+C
        CONSOLE.print("[green]Watering finished, valve closed.[/green]")

CMDS = [
    FBCliCommand(
        func=cmd_pins,
        name="pins",
        usage="pins",
        description="Show all pins the bot knows about",
        group="Pins",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_peripherals,
        name="peripherals",
        usage="peripherals",
        description="Show all peripherals the bot knows about",
        group="Pins",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_sensors,
        name="sensors",
        usage="sensors",
        description="Show all sensors the bot knows about",
        group="Pins",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_pin,
        name="pin",
        usage="pin write <n|name> <value> [analog] | pin read <n|name> | pin toggle <n|name>",
        description="Read/write/toggle a pin by number or name",
        group="Pins",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_on,
        name="on",
        usage="on <peripheral name | pin>",
        description="Turn a peripheral/pin on",
        group="Pins",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_off,
        name="off",
        usage="off <peripheral name | pin>",
        description="Turn a peripheral/pin off",
        group="Pins",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_toggle,
        name="toggle",
        usage="toggle <peripheral name | pin>",
        description="Toggle a peripheral/pin",
        group="Pins",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_water,
        name="water",
        usage="water on | water off | water <seconds>",
        description="Turn the water valve on/off or for a number of seconds",
        group="Pins",
        needsConnection=True,
    ),
]