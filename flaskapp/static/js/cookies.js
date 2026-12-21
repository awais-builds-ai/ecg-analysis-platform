
isSessionIdPresent = false
sessionId = Cookies.get('session_id')
if (sessionId !== undefined) {
	//console.log("SESSION ID " + sessionId)
	isSessionIdPresent = true 
} else {
	$(location).attr("href",baseAppUrl + "login.html")
}

requestUrl = Cookies.get('request_url')
responseUrl = Cookies.get('response_url')
notificationUrl = Cookies.get('notification_url')