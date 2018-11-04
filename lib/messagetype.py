import re

UNKNOWN                   = 0

GOIP_KEEPALIVE            = 1  # req:$count;id:$id;pass:$password;num:$gsm_num;signal:$gsm_signal ;gsm_status:$gsm_status;voip_status:$voip_status;imei:$imei;imsi:$imsi;iccid:$iccid;
SERVER_KEEPALIVE_ACK      = 2  # reg:$count;status:$status;

GOIP_RECEIVE              = 3  # RECEIVE:$recvid;id:$id;password:$password;srcnum:$srcnum;msg:$ msg
SERVER_RECEIVE_ACK        = 4  # RECEIVE $recvid OK
SERVER_RECEIVE_FAILED     = 5  # RECEIVE $recvid ERROR $errmsg

SERVER_SEND_INIT          = 6  # MSG $sendid $length $msg\n
GOIP_SEND_AUTH_REQUEST    = 7  # PASSWORD $sendid\n
GOIP_SEND_FAILED          = 8  # ERROR $sendid $errormsg
SERVER_SEND_AUTH          = 9  # PASSWORD $sendid $password\n
GOIP_AUTH_ACK             = 10  # SEND $sendid\n
GOIP_AUTH_REJECT          = 11 # ERROR $sendid PASSWORD\n
SERVER_DO_SEND            = 12 # SEND $sendid $telid $telnum\n
GOIP_SEND_OK              = 13 # OK $sendid $telid $sms_no\n
GOIP_SEND_WAIT            = 14 # WAIT $sendid $telid\n
GOIP_SEND_FAILED          = 15 # ERROR $sendid $telid errorstatus:$errorid\n
SERVER_SEND_FIN           = 16 # DONE $sendid\n
GOIP_SEND_FIN             = 17 # DONE $sendid\n

GOIP_DELIVERY_REPORT      = 18 # DELIVER:$recvid;id:$id;password:$password;sms_no:$sms_no;state:$deliver_state;num:$send_num
SERVER_DELIVERY_ACK       = 19 # DELIVER $recvid OK\n
SERVER_DELIVERY_FAILED    = 20 # DELIVER $recvid ERROR $errmsg

GOIP_GSM_NUMBER_OK        = 21 # get_gsm_num $sendid $gsmnum
GOIP_GSM_NUMBER_FAILED    = 22 # ERROR $sendid $errmsg

SENDER_GOIP = 1
SENDER_SERVER = 2
SENDER_USER = 3

TYPES = [
    {
        "match": re.compile("^req:(\d+);id:([^;]*);pass:([^;]*);", re.I),
        "type": GOIP_KEEPALIVE,
        "allowed_from": [SENDER_GOIP],
        "ack": False,
        "colonseparated": True,
        "name": "goip_keepalive",
        "password_field": "pass",
        "session_id": "req",
    },
    {
        "match": re.compile("^reg:(\d+);status:([^;]+);", re.I),
        "type": SERVER_KEEPALIVE_ACK,
        "allowed_from": [SENDER_SERVER],
        "ack": True,
        "colonseparated": True,
        "name": "server_keepalive_ack",
        "session_id": "reg",
    },
    {
        "match": re.compile("^RECEIVE:(\d+);id:([^;]+);password:([^;]+);srcnum:([^;]+);", re.I),
        "type": GOIP_RECEIVE,
        "allowed_from": [SENDER_GOIP],
        "ack": False,
        "colonseparated": True,
        "name": "goip_receive",
        "password_field": "password",
        "session_id": "RECEIVE",
        "stopfield": "msg",
    },
    {
        "match": re.compile("^RECEIVE (\d+) OK", re.I),
        "type": SERVER_RECEIVE_ACK,
        "allowed_from": [SENDER_SERVER],
        "ack": True,
        "colonseparated": False,
        "name": "server_receive_ack",
        "session_id": "recvid",
    },
    # SERVER_SEND_INIT          = 5  # MSG $sendid $length $msg\n
    {
        "match": re.compile("^MSG (\d+) (\d+) (.+)", re.I),
        "type": SERVER_SEND_INIT,
        "allowed_from": [SENDER_SERVER, SENDER_USER],
        "ack": False,
        "colonseparated": False,
        "name": "server_send_init",
        "session_id": "sendid",
    },
    # GOIP_SEND_AUTH_REQUEST    = 6  # PASSWORD $sendid\n
    {
        "match": re.compile("^PASSWORD (\d+)", re.I),
        "type": GOIP_SEND_AUTH_REQUEST,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_send_auth_request",
        "session_id": "sendid",
    },
    # GOIP_SEND_FAILED          = 7  # ERROR $sendid $errormsg
    {
        "match": re.compile("^ERROR (\d+) (.+)", re.I),
        "type": GOIP_SEND_FAILED,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_send_failed",
        "session_id": "sendid",
    },
    # SERVER_SEND_AUTH          = 8  # PASSWORD $sendid $password\n
    {
        "match": re.compile("^PASSWORD (\d+)\s+(.+)", re.I),
        "type": SERVER_SEND_AUTH,
        "allowed_from": [SENDER_SERVER, SENDER_USER],
        "ack": False,
        "colonseparated": False,
        "name": "server_send_auth",
        "session_id": "sendid",
    },
    # GOIP_AUTH_ACK             = 9  # SEND $sendid\n
    {
        "match": re.compile("^SEND (\d+)\s*$", re.I),
        "type": GOIP_AUTH_ACK,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_auth_ack",
        "session_id": "sendid",
    },
    # GOIP_AUTH_REJECT          = 10 # ERROR $sendid PASSWORD\n
    {
        "match": re.compile("^ERROR (\d+) PASSWORD", re.I),
        "type": GOIP_AUTH_REJECT,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_auth_reject",
        "session_id": "sendid",
    },
    # SERVER_DO_SEND            = 11 # SEND $sendid $telid $telnum\n
    {
        "match": re.compile("^SEND (\d+) (\d+) (.+)", re.I),
        "type": SERVER_DO_SEND,
        "allowed_from": [SENDER_SERVER, SENDER_USER],
        "ack": False,
        "colonseparated": False,
        "name": "server_do_send",
        "session_id": "sendid",
    },
    # GOIP_SEND_OK              = 12 # OK $sendid $telid $sms_no\n
    {
        "match": re.compile("^OK (\d+) (\d+) (\d+)", re.I),
        "type": GOIP_SEND_OK,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_send_ok",
        "session_id": "sendid",
    },
    # GOIP_SEND_WAIT            = 14 # WAIT $sendid $telid\n
    {
        "match": re.compile("^WAIT (\d+) (\d+)", re.I),
        "type": GOIP_SEND_WAIT,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_send_wait",
        "session_id": "sendid",
    },
    # GOIP_SEND_FAILED          = 13 # ERROR $sendid $telid errorstatus:$errorid\n
    {
        "match": re.compile("^ERROR (\d+) (\d+) errorstatus:(.+)", re.I),
        "type": GOIP_SEND_FAILED,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_send_failed",
        "session_id": "sendid",
    },
    # SERVER_SEND_FIN           = 14 # DONE $sendid\n
    {
        "match": re.compile("^DONE (\d+)", re.I),
        "type": SERVER_SEND_FIN,
        "allowed_from": [SENDER_SERVER, SENDER_USER],
        "ack": False,
        "colonseparated": False,
        "name": "server_send_fin",
        "session_id": "sendid",
    },
    # GOIP_SEND_FIN             = 15 # DONE $sendid\n
    {
        "match": re.compile("^DONE (\d+)", re.I),
        "type": GOIP_SEND_FIN,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_send_fin",
        "session_id": "sendid",
    },
    # GOIP_DELIVERY_REPORT      = 18 # DELIVER:$recvid;id:$id;password:$password;sms_no:$sms_no;state:$deliver_state;num:$send_num
    {
        "match": re.compile("^DELIVER:(\d+);id:(.+);", re.I),
        "type": GOIP_DELIVERY_REPORT,
        "allowed_from": [SENDER_GOIP],
        "ack": False,
        "colonseparated": True,
        "name": "goip_delivery_report",
        "password_field": "password",
        "session_id": "DELIVER",
    },
    # SERVER_DELIVERY_ACK       = 19 # DELIVER $recvid OK\n
    {
        "match": re.compile("^DELIVER (\d+) OK", re.I),
        "type": SERVER_DELIVERY_ACK,
        "allowed_from": [SENDER_SERVER, SENDER_USER],
        "ack": True,
        "colonseparated": False,
        "name": "server_delivery_ack",
        "session_id": "recvid",
    },
    # SERVER_DELIVERY_FAILED    = 20 # DELIVER $recvid ERROR $errmsg
    {
        "match": re.compile("^DELIVER (\d+) ERROR (.+)", re.I),
        "type": SERVER_DELIVERY_FAILED,
        "allowed_from": [SENDER_SERVER, SENDER_USER],
        "ack": True,
        "colonseparated": False,
        "name": "server_delivery_failed",
        "session_id": "recvid",
    },
    # GOIP_GSM_NUMBER_OK    = 21 # DELIVER $recvid ERROR $errmsg
    {
        "match": re.compile("^get_gsm_num (\d+) (.+)", re.I),
        "type": GOIP_GSM_NUMBER_OK,
        "allowed_from": [SENDER_GOIP],
        "ack": True,
        "colonseparated": False,
        "name": "goip_gsm_number_ok",
        "session_id": "sendid",
    },

    {
        "type": UNKNOWN,
        "allowed_from": [SENDER_GOIP, SENDER_SERVER, SENDER_USER],
        "ack": False,
        "colonseparated": False,
        "name": "unknown",
    },
]

def get(tid):
    for x in TYPES:
        if x.get('type') == tid:
            return x

def guess(gmsg):
    for t in TYPES:
        if gmsg.sender in t.get('allowed_from', []):
            if 'match' not in t or t.get('match').match(gmsg.raw):
                return t
    return get(UNKNOWN)
