from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError
from threading import Timer

import sys,os,gc

import pywt, math

import numpy as np
import datetime as dt

from utilities.alarm import alarm

class afibEvents():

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

		self.beatsCount = 0
		self.peaksCount = 0
		
		self.tachogram = []
		self.rpeaks = []
		
		
		self.eventMarkersSession = []
		self.eventMarkers = []
		self.ecgMarkers = []

		self.offset = 0
		
		self.winCount = 0

		self.windowSize = 64
		self.threshold = 52

		self.winStart = 0
		self.winEnd = self.windowSize

		self.output = {}
		self.output['ext'] = {}
		self.output['int'] = {}

		self.sub = None 
		self.activateInterface()


	def outputAFIBEventLocs(self, rrIntervals):

		self.eventMarkers = []
		while (rrIntervals.shape[0] - self.winStart) >= self.windowSize :

			RR = np.array(rrIntervals[self.winStart:self.winEnd:1])
			gridBlockSize = 25.0

			dRR = np.diff(RR)
			RR = np.array(RR[1:RR.shape[0]])

			RR = RR * 1000.0 
			dRR = dRR * 1000.0 

			xMin = np.min(RR)
			xMax = np.max(RR)
			xBlocks = int(math.ceil((xMax - xMin) / gridBlockSize))

			yMin = np.min(dRR)
			yMax = np.max(dRR)
			yBlocks = int(math.ceil((yMax - yMin) / gridBlockSize))

			grid2D = np.zeros((xBlocks, yBlocks))

			indices = np.argsort(RR)
			xAxisBP = []
			yAxisBP = []
		
			for index in indices : 

				x = 1 if RR[index] == xMin else int( math.ceil ( (RR[index] - xMin) / gridBlockSize ) )
				y = 1 if dRR[index] == yMin else int( math.ceil ( (dRR[index] - yMin) / gridBlockSize ))

				grid2D[x - 1][y - 1] = grid2D[x - 1][y - 1] + 1

				if (math.ceil(RR[index] - xMin) % gridBlockSize) == 0.0 and RR[index] != xMin:
					xAxisBP.append([x,y])
				elif (math.ceil(dRR[index] - yMin) % gridBlockSize) == 0.0 and dRR[index] != yMin:
					yAxisBP.append([x,y])

			for point in yAxisBP:
				xCord = point[0]
				yCord = point[1]
				if yCord != yBlocks:
					if grid2D[xCord - 1][yCord] >= 1 :
						grid2D[xCord - 1][yCord] =  grid2D[xCord - 1][yCord] + 1
						grid2D[xCord - 1][yCord - 1] = grid2D[xCord - 1][yCord - 1] - 1
	  
			for point in xAxisBP:
				xCord = point[0]
				yCord = point[1]
				if xCord != xBlocks:
					if grid2D[xCord][yCord - 1] >= 1 :
						grid2D[xCord][yCord - 1] =  grid2D[xCord][yCord - 1] + 1
						grid2D[xCord - 1][yCord - 1] = grid2D[xCord - 1][yCord - 1] - 1

			NEC = np.sum(grid2D >= 1)  

			if NEC > self.threshold : 
				self.eventMarkers.append(self.offset)
				self.alarmHandle.publish(2,'Atrial Fibrillation Event Alarm (Red)',[self.rpeaks[self.eventMarkers[-1]], self.rpeaks[self.eventMarkers[-1] + self.windowSize - 1]])

			self.winCount = self.winCount + 1
			#print "Window : ", self.winCount , NEC , self.winStart, self.winEnd, NEC > self.threshold
	
			self.winStart = self.winStart + self.windowSize
			self.winEnd = self.winEnd + self.windowSize
			self.offset = self.offset + self.windowSize

		self.eventMarkersSession.extend(self.eventMarkers)
		self.output['ext']['locs'] = self.eventMarkersSession
		self.output['int']['locs'] = self.eventMarkers

	def outputEventLocsECGMarker(self):

		for value in self.eventMarkers:
			#print value
			self.ecgMarkers.append([self.rpeaks[value], self.rpeaks[value + self.windowSize - 1]])
		
		self.output['ext']['markers'] = self.ecgMarkers
		self.output['int']['markers'] = self.ecgMarkers
	
	
	def updateTrackers(self):

		self.beatsCount = self.tachogram.shape[0]
		self.peaksCount = self.rpeaks.shape[0]

		self.winStart = 0
		self.winEnd = self.windowSize

		print("Beats Count", self.beatsCount)
		print("Peaks Count", self.peaksCount)
		print("Offset", self.offset)

	
	def onReceiveData(self,key,data):
		
		if key == 'rrintervals' or len(key) == 0 :
			try:
				print("Data Processing in AFIB events module")
				self.tachogram = np.array(data['int']['signal'])
				
				self.rpeaks = np.array(data['int']['rpeaksLocS'])
				
				self.outputAFIBEventLocs(self.tachogram[self.offset:])
				self.outputEventLocsECGMarker()
	
				self.updateTrackers()
			except:
				self.output['ext']['locs'] = []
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
	url = u"com.component.arr.afib.events"
	name = "afibevents"
	label = "Atrial Fibrial Events Classification"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = afibEvents(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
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




		
		


		





	
