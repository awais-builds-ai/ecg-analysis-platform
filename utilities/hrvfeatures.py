from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError
from threading import Timer

import sys
import os
import gc

import pywt, math

import numpy as np
import datetime as dt
from pprint import pprint

import scipy as sp

class hrvFeatures():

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

		self.output = {}
		self.output['ext'] = {}
		self.output['int'] = {}

		self.sub = None
		self.activateInterface()

	def computeHRVFeatures(self,t_rr, x_rr, psd_method="Lomb", interpolate="linear"):

		res = {}

		if x_rr.shape[0] >= 5 :

			meanrr = np.mean(x_rr)
			rrvar = np.var(x_rr)
			# Time domain
			res["mean"] = meanrr # Mean
			res["stdrr"] = np.sqrt(rrvar) # Standard deviation
			res["rmssd"] = np.sqrt(1./(x_rr.shape[0] - 1)*np.sum(np.diff(x_rr)**2))

			stddiff = np.std(np.diff(x_rr))

			res["sdnn"] = stddiff # Standard deviation of differences of nearest RR-intervals

			res["SD1"] = np.sqrt(2)/2*stddiff
			res["SD2"] = np.sqrt(2*np.sqrt(rrvar)**2-1/2*stddiff**2)
			res["SD1_SD2"] = res["SD1"]/res["SD2"]

			# Spectral features
			if psd_method == "Lomb":
				freq = np.linspace(0.00001, 0.5, int(t_rr.shape[0]*2.5))
				P = []
				x_zm = x_rr - meanrr
				rrvar = np.var(x_rr)
				for f in freq:
					om = 2*np.pi*f
					tau = np.arctan2(np.sum(np.sin(2*om*t_rr)), np.sum(2*om*np.cos(2*om*t_rr)))
					P_cur = np.sum(x_zm*np.cos(om*(t_rr-tau)))**2/np.sum(np.cos(om*(t_rr-tau))**2)+\
							np.sum(x_zm*np.sin(om*(t_rr-tau)))**2/np.sum(np.sin(om*(t_rr-tau))**2)
					P_cur/=2*rrvar
					P.append(P_cur)
				PSD = np.array(P)
			else:
				t_rr_u = np.linspace(t_rr[0], t_rr[-1], t_rr.shape[0]*5)
				x_rru = sp.interpolate.interp1d(t_rr, x_rr-meanrr, kind=interpolate)(t_rr_u)
				dt = np.mean(np.diff(t_rr_u))
				freq = np.fft.fftfreq(x_rru.shape[0], dt)
				PSD = abs(np.fft.fft(x_rru))

			LFP = np.sum(PSD[(freq>=0.04)&(freq<0.15)]) # Power in the low frequency part
			HFP = np.sum(PSD[(freq>=0.15)&(freq<0.4)]) # Power in the high frequency part

			res["LFHF"] = LFP/HFP # Ratio of powers
			res["SPentr"] = sp.stats.entropy(PSD[(freq>=0.04)&(freq<0.4)]) # Spectral entropy
			res["DF"] = freq[(freq>=0.04)&(freq<0.4)][np.argmax(PSD[(freq>=0.04)&(freq<0.4)])] # Dominant frequency

		return res

	def onReceiveData(self,key,data):

		if key == 'rrintervals' or len(key) == 0:

			try:
				self.output['ext']['features'] = self.computeHRVFeatures(np.array(data['int']['rpeaksLocT'])[1:],np.array(data['int']['signal']))
			except:
				self.output['ext']['features'] = {}

			#print self.label + ": " , key
			#print self.label + ": " , value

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
	url = u"com.component.hrvfeatures"
	name = "computehrvfeatures"
	label = "HRV Features Computer"

	def notifyController(self):
		self.call(self.connectUrl,self.url,self.name)

	def onServiceRequest(self,sessionId,inUrl,outUrl,pipelineKey,mode):

		if mode == 1:
			self.instances[sessionId] = hrvFeatures(self,inUrl,outUrl,sessionId,pipelineKey,self.label)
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
