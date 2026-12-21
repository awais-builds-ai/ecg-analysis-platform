from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError
from threading import Timer

import sys,os,gc
import pywt, math, time

import numpy as np
import datetime as dt


# Compression Module : Module being used for compression of the ECG signal using wavelet transforms. 

class compression():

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

		self.sub = None 
		self.activateInterface()

	def publishOutput(self,signal):
		
		output = {}
		output['ext'] = {}
		output['int'] = {}
		output['ext']['signal'] = signal.tolist()
		self.session.publish(self.pubUrl, self.pipelineKey, output)

	def compressEcgSignal(self,signal,wavelet,cascading):

		cA1 = signal
		for i in range(cascading):
			cA1,cD1 = pywt.dwt(cA1,wavelet)

		self.publishOutput(cA1)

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
		#print self.label + ": " , data
		
		self.compressEcgSignal(signal,'db1',2)
		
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
	url = u"com.component.compression"
	name = "compress"
	label = "Compression"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):
		
		if mode == 1:
			self.instances[sessionId] = compression(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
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



		
		


		





	
