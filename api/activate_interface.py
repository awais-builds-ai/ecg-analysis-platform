from autobahn.twisted.wamp import ApplicationSession
from controllers.session_controller import sessionController


class session(ApplicationSession):
    def onJoin(self, details):
        self.controller = sessionController(self)
