import asyncio
import logging
import datetime
import importlib
import random
import hashlib
import time
import re

import lib.action as action
import lib.session as session
import lib.messagetype as msgtype
import lib.exceptions as exc

log = logging.getLogger('goeep.udp')

def _load_module(spec):
    chunks = spec.split('.')
    curchunks = []
    prevpath = None
    prevmod = None
    while len(chunks):
        head, chunks = chunks[0], chunks[1:]
        curchunks.append(head)
        modpath = '.'.join(curchunks)
        try:
            mod = importlib.import_module(modpath)
            prevpath = modpath
            prevmod = mod
        except (ImportError, ModuleNotFoundError) as e:
            if len(chunks) == 0:
                if hasattr(prevmod, head):
                    return getattr(prevmod, head)
                else:
                    raise exc.BadImplementation("Couldn't find '%s' in module '%s'" % (head, prevpath))
            else:
                raise exc.BadImplementation("Couldn't load module at '%s'" % spec)
    raise exc.BadImplementation("Couldn't load module at '%s': nothing more to load" % spec)

class GoeepMessage(object):
    def __init__(self, goipproto, from_addr, raw):
        self.timestamp = datetime.datetime.now()
        self.goip = goipproto
        self.sessionmgr = self.goip.sessionmgr
        self.cf = self.goip.cf
        self.from_addr = from_addr
        self.raw = raw.strip()
        self.auth_user = None
        self.from_server = None
        self.mtype = dict()
        self.type = msgtype.UNKNOWN
        self.sender = None
        # self._parse()

    def _new_server_send_init(sessmgr, *args, **kwargs):
        if 'text' not in kwargs:
            raise exc.BadImplementation("new_server_send_init: can't create a new message without text")
        sendid = sessmgr.gen_new_session_id()
        text = kwargs.get('text', None)
        return (sendid, f"MSG {sendid} {len(text)} {text}\n")
    def _new_server_send_auth(sessmgr, *args, **kwargs):
        sendid = kwargs.get('sendid')
        password = kwargs.get('password')
        return (sendid, f"PASSWORD {sendid} {password}\n")
    def _new_server_do_send(sessmgr, *args, **kwargs):
        sendid = kwargs.get('sendid')
        # sid = kwargs.get('sid')
        telid = sessmgr.get(sendid, 'telid')
        dest = sessmgr.get(sendid, 'dest')
        if dest and len(dest):
            telnum, dest = dest[0], dest[1:]
            sessmgr.update_session(sendid, { "dest": dest })
            return (sendid, f"SEND {sendid} {telid} {telnum}\n")
        else:
            return (sendid, None)
    def _new_server_send_fin(sessmgr, *args, **kwargs):
        sendid = kwargs.get('sendid')
        return (sendid, f"DONE {sendid}")
    @classmethod
    def new(cls, sessmgr, mtype, *args, **kwargs):
        handler = {
            msgtype.SERVER_SEND_INIT: cls._new_server_send_init,
            msgtype.SERVER_SEND_AUTH: cls._new_server_send_auth,
            msgtype.SERVER_DO_SEND: cls._new_server_do_send,
            msgtype.SERVER_SEND_FIN: cls._new_server_send_fin,
        }.get(mtype, None)
        if handler is None:
            raise exc.BadImplementation(f"Can't create new message of type {mtype}")
        return handler(sessmgr, *args, **kwargs)

    def parse(self):
        self.msgdict = {}
        self.mtype = msgtype.guess(self)
        # print(self.mtype)
        self.type = self.mtype.get('type', msgtype.UNKNOWN)

        hashin = (str(time.time()) + str(self.raw)).encode('utf-8')
        self.msgid = hashlib.sha1(hashin).hexdigest()[-8:]

        if self.mtype.get('colonseparated', True):
            self._parse_colon_separated_message()
        elif self.type == msgtype.SERVER_RECEIVE_ACK:
            self._parse_server_receive_ack()
        elif self.type == msgtype.SERVER_SEND_INIT:
            self._parse_server_send_init()
        elif self.type == msgtype.GOIP_SEND_AUTH_REQUEST:
            self._parse_goip_send_auth_request()
        elif self.type == msgtype.GOIP_SEND_FAILED:
            self._parse_goip_send_failed()
        elif self.type == msgtype.SERVER_SEND_AUTH:
            self._parse_server_send_auth()
        elif self.type == msgtype.GOIP_AUTH_ACK:
            self._parse_goip_auth_ack()
        elif self.type == msgtype.GOIP_AUTH_REJECT:
            self._parse_goip_auth_reject()
        elif self.type == msgtype.SERVER_DO_SEND:
            self._parse_server_do_send()
        elif self.type == msgtype.GOIP_SEND_OK:
            self._parse_goip_send_ok()
        elif self.type == msgtype.GOIP_SEND_WAIT:
            self._parse_goip_send_wait()
        elif self.type == msgtype.GOIP_SEND_FAILED:
            self._parse_goip_send_failed()
        elif self.type == msgtype.SERVER_SEND_FIN:
            self._parse_server_send_fin()
        elif self.type == msgtype.GOIP_SEND_FIN:
            self._parse_goip_send_fin()
        elif self.type == msgtype.SERVER_DELIVERY_ACK:
            self._parse_server_delivery_ack()
        elif self.type == msgtype.SERVER_DELIVERY_FAILED:
            self._parse_server_delivery_failed()
        elif self.type == msgtype.GOIP_GSM_NUMBER_OK:
            self._parse_goip_gsm_number_ok()

        self.session_id = self.get_session_id()

    def _parse_goip_gsm_number_ok(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['number'] = m.group(2)
    def _parse_server_delivery_failed(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['recvid'] = m.group(1)
        self.msgdict['error'] = m.group(2)
    def _parse_server_delivery_ack(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['recvid'] = m.group(1)
    def _parse_goip_send_fin(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
    def _parse_server_send_fin(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
    def _parse_goip_send_failed(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['telid'] = m.group(2)
        self.msgdict['error'] = m.group(3)
    def _parse_goip_send_wait(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['telid'] = m.group(2)
    def _parse_goip_send_ok(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['telid'] = m.group(2)
        self.msgdict['sms_no'] = m.group(3)
    def _parse_server_do_send(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['telid'] = m.group(2)
        self.msgdict['telnum'] = m.group(3)
    def _parse_goip_auth_reject(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
    def _parse_goip_auth_ack(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
    def _parse_server_send_auth(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['password'] = m.group(2)
    def _parse_goip_send_failed(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['error'] = m.group(2)
    def _parse_goip_send_auth_request(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
    def _parse_server_send_init(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['sendid'] = m.group(1)
        self.msgdict['length'] = m.group(2)
        self.msgdict['msg'] = m.group(3)
    def _parse_server_receive_ack(self):
        m = self.mtype.get('match').match(self.raw)
        self.msgdict['recvid'] = m.group(1)
    def _parse_colon_separated_message(self):
        try:
            pairs = self.raw.split(';')
            acc = []
            stop = False
            for pair in pairs:
                if len(pair.strip()):
                    # log.debug('  message pair: %s' % pair)
                    if 'stopfield' in self.mtype:
                        if stop:
                            acc.append(pair)
                        else:
                            (k, v) = pair.split(':', 1)
                            if k.strip() == self.mtype.get('stopfield'):
                                stop = True
                                acc.append(v)
                            else:
                                self.msgdict[k.strip()] = v.strip()

                    else:
                        (k, v) = pair.split(':', 1)
                        self.msgdict[k.strip()] = v.strip()
            if stop:
                self.msgdict[self.mtype.get('stopfield')] = ';'.join(acc)
        except ValueError:
            log.info(f"{self.msgid}: it seems like this message isn't a colon-separated one, giving up parsing")
        # print(self.msgdict)
    def __getitem__(self, k):
        return self.msgdict[k]
    def __iter__(self):
        for x in sorted(self.msgdict, key=lambda x: x):
            yield x
    def authenticate(self):
        username = self.msgdict.get('id', None)
        if 'password_field' in self.mtype:
            password = self.msgdict.get(self.mtype['password_field'], None)
        else:
            # try to guess
            password = self.msgdict.get('pass', self.msgdict.get('password', None))
        # print(self.msgdict, username, password)
        authcls = _load_module(self.cf.AUTHENTICATION.get('module', 'lib.auth.allow_all'))
        auth = authcls(self.cf)
        if self.is_from_server():
            srvid = f"addr={self.from_addr[0]} port={self.from_addr[1]}"
            user = auth.server(srvid)
            if user is None:
                log.error(f"{self.msgid}: failed to authenticate server '{srvid}'")
        else:
            user = auth.device(username, password)
            if user is None:
                log.error(f"{self.msgid}: failed to authenticate device as '{username}'")
        if user is not None:
            log.debug(f"{self.msgid}: connection authenticated as '{user}'")

        return user

    def set_message_sender(self, sender):
        self.sender = sender
    def set_server_origin(self, is_from_server):
        self.from_server = is_from_server
    def is_from_server(self):
        return self.from_server
    def is_from_device(self):
        return not self.from_server
    def set_auth_user(self, user):
        self.auth_user = user
    def get_auth_user(self):
        return self.auth_user
    def get_session_id(self):
        return self.sessionmgr.get_session_id(self)

class ServerUDPClient(object):
    def __init__(self):
        self.goip = None
        self.transport = None
        self.queue = []

    def set_goip_protocol(self, goip):
        self.goip = goip

    def connection_made(self, transport):
        self.transport = transport

    def flush_queue(self):
        if self.transport:
            while len(self.queue):
                msg, self.queue = self.queue[0], self.queue[1:]
                self.transport.sendto(msg.encode())

    def send(self, msg):
        if self.transport:
            self.flush_queue()
            self.transport.sendto(msg.encode())

    def datagram_received(self, data, addr):
        self.goip.on_message_from_server(data, addr)

    def error_received(self, err):
        log.error("ServerUDPClient: %s" % err)

    def connection_lost(self, err):
        log.info("Server connection closed")

class GoIPUDPProtocol(object):
    def __init__(self, cf, server, server_addr):
        self.cf = cf
        self.server = server
        self.server_addr = server_addr
        self.goip_addr = None
        self.queue = []
        self.dev2phone = {}
        self.phone2dev = {}
        self.sessionmgr = session.Manager(self.cf)
        self.phone_number_requested = None
        if self.server is not None:
            self.server.set_goip_protocol(self)
        for dev in self.cf.DEVICE2PHONE:
            log.debug(f"predefined dev2phone mapping: {dev} -> {self.cf.DEVICE2PHONE.get(dev)}")
            self.dev2phone[dev] = self.cf.DEVICE2PHONE.get(dev)
            self.phone2dev[self.cf.DEVICE2PHONE.get(dev)] = dev

    def flush_queue(self):
        if self.transport and self.goip_addr:
            while len(self.queue):
                msg, self.queue = self.queue[0], self.queue[1:]
                self.transport.sendto(msg.encode(), self.goip_addr)

    def send_sms_message(self, msg):
        sendid, inmsg = GoeepMessage.new(self.sessionmgr, msgtype.SERVER_SEND_INIT, **msg)
        log.debug(f"send_sms_message: {sendid} {inmsg!r} {self.phone2dev!r}")
        if msg['sender'] in self.phone2dev:
            log.info(f"send_sms_message: sender {msg['sender']} accepted from IP {msg['ip']}, sending message to {len(msg['dest'])} destination(s)")
            act, gmsg = self.on_message_from_user(inmsg)
            self.sessionmgr.update_session(gmsg.session_id, {
                "device": self.phone2dev[msg['sender']],
                "dest": msg['dest']
            })
            return True, "accepted"
        else:
            log.warning(f"send_sms_message: sender {msg['sender']} not accepted from IP {msg['ip']}")
            return False, "unknown sender"

    def connection_made(self, transport):
        self.transport = transport
        self.flush_queue()

    def connection_lost(self, err):
        log.info("Device connection closed: %s" % err)

    def datagram_received(self, data, addr):
        goip_msg = data.decode()
        log.log(logging.NOTSET, "message from a device at %s: %s" % (str(addr), str(goip_msg)))
        self.goip_addr = addr

        act, gmsg = self.on_message(goip_msg, addr)

        if gmsg.type == msgtype.GOIP_GSM_NUMBER_OK:
            if self.phone_number_requested and str(self.phone_number_requested[0]) == str(gmsg['sendid']):
                self.dev2phone[self.phone_number_requested[1]] = gmsg['number']
                self.phone2dev[gmsg['number']] = self.phone_number_requested[1]
                log.info(f"phone number of device {self.phone_number_requested[1]} is {gmsg['number']}")
                self.phone_number_requested = None
            else:
                log.debug(f"got mismatching response for GSM phone number (session {gmsg['sendid']})")

        if gmsg.type == msgtype.GOIP_KEEPALIVE:
            # log.debug(f"{gmsg.msgid}: updating GoIP credentials")
            self.sessionmgr.update_credentials(gmsg)
            if gmsg['id'] not in self.dev2phone:
                sendid = random.randint(1, 32767)
                self.transport.sendto(f"get_gsm_num {sendid} {self.sessionmgr.get_credentials(gmsg['id'])}\n".encode(), self.goip_addr)
                log.debug(f"requested GSM phone number from device {gmsg['id']} (session {sendid})")
                self.phone_number_requested = (sendid, gmsg['id'])

        if act == action.DISCARD:
            return
        elif act == action.FORWARD:
            if self.server is not None:
                self.server.send(goip_msg)
                log.debug(f"{gmsg.msgid}: message was sent to the server at {self.server_addr!r}")
            else:
                log.log(logging.NOTSET, f"Can't forward message because there's no server connection. Dropping message.")
        elif act == action.TO_USER:
            if gmsg.type == msgtype.GOIP_SEND_AUTH_REQUEST:
                devid = self.sessionmgr.get(gmsg.session_id, 'device')
                sendid, rmsg = GoeepMessage.new(self.sessionmgr, msgtype.SERVER_SEND_AUTH,
                    sendid=gmsg.session_id,
                    password=self.sessionmgr.get_credentials(devid))
                self.transport.sendto(rmsg.encode(), self.goip_addr)
                log.debug(f"{gmsg.msgid}: user context: authentication credentials were sent to GoIP at {self.goip_addr!r}")
            elif gmsg.type == msgtype.GOIP_SEND_FAILED:
                log.error(f"{gmsg.msgid}: user context: GoIP reports that this user message couldn't be sent (GOIP_SEND_FAILED): {gmsg['error']}")
            elif gmsg.type == msgtype.GOIP_AUTH_ACK:
                sendid, rmsg = GoeepMessage.new(self.sessionmgr, msgtype.SERVER_DO_SEND, sendid=gmsg.session_id)
                if rmsg is not None:
                    self.transport.sendto(rmsg.encode(), self.goip_addr)
                    log.debug(f"{gmsg.msgid}: user context: destination telephone number was sent to GoIP at {self.goip_addr!r}")
                else:
                    log.debug(f"{gmsg.msgid}: user context: no more telephone numbers to send to, waiting for SEND_OK from GoIP")
            elif gmsg.type == msgtype.GOIP_SEND_WAIT:
                log.debug(f"{gmsg.msgid}: user context: got GOIP_SEND_WAIT, no action required")
            elif gmsg.type == msgtype.GOIP_SEND_OK:
                log.debug(f"{gmsg.msgid}: user context: SMS message was successfully sent")
                sendid, rmsg = GoeepMessage.new(self.sessionmgr, msgtype.SERVER_DO_SEND, sendid=gmsg.session_id)
                if rmsg is not None:
                    self.transport.sendto(rmsg.encode(), self.goip_addr)
                    log.debug(f"{gmsg.msgid}: user context: next destination telephone number was sent to GoIP at {self.goip_addr!r}")
                else:
                    log.debug(f"{gmsg.msgid}: user context: no more telephone numbers to send, sending SERVER_SEND_FIN")
                    sendid, rmsg = GoeepMessage.new(self.sessionmgr, msgtype.SERVER_SEND_FIN, sendid=gmsg.session_id)
                    self.transport.sendto(rmsg.encode(), self.goip_addr)
            elif gmsg.type == msgtype.GOIP_SEND_FIN:
                log.debug(f"{gmsg.msgid}: user context: got GOIP_SEND_FIN, closing send session")

    def on_message_from_user(self, inmsg):
        log.log(logging.NOTSET, f"message from user: %{inmsg!r}")

        act, gmsg = self.on_message(inmsg)
        log.debug(f"{gmsg.msgid}: action = {act}")

        if act == action.DISCARD:
            return
        elif act == action.FORWARD:
            log.log(logging.NOTSET, f"sending user message to the device at {self.goip_addr!r}")
            if self.goip_addr:
                self.transport.sendto(inmsg.encode(), self.goip_addr)
            else:
                self.queue.append(inmsg)
                log.debug("message from user is queued because device socket isn't immediately available (qlen=%d)" % len(self.queue))

        return (action.FORWARD, gmsg)


    def on_message_from_server(self, inmsg, addr):
        log.log(logging.NOTSET, "message from server at %s: %s" % (str(addr), str(inmsg)))
        act, _ = self.on_message(inmsg.decode(), addr)
        if act == action.DISCARD:
            return
        elif act == action.FORWARD:
            log.log(logging.NOTSET, f"forwarding server reply to the device at {self.goip_addr!r}")
            if self.goip_addr:
                self.transport.sendto(inmsg, self.goip_addr)
            else:
                self.queue.append(inmsg)
                log.debug("response from server is queued because device socket isn't immediately available (qlen=%d)" % len(self.queue))

    def on_message(self, inmsg, addr=None):
        gmsg = GoeepMessage(self, addr, inmsg)
        if addr is None:
            gmsg.set_message_sender(msgtype.SENDER_USER)
        elif addr == self.server_addr:
            gmsg.set_message_sender(msgtype.SENDER_SERVER)
            gmsg.set_server_origin(True)
        else:
            gmsg.set_message_sender(msgtype.SENDER_GOIP)
            gmsg.set_server_origin(False)
        gmsg.parse()
        log.info(f"{gmsg.msgid}: message type detected as '{gmsg.mtype.get('name', 'undefined')}' (ack={gmsg.mtype.get('ack', 'undefined')})")
        if gmsg.type == msgtype.UNKNOWN and self.cf.LOG_UNKNOWN_MESSAGES:
            log.info(f"{gmsg.msgid}: type UNKNOWN: {gmsg.raw}")

        initial_sender_user = self.sessionmgr.get(gmsg.session_id, 'sender') == msgtype.SENDER_USER

        curmsg = gmsg

        for ih, handler in enumerate(self.cf.MESSAGE_HANDLERS):
            log.log(logging.NOTSET, f"{gmsg.msgid}: on_message: calling next handler '{handler.get('module', None)}'")
            res, curmsg = self._handle_message(handler, curmsg, ih)
            if res == action.DISCARD:
                log.warn(f"{gmsg.msgid}: discarding message from sender at {addr}")
                return (res, gmsg)
            # elif res == action.BLACKLIST:
            #     log.warn("blacklisting sender at %s" % (gmsg.from_addr))
            #     self.blacklist(addr)
            #     return (res, None)
            elif res == action.FORWARD:
                if curmsg is None:
                    curmsg = gmsg

        if gmsg.type == msgtype.UNKNOWN:
            if not self.cf.ALLOW_UNKNOWN_MESSAGES:
                log.info(f"{gmsg.msgid}: discarding message of unknown type (set ALLOW_UNKNOWN_MESSAGES to True to allow forwarding of such messages)")
                return (action.DISCARD, gmsg)

        if gmsg.sender == msgtype.SENDER_GOIP and initial_sender_user:
            log.debug(f"{gmsg.msgid}: on_message: passing message to user context")
            return (action.TO_USER, gmsg)
        else:
            log.debug(f"{gmsg.msgid}: on_message: allowing to forward message")
            return (action.FORWARD, gmsg)

    def _handle_message(self, handler, gmsg, hndlid):
        do_handle = True
        if 'match' in handler:
            if callable(handler['match']):
                do_handle = handler['match'](gmsg)
            elif isinstance(handler['match'], re.Pattern):
                do_handle = bool(handler['match'].match(gmsg.raw))
            else:
                log.warning(f"{gmsg.msgid}: unknown match type for handler '{handler['module']}' at position [{hndlid}], skipping it")
                return (action.FORWARD, gmsg)
        if not do_handle:
            log.log(logging.NOTSET, f"{gmsg.msgid}: handler '{handler['module']}' at position [{hndlid}] doesn't match message")
            return (action.FORWARD, gmsg)
        cls = _load_module(handler.get('module', None))
        h = cls(self.cf)
        return h.handle(gmsg, handler)
