import logging

log = logging.getLogger('goeep.device')

class AbstractUser(object):
    def __init__(self, id):
        self.id = id

class Device(AbstractUser):
    def __str__(self):
        return "device:%s" % self.id

class Server(AbstractUser):
    def __str__(self):
        return "server:%s" % self.id

class ExistingSession(AbstractUser):
    def __str__(self):
        return "session:%s" % self.id
