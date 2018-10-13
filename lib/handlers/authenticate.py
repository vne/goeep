import logging
import lib.action as action
import lib.handlerbase as handlerbase

log = logging.getLogger('goeep.h.authenticate')

DEFAULT_LEVEL = logging.DEBUG

class Authenticate(handlerbase.AbstractHandler):
    def handle(self, msg, hcf=None):
        level = hcf.get('level', DEFAULT_LEVEL) if hcf is not None else DEFAULT_LEVEL
        user = msg.authenticate()
        if user is None:
            return (action.DISCARD, None)

        msg.set_auth_user(user)

        return (action.FORWARD, None)