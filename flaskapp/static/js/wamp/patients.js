

connection.onopen = function( session, details){
	 console.log("Connected to WAMP Network..");
	 
	 authenticate() 

	 function getParameters(){
	 	var urlParams = new URLSearchParams(window.location.search);
	 	self.locationId = urlParams.get('location')
	 	if (self.locationId == undefined){
	 		$(location).attr('href','/home')
	 	}
	 }
	 
	 function authenticate(){
	 	session.call(sessionStatusCheckUri,[sessionId]).then(
	 		function(response){

	 			if (response['status'] == false){
	 				Cookies.set('redirect_url', window.location.href)
	 				redirectUserToLoginPage(-3) 
	 				return 
	 			}

	 			getParameters()
	 			if (response['user_info']['user_group'] == 2 && self.locationId == '2'){
	 				$(location).attr('href','/home')
	 			}

	 			$('.username-info').html('Welcome <strong>' + response['user_info']['username'] + '</strong>')
	 			$('.active_session_id').html('<strong>' + response['session_id'] + '</strong>')
	 			$('.active_sessions_count').html('<strong>' + response['active_sessions_count'] + '</strong>')

	 			
	 			setPatientLocation(self.locationId)

	 			self.requestId = String(Math.floor(Math.random() * 10000))
	 			session.subscribe(self.responseUrl + "." + self.requestId, onReceiveResponse)
         		session.subscribe(self.notificationUrl, onReceiveNotification)

	 			parameters = {'location_id': self.locationId}
	 			doApiRequest(session, self.requestId, "fetch_patients", parameters)

	 		},
	 		function(error){
	 			console.log(error)
	 		}
	 	);
	 }

	 // Click/Touch Events Handler 

	 $(document).on('click','.card-link',function(){
	 		id = $(this).attr('id') 
	 		components = id.split('-')
	 		sourceId = components[2]
	 		patientId = components[1]

	 		connection.close() 
	 		
	 		console.log("Redirecting")
	 		redirectUrl = baseAppUrl + "patient_recording_segments?"
	 		redirectUrl = redirectUrl + "location=" + self.locationId 
	 		redirectUrl = redirectUrl + "&source=" + sourceId 
	 		redirectUrl = redirectUrl + "&patient=" + patientId 
	 		$(location).attr('href', redirectUrl)
	  });

	 // API Response 
     function onReceiveResponse(payload){
	 		key = payload[0]
	 		response = payload[1]
	 		if (key == "patients_list"){
	 			displayPatientsList(response['patients'], response['sources'])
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
	 function displayPatientsList(patientsList, sources){

	 	$('#patients').empty() 
	 	for (index in patientsList){
	 		patientId = patientsList[index]['id']
	 		nickName = patientsList[index]['nick_name']
	 		email = patientsList[index]['email']
	 		
	 		cardHtml = "<div class='col-sm-3' style='margin-bottom:20px;'><div class='card'><div class='card-body'>"
	 		cardHtml = cardHtml + "<h4 class='card-title'>" + nickName + "</h4><p class='card-text'>" + email + "</p>"

	 		linkHtml = ""
	 		for (index in sources){
	 			label = sources[index]['name'] + " Recording"
	 			sourceId = sources[index]['id']
	 			linkHtml = linkHtml + "<a href='#' id='patient-" + patientId + "-" + sourceId + "' class='card-link'>" + label + "</a><br/>"
	 		}
	 		cardHtml = cardHtml + linkHtml
	 	
	 		cardHtml = cardHtml + "</div></div></div>"
			$('#patients').append(cardHtml)
	 	}
	 	$('.patients-count').html(patientsList.length)
     }


     // Logout Function 
     $('#logout_from_wamp').click(function(){
	 		session.call(sessionCloseUri,[sessionId]).then(
	 			function(response){
	 				//console.log(response)
	 				connection.close() 
	 				redirectUserToLoginPage(-2)
	 			},
	 			function(error){
	 				console.log(error)
	 			}
	 		);
	 });
};