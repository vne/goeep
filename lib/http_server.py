import asyncio
from aiohttp import web
from passlib.apache import HtpasswdFile
import base64
import json
import netaddr
import logging
import re

log = logging.getLogger('goeep.http')


class GoeepWeb(web.UrlDispatcher):
    routes = [
        { "match": re.compile("/send_message", re.I), "handler": "send_message" },
        { "handler": "default" }
    ]
    def __init__(self, cf, goip):
        self.cf = cf
        self.goip = goip

    async def router(self, req):
        log.debug(f'incoming HTTP {req.method} to {req.path}')
        route = None
        for r in self.routes:
            match = False
            if 'match' not in r:
                match = True
            elif callable(r.get('match', None)):
                match = r.get('match')(req.path, req)
            elif isinstance(r.get('match', None), re.Pattern):
                match = r.get('match').match(req.path)
            elif isintance(r.get('match', None), str):
                match = r.get('match') == req.path

            if match:
                route = r
                break

        if 'handler' in route:
            h = getattr(self, route.get('handler'))
            if callable(h):
                res = h(req)
                if isinstance(res, web.Response):
                    return res
                else:
                    log.error(f"Handler '{route.get('handler')}' didn't return proper aiohttp.web.Response instance")
                    return web.Response(status=500)
            else:
                log.error(f"Handler '{route.get('handler')}' is not callable")
                return web.Response(status=500)

    def default(self, req):
        return web.Response(status=400)

    def authenticate(self, req, path):
        try:
            ht = HtpasswdFile(path)
            authh = req.headers['authorization']
            method, creds = authh.split(None, 1)
            if method.lower() != 'basic':
                log.warning(f"send_message: credentials check: wrong auth method {method}")
                return False
            dcreds = base64.b64decode(creds).decode()
            username, password = dcreds.split(':', 1)
            if username is None or password is None:
                log.warning(f"send_message: credentials check: empty username={username} password={password} creds={creds} dcreds={dcreds}")
                return False
            if ht.check_password(username, password):
                log.info(f"HTTP connection from IP {req.remote} was authenticated as user '{username}' (htpasswd:{self.cf.WEB_AUTHENTICATION})")
                return True
            else:
                log.warning(f"send_message: credentials check: authentication failed")
                return False
        except Exception as e:
            log.warning(f"send_message: credentials check: exception {e}")
            return False


    def ip_in_list(self, reqip, inlist):
        try:
            iplist = None
            if isinstance(inlist, str):
                iplist = json.loads(inlist)
            else:
                iplist = inlist
            if not isinstance(iplist, list):
                log.error(f"send_message: ip check: bad syntax of WEB_ALLOWED_ADDRESSES, forbidding access")
                return False
            ip = netaddr.IPAddress(reqip)
            allowed = False
            for ck in iplist:
                if '/' in ck:
                    net = netaddr.IPNetwork(ck)
                    if ip in net:
                        allowed = True
                        log.debug(f"allowing access from IP {ip} because it belongs to network {net}")
                        break
                else:
                    addr = netaddr.IPAddress(ck)
                    if ip == addr:
                        allowed = True
                        log.debug(f"allowing access from IP {ip} because it equals to IP {addr}")
                        break
            if not allowed:
                log.warning(f"preventing access from IP {ip}")
            return allowed
        except Exception as e:
            log.warning(f"send_message: ip check: exception {e}")

    def send_message(self, req):
        if self.cf.WEB_ALLOWED_ADDRESSES:
            if not self.ip_in_list(req.remote, self.cf.WEB_ALLOWED_ADDRESSES):
                return web.Response(status=403)
        if self.cf.WEB_AUTHENTICATION:
            if not self.authenticate(req, self.cf.WEB_AUTHENTICATION):
                return web.Response(status=401)

        msg = {}
        if req.method == 'GET':
            dest = []
            for x in req.query:
                if x == 'to':
                    dest.append(req.query[x])
            try:
                msg['sender'] = req.query.get('from')
                msg['dest'] = dest
                msg['text'] = req.query.get('text')
                msg['ip'] = req.remote
            except KeyError:
                return web.Response(status=400)
        else:
            return web.Response(status=400)
        log.info(f"accepting SMS message from IP {msg['ip']}: sender={msg['sender']} dest={msg['dest']}: {msg['text']}")
        ok, reason = self.goip.send_sms_message(msg)
        if ok:
            return web.Response(status=200)
        else:
            return web.Response(text=reason, status=400)



def create(cf, goip):
    gweb = GoeepWeb(cf, goip)
    return web.Server(lambda x: gweb.router(x))
