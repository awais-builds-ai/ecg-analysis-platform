from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError
from threading import Timer

import gc
import numpy as np
from utilities.alarm import alarm

class exTachSeBradEvents():

	log = Logger();

	def __init__(self,session,inUrl,outUrl,id,pipelineKey,label):
		
		self.log.info(label + ": Node is used by pipeline. Session : " + id)
		#print inUrl
		#print outUrl

		self.session = session
		self.id = id
		self.pipelineKey = pipelineKey
		self.label = label
		
		self.alarmHandle = alarm(session, id, pipelineKey)
		
		self.subUrl = inUrl
		self.pubUrl = outUrl
		
		self.avgHeartRate = 60.0
		self.beatHR = []
		
		self.eventTypes = []
		
		self.eTRate = 160.0
		self.sBRate = 35.0

		self.output = {}
		self.output['ext'] = {}
		self.output['int'] = {}

		self.sub = None 
		self.activateInterface()
	
	def outputPipeline(self):
		
		self.output['ext']['avgHeartRate'] = self.avgHeartRate
		self.output['ext']['types'] = self.eventTypes
		self.output['ext']['locs'] = []
		self.output['ext']['markers'] = []
	
	def detectEvents(self):
	
		self.avgHeartRate = np.mean(self.beatHR)
		
		if self.avgHeartRate > self.eTRate:
			self.eventTypes.append(1)
			self.alarmHandle.publish(1,'Extreme Tachycardia Alarm (Yellow)',[])
		elif self.avgHeartRate < self.sBRate:
			self.eventTypes.append(2)
			self.alarmHandle.publish(1,'Severe Bradycardia Alarm (Yellow)',[])

	def onReceiveData(self,key,data):
		
		if key == 'beatclassification' or len(key) == 0 :
			print("Data Processing in EXTACHSVBRAD module....")
			#print key, data
			
			self.beatHR = np.array(data['ext']['beatHR'])
			
			try:
				self.detectEvents()
				self.outputPipeline()
			except:
				self.output['ext']['locs'] = []
				self.output['ext']['markers'] = []
				self.output['ext']['types'] = []
				self.output['ext']['avgHeartNate'] = 60.0
			
			for key in self.pipelineKey :
				self.session.publish(self.pubUrl,key,self.output)
		
	@inlineCallbacks
	def activateInterface(self):
		
		self.sub = yield self.session.subscribe(self.onReceiveData,self.subUrl)
		self.log.info(self.label + ": Node is subscribed to the input URL. Session : " + self.id)

	def deactivateInterface(self):
 
		self.sub.unsubscribe()
		self.log.info(self.label + ": Node is unsubscribed from the input URL. Session : " + self.id)

	def __del__(self):
		self.log.info(self.label + ": Node is being terminated. Session : " + self.id)


class session(ApplicationSession):

	log = Logger()

	instances = {}
	connectUrl = u"com.component.connect"
	url = u"com.component.arr.extach.sebrad.events"
	name = "extachsebradevents"
	label = "Extreme Tachycardia and Severe Bradycardia Events Classification"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = exTachSeBradEvents(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
			return 1

		elif mode == 0:
			
			self.instances[sessionId].deactivateInterface()
			self.instances[sessionId] = None
			self.instances.pop(sessionId)
			self.log.info(self.label + " Node is disconnected from the pipeline. Session : " + sessionId)

	@inlineCallbacks
	def onJoin(self, details):

		yield sleep(4)

		self.log.info(self.label + " Node has joined the network.")
		self.notifyController();
		
		self.register(self.onServiceRequest,self.url)
		self.log.info(self.label + " Node is registered on the network.")

	def onLeave(self,details):
		self.log.info(self.label + " Node has left the network.")

		
		


		





	
