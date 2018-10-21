import logging
import lib.messagetype as msgtype
import os

PROJECT_ROOT = os.path.dirname(__file__)

LISTEN_IP = str(os.environ.get("GOEEP_LISTEN_IP", "127.0.0.1"))
LISTEN_PORT = int(os.environ.get("GOEEP_LISTEN_PORT", 44444))

WEB_LISTEN_IP = str(os.environ.get("GOEEP_WEB_LISTEN_IP", "127.0.0.1"))
WEB_LISTEN_PORT = int(os.environ.get("GOEEP_WEB_LISTEN_PORT", 44445))
WEB_AUTHENTICATION = os.environ.get("GOEEP_WEB_AUTHENTICATION", os.path.join(os.path.dirname(__file__), 'web_pwfile'))
WEB_ALLOWED_ADDRESSES = os.environ.get("GOEEP_WEB_ALLOWED_ADDRESSES", ["127.0.0.1"])

# PROXY_IP = str(os.environ.get("GOEEP_PROXY_IP", "213.219.38.29"))
# PROXY_PORT = int(os.environ.get("GOEEP_PROXY_PORT", 44444))
PROXY_IP = str(os.environ.get("GOEEP_PROXY_IP", "127.0.0.1"))
PROXY_PORT = int(os.environ.get("GOEEP_PROXY_PORT", 33333))
LOCAL_PROXY_ADDR = ('127.0.0.1', 32222)

ALLOW_UNKNOWN_MESSAGES = False
LOG_UNKNOWN_MESSAGES = True

AUTHENTICATION = {
    # "module": "lib.auth.AllowAll",
    "module": "lib.auth.Htpasswd",
    "htpasswd": os.environ.get("GOEEP_PWFILE", os.path.join(os.path.dirname(__file__), 'pwfile'))
}

LOGS = {
    "format": '%(asctime)-15s Goeep %(name)-25s %(levelname)-8s %(message)s',
    "level": int(os.environ.get("GOEEP_LOG_LEVEL", logging.DEBUG)),
    "components": {
        "passlib": logging.INFO,
        "urllib3.connectionpool": logging.INFO,
    },
    "debug_loop": bool(os.environ.get("GOEEP_DEBUG_LOOP", False))
}

MESSAGE_HANDLERS = [
    {
        "module": "lib.handlers.LogMessage",
        "level": logging.NOTSET,
        "match": lambda x: x.type not in [msgtype.GOIP_KEEPALIVE, msgtype.SERVER_KEEPALIVE_ACK],
        "file": os.path.join(os.path.dirname(__file__), 'messages.log'),
    },
    {
        "module": "lib.handlers.Authenticate",
    },
    # {
    #     "module": "lib.handlers.ForwardSMS2HTTP",
    #     "endpoint": "http://localhost:44433/incoming_message?text=%(text)s&sender=%(sender)s&device=%(device)s",
    #     "method": "GET",
    #     "match": lambda x: x.type == msgtype.GOIP_RECEIVE,
    # },
]

STATE_DIR = os.path.join(os.path.dirname(__file__))

UDP_RECV_BUF_SIZE = int(os.environ.get("GOEEP_UDP_RECV_BUF_SIZE", 65535))
