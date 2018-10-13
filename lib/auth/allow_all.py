import logging
import lib.authbase as authbase
import lib.user as user

log = logging.getLogger('goeep.auth.allowall')

class AllowAll(authbase.AuthBase):
    def authenticate(self, username, password):
        log.info("allow_all: authenticating device '%s' (consider switching to a more secure authentication method)")
        return user.Device(username, password)

