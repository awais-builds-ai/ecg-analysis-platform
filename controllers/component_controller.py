from twisted.logger import Logger

class componentController():
	
	log = Logger()
	
	def __init__(self,session):
		
		self.log.info("Component Controller is Active.")
		self.session = session
		
		self.compConnectUrl = u"com.component.connect"
		self.active = {}
		
		self.enableComponentController()
	
	def onComponentConnectRequest(self,url,name):
		
		if name not in self.active.keys():
			self.active[name] = url
		
		print("CompCtrl: Active Components => ", self.active)
	
	def enableComponentController(self):
		
		self.session.register(self.onComponentConnectRequest,self.compConnectUrl)
		self.log.info("CompCtrl: Component Controller has been enabled for access.")
