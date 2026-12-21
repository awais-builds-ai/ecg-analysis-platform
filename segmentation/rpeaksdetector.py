from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError
from threading import Timer

from segmentation.RingBuffer import RingBuffer
from segmentation.delineator import delineator

import sys, os , gc
import pywt, math

import numpy as np
import datetime as dt
from scipy import signal
from biosppy.signals import ecg as ecgLib

class rpeaksDetector():

	log = Logger();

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

		self.pSamples = []
		self.pDuration = []
		self.pChunks = 0
		self.chunkLength = 0
		self.chunkData = []

		self.rPeaksHist = []
		self.channelDataHist = []

		self.fs = 360.0

		self.segFunc = delineator()
		

		self.sub = None 
		self.activateInterface()



	def filterRPeakLocations(self, rpeakLocs):
		output = {}
		sampleOffset = sum(np.array(self.pSamples))
		durationOffset = sum(np.array(self.pDuration))

		if self.pChunks >= 1:
			sampleOffset = sampleOffset - 360 * self.pChunks
			durationOffset = durationOffset - 1 * self.pChunks

		rpeaks = []
		#print self.rPeaksHist
		for value in rpeakLocs:
			if value <= 360 and self.pChunks >= 1:
			   #print value
			   #print value + sampleOffset
				if (value + sampleOffset) not in self.rPeaksHist:
					rpeaks.append(value)
			else:
				rpeaks.append(value)

		rpeaks = np.array(rpeaks)
		locSExt = [value + sampleOffset for value in rpeaks]
		locTExt = [round(value, 3) + durationOffset for value in (rpeaks / self.fs)]

		self.rPeaksHist.extend(locSExt)
		rpeaks = np.array(self.rPeaksHist)
		locTInt = [round(value,3) for value in (rpeaks / self.fs)]

		output['locSExt'] = locSExt
		output['locTExt'] = locTExt
		output['locTInt'] = locTInt
		return output

	def publishOutput(self,rpeakLocs):
		
		output = {}
		output = {}
		output['ext'] = {}
		output['int'] = {}

		
		try:
			res = self.filterRPeakLocations(rpeakLocs)
			output['ext']['locS'] = res['locSExt']
			output['int']['rpeaksLocS'] = res['locSExt']
			output['ext']['locT'] = res['locTExt']
			output['int']['rpeaksLocT'] = res['locTInt']
			self.updateStats()
		except:
			output['ext']['locS'] = []
			output['int']['rpeaksLocS'] = []
			output['ext']['locT'] = []
			output['int']['rpeaksLocT'] = []

		self.session.publish(self.pubUrl,self.pipelineKey,output)

	def updateStats(self):

		self.pSamples.append(self.chunkLength)
		self.pDuration.append( self.chunkLength / self.fs)
		self.pChunks = self.pChunks + 1

		self.channelDataHist = self.chunkData[-360:]

	def detectRPeaks(self,signal):

		try:
			signal = np.array(signal)
			if len(self.channelDataHist) == 360 :
				signal = np.insert(signal, 0, self.channelDataHist)

			#res = ecgLib.ssf_segmenter(signal, self.fs, threshold = 200, before = 0.07, after = 0.07)
			res = ecgLib.hamilton_segmenter(signal = signal,sampling_rate = self.fs)
			#res = self.segFunc.segmentSignal(signal)
			
			rpeaks = res['rpeaks']
			
			self.chunkData = signal
			self.chunkLength = len(signal)
		except:
			rpeaks = []

		self.publishOutput(rpeaks)

	def onReceiveData(self,key,data):

		
		leadType = data.get('channel_lead_type','eas')

		if leadType == 'eas' and ('ch2' in data) and ('ch3' in data) :
			ES = np.array(data['ch3']) - np.array(data['ch2'])
			AS = np.array(data['ch1']) - np.array(data['ch2'])
			AE = np.array(data['ch1']) - np.array(data['ch3'])
			signal = list(AE)
		else:
			signal = data['ch1']

		#print self.label + ": " , key
		#print self.label + ": " , value
		
		self.detectRPeaks(signal)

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
	connectUrl = "com.component.connect"
	url = "com.component.rpeaks"
	name = "detectrpeaks"
	label = "R-Peaks Detector"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = rpeaksDetector(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
			return 1

		elif mode == 0:
			self.instances[sessionId].deactivateInterface()
			del self.instances[sessionId]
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


		
		


		





	