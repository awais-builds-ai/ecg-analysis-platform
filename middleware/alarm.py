import numpy as np

class alarm():
	def __init__(self, session, sessionId, pipeline, analysisunit = "arrhythmia"):
		self.session = session
		self.alarmPublishUrl = "com.ospp.alarms.url." + sessionId
		self.pipeline = pipeline
		self.analysisunit = analysisunit

	def publish(self, severity, description, ecgMarker = [], type = 0):

		alarmData = {}
		alarmData["type"] = type
		alarmData["severity"] = severity
		alarmData["pipeline"] = self.pipeline
		alarmData["analysisunit"] = self.analysisunit
		alarmData["description"] = description
		alarmData["data"] = {}
		alarmData["data"]["ecg_marker"] = ecgMarker
		
		self.session.publish(self.alarmPublishUrl,alarmData)
	
	@staticmethod
	def createAlarmDataUsing(name, type, description, location, marker, fs, start, percentage):
		alarmData = {}
		alarmData["name"] = name
		alarmData["type"] = type
		alarmData["description"] = description
		alarmData["marker"] = marker
		alarmData["window"] = [marker[0]/fs + start, marker[1]/fs + start]
		alarmData["missing_percentage"] = percentage
		return alarmData
	
	@staticmethod
	def getAlarmTypes():
		alarmTypes = {}
		alarmTypes[0] = "Red Alarm"
		alarmTypes[1] = "Yellow Alarm"
		alarmTypes[2] = "Green Alarm"
		return alarmTypes
	
	@staticmethod
	def getEventMapTable():
		
		mapTable = {}

		mapTable["afibevents"] = {}
		mapTable["afibevents"]["type"] = 0
		mapTable["afibevents"]["name"] = "Atrial Fibrillation"
		
		mapTable["vfibevents"] = {}
		mapTable["vfibevents"]["type"] = 0
		mapTable["vfibevents"]["name"] = "Ventricular Fibrillation"

		mapTable["bradevents"] = {}
		mapTable["bradevents"]["type"] = 0
		mapTable["bradevents"]["name"] = "Bradycardia"
	
		return mapTable
	
	@staticmethod
	def getEventTypeToAlarmTypeMap():

		map = {}
		map["svtachevents"] = {}
		map["svtachevents"][2] = 0
		map["svtachevents"][1] = 2
		
		map["pausasysevents"] = {}
		map["pausasysevents"][1] = 2
		map["pausasysevents"][2] = 0
		
		map["vtachvrytevents"] = {}
		map["vtachvrytevents"][1] = 0
		map["vtachvrytevents"][2] = 2
		
		map["extachsebradevents"] = {}
		map["extachsebradevents"][1] = 1
		map["extachsebradevents"][2] = 1
		
		return map
	
	@staticmethod
	def getEventTypeToAlarmNameMap():
	
		map = {}
		map["svtachevents"] = {}
		map["svtachevents"][2] = "SupraVentricular Tachycardia"
		map["svtachevents"][1] = "SupraVentricular Tachycardia"
		
		map["pausasysevents"] = {}
		map["pausasysevents"][1] = "Pause"
		map["pausasysevents"][2] = "Asystole"
		
		map["vtachvrytevents"] = {}
		map["vtachvrytevents"][1] = "Ventricular Tachycardia"
		map["vtachvrytevents"][2] = "Ventricular Rhythm"
		
		map["extachsebradevents"] = {}
		map["extachsebradevents"][1] = "Extreme Tachycardia"
		map["extachsebradevents"][2] = "Severe Bradycardia"
	
		return map
	
	@staticmethod
	def findmissingSamplesCount(data, markers):
		sample = data[int(markers[0]):int(markers[1])]
		missingSamplesCount = len(list(filter(lambda x: x is None, sample))) * 1.0
		print("Alarm Missing Samples", "Sample Lenght: ", len(sample), missingSamplesCount)
		return round(100.0 - (missingSamplesCount/len(sample)) * 100.0,2)

	@staticmethod
	def formatPipelineOutputsToAlarmsFormat(pipelinesOutput, start, fs, channelData):
	
		pipelinesOutput.pop("rpeaks", None)
		pipelinesOutput.pop("rrintervals", None)
		pipelinesOutput.pop("hrvfeatures", None)
		pipelinesOutput.pop("pvcevents", None)
		pipelinesOutput.pop("beatclassification", None)
		pipelinesOutput.pop("processing_time", None)
		
		fs = int(fs)
		
		alarmTypes = alarm.getAlarmTypes()
		eventMap = alarm.getEventMapTable()
		eventToAlarmTypeMap = alarm.getEventTypeToAlarmTypeMap()
		eventToAlarmNameMap = alarm.getEventTypeToAlarmNameMap()
		
		redAlarms = []
		yellowAlarms = []
		greenAlarms = []
		
		# Alarm Data (Type:0 -> red, Type:1 -> yellow, Type:2 -> Green)
	
		for key in pipelinesOutput.keys():
			index = 0
			pipelineOutput = pipelinesOutput[key]
		
			for location in pipelineOutput["locs"]:
				
				if "types" in pipelineOutput.keys():
					type = eventToAlarmTypeMap[key][pipelineOutput["types"][index]]
					name = eventToAlarmNameMap[key][pipelineOutput["types"][index]]
				elif "type" in pipelineOutput.keys():
					type = eventToAlarmTypeMap[key][pipelineOutput["type"][index]]
					name = eventToAlarmNameMap[key][pipelineOutput["type"][index]]
				else:
					type = eventMap[key]["type"]
					name = eventMap[key]["name"]
				
				
				percentage = alarm.findmissingSamplesCount(channelData, pipelineOutput["markers"][index])
				
				alarmData = alarm.createAlarmDataUsing(name, type, alarmTypes[type], location, pipelineOutput["markers"][index] , fs, start, percentage)
				if type == 0:
					redAlarms.append(alarmData)
				elif type == 1:
					yellowAlarms.append(alarmData)
				elif type == 2:
					greenAlarms.append(alarmData)
				
				index = index + 1
		
		alarms = redAlarms + yellowAlarms + greenAlarms
		
		return alarms

