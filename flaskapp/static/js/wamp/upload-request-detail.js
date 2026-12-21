
connection.onopen = function( session, details){
	 console.log("Connected to WAMP Network");

	 authenticate()

	 function getParameters(){

	 	var urlParams = new URLSearchParams(window.location.search);
	 	self.uploadId = urlParams.get('uploadId')

	 	if (self.uploadId == undefined) {
	 		$(location).attr('href', '/home')
	 	}
	 }


	 function authenticate(){
	 	session.call(sessionStatusCheckUri,[sessionId]).then(
	 		function(response){

	 			if (response['status'] == false){
	 				redirectUserToLoginPage(-3) 
	 				return 
	 			}

	 			if(response['user_info']['upload_feature'] == 0){
	 				$(location).attr('href','/home')
	 			}

	 			getParameters()

	 			$('.username-info').html('Welcome <strong>' + response['user_info']['username'] + '</strong>')

	 			$('.active_session_id').html('<strong>' + response['session_id'] + '</strong>')
	 			$('.active_sessions_count').html('<strong>' + response['active_sessions_count'] + '</strong>')

	 			self.requestId = String(Math.floor(Math.random() * 10000))
	 			session.subscribe(self.responseUrl + "." + self.requestId, onReceiveResponse)
         		session.subscribe(self.notificationUrl, onReceiveNotification)

         		doApiRequest(session, self.requestId, "fetch_upload_request_detail", {"upload_id" : self.uploadId})

	 		},
	 		function(error){
	 			console.log(error)
	 		}
	 	);
	 }

	 // API Response 
	 function onReceiveResponse(payload){
	 		key = payload[0]
	 		response = payload[1]
	 		if (key == "detail"){
	 			setLabels(response.detail)
	 			displayIssues(response.issues)
	 		}
	 		
     }

     // On Receive Notification 

   	function onReceiveNotification(payload){
        notification = payload[0]
        if (notification['code'] == -1){
        	 redirectUserToLoginPage(-1)
        } else {

        	 addAlert(notification['type'], notification['message'], notification['timeout'], notification['timeoutValue'])
        }
  	   
   	 }

     // Helper Functions

     function setLabels(detail){
     	$('.request').html(detail.requestId)
     	$('.username').html(detail.username)
     	$('.files-found').html(detail.files_found)
     	$('.files-imported').html(detail.files_imported)
     	$('.status').html("Imported")
     	$('.queued').html(convertUnixTimeStampToDateTimeFormat(detail.submitted_at))
     	$('.imported').html(convertUnixTimeStampToDateTimeFormat(detail.processed_at))
     }
   
     function displayIssues(issues){
	 		$('.upload-issues').empty()

	 		for (index in issues){
	 			issue = issues[index]
	 			htmlCode = "<tr> <th scope='row'>" + (parseInt(index) + 1) + "</th>"
	 			htmlCode = htmlCode + "<td>" + issue.file_name + "</td>"

	 			htmlCode = htmlCode + "<td>" + issue.reason + "</td>"
	 			htmlCode = htmlCode + "<td>" + convertUnixTimeStampToDateTimeFormat(issue.time_stamp) + "</td>"
     			htmlCode = htmlCode + "</tr>"
     			$('.upload-issues').append(htmlCode)
	 		}

     }

	
     // Logout Function 
     $('#logout_from_wamp').click(function(){
	 		session.call(sessionCloseUri,[sessionId]).then(
	 			function(response)
	 			{
	 				//console.log(response)
	 				redirectUserToLoginPage(-2)
	 				connection.close() 
	 			},
	 			function(error){
	 				console.log(error)
	 			}
	 		);
	 });
};