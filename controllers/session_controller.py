from configuration.settings import database_settings
from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from api.ospp_session import osppSession

import random
import datetime as dt
import gc
import json

class sessionController():
	
	log = Logger()
	
	# Global Constants
	
	validKeys = ['pipeline_keys','patient_id','sampling_frequency', 'stream_mode', 'data_type']
	idStart = 10000
	idEnd = 60000

	openUrl = u"com.ospp.session.open"
	closeUrl = u"com.ospp.session.close"
	shutdownUrl = u"com.ospp.session.shutdown"
	configBaseUrl = u"com.ospp.session.config.url."
	alarmBaseUrl =  u"com.ospp.session.alarms.url."
	
	activeList = []
	osppSessions = {}
	
	
	def __init__(self,session):
		self.log.info("Session Controller is Active.")
		
		self.session = session
		
		self.setSupportedKeys()
		self.putEngineOnline()

	def putEngineOnline(self):
		
		self.session.register(self.onOpen,self.openUrl)
		self.log.info("SessionCtrl: Session Open Function is registered on network.")
		
		self.session.register(self.onClose,self.closeUrl)
		self.log.info("SessionCtrl: Session Close Function is registered on network.")
		
		self.session.register(self.onShutdown,self.shutdownUrl)
		self.log.info("SessionCtrl: Session Force Close Function is registered on network.")
		
		self.readAppConfigFile()
		self.log.info("SessionCtrl: OSPP Engine is live.")

	def readAppConfigFile(self):


		self.configData = database_settings()

	
	def generateSessionId(self):
		
		retry = True
		count = 0
		while retry:
			id = random.randint(self.idStart,self.idEnd)
			if id not in self.activeList:
				self.activeList.append(str(id))
				retry = False
			count = count + 1;
		return str(id)
	
	def setSupportedKeys(self):
		
		self.supportedKeys = []
		self.supportedKeys.append('compression')             # Compression 1.
		self.supportedKeys.append('rpeaks')					 # Rpeaks 2.
		self.supportedKeys.append('rrintervals')			 # RR-Intervals 3.
		self.supportedKeys.append('pvcevents')				 # Premature Ventricular Contraction Beats 4.
		self.supportedKeys.append('hrvfeatures')			 # Heart Rate Variability Features 5.
		self.supportedKeys.append('afibevents')				 # Atrial Fibrillation 6.
		self.supportedKeys.append('beatclassification')		 # Beat Classification 7.
		self.supportedKeys.append('vfibevents')				 # Ventricular Flutter and Fibrillation 8.
		self.supportedKeys.append('vtachvrytevents')		 # Ventricular Tachycarida and Rhythm 9.
		self.supportedKeys.append('svtachevents')			 # Supraventricular Tachycardia 10.
		self.supportedKeys.append('bradevents')				 # Bradycardia 11.
		self.supportedKeys.append('extachsebradevents')      # Extreme Tachycardia and Severe Bradycardia 12.
		self.supportedKeys.append('pausasysevents')          # Pause and Asystole Events 13.
	

	def buildResponse(self, response, statusCode, message):
		response['status']['result_code'] = statusCode
		response['status']['result_msg'] = message
		response['timestamp'] = self.currentTimeStamp()
		return response

	def onOpen(self,configData):
		
		# we don't support list datatype any more..
		
		self.log.info("SessionCtrl: Session Open request is received to OSPP-Engine.")
		
		response = {'config':{},'status':{}}
		
		if not set(configData.keys()).issubset(set(self.validKeys)):
			return self.buildResponse(response, 101, 'Invalid Keys in Configuration Data')
		
		dataType = configData.get('data_type',1)
		
		pipelineKeys = configData.get('pipeline_keys')
		
		if pipelineKeys is None or len(pipelineKeys) == 0:
			return self.buildResponse(response, 102,'Pipeline Configuration Keys are not specified' )
				
		if not set(pipelineKeys).issubset(set(self.supportedKeys)):
			return self.buildResponse(response, 103, str(list(set(pipelineKeys).difference(set(self.supportedKeys)))) + ' is/are not supported pipeline keys')

		sessionId = self.generateSessionId()
		data = {'session' : self.session , 'session_id': sessionId, 'pipeline_keys': pipelineKeys, 'data_type': dataType}
		data['patient_id'] = configData.get('patient_id','')
		data['fs'] = configData.get('sampling_frequency',360.0)
		data['stream_mode'] = configData.get('stream_mode', 0)
		
		response = self.buildResponse(response, 100, "Success")
		response['config']['url'] = self.configBaseUrl + sessionId
		response['config']['alarmUrl'] = self.alarmBaseUrl + sessionId
		
		self.osppSessions[sessionId] = osppSession(data, self.configData)

		#For logging purposes.
		print("Active Sessions : ", self.activeList)
		
		return response

	def onClose(self,id):
		self.log.info("SessionCtrl: Session Close request is received to OSPP-Engine. Session : " + id)
		
		response = {'status' : {}}
		
		if id not in self.activeList:
			return self.buildResponse(response, 101, 'Session is not active')
		
		self.osppSessions[id].closeSession()
		self.osppSessions[id] = None
		self.osppSessions.pop(id)
		self.activeList.remove(id)
		gc.collect()
		
		return self.buildResponse(response, 100, 'Session has been closed')
		
	def onShutdown(self,id):
		self.log.info("SessionCtrl: Session Shutdown request is received to OSPP-Engine. Session : " + id)
		self.activeList.remove(int(id))
		self.osppSessions[id] = None
		self.osppSessions.pop(id)
	
	def currentTimeStamp(self):
		return dt.datetime.strftime(dt.datetime.now(),'%Y-%m-%d %H:%M:%S')
