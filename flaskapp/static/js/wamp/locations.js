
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


	 			$('.username-info').html('Welcome <strong>' + response['user_info']['username'] + '</strong>')

	 			$('.active_session_id').html('<strong>' + response['session_id'] + '</strong>')
	 			$('.active_sessions_count').html('<strong>' + response['active_sessions_count'] + '</strong>')

	 			if(response['user_info']['upload_feature'] == 1){
	 				addUploadDataOption()
	 			}
	 			
	 			self.requestId = String(Math.floor(Math.random() * 10000))
	 			session.subscribe(self.responseUrl + "." + self.requestId, onReceiveResponse)
         		session.subscribe(self.notificationUrl, onReceiveNotification)
	 			
	 			doApiRequest(session, self.requestId, "fetch_locations", {})

	 		},
	 		function(error){
	 			console.log(error)
	 		}
	 	);
	 }

	 $(document).on('click','.btn-view-patient',function(){
	 		cardId = $(this).attr('id') 
	 		locationId = cardId.split("-")[1]
	 		//console.log("Redirecting")
	 		connection.close() 
	 		$(location).attr('href',baseAppUrl + "patients?location=" + locationId)
	  });

	 $(document).on('click','#upload_data',function(){
	 		$(location).attr('href', baseAppUrl + "upload_requests")
	  });

	 // API Response 
	 function onReceiveResponse(payload){
	 		key = payload[0]
	 		response = payload[1]
	 		if (key == "locations"){
	 			displayLocations(response["locations"])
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
	 function displayLocations(locations){
	 		$('#locations').empty() 
	 		for (index in locations){
	 			locationName = locations[index]['location_name']
	 			locationId = locations[index]['id']
	 			locationDescription = locations[index]['description']
	 			cardHtml = "<div class='col-sm-6' style='margin-bottom:20px;'><div class='card'><div class='card-body'><h4 class='card-title'>" + locationName + "</h4><p class='card-text'>" + locationDescription + "</p><button type='button' id='location-" + locationId + "' class='btn btn-success btn-view-patient'>View Patients</button></div></div></div>"
				$('#locations').append(cardHtml)
	 		}
	 		$('.locations-count').html(subjectLocations.length)
	 }

	 function addUploadDataOption(){
	 		$('.upload-option').html('<button type="button" id="upload_data" class="btn btn-success float-right">Upload Data</button>')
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