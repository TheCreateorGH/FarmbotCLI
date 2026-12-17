"""
FarmBot connection (REST for data, MQTT for commands and live state)
"""

import json
import os
import threading
import time
import uuid
from typing import Literal
from urllib.parse import unquote, urlparse

import paho.mqtt.client as mqtt
import requests
from rich.markup import escape

from fbcli.errors import FarmBotError
from fbcli.globals import CONSOLE, RPC_PRIORITY


class FarmBot:
    def __init__(self, server: str) -> None:
        self.server = server.rstrip("/")
        self.token: str | None = None  # encoded JWT
        self.device: str | None = None  # e.g. "device_1234"
        self.mqtt_host: str | None = None
        self.mqtt_ws: str | None = None  # wss://host:443/ws/mqtt
        self.state: dict = {}  # last full status message
        self.show_logs = True  # print device logs as they arrive
        self.cache: dict[str, list] = {}  # REST lists that rarely change

        self._client: mqtt.Client | None = None
        self._connected = threading.Event()
        self._connect_error: str | None = None
        self._waiters: dict[str, dict] = {}  # rpc label -> {"event", "result"}

    # ---- REST -------------------------------------------------------------

    def login(self, email: str, password: str) -> None:
        """Request an API token; it also contains the MQTT broker and device id."""
        try:
            r = requests.post(
                f"{self.server}/api/tokens",
                json={"user": {"email": email, "password": password}},
                timeout=20,
            )
        except requests.RequestException as exc:
            raise FarmBotError(f"Could not reach {self.server}: {exc}") from exc
        if r.status_code != 200:
            raise FarmBotError(f"Login failed (HTTP {r.status_code}): {r.text[:200]}")
        token = r.json()["token"]
        self.token = token["encoded"]
        self.device = token["unencoded"]["bot"]
        self.mqtt_host = token["unencoded"]["mqtt"]
        self.mqtt_ws = token["unencoded"].get("mqtt_ws")

    def api_get(self, path: str):
        """GET a REST resource, e.g. api_get('sequences')."""
        try:
            r = requests.get(
                f"{self.server}/api/{path}",
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=20,
            )
        except requests.RequestException as exc:
            raise FarmBotError(f"REST request failed: {exc}") from exc
        if r.status_code != 200:
            raise FarmBotError(f"GET /api/{path} failed (HTTP {r.status_code})")
        return r.json()

    def cached(self, path: str) -> list:
        """Like api_get, but remembers the result (use 'reload' to refresh)."""
        if path not in self.cache:
            self.cache[path] = self.api_get(path)
        return self.cache[path]

    # ---- MQTT -------------------------------------------------------------

    def connect(self) -> None:
        """Try MQTT over TCP (8883) first, then WebSockets over 443 (proxy/firewall friendly)."""
        attempts: list[
            tuple[Literal["tcp", "websockets", "unix"], str | None, int, str | None]
        ] = [("tcp", self.mqtt_host, 8883, None)]
        if self.mqtt_ws:
            url = urlparse(self.mqtt_ws)
            attempts.append(
                ("websockets", url.hostname, url.port or 443, url.path or "/ws/mqtt")
            )

        proxy = (
            os.environ.get("FARMBOT_PROXY")
            or os.environ.get("HTTPS_PROXY")
            or os.environ.get("https_proxy")
            or os.environ.get("ALL_PROXY")
        )
        if proxy and "://" not in proxy:
            proxy = "http://" + proxy
        errors: list[str] = []

        for transport, host, port, path in attempts:
            label = f"{transport}://{host}:{port}" + (" via proxy" if proxy else "")
            client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION2,  # pyright: ignore[reportPrivateImportUsage]
                client_id=f"farmbot_cli_{uuid.uuid4().hex[:8]}",
                transport=transport,
            )
            client.username_pw_set(self.device, self.token)
            client.tls_set()
            # if path is None:
            #     raise ValueError("'path' is set to None, which should not be!")
            if transport == "websockets":
                client.ws_set_options(path=path)  # type: ignore
            if proxy:
                import socks  # provided by the "pysocks" package

                p = urlparse(proxy)
                kind = socks.SOCKS5 if p.scheme.startswith("socks5") else socks.HTTP
                client.proxy_set(
                    proxy_type=kind,
                    proxy_addr=p.hostname,
                    proxy_port=p.port or (1080 if kind == socks.SOCKS5 else 8080),
                    proxy_username=unquote(p.username) if p.username else None,
                    proxy_password=unquote(p.password) if p.password else None,
                )
            client.on_connect = self._on_connect
            client.on_message = self._on_message

            self._connected.clear()
            self._connect_error = None

            if host is None:
                raise ValueError("'host' is set to None, which should not be!")

            try:
                client.connect(host, port, keepalive=30)
            except Exception as exc:  # OSError, socks errors, ...
                errors.append(f"{label} -> {exc}")
                continue

            client.loop_start()
            if not self._connected.wait(15):
                client.loop_stop()
                errors.append(f"{label} -> timed out")
                continue
            if self._connect_error:  # broker answered but refused us (auth etc.)
                client.loop_stop()
                raise FarmBotError(self._connect_error)

            self._client = client
            CONSOLE.print(f"[dim]MQTT connected via {escape(label)}[/dim]")
            break
        else:
            raise FarmBotError("MQTT connection failed:\n  " + "\n  ".join(errors))

        # The status topic is retained, so the state arrives almost instantly.
        deadline = time.time() + 5
        while not self.state and time.time() < deadline:
            time.sleep(0.1)

    def disconnect(self) -> None:
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()

    def _topic(self, name: str) -> str:
        return f"bot/{self.device}/{name}"

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            self._connect_error = f"MQTT refused the connection: {reason_code}"
            self._connected.set()
            return
        for name in ("from_device", "status", "logs"):
            client.subscribe(self._topic(name))
        self._connected.set()

    def _on_message(self, client, userdata, msg):
        """Runs in the MQTT thread - keep it fast and never block here."""
        try:
            data = json.loads(msg.payload)
        except ValueError, TypeError:
            return
        channel = msg.topic.rsplit("/", 1)[-1]

        if channel == "status":
            self.state = data
        elif channel == "logs":
            kind = data.get("type", "info")
            if self.show_logs and kind != "debug":
                style = {"error": "red", "warn": "yellow", "success": "green"}.get(
                    kind, "cyan"
                )
                text = escape(str(data.get("message", "")))
                # console.print always ends with a newline. While the prompt is
                # active, patch_stdout puts this line above the input field.
                CONSOLE.print(
                    f"[dim]bot ->[/dim] [{style}]{text}[/{style}]", highlight=False
                )
        elif channel == "from_device":
            if data.get("kind") in ("rpc_ok", "rpc_error"):
                label = data.get("args", {}).get("label")
                waiter = self._waiters.get(label)
                if waiter:
                    waiter["result"] = data
                    waiter["event"].set()

    # ---- RPC --------------------------------------------------------------

    def rpc(self, body: list[dict], timeout: float = 180.0) -> dict:
        """Send an rpc_request and block until rpc_ok / rpc_error arrives."""
        label = str(uuid.uuid4())
        waiter = {"event": threading.Event(), "result": None}
        self._waiters[label] = waiter
        payload = {
            "kind": "rpc_request",
            "args": {"label": label, "priority": RPC_PRIORITY},
            "body": body,
        }

        if self._client is None:
            raise FarmBotError(
                "Somehow '_client' does not have a value, which should not be"
            )

        self._client.publish(self._topic("from_clients"), json.dumps(payload))

        try:
            if not waiter["event"].wait(  # pyright: ignore[reportOptionalMemberAccess]
                timeout
            ):
                raise FarmBotError("Timed out waiting for the bot to answer.")
        finally:
            self._waiters.pop(label, None)

        result = waiter["result"]

        if result is None:
            return {}

        # This is just for the Language Server, so it does not complain, result can never be an Event
        if isinstance(result, threading.Event):
            return {}

        if result["kind"] == "rpc_error":
            details = result.get("body") or [{}]
            message = details[0].get("args", {}).get("message", "unknown error")
            raise FarmBotError(f"Bot reported an error: {message}")
        return result

    # ---- State helpers ----------------------------------------------------

    @property
    def position(self) -> dict:
        return self.state.get("location_data", {}).get("position", {})

    @property
    def info(self) -> dict:
        return self.state.get("informational_settings", {})

    @property
    def pins(self) -> dict:
        return self.state.get("pins", {})
