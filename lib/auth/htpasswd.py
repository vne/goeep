import logging
import lib.authbase as authbase
import lib.user as user
from passlib.apache import HtpasswdFile
import lib.exceptions as exc
import config

log = logging.getLogger('goeep.auth.htpasswd')

class Htpasswd(authbase.AuthBase):
    def device(self, username, password):
        if username is None or password is None:
            log.debug(f"htpasswd: username or password were not supplied ({username}:{password})")
            return None
        htfile = self.cf.AUTHENTICATION.get('htpasswd', None)
        log.debug("htpasswd: using file '%s'" % htfile)
        if htfile is None:
            raise exc.BadConfig("Please, specify a path to .htpasswd file in AUTHENTICATION.htpasswd field of your configuration file")
        ht = HtpasswdFile(htfile)
        if ht.check_password(username, password):
            # log.info("htpasswd: device authenticated as '%s'" % username)
            return user.Device(username)
        # log.error("htpasswd: failed to authenticate device as '%s'" % (username))
        return None
