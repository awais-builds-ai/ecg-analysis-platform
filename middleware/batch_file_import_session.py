from configuration.settings import database_settings
from twisted.internet.defer import inlineCallbacks
from autobahn.twisted.wamp import ApplicationSession

from middleware.database_interface.database_api import DatabaseAPI
import os, json, time, sys, zipfile, shutil
import datetime as dt

class BatchFileImportSession(ApplicationSession):
	
	dbHandle = None

	basePath =  os.path.dirname(__file__)
	baseFolderPath = basePath + "/../data_files/"
	importingPath = baseFolderPath + "importing/"
	importedPath = baseFolderPath + "imported/"
	
	sourceTags = {
		1:"_INDIA_CLOUD",
		2:"_INDIA_DEVICE_FILES",
		3:"_OULU_TUTDEVICE",
		4:"_OULU_FARROS",
		5:"_BOXING_TUTDEVICE"
		}
	
	recordTypes = {
		1: "_ECG_",
		2: "_ACC_"
		}
	
	def onJoin(self, details):
		print("Script has joined the WAMP network")
		print("Setting DB Handle...")
		self.setDBHandle()
	
		if self.isScriptRunning():
			print("Script is already running.. We are sorry for inconvenience...")
			self.kill()
			return

		self.dbHandle.updateScriptStatus(1, running = 1)
		self.importIncomingFiles()
		self.terminate()
	
	def onLeave(self, details):
		print("Script has left the WAMP network")
		self.terminate()
	
	def setDBHandle(self):

		configData = database_settings()

		self.dbHandle = DatabaseAPI(configData)
	
	def isScriptRunning(self):
		status = self.dbHandle.checkScriptStatus(1)
		return status["running"] != 0


	def managePatientRegistration(self,nickname, subjectLocation):
	
		result = self.dbHandle.findPatientByNickName(nickname)
		if result is None:
			newPatient = {
				"nick_name": nickname,
				"email": nickname + "@example.invalid" ,
				"registered_timestamp": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
				"subject_location": subjectLocation
			}
			id = self.dbHandle.insertNewPatientInfo(newPatient)
			return id
		else:
			return result["id"]

	def generatedataIdentifier(self,record):
	
		recordType = self.recordTypes[record["type"]]
		source = self.sourceTags[record["source"]]
	
		start = dt.datetime.fromtimestamp(record["start"])
		dataIdentifier = record["subject_id"] + recordType + start.strftime("%Y%m%d")  + "_" + start.strftime("%H") + "_" + start.strftime("%M") + "_" + start.strftime("%S") + source
		return dataIdentifier
	
	def addRecordInDatabase(self, record, channelData):
	
		dataIdentifier = self.generatedataIdentifier(record)
	
		data = {}
		data["patient_id"] = record["patient_id"]
		data["identifier"] = dataIdentifier
		data["type"] = record["type"]
		data["size"] = channelData["size"]
		data["sampling_frequency"] = record["fs"]
		data["duration"] = channelData["size"]/record["fs"]
		data["start"] = record["start"]
		data["end"] = record["end"]
		data["import_timestamp"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
		data["processed"] = 2
		data["source"] = record["source"]
		#print data
		try:
			identifierId = self.dbHandle.insertRecordingSegmentInfo(data)
		except:
			print("Record is already in the database.")
			return False
	
		if identifierId is not None:
			print ("Adding Bulk data into the database,, hold on.....")
			
			try:
				self.dbHandle.insertRecordingSegment(identifierId, channelData, record["type"] , record["source"])
				print("Channel Data of Size ", channelData["size"], " added into the database")
				self.dbHandle.updateRecordingSegmentProcessedStatus(identifierId, 0)
				return True
			except:
				print("Something went wrong... ")
				return False
		else:
			return False
				
				
	def importIncomingFiles(self):
		
		fileQueue = self.dbHandle.getImportRecordingFilesQueueList(0)
		
		if len(fileQueue) == 0:
			print("Import Queue is empty")
		
		# Process all files in queue.
		for file in fileQueue:
			filename = file["filename"]
			filePath = self.baseFolderPath + filename
			tmpPath =  self.importingPath + filename
			finalPath = self.importedPath + filename
			
			if not os.path.exists(filePath):
				print("Zip File Missing from the File Path.")
				return

			# Move zip file to importing directory
			os.rename(filePath, tmpPath)
			
			# Get the files folder path for zip file.
			filesFolderPath = tmpPath.replace(".zip", "")

			zipFileHandle = zipfile.ZipFile(tmpPath, "r")
			zipFileHandle.extractall(filesFolderPath)
			zipFileHandle.close()
										
			requiredDataFileKeys = ["patientId", "recStart", "chOne", "chTwo", "chThree", "type"]
												
			filesCount = 0
			filesImportCount = 0
														
			for path, subdirs, files in os.walk(filesFolderPath):
				if len(files) == 0:
					continue
																	
				recordingFiles = filter(lambda x : ".txt" in x , files)
				for recordingFile in recordingFiles:
					filesCount = filesCount + 1
					recordingFilePath = path + "/" + recordingFile
					# READ FILE
					print("-------------------------------------")
																						
					fileHandle = open(recordingFilePath, "r")
					lines = fileHandle.readlines()
					data = None
					try:
						data = json.loads(lines[0])
					except:
						print(recordingFile, "IO ERROR ")
						self.dbHandle.addFileImportDetail(file["id"], recordingFile, 0,"IO Error")
						continue

					if type(data) is not dict:
						print(recordingFile, "Invalid Data Format")
						self.dbHandle.addFileImportDetail(file["id"], recordingFile, 0,"Invalid Data Format")
						continue

					if not set(requiredDataFileKeys).issubset(set(data.keys())):
						print(recordingFile, "Missing File Key(s)")
						self.dbHandle.addFileImportDetail(file["id"], recordingFile, 0,"Missing File Key(s)")
						continue
				
					# Start preparing record and channel Data
					record = {}
					channelData = {}
					record["subject_id"] = data["patientId"]
					record["patient_id"] = self.managePatientRegistration(record["subject_id"], 1)
					record["start"] = data["recStart"]/1000

					channelData["ch1"] = data["chOne"]
					channelData["ch2"] = data["chTwo"]
					channelData["ch3"] = data["chThree"]

					channelData["size"] = min(len(data["chOne"]), len(data["chTwo"]), len(data["chThree"]))

					if data["type"] == "ECG":
						record["fs"] = 250.0
						record["type"] = 1
					elif data["type"] == "ACC":
						record["fs"] = 16.0
						record["type"] = 2

					record["end"] = record["start"] + int(channelData["size"]/record["fs"])
					record["source"] = 2

					if self.addRecordInDatabase(record, channelData) == False:
						print(recordingFile, "Probably similar Record is already in the database.")
						self.dbHandle.addFileImportDetail(file["id"], recordingFile, 0, "Probably similar Record is already in the database.")
						continue

					filesImportCount = filesImportCount + 1
					print(recordingFile, "Imported Successfully.")
					self.dbHandle.addFileImportDetail(file["id"], recordingFile, 1, "Imported Successfully.")

			os.rename(tmpPath , finalPath)
			shutil.rmtree(filesFolderPath)

			print("Files: " , filesCount)
			print("Imported Files Count: " , filesImportCount)
				
			self.dbHandle.updateRecordingFileQueueStatus(file["id"], 1, filesCount, filesImportCount)
				
		# End of main loop

		# Try to link ACC segmnts with ECG if any missing
		self.linkACCSegmentsWithECG()

	def linkACCSegmentsWithECG(self):

		print("Sycing ECG recording segments with their corresponding ACC recording segments....")
		segments = self.dbHandle.getECGRecordingSegmentsByMissingACCIdentifier()
		index = 0
		updates = 0
		errors = 0
		troublemaker = []
		for segment in segments:
			index = index + 1
			search = segment["identifier"].replace("ECG", "ACC")
			print(index, segment["identifier"], search, segment["id"])
			accSegment = self.dbHandle.findRecordingSegmentByIdentifier(search)
			if accSegment is None:
				self.dbHandle.updateRecordingSegmentAccIdentifier(segment["id"], -1)
				errors = errors + 1
				continue
			print("Found Corresponding ACC Segment." , accSegment["id"], accSegment["identifier"])
			self.dbHandle.updateRecordingSegmentAccIdentifier(segment["id"], accSegment["id"])
			print("Acc Identifier Updated")
			updates = updates + 1

		print("Total Records: ", index)
		print("Total Updated: ", updates)
		print("Total Errors: ", errors)
	
	def terminate(self):
		self.dbHandle.updateScriptStatus(1, running = 0)
		self.dbHandle.connection.close()
		self.kill()

	def kill(self):
		os._exit(2020)
