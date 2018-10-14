import logging
import os

LISTEN_IP = str(os.environ.get("GOEEP_LISTEN_IP", "127.0.0.1"))
LISTEN_PORT = int(os.environ.get("GOEEP_LISTEN_PORT", 44444))

WEB_LISTEN_IP = str(os.environ.get("GOEEP_WEB_LISTEN_IP", "127.0.0.1"))
WEB_LISTEN_PORT = int(os.environ.get("GOEEP_WEB_LISTEN_PORT", 44445))

PROXY_IP = str(os.environ.get("GOEEP_PROXY_IP", "127.0.0.1"))
PROXY_PORT = int(os.environ.get("GOEEP_PROXY_PORT", 33333))

AUTHENTICATION = {
    # "module": "lib.auth.allow_all",
    "module": "lib.auth.Htpasswd",
    "htpasswd": os.environ.get("GOEEP_PWFILE", os.path.join(os.path.dirname(__file__), 'pwfile'))
}

LOGS = {
    "format": '%(asctime)-15s Goeep %(name)-25s %(levelname)-8s %(message)s',
    "level": int(os.environ.get("GOEEP_LOG_LEVEL", logging.DEBUG)),
    "components": {
        "passlib": logging.INFO
    },
    "debug_loop": bool(os.environ.get("GOEEP_DEBUG_LOOP", False))
}

MESSAGE_HANDLERS = [
    {
        "module": "lib.handlers.LogMessage",
        "level": logging.INFO
    },
    {
        "module": "lib.handlers.Authenticate",
    }
]

UDP_RECV_BUF_SIZE = int(os.environ.get("GOEEP_UDP_RECV_BUF_SIZE", 65535))
