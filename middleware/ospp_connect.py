from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger
from autobahn.twisted.util import sleep

import json
import numpy as np

class ProcessRecordingUsingOSPP:
	
	openSessionUrl = u"com.ospp.session.open"
	closeSessionUrl = u"com.ospp.session.close"
	
	def __init__(self, session, segmentId, pipelineKeys, dbHandle = None, sendNotification = None, callback = None, key = -1):
		
		self.session = session
		self.session.manageSegmentToProcessQueue(segmentId, 0)
		
		self.key = key
		self.callback = callback
		
		self.sendNotification = sendNotification
	
		#Set the pipeline keys
		self.pipelineKeys = pipelineKeys
		
		# Database Handle
		self.dbApi = dbHandle
		
		# Extract Segment
		self.segment = self.dbApi.findRecordingSegmentInfoById(segmentId)
		nickName = self.dbApi.findPatientNickNameById(self.segment["patient_id"])
		
		self.samplingFrequency = self.segment["sampling_frequency"]
		self.patientId = nickName
		
		self.outputUrl = ""
		self.streamUrl = ""
		self.configUrl = ""
		self.sessionId = ""
		
		self.openSession()
	
	@inlineCallbacks
	def openSession(self):
		
		sessionRequest = {}
		sessionRequest["pipeline_keys"] = self.pipelineKeys
		if self.patientId != None:
			sessionRequest["patient_id"] = self.patientId
		if self.samplingFrequency != None :
			sessionRequest ["sampling_frequency"] = self.samplingFrequency
		
		sessionRequest["stream_mode"] = 1
		sessionRequest["data_type"] = 1

		#print sessionRequest
		
		response = yield self.session.call(self.openSessionUrl, sessionRequest )
		
		if response["status"]["result_code"] == 100 :
			self.configUrl = response["config"]["url"]
			self.configUrlSub = yield self.session.subscribe(self.onReceiveConfig, self.configUrl)
		else:
			print(response)

	@inlineCallbacks
	def onReceiveConfig(self,config):
		self.configUrlSub.unsubscribe()
		
		if config["status"]["resultCode"] == 1 :
			self.outputUrl = config["config"]["outputUrl"]
			self.sessionId = config["config"]["sessionId"]
			self.streamUrl = config["config"]["streamUrl"]
			
			self.outputSub = yield self.session.subscribe(self.onReceiveResults, self.outputUrl)
			self.sendData()
		else:
			print(config)

	@inlineCallbacks
	def sendData(self):
		
		yield self.session.publish(self.streamUrl, {"segment_id": self.segment["id"] })
		
		# Send the Request Submitted Notification
		message = "<strong> Notification : </strong>  The pipeline analysis request for " + self.segment["identifier"] + " is being processed now. "
		payload = {}
		payload["data_source"] = self.segment["source"]
		payload["sampling_frequency"] = self.segment["sampling_frequency"]
		self.sendNotification(1, 101, message, payload, True, 3000)
	
	def onReceiveResults(self, results):
		
		self.outputSub.unsubscribe()
		
		# Send the Results Recieved and Updated Notification
		message = "<strong> Notification : </strong> The analysis for " + self.segment["identifier"] + " has been completed and updated in database."
		payload = {}
		payload["segment_id"] = self.segment["id"]
		self.sendNotification(1, 100, message, payload, False, 0)
		
		self.segment = None
		self.closeSession()

	@inlineCallbacks
	def closeSession(self) :
		response = yield self.session.call(self.closeSessionUrl, self.sessionId)
		#print response

		self.callback(self.key)
