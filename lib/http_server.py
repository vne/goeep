import asyncio
from aiohttp import web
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

    def send_message(self, req):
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
        log.info(f"accepting SMS message from {msg['sender']} to {msg['dest']}: {msg['text']}")
        ok, reason = self.goip.send_sms_message(msg)
        if ok:
            return web.Response(status=200)
        else:
            return web.Response(text=reason, status=400)



def create(cf, goip):
    gweb = GoeepWeb(cf, goip)
    return web.Server(lambda x: gweb.router(x))
