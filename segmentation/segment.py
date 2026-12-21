from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError
from threading import Timer

from segmentation.RingBuffer import RingBuffer
from segmentation.delineator import delineator

import sys,os,gc
import math

import numpy as np
import datetime as dt
from scipy import signal
from biosppy.signals import ecg as ecgLib

class segmentation():

	log = Logger();

	def __init__(self,session,inUrl,outUrl,id,pipelineKeys,label):
		
		self.log.info(label + ": Node is used by pipeline. Session : " + id)
		#print inUrl
		#print outUrl

		self.session = session
		self.id = id
		self.pipelineKeys = pipelineKeys
		self.label = label
		
		self.subUrl = inUrl
		self.pubUrl = outUrl

		self.segment = []
		self.segmentLength = 0

		self.segmentsC = 0

		self.segmentsSampleC = []
		self.segmentsDuration = []
		
		self.sampleOffset = 0
		self.durationOffset = 0

		self.sessionRPeaks = []
		self.rPeaks = []

		self.tachogram = []

		self.lastRPeak = 0
		self.lastSegmentChunk = []

		self.output = {"ext" : {}, "int" : {}}

		self.output["ext"]["signal"] = []
		self.output["int"]["signal"] = []
		
		self.output["ext"]["rpeaks"] = []
		self.output["ext"]["locS"] = []
		self.output["ext"]["locT"] = []
		
		self.output["int"]["qrswidths"] = []
		
		self.output["int"]["rpeaksLocS"] = []
		self.output["int"]["rpeaksLocT"] = []

		self.sub = None 
		if self.session is not None:
			self.activateInterface()
		
	def updateTrackers(self):
		
		self.segmentsSampleC.append(self.segmentLength)
		self.segmentsDuration.append(self.segmentLength / self.fs)
		self.segmentsC = self.segmentsC + 1

		self.sampleOffset = sum(np.array(self.segmentsSampleC)) - self.fs
		self.durationOffset = sum(np.array(self.segmentsDuration)) - 1

		self.lastRPeak = self.rpeaks[-1] if len(self.rpeaks) >= 1 else 0
		
		self.lastSegmentChunk = self.segment[int(-self.fs):]

	def outputRPeaks(self, rpeakLocs):

		#print self.sessionRPeaks
		
		# Compute the absolute locations of R-Peak
		# Sample and Time values. 
		locSExt = []
		locTExt = []

		for value in rpeakLocs:
			if (value + self.sampleOffset) not in self.sessionRPeaks:
				locSExt.append(value + self.sampleOffset * 1.0)
				locTExt.append(value/(self.fs * 1.0) + self.durationOffset)

		self.rpeaks = locTExt
		self.sessionRPeaks.extend(locSExt)

		if "rpeaks" in self.pipelineKeys : 
			self.output["ext"]["locS"] = list(locSExt)
			self.output["ext"]["locT"] = list(locTExt)
		
		self.output["int"]["rpeaksLocS"] = list(self.sessionRPeaks)
		self.output["int"]["rpeaksLocT"] = list([value/(self.fs * 1.0) for value in np.array(self.sessionRPeaks)])
			
		#print self.output["int"]["rpeaksLocT"]

	def outputQrsWidths(self, qrsWidths):

		self.output["int"]["qrswidths"] = [value/(self.fs * 1.0) for value in qrsWidths]


	def outputRRIntervals(self):
		
		rpeaks = self.rpeaks
		if self.segmentsC >= 1 :
			rpeaks = list(np.insert(rpeaks,0,self.lastRPeak))
		
		rrIntervals = list(np.diff(rpeaks))
		self.tachogram.extend(rrIntervals)

		if "rrintervals" in self.pipelineKeys:
			self.output["ext"]["signal"] = list(self.tachogram)

		self.output["int"]["signal"] = list(self.tachogram)
		
	def processSegmentSignal(self):

		self.segment = np.array(self.segment)
		self.segmentLength = self.segment.shape[0]

		if len(self.lastSegmentChunk) == int(self.fs) :
			self.segment = np.insert(self.segment, 0, self.lastSegmentChunk)
		
		try:
			rpeakLocs = []
			qrsWidths = []
			# if signal duration is more than equal to 20 seconds
			if self.segmentLength >= int(self.fs) * 20 and False:
				self.segFunc = delineator()
				res = self.segFunc.segmentSignal(self.segment)
				rpeakLocs = res[4]
				qrsWidths = res[5] - res[3]
			else: # if signal duration is less than 20 seconds, then apply Hamilton Segmentation
				#print self.segment
				res = ecgLib.hamilton_segmenter(signal = self.segment,sampling_rate = int(self.fs))
				rpeakLocs = list(res["rpeaks"])
				#print rpeakLocs
		except:
			rpeakLocs = []

		#print "Sample Offset", self.sampleOffset
		#print "Duration Offset", self.durationOffset

		self.outputRPeaks(rpeakLocs)
		self.outputQrsWidths(qrsWidths)
		self.outputRRIntervals()
		self.updateTrackers()
	
	def onReceiveData(self,key,data):
		
		try:
			self.fs = data.get("fs",360.0)
			
			leadType = data.get("channel_lead_type","eas")

			#if data.get("channel_lead_type") != None :
			data["ch1"] = [0 if x is None else x for x in data["ch1"]]
			data["ch2"] = [0 if x is None else x for x in data["ch2"]]
			data["ch3"] = [0 if x is None else x for x in data["ch3"]]

			if leadType == "eas" and ("ch2" in data) and ("ch3" in data):
				ES = np.array(data["ch3"]) - np.array(data["ch2"])
				AS = np.array(data["ch1"]) - np.array(data["ch2"])
				AE = np.array(data["ch1"]) - np.array(data["ch3"])
				self.segment = list(AE)
			else:
				self.segment = data["ch1"]
		
			self.processSegmentSignal()
		except: 
			pass
		
		#print "Segmentation Component Publish", self.output
		
		
		
		if len(self.pipelineKeys) > 0 :
			for key in self.pipelineKeys :
				self.session.publish(self.pubUrl,key,self.output)
		else:
			self.session.publish(self.pubUrl,"",self.output)

		self.segment = None
		self.output = {"ext": {}, "int": {}}
		data = None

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
	url = u"com.component.segmentation"
	name = "segmentation"
	label = "Segmentation"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKeys,mode):
		
		if mode == 1:
			self.instances[sessionId] = segmentation(self,inUrl,outUrl,sessionId,pipelineKeys,self.label)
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

		
		
if __name__ == "__main__":
	runner = ApplicationRunner(url=u"ws://127.0.0.1:8000/ws", realm=u"ospp-enine")
	runner.run(session)

		





	
