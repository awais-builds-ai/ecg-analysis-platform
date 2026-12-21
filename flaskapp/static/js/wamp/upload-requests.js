
connection.onopen = function( session, details){
	 console.log("Connected to WAMP Network");

	 authenticate()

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

	 			setupFileUploader()
	 			self.userId = response['user_info']['id']

	 			$('.username-info').html('Welcome <strong>' + response['user_info']['username'] + '</strong>')

	 			$('.active_session_id').html('<strong>' + response['session_id'] + '</strong>')
	 			$('.active_sessions_count').html('<strong>' + response['active_sessions_count'] + '</strong>')

	 			self.requestId = String(Math.floor(Math.random() * 10000))
	 			session.subscribe(self.responseUrl + "." + self.requestId, onReceiveResponse)
         		session.subscribe(self.notificationUrl, onReceiveNotification)

         		doApiRequest(session, self.requestId, "fetch_upload_requests_history", {})

	 		},
	 		function(error){
	 			console.log(error)
	 		}
	 	);
	 }

	 $(document).on('click','.view-request-detail',function(){
	 		id = $(this).attr('id') 
	 		components = id.split('-')
	 		requestId = components[1]
	 		
	 		console.log("Redirecting")
	 		redirectUrl = baseAppUrl + "upload_request_detail"
	 		redirectUrl = redirectUrl + "?uploadId=" + self.requestId
	 		$(location).attr('href', redirectUrl)
	  });

	 // API Response 
	 function onReceiveResponse(payload){
	 		key = payload[0]
	 		response = payload[1]
	 		if (key == "history"){
	 			displayRequestsHistory(response["requests"])
	 		}
     }

     // On Receive Notification 

   	function onReceiveNotification(payload){
        notification = payload[0]
        hideAlert(self.waitAlert)
        if (notification['code'] == -1){
        	 redirectUserToLoginPage(-1)
        } else {

        	 addAlert(notification['type'], notification['message'], notification['timeout'], notification['timeoutValue'])
        }
  	   
   	 }

     // Helper Functions
     function setupFileUploader(){
     		var fineUploader = new qq.FineUploader({
            element: document.getElementById("upload-file-container"),
            template: 'qq-template-gallery',
            request: {
                method: "POST",
                endpoint: '/upload'
            },
            multiple: false, 
            validation: {
                allowedExtensions: ['zip']
            },
            callbacks: {
                onComplete: function(id, name, response, xhr) {
                    if (response["success"] == true) {
                         var uuid = fineUploader.getUuid(id)
                         createImportFileRequest(uuid)
                        
                    }
    
                }
            }
        });
     }

     function createImportFileRequest(uuid){
     		self.waitAlert = addAlert(0, "Please give system a moment to add newly uploaded file in import queue.", true, 2000)
     		doApiRequest(session, self.requestId, "import_file_request", {'uuid': uuid, 'userId': self.userId})
     }

     function displayRequestsHistory(requests){
	 		$('.requests-history').empty()

	 		for (index in requests){
	 			request = requests[index]
	 			htmlCode = "<tr> <th scope='row'>" + (parseInt(index) + 1) + "</th>"
	 			htmlCode = htmlCode + "<td>" + request.requestId + "</td>"

	 			status = "Queued"
	 			if(request.status == 1){ status = "Imported" }

	 			htmlCode = htmlCode + "<td>" + status + "</td>"
	 			htmlCode = htmlCode + "<td>" + convertUnixTimeStampToDateTimeFormat(request.submitted_at) + "</td>"
     			if (request.status == 1){
     				htmlCode = htmlCode + "<td><a href='#' id='request-" + request.id + "' class='btn btn-primary view-request-detail'>View</a></td>"
     			} else if (request.status == 0) {
     				htmlCode = htmlCode + "<td></td>"
     			}
     			htmlCode = htmlCode + "</tr>"
     			$('.requests-history').append(htmlCode)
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