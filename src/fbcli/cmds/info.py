import time

from rich.live import Live
from rich.markup import escape
from rich.table import Table

from fbcli.cmds.info_helpers import h_position_panel
from fbcli.errors import FarmBotError
from fbcli.farmbot import FarmBot
from fbcli.globals import CONSOLE, DEFAULT_SPEED, LIMITS, SAFE_Z, FBCliCommand
from fbcli.helper.formatter import fmt_duration, fmt_position, fmt_time
from fbcli.helper.ping import bot_ping


def cmd_status(bot: FarmBot, args: list[str]) -> None:
    info = bot.info
    table = Table(
        title=f"FarmBot {bot.device}", show_header=False, border_style="green"
    )
    table.add_column(style="bold")
    table.add_column()
    table.add_row("Position", fmt_position(bot.position))
    table.add_row("Busy", "[yellow]yes[/yellow]" if info.get("busy") else "no")
    table.add_row("Locked (E-stop)", "[red]YES[/red]" if info.get("locked") else "no")
    table.add_row("Sync status", escape(str(info.get("sync_status", "?"))))
    table.add_row("FarmBot OS", escape(str(info.get("controller_version", "?"))))
    table.add_row("Firmware", escape(str(info.get("firmware_version", "?"))))
    table.add_row("Uptime", fmt_duration(info.get("uptime")))
    table.add_row(
        "CPU / Memory / Disk",
        f"{info.get('cpu_usage', '?')}% / {info.get('memory_usage', '?')} MB / {info.get('disk_usage', '?')}%",
    )
    table.add_row("SoC temperature", f"{info.get('soc_temp', '?')} °C")
    table.add_row("WiFi level", str(info.get("wifi_level", "?")))
    CONSOLE.print(table)


def cmd_connstatus(bot: FarmBot, args: list[str]) -> None:
    """Connectivity overview, replicating the web app's 'Connectivity' panel.

    Mirrors Farmbot-Web-App frontend/devices/connectivity/:
      user api  : this REST call just succeeded
      user mqtt : this CLI's MQTT session state
      bot mqtt  : ping/pong probe on bot/<device>/ping/<ts> -> pong/<ts>
                  (the web app does the same every 2s, 5.5s timeout)
      bot api   : 'last_saw_api' from /api/device, up if < 6 hours ago
      bot fw    : board letter in firmware_version, e.g. "6.6.26.I" -> "I"
    """
    from datetime import datetime, timezone

    from rich.text import Text

    # ---- helpers ----------------------------------------------------------

    def age_seconds(value) -> float | None:
        """Seconds since an API timestamp (epoch number or ISO string)."""
        if value in (None, "", 0):
            return None
        if isinstance(value, (int, float)):
            dt = datetime.fromtimestamp(value, tz=timezone.utc)
        else:
            try:
                dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
            except ValueError:
                return None
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).total_seconds()

    def ago(seconds: float | None) -> str:
        """moment().fromNow() style, as used by the web app."""
        if seconds is None:
            return "No messages seen yet."
        s = max(0.0, seconds)
        if s < 45:
            return "a few seconds ago"
        if s < 90:
            return "a minute ago"
        if s < 2700:
            return f"{s / 60:.0f} minutes ago"
        if s < 5400:
            return "an hour ago"
        if s < 79200:
            return f"{s / 3600:.0f} hours ago"
        if s < 129600:
            return "a day ago"
        if s < 2160000:
            return f"{s / 86400:.0f} days ago"
        return "a month ago"

    # ---- pull the data ------------------------------------------------------

    with CONSOLE.status("[bold green]Probing connections ...[/bold green]"):
        t0 = time.perf_counter()
        device = bot.api_get("device")  # proves computer -> internet
        rest_ms = (time.perf_counter() - t0) * 1000
        user_mqtt = bot._client is not None and bot._client.is_connected()
        age_api = age_seconds(device.get("last_saw_api"))
        fw_version = bot.info.get("firmware_version")
        rtt = bot_ping(bot) if user_mqtt else None  # needs our own broker session

    # ---- statuses: True = up, False = down, None = unknown (like the web app)

    user_api = True  # the REST call just worked
    bot_mqtt = None if not user_mqtt else (rtt is not None)
    bot_api = None if not user_api else (age_api is not None and age_api < 6 * 3600)
    letters = {"R", "F", "G", "H", "I", "J", "K", "L", "E", "D", "C"}  # FIRMWARE_LOOKUP
    if not bot_mqtt or fw_version is None:
        bot_fw = None  # cascades to "Unknown."
    else:
        parts = str(fw_version).split(".")
        bot_fw = len(parts) > 3 and parts[3] in letters

    # key -> (status, last message seen, note)
    conn = {
        "user_api": (user_api, "just now", f"REST {rest_ms:.0f} ms"),
        "user_mqtt": (
            user_mqtt,
            "just now" if user_mqtt else "No recent messages.",
            "MQTT session",
        ),
        "bot_mqtt": (
            bot_mqtt,
            "just now" if bot_mqtt else "No recent messages.",
            f"ping/pong {rtt:.0f} ms" if rtt is not None else "",
        ),
        "bot_api": (
            bot_api,
            ago(age_api),
            f"last_saw_api: {device.get('last_saw_api') or 'null'}",
        ),
        "bot_fw": (
            bot_fw,
            (
                "Unknown."
                if bot_fw is None
                else ("Connected." if bot_fw else "Disconnected.")
            ),
            f"fw {fw_version or '?'}",
        ),
    }
    # Connectivity code like the web app: userAPI=1 userMQTT=2 botMQTT=4 botAPI=8 botFW=16
    code = sum(
        (1 << i)
        for i, k in enumerate(
            ("user_api", "user_mqtt", "bot_mqtt", "bot_api", "bot_fw")
        )
        if conn[k][0] is True
    )

    # ---- ASCII diagram -------------------------------------------------------

    style = {True: "green", False: "red", None: "bright_black"}
    icon = {True: "✔", False: "✘", None: "?"}

    def seg(key: str, char: str) -> tuple[str, str]:
        return (char, style[conn[key][0]])

    diagram = Text.assemble(
        " " * 19 + "This Computer\n",
        " " * 18,
        seg("user_api", "/"),
        " " * 13,
        seg("user_mqtt", "\\"),
        "\n",
        " " * 17,
        seg("user_api", "/"),
        " " * 15,
        seg("user_mqtt", "\\"),
        "\n",
        " " * 12 + "WebApp" + " " * 12 + "MessageBroker\n",
        " " * 17,
        seg("bot_api", "\\"),
        " " * 15,
        seg("bot_mqtt", "/"),
        "\n",
        " " * 18,
        seg("bot_api", "\\"),
        " " * 13,
        seg("bot_mqtt", "/"),
        "\n",
        " " * 22 + "FarmBot\n",
        "\n",
        " " * 6 + "RaspberryPi ",
        seg("bot_fw", "-" * 8),
        " Farmduino",
    )
    CONSOLE.print(diagram, highlight=False)

    # ---- connection list (same row order as the web app) ----------------------

    border = "red" if any(conn[k][0] is False for k in conn) else "green"
    table = Table(title="Connections", border_style=border)
    table.add_column("", justify="center")
    table.add_column("From")
    table.add_column("To")
    table.add_column("Last message seen")
    table.add_column("Note", justify="right")
    for key, src, dst in [
        ("user_api", "This computer", "Internet"),
        ("user_mqtt", "This computer", "Message Broker"),
        ("bot_mqtt", "FarmBot", "Message Broker"),
        ("bot_api", "FarmBot", "Web App"),
        ("bot_fw", "Raspberry Pi", "Farmduino"),
    ]:
        st, last, note = conn[key]
        s = style[st]
        table.add_row(f"[{s}]{icon[st]}[/{s}]", src, dst, last, escape(note))
    CONSOLE.print(table)
    CONSOLE.print(
        f"[dim]Connectivity code: {code}. "
        "Always upgrade FarmBot OS before troubleshooting.[/dim]"
    )


def cmd_pos(bot: FarmBot, args: list[str]) -> None:
    CONSOLE.print(f"Position: [bold]{fmt_position(bot.position)}[/bold]")


def cmd_watch(bot: FarmBot, args: list[str]) -> None:
    with Live(h_position_panel(bot), console=CONSOLE, refresh_per_second=4) as live:
        try:
            while True:
                live.update(h_position_panel(bot))
                time.sleep(0.25)
        except KeyboardInterrupt:
            pass


def cmd_device(bot: FarmBot, args: list[str]) -> None:
    device = bot.api_get("device")
    table = Table(title="Device (web app)", show_header=False, border_style="green")
    table.add_column(style="bold")
    table.add_column()
    for key in (
        "name",
        "timezone",
        "fbos_version",
        "last_saw_api",
        "last_saw_mq",
        "mounted_tool_id",
        "ota_hour",
    ):
        if key in device:
            table.add_row(key, escape(str(device[key])))
    CONSOLE.print(table)


def cmd_limits(bot: FarmBot, args: list[str]) -> None:
    table = Table(title="Soft limits (edit LIMITS in the script)", border_style="green")
    table.add_column("Axis")
    table.add_column("Min", justify="right")
    table.add_column("Max", justify="right")
    for axis, (lo, hi) in LIMITS.items():
        table.add_row(axis.upper(), f"{lo:g}", f"{hi:g}")
    CONSOLE.print(table)
    CONSOLE.print(f"Safe travel Z: {SAFE_Z:g}   Default speed: {DEFAULT_SPEED}%")


def cmd_logs(bot: FarmBot, args: list[str]) -> None:
    usage = "logs on|off|<count>"
    if not args:
        raise FarmBotError(f"Usage: {usage}")
    arg = args[0].lower()
    if arg in ("on", "off"):
        bot.show_logs = arg == "on"
        CONSOLE.print(
            f"Live bot logs are now [bold]{'ON' if bot.show_logs else 'OFF'}[/bold]."
        )
    elif arg.isdigit():
        logs = sorted(
            bot.api_get("logs"), key=lambda l: l.get("created_at") or 0, reverse=True
        )[: int(arg)]
        table = Table(title=f"Last {len(logs)} logs", border_style="green")
        for col in ("Time", "Type", "Message"):
            table.add_column(col)
        for log in reversed(logs):  # oldest first, newest at the bottom
            table.add_row(
                fmt_time(log.get("created_at")),
                escape(str(log.get("type", ""))),
                escape(str(log.get("message", ""))),
            )
        CONSOLE.print(table)
    else:
        raise FarmBotError(f"Usage: {usage}")


def cmd_logsdump(bot: FarmBot, args: list[str]) -> None:
    usage = "logsdump"
    logs = sorted(
        bot.api_get("logs"), key=lambda l: l.get("created_at") or 0, reverse=True
    )
    CONSOLE.print(logs)


def cmd_photos(bot: FarmBot, args: list[str]) -> None:
    count = int(args[0]) if args and args[0].isdigit() else 5
    images = sorted(
        bot.api_get("images"), key=lambda i: i.get("created_at") or "", reverse=True
    )[:count]
    table = Table(title=f"Last {len(images)} photos", border_style="green")
    for col in ("ID", "Taken", "X", "Y", "Z", "URL"):
        table.add_column(
            col, justify="right" if col in ("ID", "X", "Y", "Z") else "left"
        )
    for img in images:
        meta = img.get("meta") or {}
        table.add_row(
            str(img.get("id")),
            fmt_time(img.get("created_at")),
            str(meta.get("x", "?")),
            str(meta.get("y", "?")),
            str(meta.get("z", "?")),
            escape(str(img.get("attachment_url", ""))),
        )
    CONSOLE.print(table)

CMDS = [
    FBCliCommand(
        func=cmd_status,
        name="status",
        usage="status",
        description="Show FarmBot status information",
        group="Info",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_connstatus,
        name="connstatus",
        usage="connstatus",
        description="Show connectivity overview (like the web app)",
        group="Info",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_pos,
        name="pos",
        usage="pos",
        description="Show current position",
        group="Info",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_watch,
        name="watch",
        usage="watch",
        description="Watch position in real time (Ctrl-C to stop)",
        group="Info",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_device,
        name="device",
        usage="device",
        description="Show device info from the web app",
        group="Info",
        needsConnection=True,
    ),
    FBCliCommand(
        func=cmd_limits,
        name="limits",
        usage="limits",
        description="Show soft limits and safe travel Z",
        group="Info",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_logs,
        name="logs",
        usage="logs on|off|<count>",
        description="Show live logs or last <count> logs",
        group="Info",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_logsdump,
        name="logsdump",
        usage="logsdump",
        description="Dump all logs (for debugging)",
        group="Info",
        needsConnection=False,
    ),
    FBCliCommand(
        func=cmd_photos,
        name="photos",
        usage="photos [<count>]",
        description="Show last <count> photos (default 5)",
        group="Info",
        needsConnection=True,
    ),
]