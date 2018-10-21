import logging
import asyncio
import time
import datetime

import lib.udp_server as udp_server
import lib.http_server as http_server
import lib.exceptions as exc

VERSION = "0.1"

DEFAULTS = {
    "UDP_RECV_BUF_SIZE": 65535,
    "PROXY_IP": None,
    "PROXY_PORT": None,
    "LOCAL_PROXY_ADDR": None,
    "LISTEN_IP": None,
    "LISTEN_PORT": None,
    "WEB_LISTEN_IP": None,
    "WEB_LISTEN_PORT": None,
    "DOUBLE_CTRL_C_TIMEOUT": 3,
    "AUTHENTICATION": {
        "module": "lib.auth.AllowAll"
    },
    "WEB_AUTHENTICATION": None,
    "WEB_ALLOWED_ADDRESSES": [],
    "MESSAGE_HANDLERS": [],
    "ALLOW_UNKNOWN_MESSAGES": True,
    "LOG_UNKNOWN_MESSAGES": True,
    "LOGS": {
        "format": '%(asctime)-15s Goeep %(name)-25s %(levelname)-8s %(message)s',
        "level": logging.INFO,
        "debug_loop": False
    },
    "DEVICE2PHONE": {}
}

MANDATORY_OPTIONS = ["LISTEN_IP", "LISTEN_PORT"]

log = logging.getLogger('goeep.server')

class GoeepServer(object):
    def __init__(self, cf):
        self.cf = cf

    def start(self):
        try:
            loop = asyncio.get_event_loop()
            loop.set_debug(self.cf.LOGS.get('debug_loop', False))
            asyncio.ensure_future(self.run())
            loop.run_forever()
        except KeyboardInterrupt:
            print("\nExiting...")
            loop.close()

    async def run(self):
        loop = asyncio.get_running_loop()

        self.proxy_protocol = None
        self.proxy_transport = None
        self.proxy_client = None
        self.proxy_addr = None
        if self.cf.PROXY_IP and self.cf.PROXY_PORT:
            loop = asyncio.get_running_loop()
            self.proxy_addr = (self.cf.PROXY_IP, self.cf.PROXY_PORT)
            self.proxy_client = udp_server.ServerUDPClient()
            self.proxy_transport, self.proxy_protocol = await loop.create_datagram_endpoint(
                lambda: self.proxy_client,
                remote_addr=self.proxy_addr,
                local_addr = self.cf.LOCAL_PROXY_ADDR if hasattr(self.cf, 'LOCAL_PROXY_ADDR') else None,
            )

        self.goip_transport, self.goip_protocol = await loop.create_datagram_endpoint(
            lambda: udp_server.GoIPUDPProtocol(self.cf, self.proxy_client, self.proxy_addr),
            local_addr=(self.cf.LISTEN_IP, self.cf.LISTEN_PORT)
        )
        log.info("listening for GoIP messages on %s:%s" % (str(self.cf.LISTEN_IP), str(self.cf.LISTEN_PORT)))
        if self.cf.PROXY_IP and self.cf.PROXY_PORT:
            lsock = self.proxy_transport.get_extra_info('socket')
            log.info(f"serving as proxy for the server at {self.cf.PROXY_IP!s}:{self.cf.PROXY_PORT!s} (local endpoint {lsock.getsockname()!r})")


        if self.cf.WEB_LISTEN_IP and self.cf.WEB_LISTEN_PORT:
            http = http_server.create(self.cf, self.goip_protocol)
            await loop.create_server(http, self.cf.WEB_LISTEN_IP, port=self.cf.WEB_LISTEN_PORT)
            log.info(f"listening for incoming HTTP connections at {self.cf.WEB_LISTEN_IP!s}:{self.cf.WEB_LISTEN_PORT!s}")

    @classmethod
    def process_config(cls, cf):
        for x in DEFAULTS:
            if not hasattr(cf, x):
                setattr(cf, x, DEFAULTS[x])
        return cf

    @classmethod
    def create(cls, cf):
        ncf = cls.process_config(cf)
        missing = []
        for x in MANDATORY_OPTIONS:
            if not hasattr(ncf, x):
                missing.append(x)
        if len(missing):
            raise exc.BadConfig("Please, define the following options in the configuration file: %s" % ', '.join(missing))

        ncf.blacklist = set()
        ncf.start_time = time.time()
        ncf.start_date = datetime.datetime.now()

        return cls(ncf)
