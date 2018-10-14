import asyncio
from aiohttp import web
import logging

log = logging.getLogger('goeep.http')


class GoeepWeb(web.UrlDispatcher):
    def __init__(self, cf, goip):
        self.cf = cf
        self.goip = goip

    async def router(self, req):
        return web.Response(text="OK, web thanks\n")

def create(cf, goip):
    gweb = GoeepWeb(cf, goip)
    return web.Server(lambda x: gweb.router(x))
