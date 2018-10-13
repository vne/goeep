import lib.exceptions as exc

class AbstractHandler(object):
    def __init__(self, cf):
        self.cf = cf
    def handle(self, msg):
        raise exc.BadImplementation("AbstractHandler should be subclassed")