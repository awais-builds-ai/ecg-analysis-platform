import pymysql as db
import json
import datetime as dt
from .Engine import Engine
import hashlib, string ,random

class DatabaseAPI:

	# init Function
	def __init__(self, configData):
		self.engine = Engine(configData)

		if not configData["ssh_host"]:
			self.connection = self.engine.connectLocal()
		else:
			self.connection = self.engine.connectRemote()

	def getNowTimeStamp(self):
		return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
	
	def insertNewPatientInfo(self, data):
		query = "INSERT INTO core_patients_info (nick_name, email, registered_timestamp, subject_location) VALUES (%s, %s, %s, %s)"
		cursor = self.connection.cursor()
		args = (data['nick_name'], data['email'], data['registered_timestamp'], data['subject_location'],)
		cursor.execute(query, args)
		self.connection.commit()
		return cursor.lastrowid
	
	def findPatientByNickName(self, nickName):

		query = "SELECT * FROM core_patients_info where nick_name=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (nickName,)
		cursor.execute(query, args)
		return cursor.fetchone()
	
	def findPatientsByLocation(self, subjectLocation):
	
		query = "SELECT * FROM core_patients_info where subject_location=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (subjectLocation,)
		cursor.execute(query, args)
		return cursor.fetchall()
	
	def findPatientNickNameById(self, id):
	
		query = "SELECT nick_name FROM core_patients_info where id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (id,)
		cursor.execute(query, args)
		record = cursor.fetchone()
		if record is None:
			return None
		return record['nick_name']

	def findPatientInfoById(self, id):
	
		query = "SELECT * FROM core_patients_info where id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (id,)
		cursor.execute(query, args)
		record = cursor.fetchone()
		return record

	def getSubjectLocations(self):
	
		query = "SELECT * FROM core_subject_location_info"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query)
		return cursor.fetchall()
	
	def getSubjectLocationInfoById(self, id):
	
		query = "SELECT * FROM core_subject_location_info where id=%s"
		args = (id, )
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query, args)
		return cursor.fetchone()
	
	def findSourceIdsFromLocationId(self, locationId):
	
		query = "SELECT id, name FROM core_sources_info WHERE location_id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (locationId,)
		cursor.execute(query, args)
		return cursor.fetchall()

	def insertRecordingSegmentInfo(self, data):

		query = "INSERT INTO core_recording_segments_info (patient_id, identifier, type, size, sampling_frequency, duration, start , end, import_timestamp, processed, source) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
		cursor = self.connection.cursor()
		args = (data['patient_id'], data['identifier'], data['type'], data['size'], data['sampling_frequency'], data['duration'], data['start'], data['end'], data['import_timestamp'], data['processed'], data['source'], )
		cursor.execute(query, args)
		self.connection.commit()

		return cursor.lastrowid
	
	def getRecordingSegmentInfoList(self, recordType, source):
	
		query = "SELECT * FROM core_recording_segments_info where type=%s AND source=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (recordType, source,)
		cursor.execute(query, args)
		return cursor.fetchall()
	
	def getPendingRecordingSegmentInfoList(self, recordType, source):
	
		query = "SELECT * FROM core_recording_segments_info where type=%s AND source=%s AND processed=0"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (recordType, source,)
		cursor.execute(query, args)
		return cursor.fetchall()
	
	def getUnprocessedRecordingSegmentsList(self, recordType):
	
		query = "SELECT * FROM core_recording_segments_info where type=%s AND processed=0"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (recordType,)
		cursor.execute(query, args)
		return cursor.fetchall()
	
	
	def getECGRecordingSegmentsByMissingACCIdentifier(self):
	
		query = "SELECT * FROM core_recording_segments_info where acc_identifier_id is NULL AND type=1"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query)
		return cursor.fetchall()
	
	def	getRecordingSegmentsInfoList(self, patientId, recordType, source):
	
		query = "SELECT * FROM core_recording_segments_info where patient_id=%s AND source=%s AND type=%s ORDER BY start ASC"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (patientId, source, recordType,)
		cursor.execute(query, args)
		return cursor.fetchall()
	
	def getProcessedRecordingSegmentInfoListByPatientId(self, patientId, recordType, source ):
	
		query = "SELECT * FROM core_recording_segments_info where patient_id=%s AND source=%s AND type=%s AND processed=1"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (patientId, source, recordType,)
		cursor.execute(query, args)
		return cursor.fetchall()
	
	def getRecordingSegmentInfoList(self, source):
	
		query = "SELECT * FROM core_recording_segments_info where source=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (source,)
		cursor.execute(query, args)
		return cursor.fetchall()

	
	def findRecordingSegmentInfoById(self, id):

		query = "SELECT * FROM core_recording_segments_info where id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (id,)
		cursor.execute(query, args)
		return cursor.fetchone()
	
	def getRecordingSegmentMeasurementStartAndSamplingFrquency(self, id):
	
		query = "SELECT id, start, sampling_frequency FROM core_recording_segments_info where id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (id,)
		cursor.execute(query,args)
		return cursor.fetchone()
	
	def findRecordingSegmentByIdentifier(self, identifier):
	
		query = "SELECT * FROM core_recording_segments_info where identifier=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (identifier,)
		cursor.execute(query, args)
		return cursor.fetchone()
	
	def updateRecordingSegmentProcessedStatus(self, id, status):
		
		query = "UPDATE core_recording_segments_info set processed=%s where id=%s"
		cursor = self.connection.cursor()
		args = (status, id,)
		cursor.execute(query, args)
		self.connection.commit()
	
	def updateRecordingSegmentAccIdentifier(self, id, accIdentifierId):
		
		query = "UPDATE core_recording_segments_info set acc_identifier_id=%s where id=%s"
		cursor = self.connection.cursor()
		args = (accIdentifierId, id,)
		cursor.execute(query, args)
		self.connection.commit()
	
	def updateRecordingSegmentInfo(self, id, updateInfo):
		query = "UPDATE core_recording_segments_info set identifier=%s where id=%s"
		cursor = self.connection.cursor()
		args = (updateInfo['identifier'], id,)
		cursor.execute(query, args)
		self.connection.commit()
	
	def deleteRecordingSegmentInfo(self, id):
		query = "DELETE FROM core_recording_segments_info where id=%s"
		cursor = self.connection.cursor()
		args = (id,)
		cursor.execute(query, args)
		self.connection.commit()

	def findTableName(self, recordType, source):

		query = "SELECT * FROM core_sources_info where id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query, (source,))
		matches = cursor.fetchone()
		if matches is None:
			return None
		if recordType == 1:
			return matches['recording_segments_ecg_link']
		else:
			return matches['recording_segments_acc_link']
	
	def insertRecordingSegment(self, identifierId, record, recordType, source):
		
		# Find database table name using source and record type
		table = self.findTableName(recordType, source)
		
		query = "INSERT INTO " + table + "(identifier_id, ch1, ch2, ch3) VALUES (%s, %s, %s, %s)"
		cursor = self.connection.cursor()
		args = (identifierId, json.dumps(record['ch1']),json.dumps(record['ch2']),json.dumps(record['ch3']),)
		cursor.execute(query, args)
		self.connection.commit()
	
	def findAnalysisResultsByIdentifierId(self, identifierId):
	
		query = "SELECT * FROM core_pipeline_analysis_results_ecg where identifier_id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (identifierId,)
		cursor.execute(query, args)
		return cursor.fetchone()
	
	def getPipelineKeysFromAnalysisResultBySegmentId(self, segmentId):
	
		query = "SELECT pipeline_keys FROM core_pipeline_analysis_results_ecg where identifier_id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (segmentId,)
		cursor.execute(query, args)
		result = cursor.fetchone()
		if result is None:
			return None
		return result['pipeline_keys']
	
	def updateAnalysisResults(self, identifierId, data):
	
		query = "UPDATE core_pipeline_analysis_results_ecg SET pipeline_keys=%s, updated_timestamp=%s, analysis_results=%s where identifier_id=%s"
		cursor = self.connection.cursor()
		args = (json.dumps(data['pipeline_keys']), self.getNowTimeStamp(), json.dumps(data['analysis_results']), identifierId, )
		cursor.execute(query , args)
		self.connection.commit()
	
	def insertAnalysisResults(self, identifierId, data, sourceId):
	
		query = "INSERT INTO core_pipeline_analysis_results_ecg (identifier_id, analysis_results, pipeline_keys, created_timestamp, updated_timestamp, source_id) VALUES (%s, %s, %s, %s, %s, %s)"
		cursor = self.connection.cursor()
		args = (identifierId, json.dumps(data['analysis_results']), json.dumps(data['pipeline_keys']), self.getNowTimeStamp() , self.getNowTimeStamp(), sourceId,)
		cursor.execute(query , args)
		self.connection.commit()
	
	def getAnalysisResultIdentifierIds(self):
	
		query = "SELECT id, identifier_id FROM core_pipeline_analysis_results_ecg WHERE True"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query)
		return cursor.fetchall()
	
	def deleteAnalysisResults(self, id):
		query = "DELETE FROM core_pipeline_analysis_results_ecg where id=%s"
		cursor = self.connection.cursor()
		args = (id, )
		cursor.execute(query, args)
		self.connection.commit()

	def getRecordingSegment(self, identifierId, recordType, source):

		table = self.findTableName(recordType, source)

		query = "SELECT * FROM " + table + " where identifier_id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (identifierId,)
		cursor.execute(query, args)
		recording = cursor.fetchone()
		return recording
	
	def updateRecordingSegment(self, identifierId, record):

		table = "recording_segments_ecg_source_oulu_tut_device"
		cursor = self.connection.cursor()
		query = "UPDATE " + table + " SET ch1=%s, ch2=%s, ch3=%s where identifier_id=%s"
		args = (json.dumps(record['ch1']),json.dumps(record['ch2']), json.dumps(record['ch3']), identifierId, )
		cursor.execute(query, args)
		self.connection.commit()

	def deleteRecordingSegment(self, identifierId, recordType, source):

		table = self.findTableName(recordType, source)
		if table is None:
			return False
		cursor = self.connection.cursor()
		query = "DELETE FROM " + table + " where identifier_id=%s"
		args = (identifierId, )
		cursor.execute(query, args)
		self.connection.commit()

	def getSampleCountUsing(self, patientId, recordType, source):

		query = "SELECT SUM(size) FROM core_recording_segments_info WHERE patient_id=%s AND source=%s AND type=%s"
		args = (patientId, source, recordType,)
		cursor = self.connection.cursor()
		cursor.execute(query , args)
		value = cursor.fetchone()
		return value[0]
	
	def getLocationAccessControlFor(self, userGroup):
	
		query = "SELECT location_id FROM location_user_access_control where user_group=%s"
		args = (userGroup,)
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query , args)
		results = cursor.fetchall()
		control = []
		for result in results:
			control.append(result['location_id'])
		return control
	
	
	def updateUserForLoginEvent(self, userId, loginCount):
		
		loginCount = loginCount + 1
		query = "UPDATE core_users_info SET login_count=%s, last_login_timestamp=%s where id=%s"
		args = (loginCount, self.getNowTimeStamp() , userId,)
		cursor = self.connection.cursor()
		cursor.execute(query, args)
		self.connection.commit()
	
	
	def getUsernameFromId(self, id):
		query = "SELECT username FROM core_users_info where id=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (id, )
		cursor.execute(query, args)
		userInfo = cursor.fetchone()
		return userInfo

	def authenticateUser(self, username, password):
		
		h = hashlib.new('ripemd160')
		h.update(password.encode('utf-8'))
		
		query = "SELECT id, user_group, username, password, login_count, upload_feature FROM core_users_info where username=%s"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		args = (username, )
		cursor.execute(query, args)
		userInfo = cursor.fetchone()
		if userInfo is None:
			return {'status': False, 'user_info' : {} }
	
		if userInfo['password'] == h.hexdigest():
			return {'status': True, 'user_info': userInfo}
		else:
			return {'status': False, 'user_info' : {} }

	def addNewSessionLog(self, sessionId, data):

		query = "INSERT INTO core_sessions_usage_log (session_id, opened_at, user_id, username) VALUES (%s, %s, %s, %s)"
		cursor = self.connection.cursor()
		args = (sessionId, self.getNowTimeStamp(), data['user_id'], data['username'])
		cursor.execute(query , args)
		self.connection.commit()

	def updateSessionLog(self, sessionId, autoClose):
		
		query = "UPDATE core_sessions_usage_log SET closed_at=%s, auto_close=%s where session_id=%s"
		args = (self.getNowTimeStamp() , autoClose , sessionId,)
		cursor = self.connection.cursor()
		cursor.execute(query, args)
		self.connection.commit()

	def checkScriptStatus(self, id):

		query = "SELECT running FROM core_scripts where id=%s"
		args = (id,)
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query, args)
		return cursor.fetchone()

	def updateScriptStatus(self, id, running = 0):

		if running == 0:
			query = "UPDATE core_scripts SET running=%s, last_run_timestamp=%s WHERE id=%s"
			args = (running, self.getNowTimeStamp(), id,)
		else:
			query = "UPDATE core_scripts SET running=%s WHERE id=%s"
			args = (running, id,)
		cursor = self.connection.cursor()
		cursor.execute(query, args)
		self.connection.commit()

	def getImportRecordingFilesQueueList(self, mode ):

		if mode == 0:
			query = "SELECT id, filename FROM core_import_recording_files_queue where status=0"
		elif mode == 1:
			query = "SELECT id,requestId, status, queued_timestamp FROM core_import_recording_files_queue ORDER BY queued_timestamp DESC"
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query)
		return cursor.fetchall()

	def getImportRecordingFileQueueInfo(self, queueId):
		query = "SELECT * FROM core_import_recording_files_queue where id=%s"
		args = (queueId,)
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query,args)
		return cursor.fetchone()
	

	def updateRecordingFileQueueStatus(self, queueId , status, filesFound, filesImported):

		query = "UPDATE core_import_recording_files_queue SET status=%s, imported_timestamp=%s, files_found=%s, files_imported=%s where id=%s"
		args = (status, self.getNowTimeStamp() , filesFound, filesImported, queueId, )
		cursor = self.connection.cursor()
		cursor.execute(query, args)
		self.connection.commit()
	
	def addFileInImportRecordingFilesQueue(self, fileName, userId):
		
		requestId = dt.datetime.now().strftime("%Y%m%d%H%M%S") + "_UPLOAD_REQUEST_" + ''.join(random.choice(string.ascii_uppercase + string.digits) for _ in range(4))
		query = "INSERT INTO core_import_recording_files_queue (requestId, fileName, status, user_id, queued_timestamp) VALUES (%s, %s, %s, %s, %s)"
		cursor = self.connection.cursor()
		args = (requestId, fileName, 0, userId , self.getNowTimeStamp())
		cursor.execute(query, args)
		self.connection.commit()

	def addFileImportDetail(self, queueId, fileName, imported, reason):

		query = "INSERT INTO core_import_file_details (queue_id, file_name, imported, reason, timestamp) VALUES(%s,%s,%s,%s,%s)"
		args = (queueId, fileName, imported, reason, self.getNowTimeStamp())
		cursor = self.connection.cursor()
		cursor.execute(query, args)
		self.connection.commit()
	
	def getFileImportDetailList(self, queueId, imported ):
		query = "SELECT file_name, reason, timestamp FROM core_import_file_details where queue_id=%s AND imported=%s"
		args = (queueId, imported, )
		cursor = self.connection.cursor(db.cursors.DictCursor)
		cursor.execute(query, args)
		return cursor.fetchall()
	
	def addFileInImportRecordingFilesQueue(self, requestId, fileName, userId):
	
		query = "INSERT INTO core_import_recording_files_queue (requestId, fileName, status, user_id, queued_timestamp) VALUES (%s, %s, %s, %s, %s)"
		cursor = self.connection.cursor()
		args = (requestId, fileName, 0, userId , self.getNowTimeStamp())
		cursor.execute(query, args)
		self.connection.commit()















