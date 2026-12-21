from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError

import gc
import numpy as np
from utilities.alarm import alarm


class sVTachEvents():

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
		
		self.beatHR = []
		self.rpeaks = []
		self.beatLabels = []
		
		self.eventLocs = []
		self.eventTypes = []
		self.eventMarkers = []
		self.avgHeartRateList = []
		
		self.alarmHistory = []
		
		# SVT: Supraventricular Beat , Configuration Parameters of the Module
		self.SVTBeatNumber = 2   # SVT Beat Number : 2
		self.SVTRate = 120.0     # SVT Rate:  120.0
		self.ptSVTRate = 160.0   # pt SVT Rate: 160.0
		
		self.output = {}
		self.output['ext'] = {}
		self.output['int'] = {}

		self.sub = None 
		self.activateInterface()
	
	def outputPipeline(self):
		self.output['ext']['locs'] = self.eventLocs
		self.output['ext']['types'] = self.eventTypes
		self.output['ext']['markers'] = self.eventMarkers
	#self.output['ext']['avgHeartRateFor3SVTConsecutiveBeats'] = self.avgHeartRateList
	
	def detectEvents(self):
		
		self.eventLocs = []
		self.eventTypes = []
		self.eventMarkers = []
		self.avgHeartRateList = []
	
		for i in range(self.beatLabels.shape[0] - 2):
			if self.beatLabels[i] == self.SVTBeatNumber and self.beatLabels[i + 1] == self.SVTBeatNumber and self.beatLabels[i + 2] == self.SVTBeatNumber:
				avgHeartRate = np.mean(np.array([self.beatHR[i], self.beatHR[i + 1], self.beatHR[i + 2]]))
				self.avgHeartRateList.append(avgHeartRate)
				
				if avgHeartRate > self.SVTRate or avgHeartRate > self.ptSVTRate:
					self.eventLocs.append([i + 1,i + 3])
					self.eventMarkers.append([self.rpeaks[i], self.rpeaks[i + 2]])

				if avgHeartRate > self.SVTRate :
					self.eventTypes.append(1)
					
					if self.eventMarkers[-1][0] not in self.alarmHistory:
						self.alarmHistory.append(self.eventMarkers[-1][0])
						self.alarmHandle.publish(0, 'SupraVentricular Tachycardia Alarm (GREEN)',self.eventMarkers[-1])
				elif avgHeartRate > self.ptSVTRate:
					self.eventTypes.append(2)
					
					if self.eventMarkers[-1][0] not in self.alarmHistory:
						self.alarmHistory.append(self.eventMarkers[-1][0])
						self.alarmHandle.publish(2, 'SupraVentricular Tachycardia Alarm (RED)',self.eventMarkers[-1])

	def onReceiveData(self,key,data):
		
		if key == 'beatclassification' or len(key) == 0 :

			print("Data Processing in SVTACH events module....")
			#print key, data
			
			self.beatHR = np.array(data['ext']['beatHR'])
			self.rpeaks = np.array(data['int']['rpeaksLocS'])
			self.beatLabels = np.array(data['ext']['beatlabels'])

			try:
				self.detectEvents()
				self.outputPipeline()
			except:
				self.output['ext']['locs'] = []
				self.output['ext']['markers'] = []
				self.output['ext']['types'] = []
			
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
	url = u"com.component.arr.svtach.events"
	name = "svtachevents"
	label = "Supraventricular Tachycardia Events Classification"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = sVTachEvents(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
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

		
		


		





	
