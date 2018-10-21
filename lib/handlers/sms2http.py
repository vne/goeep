import logging
import lib.action as action
import lib.messagetype as msgtype
import lib.handlerbase as handlerbase
import lib.exceptions as exc
import requests
from urllib.parse import quote, urlencode
import time
import json
import os

log = logging.getLogger('goeep.h.sms2http')

DEFAULT_LEVEL = logging.DEBUG

async def send_async(method, endpoint):
    async with aiohttp.ClientSession() as session:
        if method == 'GET':
            async with session.get(endpoint) as res:
                log.debug(f"response status is {res.status}")
                await res.text()

class ForwardSMS2HTTP(handlerbase.AbstractHandler):
    def handle(self, msg, hcf=None):
        level = hcf.get('level', DEFAULT_LEVEL) if hcf is not None else DEFAULT_LEVEL
        if msg.type not in [msgtype.GOIP_RECEIVE,]:
            log.debug(f"{msg.msgid}: skipping forwarding message to HTTP because it's of unsupported type '{msg.mtype['name']}'")
            return (action.FORWARD, None)
        endpoint = hcf.get('endpoint', None)
        if endpoint is None:
            log.error(f"{msg.msgid}: missing mandatory 'endpoint' configuration parameter, skipping")
            return (action.FORWARD, None)
        method = hcf.get('method', 'GET').upper()
        if method not in ['GET', 'POST', 'HEAD']:
            log.error(f"{msg.msgid}: unsupported HTTP method {hcf.get('method')} is specified in configuration, skipping")
            return (action.FORWARD, None)

        valid_responses = hcf.get('valid_responses', [200,201,202,203,204,205])
        log.log(logging.NOTSET, f"valid responses are: {', '.join(map(str, valid_responses))}")

        log.log(level, f"{msg.msgid}: got message of type {msg.mtype['name']}")
        ctx = {
            "sender": msg['srcnum'],
            "dest": msg.goip.dev2phone[msg.auth_user.id],
            "device": str(msg.get_auth_user()),
            "text": msg['msg'],
        }
        quoted_ctx = {}
        for x in ctx:
            quoted_ctx[x] = quote(ctx[x])

        url = endpoint % quoted_ctx
        log.debug(f"{msg.msgid}: sending {method} request to {url}")
        if method == 'GET':
            res = requests.get(url)
        elif method == 'HEAD':
            res = requests.head(url)
        elif method == 'POST':
            res = requests.post(url, data=ctx)
        if res.status_code in valid_responses:
            log.info(f"{msg.msgid}: HTTP response {res.status_code} is valid, message forwarded to {endpoint}")
        else:
            log.error(f"{msg.msgid}: got invalid HTTP response {res.status_code} from endpoint {endpoint}")
        if res.text and len(res.text):
            log.log(logging.DEBUG, f"{msg.msgid}: response body: {res.text}")

        return (action.FORWARD, None)
