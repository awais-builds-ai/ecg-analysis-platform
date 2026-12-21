from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError

from controllers.pipeline_controller import pipelineController



class session(ApplicationSession):

	log = Logger()

	@inlineCallbacks
	def onJoin(self, details):

		yield sleep(2)

		self.log.info("Pipeline Configuration Node has joined the network.")
		self.pipeCtrl = pipelineController(self)


	def onLeave(self,details):
		self.log.info("Pipeline Configuration Node has left the network.")


		
		


		





	
