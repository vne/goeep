import asyncio
from aiohttp import web
import logging

log = logging.getLogger('goeep.http')

async def router(req):
    return web.Response(text="OK, web thanks\n")


def create():
    return web.Server(router)
