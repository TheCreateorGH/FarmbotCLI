import time

from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.helper.cs_node import node


def named_pins(bot: FarmBot) -> dict[int, dict]:
    """Map pin number -> {"label", "kind", "mode"} from peripherals and sensors."""
    out: dict[int, dict] = {}
    try:
        for p in bot.cached("peripherals"):
            if isinstance(p.get("pin"), int):
                out[p["pin"]] = {
                    "label": p.get("label", ""),
                    "kind": "peripheral",
                    "mode": 0,
                }
        for s in bot.cached("sensors"):
            if isinstance(s.get("pin"), int):
                out[s["pin"]] = {
                    "label": s.get("label", ""),
                    "kind": "sensor",
                    "mode": s.get("mode", 0),
                }
    except FarmBotError:
        pass  # names are a convenience only - raw pin numbers still work
    return out


def resolve_pin(bot: FarmBot, token: str) -> int:
    """Accept a pin number or a (partial) peripheral/sensor name."""
    if token.isdigit():
        return int(token)
    query = token.lower()
    named = named_pins(bot)
    exact = [pin for pin, i in named.items() if i["label"].lower() == query]
    partial = [pin for pin, i in named.items() if query in i["label"].lower()]
    hits = exact or partial
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise FarmBotError(
            f"No pin, peripheral or sensor called '{token}'. Try 'pins'."
        )
    raise FarmBotError(
        "Ambiguous name, matches: " + ", ".join(named[h]["label"] for h in hits)
    )


def read_pin_value(bot: FarmBot, pin: int, mode: int = 0):
    """Ask the bot to read a pin, then fetch the value from the state tree."""
    bot.rpc([node("read_pin", pin_number=pin, label="cli", pin_mode=mode)], timeout=20)
    time.sleep(0.4)  # let the updated status message arrive
    return bot.pins.get(str(pin), {}).get("value")


def pin_label(bot: FarmBot, pin: int) -> str:
    return named_pins(bot).get(pin, {}).get("label") or f"pin {pin}"
