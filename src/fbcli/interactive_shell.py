import threading
import time

from prompt_toolkit import HTML, PromptSession
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import FileHistory
from prompt_toolkit.patch_stdout import patch_stdout

from fbcli.cmds.DEFENITIONS import ALIASES, COMMANDS
from fbcli.farmbot import FarmBot
from fbcli.globals import (
    CACHE_INITIALIZED,
    CONSOLE,
    DOTS_STATE,
    HISTORY_FILE,
    LOCK,
    MQTT_CONN,
)
from fbcli.helper.formatter import fmt_position
from fbcli.helper.ping import bot_ping
from fbcli.utils import run_command


def _background_ping_worker(bot):
    global MQTT_CONN
    """Continuously checks bot connectivity in the background without blocking the UI."""
    while True:
        try:
            result = bot_ping(bot)
            with LOCK:
                MQTT_CONN = result is not None
        except Exception:
            with LOCK:
                MQTT_CONN = False
        time.sleep(1.0)


def toolbar_text(bot: FarmBot) -> FormattedText:
    """Status line below the prompt, refreshed twice a second (non-blocking)."""
    global CACHE_INITIALIZED, DOTS_STATE

    # Lazily start the background worker on first render
    if not CACHE_INITIALIZED:
        with LOCK:
            if not CACHE_INITIALIZED:
                CACHE_INITIALIZED = True
                threading.Thread(
                    target=_background_ping_worker, args=(bot,), daemon=True
                ).start()

    interval = 0.5

    with LOCK:
        mqttconn = MQTT_CONN

    if not mqttconn:
        if int(time.time() / (interval / 4)) % 3 == 0:
            match DOTS_STATE:
                case ".":
                    DOTS_STATE = ".."
                case "..":
                    DOTS_STATE = "..."
                case _:
                    DOTS_STATE = "."

        return FormattedText(
            [
                (
                    "fg:ansired bg:white bold",
                    f" OFFLINE / DISCONNECTED | The MQTT Server is not available right now. Please wait{DOTS_STATE} "
                    + " " * 1000,
                )
            ]
        )

    parts = [
        ("", " "),
        ("", fmt_position(bot.position)),
        ("", "   |   "),
    ]

    if bot.info.get("busy"):
        parts.append(("bg:#ff8800 bold", "BUSY"))
    else:
        parts.append(("", "idle"))

    if bot.info.get("locked"):
        parts.append(("", "   |   "))
        if int(time.time() / interval) % 2 == 0:
            parts.append(("fg:ansired bold", " LOCKED (E-STOP) "))
        else:
            parts.append(("", "                 "))

    parts.append(("", " "))
    return FormattedText(parts)


def interactive(bot: FarmBot) -> None:
    words = sorted(set(cmd.name for cmd in COMMANDS) | set(ALIASES) | {"exit", "x", "y", "z"})
    session = PromptSession(
        history=FileHistory(str(HISTORY_FILE)),  # arrow up/down remembers old commands
        completer=WordCompleter(words, ignore_case=True),  # Tab completes command names
        bottom_toolbar=lambda: toolbar_text(bot),
        refresh_interval=0.5,
    )
    while True:
        try:
            # patch_stdout: anything printed by the MQTT thread while we wait for input
            # appears above the prompt instead of inside the input field.
            with patch_stdout(raw=True):
                line = session.prompt(
                    HTML("<ansigreen><b>farmbot</b></ansigreen>&gt; ")
                )
        except EOFError, KeyboardInterrupt:
            CONSOLE.print()
            break
        if not run_command(bot, line):
            break
