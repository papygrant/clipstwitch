"""Entry point of the installed application: starts the server and opens the interface.

    python -m clipstwitch          (or ClipsTwitch.exe once packaged)

Closing the console window stops the application.
"""

import logging
import socket
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from .main import create_app

HOST = "127.0.0.1"
PREFERRED_PORT = 8765
STARTUP_TIMEOUT_SECONDS = 60

logger = logging.getLogger(__name__)


def main() -> None:
    url = f"http://{HOST}:{PREFERRED_PORT}"
    if _is_clipstwitch_running(url):
        print("ClipsTwitch est déjà lancé : ouverture dans le navigateur.")
        webbrowser.open(url)
        return

    port = PREFERRED_PORT if _is_port_free(PREFERRED_PORT) else _any_free_port()
    url = f"http://{HOST}:{port}"
    _print_banner(url)
    threading.Thread(target=_open_browser_when_ready, args=(url,), daemon=True).start()
    uvicorn.run(create_app(), host=HOST, port=port, log_level="warning")


def _print_banner(url: str) -> None:
    print("=" * 60)
    print("  ClipsTwitch est lancé.")
    print(f"  Interface : {url}")
    print("  Ferme cette fenêtre pour quitter l'application.")
    print("=" * 60)


def _open_browser_when_ready(url: str) -> None:
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if _is_clipstwitch_running(url):
            webbrowser.open(url)
            return
        time.sleep(0.3)
    logger.error("Le serveur n'a pas démarré à temps : ouvre %s à la main.", url)


def _is_clipstwitch_running(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/layouts", timeout=1) as response:
            return response.status == 200
    except OSError:
        return False


def _is_port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        return probe.connect_ex((HOST, port)) != 0


def _any_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((HOST, 0))
        return probe.getsockname()[1]


if __name__ == "__main__":
    main()
