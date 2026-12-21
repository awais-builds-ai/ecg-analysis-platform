
from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

import gc
import numpy as np
from utilities.alarm import alarm


class vFibEvents():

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
		
		self.tachogram = []
		self.beatHR = []
		self.rpeaks = []
		
		## TO THINK ABOUT ##
		## Important configuration parameters, could be dynamically configured when activating the module for application setup.
		####################
		
		self.VFRate = 240.0 #Ventricular Fibrillation Heart Rate: 240.0 bpm
		self.VFTime = 4.0   #Ventricular Fibrillation Event Duration Check
		
		self.eventLocs = []
		self.eventMarkers = []
		self.eventDurations = []
		self.alarmHistory = []

		self.output = {}
		self.output['ext'] = {}
		self.output['int'] = {}

		self.sub = None 
		self.activateInterface()
	
	def outputPipeline(self):
		self.output['ext']['locs'] = self.eventLocs
		self.output['ext']['markers'] = self.eventMarkers
		self.output['ext']['durations'] = self.eventDurations
	
	def detectEvents(self):
		
		
		self.eventLocs = []
		self.eventMarkers = []
		self.eventDurations = []

		duration = 0
		isHRGreater = False
		beatStartIndex = 0
		beatEndIndex = 0
		
		for i in range(0,self.beatHR.shape[0]):

			#print i, self.beatHR[i]
			if self.beatHR[i] > self.VFRate:
				
				if isHRGreater == False:
					isHRGreater = True
					beatStartIndex = i
					
				duration = duration + self.tachogram[i]
				#print "Count -> YES: HR > " + str(self.VFRate), duration
			else:
				if isHRGreater == True:
					isHRGreater = False
					beatEndIndex = i - 1
					
					if duration > self.VFTime:
						#print "VFIB EVENT DETECTED", duration, beatStartIndex, beatEndIndex
						self.eventLocs.append([beatStartIndex + 1, beatEndIndex + 1])
						self.eventDurations.append(duration)
						self.eventMarkers.append([self.rpeaks[beatStartIndex], self.rpeaks[beatEndIndex]])
						
						# Mechanism to prevent multiple alarm 
						if self.eventMarkers[-1][0] not in self.alarmHistory :
							self.alarmHistory.append(self.eventMarkers[-1][0])
							self.alarmHandle.publish(2,'Ventricular Fibrillation Alarm  (RED)',self.eventMarkers[-1])
					
					duration = 0
					#print "RESET"
	
		#print self.beatHR
		#print self.beatHR.shape
		#print self.tachogram.shape
		pass
		
	def onReceiveData(self,key,data):
		
		if key == 'beatclassification' or len(key) == 0 :
			print("Data Processing in VFIB events module....")
			#print key, data
			
			self.tachogram = np.array(data['ext']['rrintervals'])
			self.beatHR = np.array(data['ext']['beatHR'])
			self.rpeaks = np.array(data['int']['rpeaksLocS'])
						
			#print self.beatHR.shape, self.tachogram.shape, self.rpeaks.shape
			#print self.beatHR
			
			try:
				self.detectEvents()
				self.outputPipeline()
			except:
				self.output['ext']['locs'] = []
				self.output['ext']['markers'] = []
				self.output['ext']['durations'] = []
			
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
	url = u"com.component.arr.vfib.events"
	name = "vfibevents"
	label = "Ventricular Fibrillation and Flutter Events Classification"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = vFibEvents(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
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

		
		


		





	
