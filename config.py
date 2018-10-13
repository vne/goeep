import logging
import os

LISTEN_IP = "127.0.0.1"
LISTEN_PORT = 44444

WEB_LISTEN_IP = "127.0.0.1"
WEB_LISTEN_PORT = 44445

PROXY_IP = "127.0.0.1"
PROXY_PORT = 33333

AUTHENTICATION = {
    # "module": "lib.auth.allow_all",
    "module": "lib.auth.Htpasswd",
    "htpasswd": os.path.join(os.path.dirname(__file__), 'pwfile')
}

LOGS = {
    "format": '%(asctime)-15s Goeep %(name)-25s %(levelname)-8s %(message)s',
    "level": logging.DEBUG,
    "components": {
        "passlib": logging.INFO
    }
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

UDP_RECV_BUF_SIZE = 32767
# DOUBLE_CTRL_C_TIMEOUT = 3