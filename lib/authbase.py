import lib.exceptions as exc
import lib.user as user

class AuthBase(object):
    def __init__(self, cf):
        self.cf = cf
    def authenticate(self):
        raise exc.BadImplementation("AuthBase should be subclassed")
    def server(self, reason):
        return user.Server(reason)
