"""
Configuration for the App
"""

import threading
from dataclasses import dataclass
from pathlib import Path
import types

from rich.console import Console

DEFAULT_SERVER = "https://my.farm.bot"

# Soft limits in mm. Moves outside of these ask for confirmation first.
# Genesis is roughly 2900 x 1400 x 400 mm - adjust to your real bed size.
LIMITS = {"x": (0.0, 2900.0), "y": (0.0, 1400.0), "z": (-400.0, 0.0)}

DEFAULT_SPEED = 100  # movement speed in percent (1-100)
SAFE_Z = 0.0  # height used when travelling between points
WATER_PIN = 8  # pin of the water valve (same as in the Lua scripts)
RPC_PRIORITY = 600  # priority used by the FarmBot web app for RPCs
MAX_GRID_POINTS = 500  # safety cap for the 'grid' command

# Local files (saved places and command history)
PLACES_FILE = Path.home() / ".farmbot_cli_places.json"
HISTORY_FILE = Path.home() / ".farmbot_cli_history"


MQTT_CONN = True
DOTS_STATE = "."
CACHE_INITIALIZED = False
LOCK = threading.Lock()
MQTTCONNERRDOTS = "."

CONSOLE = Console()


@dataclass
class FBCliCommand:
    func: types.FunctionType
    name: str
    usage: str
    description: str
    group: str
    needsConnection: bool
