import json
import threading
import time

from fbcli.farmbot import FarmBot


def bot_ping(bot: FarmBot, timeout: float = 5.5) -> float | None:
    """MQTT ping/pong round trip in ms (None = no answer), like the web app."""
    client = bot._client
    if client is None:
        return None
    stamp = int(time.time() * 1000)
    want = f"{bot._topic('pong')}/{stamp}"
    done = threading.Event()

    def on_pong(client, userdata, msg):
        if msg.topic == want:
            done.set()

    filt = f"{bot._topic('pong')}/#"
    client.message_callback_add(filt, on_pong)
    client.subscribe(filt)
    t0 = time.perf_counter()
    client.publish(f"{bot._topic('ping')}/{stamp}", json.dumps(stamp))
    ok = done.wait(timeout)

    try:
        client.message_callback_remove(filt)
        client.unsubscribe(filt)
    except Exception:
        pass
    return (time.perf_counter() - t0) * 1000 if ok else None
