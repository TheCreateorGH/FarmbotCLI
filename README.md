# FarmBot Control

This repository contains the original terminal client (`main.py`) and a local
web dashboard with the same FarmBot REST/MQTT connection layer.

## Web dashboard

Start the browser dashboard from the repository root:

```bash
uv run python webapp.py
```

Then open <http://127.0.0.1:8765>. The dashboard keeps FarmBot credentials and
the MQTT token on the local Python process; the browser only receives current
device state and action results. Configure `FARMBOT_WEB_HOST` and
`FARMBOT_WEB_PORT` to change the bind address and port.

The interface includes live position and system status, safe movement,
homing, photos, watering, pin controls, sync, sequence/data views, activity
logs, emergency stop, unlock, reboot, and shutdown. It follows the same
configured limits and FarmBot API/MQTT protocol as the terminal client.

The packaged convenience command is also available in the development
environment:

```bash
uv run fbweb
```