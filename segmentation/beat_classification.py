from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner

import gc

import numpy as np
import datetime as dt

class beatClassification():

	log = Logger();

	# Classify Beats into Four Types 
	# 0 - Normal Beat
	# 1 - Ventricular Beat
	# 2 - Supraventricular Beat
	# 3 - Premature Ventricular Contraction Beat
	# 4 - Artefact

	def __init__(self,session,inUrl,outUrl,id,pipelineKey,label):
		
		self.log.info(label + ": Node is used by pipeline. Session : " + id)
		#print inUrl
		#print outUrl

		self.session = session
		self.id = id
		self.pipelineKey = pipelineKey
		self.label = label
		
		self.subUrl = inUrl
		self.pubUrl = outUrl

		# Configuration Thresholds
		self.qrsWidthThreshold = 0.110
		self.prematurity = 0.6

		self.offset = 0
		self.beatsCount = 0
		self.peaksCount = 0

		self.tachogram = []
		self.rpeaks = []
		self.qrsWidths = []

		self.eventMarkers = []
		self.ecgMarkers = []
		
		self.continousFlag = False   # This flag is set to TRUE automatically when continous data is sent

		self.output1 = {}
		self.output1['ext'] = {}
		self.output1['int'] = {}

		self.output2 = {}
		self.output2['ext'] = {}
		self.output2['int'] = {}

		self.beatLabels = []
		self.beatHR = []

		self.sub = None 
		self.activateInterface()

	def detectPvcEvents(self,RR1,RR2,RR3):

		# For Detecting Isolated Premature Ventricular Events
		if( ((1.15 * RR2) < RR1) and ((1.15 * RR2) < RR3) ):
			return True

		#if( (abs(RR1 - RR2) < 0.3 ) and ( (RR1 < 0.8) and (RR2 < 0.8) and (RR3 > 1.2 * ((RR1 + RR2)/2.0)) ) ): 
			#return True

		#if( (abs(RR2 - RR3) < 0.3 ) and ( (RR2 < 0.8) and (RR3 < 0.8) and (RR1 > 1.2 * ((RR2 + RR3)/2.0)) ) ): 
			#return True

		return False
		
	def outputPipeline1(self):
		self.output1['ext']['beatlabels'] = self.beatLabels
		self.output1['ext']['beatHR'] = self.beatHR
		self.output1['ext']['rrintervals'] = list(self.tachogram)
	
		self.output1['int']['rpeaksLocS'] = list(self.rpeaks)

	# PVC Events Pipeline Output
	def outputPipeline2(self):

		#print self.eventMarkers
		self.output2['ext']['locs'] = self.eventMarkers
		self.output2['int']['locs'] = self.eventMarkers

		self.ecgMarkers = []
		for value in self.eventMarkers:
			self.ecgMarkers.append([self.rpeaks[value - 1], self.rpeaks[value]])

		self.output2['ext']['markers'] = self.ecgMarkers
		self.output2['int']['markers'] = self.ecgMarkers


	# Checking PVC Beats everytime.
	def detectPvcBeats(self, tachogram):
		
		self.eventMarkers = []
		for i in range(1, tachogram.shape[0] - 1):
			if self.detectPvcEvents(tachogram[i - 1],tachogram[i], tachogram[i + 1]):
				self.eventMarkers.append(i + 1)
				self.beatLabels[i] = 3

	# Label each RR-Interval Beat Type
	# Compute Heart Rate for each Beat Type
	def processRRIntervals(self,rrIntervals):
		
		HR = 60 if self.continousFlag == False else self.beatHR[-1]

		for i in range(0,rrIntervals.shape[0]):

			beatType = 0       #Normal Beat
			#Classify Beat as Artefact
			if rrIntervals[i] <= 0.2:
				beatType = 4   #Artefact Beat

			#Classify Beat as Ventricular or Supraventricular Beat
			if rrIntervals[i] < self.prematurity:

				if self.qrsWidths.shape[0] > 0:
					if self.qrsWidths[i] > self.qrsWidthThreshold:
						beatType = 1    #Ventricular Beat
					else:
						beatType = 2	#Supraventricular Beat
				else:
					beatType = 1        #Ventricular Beat

			self.beatLabels.append(beatType)
			
			if i >= 1 or self.continousFlag == True:
				if self.beatLabels[-1] == 0 and self.beatLabels[-2] == 0:
					HR = HR + 0.5 * ( (60 / rrIntervals[i]) - HR )

			self.beatHR.append(HR)

	def updateTrackers(self):

		self.beatsCount = self.tachogram.shape[0]
		self.peaksCount = self.rpeaks.shape[0]

		if self.beatsCount >= 2 :
			self.continousFlag = True
			self.offset = self.beatsCount - 2

		#print "Beats Count", self.beatsCount
		#print "Peaks Count", self.peaksCount


	def onReceiveData(self,key,data):
		
		if key == 'rrintervals' or len(key) == 0 :
			
			print("Data Processing in Beat Classification module....")
			#print key, data

			self.tachogram = np.array(data['int']['signal'])
			self.qrsWidths = np.array(data['int']['qrswidths'])
			self.rpeaks = np.array(data['int']['rpeaksLocS'])

			self.processRRIntervals(self.tachogram[self.beatsCount : ])
			self.detectPvcBeats(self.tachogram)

			self.outputPipeline1()
			self.outputPipeline2()

			self.updateTrackers()
			
			for key in self.pipelineKey :
				if key == 'beatclassification':
					self.session.publish(self.pubUrl,key,self.output1)
				else:
					self.session.publish(self.pubUrl,key,self.output2)
		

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
	url = u"com.component.beat.classification"
	name = "beatclassification"
	label = "Beat Classification"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = beatClassification(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
			return 1

		elif mode == 0:
			
			self.instances[sessionId].deactivateInterface()
			self.instances[sessionId] = None
			self.instances.pop(sessionId)
			gc.collect()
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

		
		


		





	
