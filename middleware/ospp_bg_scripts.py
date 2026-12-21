from autobahn.twisted.wamp import ApplicationRunner
from middleware.batch_recording_analysis_session import BatchRecordingAnalysisSession
from middleware.batch_file_import_session import BatchFileImportSession

import sys

def launchBackgroundScript():
	
	if len(sys.argv) != 2:
		print("Mode is required to run background script")
		return

	mode = int(sys.argv[1])
	if mode != 1 and mode != 2:
		print("Invalid Mode")
		return

	print("Running Mode: ", mode, sep = " ")
	runner = ApplicationRunner(url=u"ws://127.0.0.1:8000/ws", realm=u"ospp-engine")

	print("Starting Application Component...")

	if mode == 1:
		runner.run(BatchFileImportSession)
	elif mode == 2:
		runner.run(BatchRecordingAnalysisSession)

if __name__ == "__main__":
	launchBackgroundScript()
	
	
	



