from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from autobahn.twisted.util import sleep
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.wamp.exception import ApplicationError

from middleware.database_interface.database_api import DatabaseAPI

import datetime as dt
import time
import json
import numpy as np

class osppSession():
	
	log = Logger()
	
	#Global Constants
	
	pipeConnectUrl = u"com.pipeline.connect"
	pipeDisconnectUrl = u"com.pipeline.disconnect"
	baseConfigUrl = u"com.ospp.session.config.url."
	baseInputUrl = u"com.ospp.session.input."
	baseOutputUrl =  u"com.ospp.session.output."
	basePipelineSetupFinishUrl = u"com.ospp.session.pipeline.setup.complete."
	
	shutdownUrl = u"com.ospp.session.shutdown"
	
	# Output Envelope Keys
	timeKey = 'processing_time'
	requestIdKey = 'request_id'
	
	validKeys = ['ch1','ch2','ch3','start_time_stamp','end_time_stamp','data_type','pain_start_marker','pain_end_marker','request_id','channel_lead_type']
	requiredKeys = ['ch1','ch2','ch3']
	
	def __init__(self,data, configData):

		self.session = data['session']
		
		self.dbApi = DatabaseAPI(configData)
		
		self.sessionId = data['session_id']
		self.configUrl = self.baseConfigUrl + self.sessionId
		self.streamUrl = self.baseInputUrl + self.sessionId
		self.outputUrl = self.baseOutputUrl + self.sessionId
		self.pipelineSetupFinishAlertUrl = self.basePipelineSetupFinishUrl + self.sessionId
		
		self.pipelineKeys = data['pipeline_keys']
		self.patientId = data['patient_id']
		self.samplingFrequency = data['fs']
		self.streamMode = data['stream_mode']
		
		self.inSub = None
		self.outSubs = []
		self.pipeSetupSub = None
		
		self.log.info("OSPP Session is active. Session : " + self.sessionId)
		self.log.info("OSPP Session: pipeline keys => " + str(self.pipelineKeys))
		
		self.connectPipeline()

	
	def currentTimeStamp(self):
		return dt.datetime.strftime(dt.datetime.now(),'%Y-%m-%d %H:%M:%S')
	
	def getChannelRecording(self, segmentId , recordType, source):
		
		data = {'ch1':[], 'ch2':[], 'ch3':[], 'channel_lead_type': 'eas' }
		
		recording = self.dbApi.getRecordingSegment(segmentId, recordType, source)
		ch1 = json.loads(recording['ch1'])
		ch2 = json.loads(recording['ch2'])
		ch3 = json.loads(recording['ch3'])
		
		if source == 1 or source == 2:
			data['ch1'] = ch1      # A
			data['ch2'] = ch2      # S
			data['ch3'] = ch3		# E
		elif source == 3 or source == 5 :
			data['ch1'] = ch1      # A
			data['ch2'] = ch3      # S
			data['ch3'] = ch2      # E
		elif source == 4:
			data['ch1'] = ch2     # AE Lead as channel 1
			data['ch2'] = ch3     # AS Lead as channel 2
			data['ch3'] = list(np.array(ch3) - np.array(ch2))  # ES Lead as channel 3
			data['channel_lead_type'] = "standard"
		
		return data
	
	def saveOutput(self):
	
		data = {}
		data['pipeline_keys'] = self.pipelineKeys
		data['analysis_results'] = self.output
		
		matches = self.dbApi.findAnalysisResultsByIdentifierId(self.segment['id'])
		
		if matches is None:
			# Add the analysis results
			print("Adding the analysis result into database...")
			self.dbApi.insertAnalysisResults(self.segment['id'], data, self.segment['source'])
			print("Updating the Recording Segment Processed Status...")
			self.dbApi.updateRecordingSegmentProcessedStatus(self.segment['id'], 1)
		else:
			# Update the analysis results
			print("Updating the analysis result into database..")
			self.dbApi.updateAnalysisResults(self.segment['id'], data)
			print("Updating the Recording Segment Processed Status...")
			self.dbApi.updateRecordingSegmentProcessedStatus(self.segment['id'], 1)
	
	def publishOnOutputUrl(self, resultCode, resultMsg, completed , save = False):

		self.output['status']['result_code'] = resultCode
		self.output['status']['result_msg'] = resultMsg
		self.output['completed'] = completed
		self.output['time_stamp'] = self.currentTimeStamp()
		self.output['results'][self.timeKey] = time.time() - self.t1
		
		if save == True:
			self.saveOutput()
		
		self.session.publish(self.outputUrl,self.output)
	
	def publishToPipelineNetwork(self, data):
		self.session.publish(self.systemInUrl,"",data)
	
	def OnReceiveInput(self,data):
		
		self.log.info("OSPP Session: Receiving Input data .... , Session : " + self.sessionId)
		self.t1 = time.time()
		
		# Init the output so multiple requests for same session don't overlap
		self.output = {'sessionId': self.sessionId, 'patient_id' : self.patientId, 'status': {}, 'results': {}}
		
		#print "OSPP Session: Input ",data
		
		dataKeys = list(data.keys())
			
		if self.requestIdKey in dataKeys:
			self.output[self.requestIdKey] = data[self.requestIdKey]
		
		# check stream Mode
		
		if self.streamMode == 1:
		
			if 'segment_id' not in dataKeys:
				self.publishOnOutputUrl(104,'Segment ID missing in Streaming Data', False)
				return
			
			self.segment = self.dbApi.findRecordingSegmentInfoById(data['segment_id'])
			data = self.getChannelRecording(self.segment['id'], self.segment['type'], self.segment['source'])
			data['fs'] = self.segment['sampling_frequency']
	
		elif self.streamMode == 0:

			if not set(dataKeys).issubset(set(self.validKeys)):
				self.publishOnOutputUrl(101, 'Invalid Keys in Streaming Data', False)
				return
			
			if not (set(self.requiredKeys).difference(set(dataKeys)) == set([])):
				self.publishOnOutputUrl(102, 'Channel Data is missing; ' + str(list(set(self.requiredKeys).difference(set(dataKeys)))), False )
				return
		
			if len(data['ch1']) == 0 or len(data['ch2']) == 0 or len(data['ch3']) == 0:
				self.publishOnOutputUrl(103, 'Empty channel(s) Found (Ch1/Ch2/Ch3)', False)
				return
			
			data['fs'] = self.samplingFrequency
				
		## end of IF

		self.publishToPipelineNetwork(data)

	def OnReceiveResults(self,key,data):
	
		#print "OSPP Session: Key ", key
		#print "OSPP Session: Results ", data
		if key in self.pipelineKeys:
		
			trigger = True
			self.output['results'][key] = data['ext']
		
			#print self.output
			#print self.pipelineKeys
			
			for key in self.pipelineKeys:
				if key not in self.output['results'].keys():
					trigger = False
		
			if trigger:
				self.log.info("OSPP Session: Sending Results Back .... , Session : " + self.sessionId)
				self.publishOnOutputUrl(100, "Success", True, save = True)


	@inlineCallbacks
	def onPipelineSetupComplete(self,systemInUrl,systemOutUrls,activeNodes):
		
		self.systemInUrl = systemInUrl
		self.activeNodes = activeNodes
		
		self.inSub = yield self.session.subscribe(self.OnReceiveInput,self.streamUrl)
		for url in systemOutUrls:
			#print url
			sub = yield self.session.subscribe(self.OnReceiveResults,url)
			self.outSubs.append(sub)
		
		yield sleep(0.5)
		
		config = {'status':{},'config':{}}
		
		config['config'] = {'sessionId':self.sessionId,'streamUrl':self.streamUrl,'outputUrl':self.outputUrl}
		config['status']['resultCode'] = 1
		config['status']['resultMsg'] = "Configuration has been successful."
		config['timeStamp'] = self.currentTimeStamp()
		
		self.session.publish(self.configUrl,config)
		self.log.info("OSPP Session: Sending config information. Session: " + self.sessionId)

	@inlineCallbacks
	def connectPipeline(self):
		
		self.pipeSetupSub = yield self.session.subscribe(self.onPipelineSetupComplete,self.pipelineSetupFinishAlertUrl)
			
		self.log.info("OSPP Session: Connecting to pipeline.. Session : " + self.sessionId)
		self.response = yield self.session.call(self.pipeConnectUrl,self.sessionId,self.pipelineKeys)
		
	@inlineCallbacks
	def disconnectPipeline(self):
		
		self.log.info("OSPP Session: Disconnecting from pipeline.. Session : " + self.sessionId)
		yield self.session.call(self.pipeDisconnectUrl,self.sessionId,self.activeNodes)
		self.log.info("OSPP Session: Pipeline has been disconnected. Session : " + self.sessionId)
	
	def closeSession(self):
		
		self.inSub.unsubscribe()
		self.pipeSetupSub.unsubscribe()
		
		for sub in self.outSubs:
			sub.unsubscribe()
		
		self.disconnectPipeline()
		self.log.info("OSPP Session: Session has been closed. Session : " + self.sessionId)
