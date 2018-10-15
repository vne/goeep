import logging
import lib.action as action
import lib.messagetype as msgtype
import lib.handlerbase as handlerbase
import lib.exceptions as exc
import time
import json
import os

log = logging.getLogger('goeep.h.authenticate')

DEFAULT_LEVEL = logging.DEBUG
DEFAULT_STATE_FILE = 'goeep.sessions'

UNKNOWN                   = 0

GOIP_KEEPALIVE            = 1
SERVER_KEEPALIVE_ACK      = 2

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
GOIP_SEND_FAILED          = 14 # ERROR $sendid $telid errorstatus:$errorid\n
SERVER_SEND_FIN           = 15 # DONE $sendid\n
GOIP_SEND_FIN             = 16 # DONE $sendid\n

class Authenticate(handlerbase.AbstractHandler):
    def handle(self, msg, hcf=None):
        level = hcf.get('level', DEFAULT_LEVEL) if hcf is not None else DEFAULT_LEVEL

        if msg.sender is not None:
            if 'allowed_from' not in msg.mtype:
                raise exc.BadImplementation(f"{msg.msgid}: Message type {msg.type} doesn't have 'allowed_from' defined")
            allowed_from = msg.mtype.get('allowed_from')
            if msg.sender not in allowed_from:
                log.warning(f"{msg.msgid}: discarding message because it it's sender isn't allowed to send messages of type {msg.mtype.get('name', 'undefined')}")
                return (action.DISCARD, None)

        statedir = msg.cf.STATE_DIR if hasattr(msg.cf, 'STATE_DIR') else msg.cf.PROJECT_ROOT
        statefile = os.path.join(statedir, getattr(msg.cf, 'STATE_FILE', DEFAULT_STATE_FILE))
        state = self.read_state(statefile)

        # these types of messages should provide password to authenticate themselves
        should_authenticate = msg.type in [
            msgtype.UNKNOWN,
            msgtype.GOIP_KEEPALIVE,
            msgtype.GOIP_RECEIVE,
            msgtype.GOIP_DELIVERY_REPORT,
        ]

        # these types of messages create new message session
        create_new_session = msg.type in [
            msgtype.GOIP_KEEPALIVE,
            msgtype.GOIP_RECEIVE,
            msgtype.SERVER_SEND_INIT,
            msgtype.GOIP_DELIVERY_REPORT,
        ]

        remove_session = msg.type in [
            msgtype.SERVER_KEEPALIVE_ACK,
            msgtype.GOIP_SEND_FIN,
            msgtype.SERVER_RECEIVE_ACK,
            msgtype.SERVER_RECEIVE_FAILED,
            msgtype.SERVER_DELIVERY_ACK,
            msgtype.SERVER_DELIVERY_FAILED,
        ]

        sid = self.get_session_id(msg)
        if create_new_session:
            if sid is None:
                log.warning(f"{msg.msgid}: message doesn't define a session id (probably, it was sent from the wrong side), giving up")
                return (action.DISCARD, None)
            else:
                state[sid] = { "messages": [ msg.raw ], "create_time": time.time() }
                self.write_state(statefile, state)
                log.debug(f"{msg.msgid}: new session {sid} was created")

        if should_authenticate:
            user = msg.authenticate()
            if user is None:
                return (action.DISCARD, None)
            msg.set_auth_user(user)
            return (action.FORWARD, None)
        else:
            # messages that do not require authentication should belong to an existing session
            if sid not in state:
                log.warning(f"{msg.msgid}: message was not authenticated because it doesn't belong to any session")
                return (action.DISCARD, None)
            if not create_new_session:
                log.debug(f"{msg.msgid}: message was authenticated because it belongs to the session {sid}")
            state[sid]['messages'].append(msg.raw)
            self.write_state(statefile, state)

            if remove_session and sid in state:
                del state[sid]
                self.write_state(statefile, state)
                log.debug(f"{msg.msgid}: session {sid} was closed and removed")

            return (action.FORWARD, None)

    def get_session_id(self, msg):
        sidname = msg.mtype.get('session_id', None)
        if sidname is None and msg.type != msgtype.UNKNOWN:
            raise exc.BadImplementation(f"Message type {msg.type} doesn't have session_id defined")
        if msg.type == msgtype.UNKNOWN:
            return None
        return msg[sidname]

    def read_state(self, fpath):
        try:
            state = json.loads(open(fpath).read())
            log.log(logging.NOTSET, f"Authentication state read from '{fpath}'")
        except FileNotFoundError:
            log.debug(f"File '{fpath}' with authentication state doesn't exist")
            state = {}
        except json.decoder.JSONDecodeError as e:
            log.debug(f"Error parsing authentication state file, dropping state: {str(e)}")
            state = {}
        return state

    def write_state(self, fpath, state):
        try:
            with open(fpath, 'w') as fh:
                fh.write(json.dumps(state, indent=4))
            log.log(logging.NOTSET, f"Authentication state saved to '{fpath}'")
        except Exception as e:
            log.error(f"Error saving authentication state to '{fpath}': {e}")
