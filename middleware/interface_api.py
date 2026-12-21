import re
from configuration.settings import ROOT, database_settings
from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger
from autobahn.twisted.wamp import ApplicationSession
from autobahn.twisted.wamp import ApplicationRunner
from autobahn.twisted.util import sleep


from middleware.database_interface.database_api import DatabaseAPI
from middleware.ospp_connect import ProcessRecordingUsingOSPP
from middleware.alarm import alarm
import json, time, numpy as np, string, os , datetime as dt, gc, random, shutil
from threading import Timer

import gc

class UInterfaceAPISession():
	log = Logger()

	activePipelineKeys =  ["rpeaks", "rrintervals", "hrvfeatures", "afibevents", "beatclassification", "vfibevents", "vtachvrytevents", "svtachevents", "bradevents", "extachsebradevents", "pausasysevents"]
	invisibleKeys = ["rpeaks", "rrintervals","beatclassification"]
	
	keyToNameMap = {"rpeaks": "R-Peaks", "rrintervals":"Tachogram","hrvfeatures":"HeartRate Variability Features","afibevents": "Atrial Fibrillation", "vfibevents":"Ventricular Fibrillation", "vtachvrytevents": "Ventricular Tachycardia and Rhythm", "svtachevents":"Supraventricular Tachycardia","bradevents":"Bradycardia", "extachsebradevents":"Extreme Tachycardia and Severe Bradycardia","pausasysevents":"Pause and Asystole", "beatclassification":"Beat Classification"}
	
	def __init__(self, session, sessionId, userInfo, dbHandle):
		
		self.sessionId = str(sessionId)

		self.logMessage("Firing up engine for UI API functions.")
		self.dbApi = dbHandle
		
		self.logMessage("Connected to the Database")
		self.session = session
		self.userInfo = userInfo
		
		self.accessList = self.dbApi.getLocationAccessControlFor(self.userInfo["user_group"])
		
		self.osppConnections = {}
		self.connectionCount = 0
		
		self.latestRTS =  time.mktime(dt.datetime.utcnow().timetuple())
		
		self.launchInterface()
	
	
	@inlineCallbacks
	def launchInterface(self):
		
		self.keys = [
					 "fetch_locations",
					 "fetch_patients",
					 "fetch_patient_recording_segments",
					 "fetch_patient_recording_segment_analysis",
					 "fetch_record_streaming_frame",
					 "pipeline_analysis_request",
					 "fetch_upload_requests_history",
					 "fetch_upload_request_detail",
					 "import_file_request"
		]

		self.requestUrl = u"com.uri.api.request." + self.sessionId
		self.responseUrl = u"com.uri.api.response." + self.sessionId
		self.notificationUrl = u"com.uri.api.notifications." + self.sessionId
		
		self.funcMapTable = {}
		self.funcMapTable[self.keys[0]] = self.fetchLocations
		self.funcMapTable[self.keys[1]] = self.fetchPatients
		self.funcMapTable[self.keys[2]] = self.fetchPatientRecordingSegments
		self.funcMapTable[self.keys[3]] = self.fetchPatientRecordingSegmentAnalysis
		self.funcMapTable[self.keys[4]] = self.fetchRecordStreamingFrame
		self.funcMapTable[self.keys[5]] = self.pipelineAnalysisRequest
		self.funcMapTable[self.keys[6]] = self.fetchUploadRequestsHistory
		self.funcMapTable[self.keys[7]] = self.fetchUploadRequestDetail
		self.funcMapTable[self.keys[8]] = self.createImportFileRequest
	
		self.launchService = yield self.session.subscribe(self.onReceiveRequest, self.requestUrl)
		self.logMessage("Engine Launch Completed")

	def onReceiveRequest(self, key, payload, requestId):
		self.latestRTS =  time.mktime(dt.datetime.utcnow().timetuple())
		if key in self.keys:
			self.funcMapTable[key](key, payload, requestId)

	def validateAccess(self, locationId):
		if locationId in self.accessList:
			return True
		else:
			return False

	def fetchLocations(self, key, payload, requestId):
		locations = list(filter(lambda x : x["id"] in self.accessList, list(self.dbApi.getSubjectLocations())))
		
		self.session.publish(self.responseUrl + "." + requestId, "locations", {"locations": locations} )
		locations = None
	
	def fetchPatients(self, key, payload, requestId):

		locationId = payload.get("location_id", None)
		if locationId is None:
			return
	
		if self.validateAccess(int(locationId)) == False:
			return
		
		locationInfo = self.dbApi.getSubjectLocationInfoById(locationId)
		sources = self.dbApi.findSourceIdsFromLocationId(locationId)
		
		patients = self.dbApi.findPatientsByLocation(locationId)
		for patient in patients:
			patient.pop("registered_timestamp", None)
		
		self.session.publish(self.responseUrl + "." + requestId, "patients_list", {"patients" : patients, "sources": sources, "location_info": locationInfo })
		
		locationInfo = None
		sources = None
		patients = None

	def fetchPatientRecordingSegments(self, key, payload, requestId):
	
		locationId = payload.get("location_id", None)
		sourceId = payload.get("source_id", None)
		patientId = payload.get("patient_id", None)
		recordType = payload.get("record_type", None)
		metadata = payload.get("metadata", None)
		
		if locationId is None or sourceId is None or patientId is None or recordType is None or metadata is None:
			return
		
		if self.validateAccess(int(locationId)) == False:
			return
	
		if metadata is True:
			locationInfo = self.dbApi.getSubjectLocationInfoById(locationId)
			sources = self.dbApi.findSourceIdsFromLocationId(locationId)
			patientInfo = self.dbApi.findPatientInfoById(patientId)
			patientInfo.pop("registered_timestamp", None)
			
			self.session.publish(self.responseUrl + "." + requestId, "metadata", {"location_info": locationInfo, "sources": sources, "patient_info": patientInfo})
			
		segments = self.dbApi.getRecordingSegmentsInfoList(patientId, recordType, sourceId)
		for segment in segments:
			segment.pop("import_timestamp", None)

		self.session.publish(self.responseUrl + "." + requestId, "patient_recording_segments", {"segments": segments})


	def publishPipelinesStatus(self, pipelineKeys, requestId):

		pipelinesStatus = []
		
		for pipelineKey in self.activePipelineKeys:
			keyInfo = {}
			keyInfo["name"] = self.keyToNameMap[pipelineKey]
			keyInfo["key"] = pipelineKey
			keyInfo["status"] = False
			if pipelineKey in pipelineKeys:
				keyInfo["status"] = True
			keyInfo["display"] = True
			if pipelineKey in self.invisibleKeys:
				keyInfo["display"] = False
			pipelinesStatus.append(keyInfo)
		
		self.session.publish(self.responseUrl+ "." + requestId, "pipelines_status" , {"status": pipelinesStatus})

	def publishAlarmNotifications(self, segmentId, channelData, requestId):
		# Get Segment Information
		segmentInfo = self.dbApi.findRecordingSegmentInfoById(segmentId)
		if segmentInfo is None:
			return
		if segmentInfo["processed"] == 0:
			return
		
		# Get Analysis Result from segment ID
		results = self.dbApi.findAnalysisResultsByIdentifierId(segmentId)
		if results is None:
			return
		
		pipelinesOutput = json.loads(results["analysis_results"])["results"]
		alarmNotifications = alarm.formatPipelineOutputsToAlarmsFormat( pipelinesOutput , segmentInfo["start"], segmentInfo["sampling_frequency"], channelData )
		self.session.publish(self.responseUrl + "." + requestId, "alarms" , {"alarms": alarmNotifications})
		print("Alarms Generated Successfully for " + str(segmentId))
	
	@inlineCallbacks
	def fetchPatientRecordingSegmentAnalysis(self, key, payload, requestId):
		#print key, payload
		
		self.dbApi.connection.commit()
	
		locationId = payload.get("location_id", None)
		patientId = payload.get("patient_id", None)
		segmentId = payload.get("segment_id", None)
		metadata = payload.get("metadata", None)
	
		if locationId is None or patientId is None or segmentId is None or metadata is None:
			return
		
		if self.validateAccess(int(locationId)) == False:
			return
		
		segmentInfo = self.dbApi.findRecordingSegmentInfoById(segmentId)
		accSegmentInfo = self.dbApi.findRecordingSegmentInfoById(segmentInfo["acc_identifier_id"])
	
		if metadata is True:
			locationInfo = self.dbApi.getSubjectLocationInfoById(locationId)
			patientInfo = self.dbApi.findPatientInfoById(patientId)

			if accSegmentInfo is not None:
				accSegmentInfo.pop("import_timestamp", None)

			patientInfo.pop("registered_timestamp", None)
			segmentInfo.pop("import_timestamp", None)
			
			self.session.publish(self.responseUrl + "." + requestId, "metadata", {"location_info": locationInfo, "segment_info": segmentInfo, "acc_segment_info" : accSegmentInfo, "patient_info": patientInfo})
			
		yield sleep(1)

		results = self.dbApi.findAnalysisResultsByIdentifierId(segmentId)
		
		if results is None:
			self.publishPipelinesStatus([], requestId)
			self.publishSystemNotification(2, -400, "No Analysis Result Found. Consider sending a pipeline analysis request", {}, False, 0 )
			segmentInfo = None
			return

		analysis = {}
		analysis["analysis"] = results["analysis_results"]
		analysis["updated"] = time.mktime(results["updated_timestamp"].timetuple())

		self.session.publish(self.responseUrl + "." + requestId, "patient_recording_segment_analysis", {"analysis": analysis})
	
		self.publishPipelinesStatus(json.loads(results["pipeline_keys"]), requestId)
		
		results = None
		analysis = None
		segmentInfo = None
	
	def calculateACCSignal(self, segmentId, sourceId, start, end):
		segment = self.dbApi.findRecordingSegmentInfoById(segmentId)

		if segment is None:
			return []

		id = segment["acc_identifier_id"]
		if id is None:
			return []
		
		ecgFs = segment["sampling_frequency"]
		
		accSegment = self.dbApi.findRecordingSegmentInfoById(id)
		accFs = accSegment["sampling_frequency"]
		ratio = ecgFs / accFs
		print(ecgFs, accFs, ratio)
		
		recording = self.dbApi.getRecordingSegment(id, 2, sourceId)
		
		ch1Data = json.loads(recording["ch1"])
		ch2Data = json.loads(recording["ch2"])
		ch3Data = json.loads(recording["ch3"])
		
		# Down sample the start and end points
		
		start = int(start / ratio)
		end = int(end / ratio)
		
		slice = {}
		slice["ch1"] = ch1Data[start:end]
		slice["ch2"] = ch2Data[start:end]
		slice["ch3"] = ch3Data[start:end]
		
		print("ACC Limit", len(ch1Data))
		print("ACC Slice", start, end , len(slice["ch1"]))
		
		ch1Data = None
		ch2Data = None
		ch3Data = None
		
		return slice["ch1"]
			
	def fetchRecordStreamingFrame(self, key, payload, requestId):
		#print key, payload

		segmentId = payload.get("segment_id", None)
		sourceId = payload.get("source_id", None)
		start = payload.get("start", None)
		end = payload.get("end", None)
		shouldFetchAlarms = payload.get("should_fetch_alarms", None)
	
		if segmentId is None or start is None or end is None or sourceId is None:
			return
		if start < 0 :
			return
		
		if self.userInfo["user_group"] == 2 and (sourceId == "3" or sourceId == "4"):
			return
		
		recording = self.dbApi.getRecordingSegment(segmentId, 1, sourceId)
	
		ch1Data = json.loads(recording["ch1"])
		ch2Data = json.loads(recording["ch2"])
		ch3Data = json.loads(recording["ch3"])
		
		# Publish Alarm Notification If should Fetch Alarms is set to True
		if shouldFetchAlarms == True:
			self.publishAlarmNotifications(segmentId, ch1Data, requestId)
		
		accSignal = self.calculateACCSignal(segmentId, sourceId, start, end)
		
		print("ECG Limit", len(ch1Data))
			
		if end > len(ch1Data):
			return

		slice = {}
		slice["ch1"] = ch1Data[start:end]
		slice["ch2"] = ch2Data[start:end]
		slice["ch3"] = ch3Data[start:end]
		
		print("ECG Slice", start, end, len(slice["ch1"]))
		
		ch1Data = None
		ch2Data = None
		ch3Data = None
		
		leads = self.calculateECGChannelLeadsUsing(slice, int(sourceId))
		
		slice = None
		
		leads["recording"]["start"] = start
		leads["recording"]["end"] = end
		leads["recording"]["acc"] = accSignal
		print("Recording Published...")
		self.session.publish(self.responseUrl + "." + requestId, "stream_frame", {"recording": leads})

	def fetchUploadRequestsHistory(self,key, payload, requestId):
		results = self.dbApi.getImportRecordingFilesQueueList(1)
		for result in results:
			if result["queued_timestamp"] is not None:
				result["submitted_at"] = time.mktime(result["queued_timestamp"].timetuple())
			result.pop("queued_timestamp", None)
		self.session.publish(self.responseUrl + "." + requestId, "history", {"requests": results})
	
	def fetchUploadRequestDetail(self, key, payload, requestId):
		
		uploadId = payload.get("upload_id", None)
		if uploadId is None:
			return
		
		detail = self.dbApi.getImportRecordingFileQueueInfo(uploadId)
		
		if detail["status"] == 0:
			return
		
		detail["submitted_at"] = time.mktime(detail["queued_timestamp"].timetuple())
		detail["processed_at"] = time.mktime(detail["imported_timestamp"].timetuple())
		
		detail.pop("queued_timestamp")
		detail.pop("imported_timestamp")
		detail.pop("fileName")
		detail.pop("id")
	
		result = self.dbApi.getUsernameFromId(detail["user_id"])
		detail["username"] = result["username"]
		
		detail.pop("user_id")

		issues = self.dbApi.getFileImportDetailList(uploadId, 0)
		for issue in issues:
			if issue["timestamp"] is not None:
				issue["time_stamp"] = time.mktime(issue["timestamp"].timetuple())
			issue.pop("timestamp", None)
				
		response = {}
		response["issues"] = issues
		response["detail"] = detail
		self.session.publish(self.responseUrl + "." + requestId, "detail", response)

		

	def createImportFileRequest(self, key, payload, requestId):
		uuid = payload.get("uuid", None)
		userId = payload.get("userId", None)
		if not isinstance(uuid, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", uuid) or userId is None:
			return
	
		identifier = dt.datetime.now().strftime("%Y%m%d%H%M%S") + "_UPLOAD_REQUEST_" + ''.join(random.choice(string.ascii_uppercase + string.digits) for _ in range(4))
	
		mediaPath =  str(ROOT / "flaskapp/media/upload" / uuid) + os.sep
		filePath = str(ROOT / "data_files" / (identifier + ".zip"))
		filesList =  os.listdir(mediaPath)
		filesList = list(filter(lambda x : ".zip" in x , filesList))
		if len(filesList) == 0:
			return
		file = filesList[0]
		os.rename (mediaPath + file, filePath)
		if os.path.exists(filePath):
			print("File exists on the path..")
			self.dbApi.addFileInImportRecordingFilesQueue(identifier, identifier + ".zip", userId)
			print("File added in the import queue...")
			shutil.rmtree(mediaPath)
		else:
			return
	
		self.fetchUploadRequestsHistory(key, {}, requestId)
		self.publishSystemNotification(1, 100, identifier + " request is queued. Please see uploads history for status", {}, False, 0)

	def pipelineAnalysisRequest(self, key, payload, requestId):
		
		pipelineKeys = payload.get("pipeline_keys", None)
		segmentId = payload.get("segment_id", None)
		if pipelineKeys is None or segmentId is None:
			return
		
		message = "<strong> Notification: </strong> System has received your analysis request. System is going to configure the pipelines and process the data asap!"
		self.session.publish(self.responseUrl + "." + requestId, "analysis_request_status", {"message" : message})
		
		self.osppConnections[self.connectionCount] = ProcessRecordingUsingOSPP(self.session, segmentId, pipelineKeys, dbHandle = self.dbApi, sendNotification = self.publishSystemNotification, callback = self.cleanupConnection, key = self.connectionCount )
		self.connectionCount = self.connectionCount + 1

	# Helper Functions
	
	def cleanupConnection(self, key):
		print("Cleaning up connection", key)
		self.osppConnections[key] = None
		self.osppConnections.pop(key)
		gc.collect()

	def publishSystemNotification(self, type, code,  message, payload, timeout, timeoutValue):
		
		notification = {}
		notification["type"] = type
		notification["code"] = code
		notification["message"] = message
		notification["timeout"] = timeout
		notification["timeoutValue"] = timeoutValue
		notification["payload"] = payload
		self.session.publish(self.notificationUrl, notification)

	def subtract(self, value1, value2):
		if value1 is None or value2 is None:
			return None
		else:
			return value1 - value2

	def calculateECGChannelLeadsUsing(self, slice, source):

		leads = {}
		leads["recording"] = {}
		
		ES = []
		AS = []
		AE = []

		for i in range(0, len(slice["ch1"])):
			
			if source == 1 or source == 2:
				ES.append(self.subtract(slice["ch3"][i], slice["ch2"][i]))
				AS.append(self.subtract(slice["ch1"][i], slice["ch2"][i]))
				AE.append(self.subtract(slice["ch1"][i], slice["ch3"][i]))
			elif source == 3 or source == 5:
				ES.append(self.subtract(slice["ch2"][i], slice["ch3"][i]))
				AS.append(self.subtract(slice["ch1"][i], slice["ch3"][i]))
				AE.append(self.subtract(slice["ch1"][i], slice["ch2"][i]))
			elif source == 4:
				ES.append(self.subtract(slice["ch3"][i], slice["ch2"][i]))
				AS.append(slice["ch3"][i])
				AE.append(slice["ch2"][i])
	
		leads["recording"]["ES"] = ES
		leads["recording"]["AS"] = AS
		leads["recording"]["AE"] = AE
	
		return leads
	
	def closeSession(self):

		self.logMessage("Doing clean up.....")
		
		# Unsubcribe to frame request Uri
		self.launchService.unsubscribe()

		self.sessionId = 0
		self.dbApi = None
		self.session = None
	
	def logMessage(self, message):
		self.log.info("UInterfaceAPISession (" + self.sessionId + "): " + message)

class session(ApplicationSession):
	
	log = Logger()
	interfaceSessions = {}
	activeSessions = {}
	openSessionUri = u"com.uri.open.session"
	closeSesionUri = u"com.uri.close.session"
	sessionStatusCheckUri = u"com.uri.session.status.check"
	
	idStart = 10000
	idEnd = 60000
	inactivityTimeout = 60 * 60   # 5 minutes.
	
	def generateSessionId(self):
		retry = True
		count = 0
		while retry:
			id = random.randint(self.idStart,self.idEnd)
			if id not in self.activeSessions.keys():
				self.activeSessions[id] = {}
				retry = False
			count = count + 1;
		return id
	
	def readAppConfigFile(self):



		self.configData = database_settings()

	
	def onJoin(self, details):
		self.logMessage("Joined the network")
		
		self.readAppConfigFile()
		
		self.segmentIdsToProcess = []
	
		self.register(self.openSession, self.openSessionUri)
		self.logMessage("Registered onOpenSession RPC for Interface Session" )
		self.register(self.closeSession , self.closeSesionUri)
		self.logMessage("Registered onCloseSession RPC for Interface Session" )
	
		self.register(self.onSessionStatusCheckRequest, self.sessionStatusCheckUri)
		self.logMessage("Registered onSessionStatusCheckRequest for Interface session")

		Timer(5, self.checkForInActiveSessions, ()).start()

	def openSession(self, username, password):
		
		dbHandle = DatabaseAPI(self.configData)
		authenticationInfo = dbHandle.authenticateUser(username, password)
	
		if authenticationInfo["status"] == False:
			response = {}
			response["status"] = {}
			response["status"]["result_code"] = 200
			response["status"]["result_msg"] = "<strong> Sorry! </strong> Username/Password is not correct. Please try again! "
			return response
	
		loginCount = authenticationInfo["user_info"].pop("login_count", None)
		dbHandle.updateUserForLoginEvent(authenticationInfo["user_info"]["id"], loginCount)
		authenticationInfo["user_info"].pop("password", None)
		
		userInfo = authenticationInfo["user_info"]
		
		self.logMessage("Received New Open Session Request..." )
		sessionId = self.generateSessionId()
		self.logMessage("Generated New Session ID")
		
		dbHandle.addNewSessionLog(sessionId, {"user_id": userInfo["id"], "username": userInfo["username"]})
		
		session = UInterfaceAPISession(self, sessionId, userInfo , dbHandle)
		self.interfaceSessions[sessionId] = session
		
		self.activeSessions[sessionId]["user_info"] = userInfo
		self.activeSessions[sessionId]["db_handle"] = dbHandle
		
		self.logMessage("Active Sessions ")
	
		response = {}
		response["status"] = {}
		response["status"]["result_code"] = 100
		response["status"]["result_msg"] = "<strong> Yay! </strong> Authentication was successfull. "
		response["payload"] = {}
		response["payload"]["response_url"] = session.responseUrl
		response["payload"]["notification_url"] = session.notificationUrl
		response["payload"]["session_id"] = sessionId
		response["payload"]["request_url"] = session.requestUrl
		return response
	
	def closeSession(self, sessionId, autoClose = False):
		
		if sessionId is None:
			return {"status": False, "message": "Session ID is 0/LUL."}

		sessionId = int(sessionId)
		self.logMessage("Received New Close Session Request..." )
		
		if sessionId in self.activeSessions.keys():
			self.interfaceSessions[sessionId].closeSession()
			self.interfaceSessions[sessionId] = None
			self.interfaceSessions.pop(sessionId)
			gc.collect()
			
			dbHandle = self.activeSessions[sessionId]["db_handle"]
			dbHandle.updateSessionLog(sessionId, autoClose)
			
			self.activeSessions.pop(sessionId, None)
			

			return {"status": True, "message":"Successfull... Bye Bye !!! "}
		else:
			return {"status": False, "message":"Session ID not active or doesnot exist."}
	
	def onSessionStatusCheckRequest(self, sessionId):

		if sessionId is None:
			return {"status":False}
	
		if int(sessionId) in self.activeSessions.keys():
			return {"status": True , "session_id": sessionId, "active_sessions_count": len(self.activeSessions.keys()),"user_info": self.activeSessions[int(sessionId)]["user_info"]}
		else:
			return {"status": False}

	# Mode: 0 - Search segment ID if it is in the queue.
	# Mode: 1 - Add Segment ID to the queue.
	# Mode: 2 - Delete Segment ID from the queue.
	def manageSegmentToProcessQueue(self, segmentId, mode):
		
		if mode == 0:
			if segmentId in self.segmentIdsToProcess:
				return False
			else:
				return True
		elif mode == 1:
			self.segmentIdsToProcess.append(segmentId)
		elif mode == 2:
			self.segmentIdsToProcess.remove(segmentId)

	def checkForInActiveSessions(self):
	
		now = time.mktime(dt.datetime.utcnow().timetuple())
		#print "Checking for Inactive sessions"
		for id in self.interfaceSessions.keys():
			diff = now - self.interfaceSessions[id].latestRTS
			#print id, diff
			if diff >= self.inactivityTimeout :
				self.interfaceSessions[id].publishSystemNotification(2, -1, "You have been logged out because of inactivity", {}, False, 0)
				self.closeSession(id, autoClose = True)

		Timer(5, self.checkForInActiveSessions, ()).start()
	
	def logMessage(self, message):
		self.log.info("Interface API Controller: " + message)

	def onLeave(self,details):
		self.logMessage("Left the network")
		self.logMessage("Killing myself....")
		os._exit(2020)

if __name__ == "__main__":
	runner = ApplicationRunner(url=u"ws://127.0.0.1:8000/ws", realm=u"ospp-engine")
	runner.run(session)
