from twisted.internet.defer import inlineCallbacks
from twisted.logger import Logger

from controllers.component_controller import componentController

class pipelineController():
	
	log = Logger()
	
	def __init__(self,session):
		
		self.log.info("Pipeline Controller is Active.")
		self.session = session
		
		self.pipeConnectUrl = u"com.pipeline.connect"
		self.pipeDisconnectUrl = u"com.pipeline.disconnect"
		
		self.enablePipelineController()
		
		self.compCtrl = componentController(session)
	
	def enablePipelineController(self):
		
		self.keyMap = {}
		self.keyMap['compress'] = ['compression']
		self.keyMap['segmentation'] = ['rpeaks','rrintervals']
		self.keyMap['afibevents'] = ['afibevents']
		self.keyMap['computehrvfeatures'] = ['hrvfeatures']
		self.keyMap['beatclassification'] = ['beatclassification','pvcevents']
		self.keyMap['vfibevents'] = ['vfibevents']
		self.keyMap['vtachvrytevents'] = ['vtachvrytevents']
		self.keyMap['svtachevents'] = ['svtachevents']
		self.keyMap['bradevents'] = ['bradevents']
		self.keyMap['extachsebradevents'] = ['extachsebradevents']
		self.keyMap['pausasysevents'] = ['pausasysevents']
		
		self.config = {}
		self.config['compression'] = {'nodes':['compress'],'output':'compress'}
		self.config['rpeaks'] = {'nodes':['segmentation'],'output':'segmentation'}
		self.config['rrintervals'] = {'nodes':['segmentation'],'output':'segmentation'}
		self.config['pvcevents'] = {'nodes': ['segmentation','beatclassification'],'output':'beatclassification'}
		self.config['hrvfeatures'] = {'nodes':  ['segmentation','computehrvfeatures'],'output':'computehrvfeatures'}
		self.config['afibevents'] = {'nodes':  ['segmentation','afibevents'],'output':'afibevents'}
		self.config['beatclassification'] = {'nodes':  ['segmentation','beatclassification'],'output':'beatclassification'}
		self.config['vfibevents'] = {'nodes':  ['segmentation','beatclassification','vfibevents'],'output':'vfibevents'}
		self.config['vtachvrytevents'] = {'nodes':  ['segmentation','beatclassification','vtachvrytevents'],'output':'vtachvrytevents'}
		self.config['svtachevents'] = {'nodes':  ['segmentation','beatclassification','svtachevents'],'output':'svtachevents'}
		self.config['bradevents'] = {'nodes':  ['segmentation','beatclassification','bradevents'],'output':'bradevents'}
		self.config['extachsebradevents'] = {'nodes':  ['segmentation','beatclassification','extachsebradevents'],'output':'extachsebradevents'}
		self.config['pausasysevents'] = {'nodes':  ['segmentation','pausasysevents'],'output':'pausasysevents'}
		
		#print "PipeCtrl: ", self.config
		
		self.session.register(self.onPipelineConnectRequest,self.pipeConnectUrl)
		self.session.register(self.onPipelineDisconnectRequest,self.pipeDisconnectUrl)
		
		self.log.info("PipeCtrl: Pipeline Controller has been enabled for access.")
	
	def getPipelineKeysFromNodeKey(self, key, requiredPipeKeys):
		return self.keyMap[key]
	
	def getOutputNodesFromKeys(self,keys):
		nodes = []
		for key in keys:
			nodes.append(self.config[key]['output'])
		return nodes
	
	def getNodeOutUrl(self,name,id):
		return u"com.node." + name + ".output." + id
	
	@inlineCallbacks
	def onPipelineConnectRequest(self,sessionId,requiredPipeKeys):
		
		self.log.info("PipeCtrl: pipeline connect request received. Session : " + sessionId)
		
		outUrls = []
		active = []
		
		alertUrl = u"com.ospp.session.pipeline.setup.complete." + sessionId
		outUrls = []
		
		outputNodes = self.getOutputNodesFromKeys(requiredPipeKeys)
		#print outputNodes
		
		inUrl = u"com.pipeline.input." + sessionId
		
		for key in requiredPipeKeys:
			path = self.config[key]['nodes']
			
			pipelineKeys = ""
			nodeInUrl = inUrl
			for node in path:
				
				nodeOutUrl = self.getNodeOutUrl(node,sessionId)
				
				if node not in active:
					
					pipelineKeys = self.getPipelineKeysFromNodeKey(node, requiredPipeKeys)
					if node in outputNodes:
						outUrls.append(nodeOutUrl)
				
					print(pipelineKeys)
					print(nodeInUrl)
					print(nodeOutUrl)
					
					yield self.session.call(self.compCtrl.active[node], sessionId, nodeInUrl, nodeOutUrl,pipelineKeys, 1)
			
					active.append(node)

				nodeInUrl = nodeOutUrl
	
		#print outUrls
		self.log.info("PipeCtrl: Active Nodes : " + str(active) + " - Session : " + sessionId)
		
		"""nodeKey = "compress"
			pipelineKey = "compression"
			node0OutUrl = self.getPipelineOutUrl(pipelineKey,sessionId)
			
			if pipelineKey in requiredPipeKeys:
			outUrls.append(node0OutUrl)
			
			yield self.session.call(self.compCtrl.active[nodeKey], sessionId, inUrl, node0OutUrl,"compression", 1)
			
			nodeKey = "detectrpeaks"
			pipelineKey = "rpeaks"
			node1OutUrl = self.getPipelineOutUrl(pipelineKey,sessionId)
			
			if pipelineKey in requiredPipeKeys:
			outUrls.append(node1OutUrl)
			
			yield self.session.call(self.compCtrl.active[nodeKey], sessionId,node0OutUrl,node1OutUrl,"rpeaks", 1)
			
			nodeKey = "tachogram"
			pipelineKey = "rrintervals"
			node2OutUrl = self.getPipelineOutUrl(pipelineKey,sessionId)
			
			if pipelineKey in requiredPipeKeys:
			outUrls.append(node2OutUrl)
			
			yield self.session.call(self.compCtrl.active[nodeKey], sessionId,node1OutUrl,node2OutUrl,"rrintervals", 1)
			
			nodeKey = "detectpvcevents"
			pipelineKey = "pvcevents"
			node3OutUrl = self.getPipelineOutUrl(pipelineKey,sessionId)
			
			if pipelineKey in requiredPipeKeys:
			outUrls.append(node3OutUrl)
			
			yield self.session.call(self.compCtrl.active[nodeKey], sessionId,node2OutUrl,node3OutUrl,"pvcevents", 1)
			
			nodeKey = "computehrvfeatures"
			pipelineKey = "hrvfeatures"
			node4OutUrl = self.getPipelineOutUrl(pipelineKey,sessionId)
			
			if pipelineKey in requiredPipeKeys:
			outUrls.append(node4OutUrl)
			
			yield self.session.call(self.compCtrl.active[nodeKey], sessionId,node3OutUrl,node4OutUrl,"hrvfeatures", 1)"""
		
		self.log.info("PipeCtrl: Pipeline Setup is completed. Session : " + sessionId)
		
		yield self.session.publish(alertUrl,inUrl,outUrls,active)
	#for key in self.compCtrl.active.keys() :
	#print key
	
	@inlineCallbacks
	def onPipelineDisconnectRequest(self,sessionId,activeNodes):
		
		self.log.info("PipeCtrl: pipeline disconnect request received. Session : " + sessionId)
		for node in activeNodes:
			yield self.session.call(self.compCtrl.active[node],sessionId, None, None, None, 0)
		
		self.log.info("PipeCtrl: All nodes have been disconnected from the pipeline. Session : " + sessionId)
