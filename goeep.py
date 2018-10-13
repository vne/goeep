#!/usr/bin/env python

import logging
import sys
import os

import lib.server as server

try:
    import config
except ImportError:
    print("Missing config.py configuration file")
    sys.exit(1)

if hasattr(config, 'LOGS'):
    logconfig = {
        "level": config.LOGS.get('level', logging.INFO),
        "format": config.LOGS.get('format', None),
        "filename": config.LOGS.get('filename', None),
        "filemode": config.LOGS.get('filemode', None),
        "datefmt": config.LOGS.get('datefmt', None)
    }
    logging.basicConfig(**logconfig)
    if 'components' in config.LOGS:
        for c in config.LOGS['components']:
            logging.getLogger(c).setLevel(config.LOGS['components'][c])

goeepserver = server.GoeepServer.create(config)
goeepserver.start()
