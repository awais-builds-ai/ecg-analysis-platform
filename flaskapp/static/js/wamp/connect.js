
// WAMP Interface Connection Javascript File 

realmName = "ospp-engine"                         // realm-name 
wampRouterUrl = (document.location.protocol === "http:" ? "ws:" : "wss:") + "//" + document.location.host + "/ws";
console.log("WAMP Router URL: " + wampRouterUrl)

sessionOpenUri = "com.uri.open.session"
sessionCloseUri = "com.uri.close.session"
sessionStatusCheckUri = "com.uri.session.status.check"

baseAppUrl = document.location.protocol + "//" + document.location.host + "/"
//console.log("BASE App URL " + baseAppUrl)

var connection = new autobahn.Connection({
        url: wampRouterUrl,
        realm : realmName
});

connection.open()

// API Request 
function doApiRequest(session, requestId, key, parameters){
	session.publish(self.requestUrl, [key, parameters, requestId])
}





 

