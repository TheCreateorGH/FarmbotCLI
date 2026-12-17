import json

from fbcli.errors import FarmBotError
from fbcli.globals import PLACES_FILE


def load_places() -> dict:
    try:
        return json.loads(PLACES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_places(places: dict) -> None:
    try:
        PLACES_FILE.write_text(json.dumps(places, indent=2), encoding="utf-8")
    except OSError as exc:
        raise FarmBotError(f"Could not write {PLACES_FILE}: {exc}") from exc