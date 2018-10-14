import re

UNKNOWN = 0
GOIP_KEEPALIVE = 1
SERVER_KEEPALIVE_ACK = 2
GOIP_RECEIVE = 3
SERVER_RECEIVE_ACK = 4

TYPES = [
    {
        "match": re.compile("^req:(\d+);id:([^;]*);pass:([^;]*);", re.I),
        "type": GOIP_KEEPALIVE,
        "ack": False,
        "colonseparated": True,
        "name": "goip_keepalive",
        "password_field": "pass",
    },
    {
        "match": re.compile("^reg:(\d+);status:([^;]+);", re.I),
        "type": SERVER_KEEPALIVE_ACK,
        "ack": True,
        "colonseparated": True,
        "name": "server_keepalive_ack"
    },
    {
        "match": re.compile("^RECEIVE:(\d+);id:([^;]+);password:([^;]+);srcnum:([^;]+);", re.I),
        "type": GOIP_RECEIVE,
        "ack": False,
        "colonseparated": True,
        "name": "goip_receive",
        "password_field": "password",
    },
    {
        "match": re.compile("^RECEIVE (\d+) OK", re.I),
        "type": SERVER_RECEIVE_ACK,
        "ack": True,
        "colonseparated": False,
        "name": "server_receive_ack"
    },
    {
        "type": UNKNOWN,
        "ack": False,
        "colonseparated": False,
        "name": "unknown"
    },

]

def guess(raw):
    for t in TYPES:
        if 'match' not in t or t.get('match').match(raw):
            return t
    return dict()
