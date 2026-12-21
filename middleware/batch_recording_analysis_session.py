from configuration.settings import database_settings
from twisted.internet.defer import inlineCallbacks
from autobahn.twisted.wamp import ApplicationSession

from middleware.database_interface.database_api import DatabaseAPI
from middleware.ospp_connect import ProcessRecordingUsingOSPP

import json, os

class BatchRecordingAnalysisSession(ApplicationSession):

	dbHandle = None
	configData = None
	basePath =  os.path.dirname(__file__)
	
	pipelineKeys =  ["rpeaks", "rrintervals", "hrvfeatures", "afibevents", "beatclassification", "vfibevents", "vtachvrytevents", "svtachevents", "bradevents", "extachsebradevents", "pausasysevents"]
	
	recordingSegments = []
	segmentsToProcessCount = 0
	index = 0
	
	def setAppConfigData(self):

		self.configData = database_settings()


	def setDBHandle(self):
		self.dbHandle = DatabaseAPI(self.configData)
	
	def isScriptRunning(self):
		status = self.dbHandle.checkScriptStatus(2)
		return status["running"] != 0
	
	def initSetup(self):
	
		print("Setting App Config Data...")
		self.setAppConfigData()
		print("Setting DB Handle...")
		self.setDBHandle()
	

	def getUnProcessedRecordings(self):
		self.recordingSegments = self.dbHandle.getUnprocessedRecordingSegmentsList(1)
		self.segmentsToProcessCount = len(self.recordingSegments)
		print("Found Records ", self.segmentsToProcessCount, "To process...", sep = " ")
		if self.segmentsToProcessCount == 0:
			print("No records to process")
			self.terminate()
	
	def startProcessing(self):
		self.recordingSegment = self.recordingSegments[self.index]
		print("----------------------------------")
		print(self.index, "Going to process...", self.recordingSegment["id"], self.recordingSegment["identifier"], sep = " ")
		ProcessRecordingUsingOSPP(self, self.recordingSegment["id"], self.pipelineKeys, dbHandle = self.dbHandle, sendNotification = self.publishSystemNotification, callback = self.nextRecordingSegment, key = self.index)
	
	def nextRecordingSegment(self, key):
		print("Record with index", key, "has been processed...", sep = " ")
		self.index = key + 1
		print("Next Record with index ", key + 1, "should be processed", sep = " ")
		# if we have processed all of the records...
		if self.index >= self.segmentsToProcessCount:
			print("All records are processed", "Bye Bye....", sep = " ")
			self.terminate()
			return

		# Again do a call to process the next record
		self.startProcessing()
	
	def manageSegmentToProcessQueue(self, segmentId, mode):
		pass
	
	def publishSystemNotification(self, type, code,  message, payload, timeout, timeoutValue):
		print(message)
	
	def onJoin(self, details):

		print("Script has joined the WAMP network")
		self.initSetup()
		
		if self.isScriptRunning():
			print("Script is already running.. We are sorry for inconvenience...")
			self.kill()
			return
		
		self.dbHandle.updateScriptStatus(2, running = 1)
		
		self.getUnProcessedRecordings()
		self.startProcessing()

	def onLeave(self, details):
		print("Script is leaving the WAMP network")
		self.terminate()

	def terminate(self):
		self.dbHandle.updateScriptStatus(2, running = 0)
		self.dbHandle.connection.close()
		self.kill()

	def kill(self):
		os._exit(2020)

		
		
