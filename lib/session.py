import logging
import random
import json
import time
import copy
import os

import lib.messagetype as msgtype

log = logging.getLogger('cp.session')

DEFAULT_STATE_FILE = 'goeep.sessions'

class Manager(object):
    def __init__(self, cf):
        self.cf = cf
        self.statedir = self.cf.STATE_DIR if hasattr(self.cf, 'STATE_DIR') else self.cf.PROJECT_ROOT
        self.statefile = os.path.join(self.statedir, getattr(self.cf, 'STATE_FILE', DEFAULT_STATE_FILE))
        self.state = self.read_state()
        self.creds = {}
        self.removed = {}

    def exists(self, sid):
        return sid in self.state

    def gen_new_session_id(self):
        sid = None
        while sid is None or self.exists(sid):
            sid = random.randint(9999, 4294967295) # let is be 5 digits at least, and not larger than 2^32-1
        return sid

    def create(self, sid, msg, data=None):
        if isinstance(data, dict):
            ctx = copy.copy(data)
        else:
            ctx = {}
        ctx.update({
            "messages": [ msg.raw ],
            "type": msg.type,
            "sender": msg.sender,
            "device": msg['id'] if 'id' in msg else None,
            "text": msg['msg'] if 'msg' in msg else None,
            "telid": random.randint(10000, 4294967295),
            "create_time": time.time()
        })
        self.state[sid] = ctx
        self.write_state()

    def append(self, sid, msg):
        if sid not in self.state:
            log.error(f"Session {sid} couldn't be found, message should be rejected")
            return False
        self.state[sid]['messages'].append(msg.raw)
        self.write_state()
        return True

    def remove(self, sid):
        if sid not in self.state:
            log.error(f"Session {sid} couldn't be found, message should be rejected")
            return False
        del self.state[sid]
        self.write_state()
        self.removed[sid] = True
        return True

    def get(self, sid, key):
        if sid not in self.state:
            # if sid not in self.removed:
            #     log.error(f"Session {sid} couldn't be found")
            return False
        return self.state[sid].get(key, None)

    def clear_removed(self):
        self.removed = {}

    def read_state(self):
        try:
            state = json.loads(open(self.statefile).read())
            log.log(logging.NOTSET, f"Authentication state read from '{self.statefile}'")
        except FileNotFoundError:
            log.debug(f"File '{self.statefile}' with authentication state doesn't exist")
            state = {}
        except json.decoder.JSONDecodeError as e:
            log.debug(f"Error parsing authentication state file, dropping state: {str(e)}")
            state = {}
        return state

    def write_state(self):
        try:
            with open(self.statefile, 'w') as fh:
                fh.write(json.dumps(self.state, indent=4))
            log.log(logging.NOTSET, f"Authentication state saved to '{self.statefile}'")
        except Exception as e:
            log.error(f"Error saving authentication state to '{self.statefile}': {e}")

    def get_session_id(self, msg):
        sidname = msg.mtype.get('session_id', None)
        if sidname is None and msg.type != msgtype.UNKNOWN:
            raise exc.BadImplementation(f"Message type {msg.type} doesn't have session_id defined")
        if msg.type == msgtype.UNKNOWN:
            return None
        return msg[sidname]

    def update_session(self, sid, data):
        if sid not in self.state:
            log.error(f"Can't find session id in session store")
            return False
        if not isinstance(data, dict):
            log.error(f"Can't update session with non-dict data")
            return False
        self.state[sid].update(data)
        self.write_state()

    def update_credentials(self, msg):
        if msg.type != msgtype.GOIP_KEEPALIVE:
            return
        goipid = msg['id']
        password = msg[msg.mtype.get('password_field', 'pass')]
        log.log(logging.NOTSET, f"updating GoIP credentials for {goipid}")
        self.creds[goipid] = password

    def get_credentials(self, goipid):
        log.debug(f"retrieving GoIP credentials: {goipid}")
        # log.debug(f"credstore: {self.creds!r}")
        return self.creds.get(goipid, None)