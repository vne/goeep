import logging
import lib.action as action
import lib.handlerbase as handlerbase

log = logging.getLogger('goeep.h.log_message')

DEFAULT_LEVEL = logging.DEBUG

class LogMessage(handlerbase.AbstractHandler):
    def handle(self, msg, hcf=None):
        level = hcf.get('level', DEFAULT_LEVEL) if hcf is not None else DEFAULT_LEVEL
        if 'file' in hcf:
            with open(hcf['file'], 'a') as fh:
                fh.write(f"Message from {msg.from_addr} received at {msg.timestamp}\n")
                for x in msg:
                    fh.write(f"  message field: {x} = {msg[x]}\n")
                fh.write(f"Raw (len={len(msg.raw)}):\n{msg.raw}\n")
                fh.write("\n")
                log.log(level, f"{msg.msgid}: message logged to file '{hcf['file']}'")
        else:
            log.log(level, "Message from %s received at %s" % (msg.from_addr, msg.timestamp))
            for x in msg:
                log.log(level, '  message field: %s = %s' % (x, msg[x]))
        return (action.FORWARD, None)