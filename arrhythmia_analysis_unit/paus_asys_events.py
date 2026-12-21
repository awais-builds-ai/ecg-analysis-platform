
from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession

from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger


import gc
import numpy as np

from utilities.alarm import alarm

class pausAsysEvents():

	log = Logger();

	def __init__(self,session,inUrl,outUrl,id,pipelineKey,label):
		
		self.log.info(label + ": Node is used by pipeline. Session : " + id)
		#print inUrl
		#print outUrl

		self.session = session
		self.id = id
		self.pipelineKey = pipelineKey
		self.label = label

		self.PTime = 2.0
		self.AsTime = 4.0
		
		self.alarmHandle = alarm(session, id, pipelineKey)

		self.subUrl = inUrl
		self.pubUrl = outUrl

		self.rpeakLocs = []
		self.tachogram = []

		self.offset = 0
		self.chunksCount = 0

		self.eventLocs = []
		self.eventType = []
		self.eventMarkers = []
		
		self.alarmHistory = []
		
		self.continousFlag = False

		self.output = {}
		self.output['ext'] = {}
		self.output['int'] = {}

		self.sub = None 
		self.activateInterface()

	def detectEvents(self):
		
		self.eventLocs = []
		self.eventType = []
		self.eventMarkers = []

		for i in range(0, self.tachogram.shape[0]):
			
			if self.tachogram[i] > self.AsTime:
				self.eventLocs.append(i + 1)
				self.eventType.append(2)
				self.eventMarkers.append([self.rpeakLocs[i], self.rpeakLocs[i + 1]])
				
				if self.eventMarkers[-1][0] not in self.alarmHistory:
					self.alarmHistory.append(self.eventMarkers[-1][0])
					self.alarmHandle.publish(2,'Asystole Alarm (Red)',self.eventMarkers[-1])
	
			elif self.tachogram[i] > self.PTime:
				self.eventLocs.append(i + 1)
				self.eventType.append(1)
				self.eventMarkers.append([self.rpeakLocs[i], self.rpeakLocs[i + 1]])
				
				if self.eventMarkers[-1][0] not in self.alarmHistory:
					self.alarmHistory.append(self.eventMarkers[-1][0])
					self.alarmHandle.publish(0,'Pause Alarm (Green)',self.eventMarkers[-1])

	def outputPipeline(self):
		
		self.output['ext']['locs'] = self.eventLocs
		self.output['ext']['type'] = self.eventType
		self.output['ext']['markers'] = self.eventMarkers
	
	def updateTrackers(self):
		self.continousFlag = True
		self.chunksCount = self.chunksCount + 1
		
	def onReceiveData(self,key,data):
		
		if key == 'rrintervals' or len(key) == 0 :
			print("Data Processing in PAUSASYS module....")
			#print key, data
			
			self.tachogram = np.array(data['int']['signal'])
			self.rpeakLocs = np.array(data['int']['rpeaksLocS'])
			
			try:
				self.detectEvents()
				
				self.updateTrackers()
				self.outputPipeline()
			except:
				self.output['ext']['locs'] = []
				self.output['ext']['type'] = []
				self.output['ext']['markers'] = []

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
	url = u"com.component.arr.paus.asys.events"
	name = "pausasysevents"
	label = "Pause and Asystole Events Classification"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = pausAsysEvents(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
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

		
		


		





	
