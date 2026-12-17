import time

from rich.markup import escape
from rich.table import Table

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE
from fbcli.helper.cs_node import node
from fbcli.helper.pins import pin_label, resolve_pin
from fbcli.helper.util import run_rpc


def h_switch(bot: FarmBot, args: list[str], value: int) -> None:
    """Shared implementation of 'on' and 'off'."""
    if not args:
        raise FarmBotError(f"Usage: {'on' if value else 'off'} <peripheral name | pin>")
    pin = resolve_pin(bot, " ".join(args))
    run_rpc(
        bot,
        [node("write_pin", pin_number=pin, pin_value=value, pin_mode=0)],
        f"Switching {pin_label(bot, pin)} {'on' if value else 'off'} ...",
        30,
    )
    state = "[green]ON[/green]" if value else "off"
    CONSOLE.print(f"{escape(pin_label(bot, pin))} (pin {pin}) is now {state}")


def h_print_pin_table(
    bot: FarmBot, title: str, items: list[dict], analog_aware: bool
) -> None:
    table = Table(title=title, border_style="green")
    for col in ("Pin", "Name", "Mode", "Value"):
        table.add_column(col, justify="right" if col in ("Pin", "Value") else "left")
    for item in sorted(items, key=lambda i: i.get("pin") or 0):
        pin = item.get("pin")
        mode = item.get("mode", 0) if analog_aware else 0
        value = bot.pins.get(str(pin), {}).get("value", "?")
        if not analog_aware and value in (0, 1):  # peripherals are on/off switches
            value = "[green]ON[/green]" if value == 1 else "off"
        table.add_row(
            str(pin),
            escape(str(item.get("label", ""))),
            "analog" if mode == 1 else "digital",
            str(value),
        )
    CONSOLE.print(table)


def h_refresh_and_show(bot: FarmBot, path: str, title: str, analog_aware: bool) -> None:
    """Read every pin of the given resource list, then show a table."""
    try:
        items = [i for i in bot.cached(path) if isinstance(i.get("pin"), int)]
    except FarmBotError as exc:
        raise FarmBotError(f"Could not load {path}: {exc}") from exc
    if not items:
        CONSOLE.print(f"No {path} configured in the web app.")
        return
    with CONSOLE.status(f"[bold green]Reading {len(items)} {path} ...[/bold green]"):
        for item in items:
            try:
                bot.rpc(
                    [
                        node(
                            "read_pin",
                            pin_number=item["pin"],
                            label=str(item.get("label", "cli")),
                            pin_mode=item.get("mode", 0) if analog_aware else 0,
                        )
                    ],
                    timeout=20,
                )
            except FarmBotError as exc:
                CONSOLE.print(
                    f"[yellow]Could not read pin {item['pin']}: {escape(str(exc))}[/yellow]"
                )
        time.sleep(0.5)
    h_print_pin_table(bot, title.capitalize(), items, analog_aware)
