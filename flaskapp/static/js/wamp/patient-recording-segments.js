
connection.onopen = function( session, details){
	
	 console.log("Connected to WAMP Network");
	 self.recordType = 1
	 authenticate() 
	
	 function getParameters(){

	 	var urlParams = new URLSearchParams(window.location.search);
	 	self.locationId = urlParams.get('location')
	 	self.sourceId = urlParams.get('source')
	 	self.patientId = urlParams.get('patient')

	 	if (self.locationId == undefined || self.sourceId == undefined || self.patientId == undefined) {
	 		$(location).attr('href', '/home')
	 	}

	 	$('.patients-location').attr('href','/patients?location='+self.locationId)
	 }
	 
	 function authenticate(){
	 	session.call(sessionStatusCheckUri,[sessionId]).then(
	 		function(response){

	 			if (response['status'] == false) {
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

				doApiRequestWrapper(true)

				
	 		},
	 		function(error){
	 			console.log(error)
	 		}
	 	);
	 }

	 // API Response 
	 function onReceiveResponse(payload) {
	 		key = payload[0]
	 		response = payload[1]

	 		if (key == "patient_recording_segments"){
	 			displayRecordingSegmentsList(response["segments"])
	 		}
	 		if (key == "metadata"){
	 			self.patient = response['patient_info']
	 			setPatientName(self.patient['nick_name'])

	 			showSourceOptions(response['sources']) 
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

	 // doApiRequest Wrapper 

	 function doApiRequestWrapper(metadata){
	 	parameters =  {'location_id': self.locationId, 'source_id': self.sourceId, 'patient_id': self.patientId, 'record_type': self.recordType, 'metadata': metadata}
		doApiRequest(session,self.requestId, "fetch_patient_recording_segments", parameters )
		showSegmentsFetchAlert() 
	 }

 	 // Main Click/Touch event handlers. 

	 $(document).on('change','.source-option',function(){
	 		id = $(this).attr('id') 
	 		components = id.split('-')
	 		self.sourceId = components[1]
	 		doApiRequestWrapper(false)
	  });

	 $(document).on('change','.type-option',function(){
	 		id = $(this).attr('id') 
	 		components = id.split('-')
	 		self.recordType = components[1]
	 		doApiRequestWrapper(false)
	  });

     $(document).on('click','.view-recording-segment',function(){
	 		id = $(this).attr('id') 
	 		components = id.split('-')
	 		segmentId = components[1]
	 		
	 		console.log("Redirecting")
	 		redirectUrl = baseAppUrl + "recording_segment_analysis"
	 		redirectUrl = redirectUrl + "?location=" + self.locationId + "&source=" + self.sourceId
	 		redirectUrl = redirectUrl + "&patient=" + self.patientId + "&segment=" + segmentId
	 		$(location).attr('href', redirectUrl)
	  });

 
     // Helper Functions 

	 function displayRecordingSegmentsList(recordingSegments){
	 		
	 		$('.segments-count').html(recordingSegments.length + " segments")
	 		$('.segments-list').empty()

	 		hideAlert(self.segmentsFetchWaitAlert)

	 		if (recordingSegments.length == 0) {
	 			alertText = "No recording segments available for selected source."
	 			addAlert(2, alertText, false , 0)
	 			return
	 		}

	 		displayRecordingTimeline(recordingSegments)

	 		for (index in recordingSegments){
	 			recordingSegment = recordingSegments[index]
	 			htmlCode = "<tr> <th scope='row'>" + (parseInt(index) + 1) + "</th>"
     			htmlCode = htmlCode + "<td>" + convertUnixTimeStampToDateTimeFormat(recordingSegment['start']) + "</td>"
     			htmlCode = htmlCode + "<td>" + convertUnixTimeStampToDateTimeFormat(recordingSegment['end']) + "</td>"
     			htmlCode = htmlCode + "<td>" + formatSeconds(recordingSegment['duration']) + "</td>"
     			htmlCode = htmlCode + "<td>" + recordingSegment['sampling_frequency'] + " Hz</td>"
     			htmlCode = htmlCode + "<td>" + getType(recordingSegment['type']) + "</td>"

     			if (self.recordType == 1){
     				htmlCode = htmlCode + "<td><a href='#' id='segment-" + recordingSegment['id'] + "' class='btn btn-primary view-recording-segment'>View</a></td>"
     			} else if (self.recordType == 2) {
     				htmlCode = htmlCode + "<td></td>"
     			}
     	
     			htmlCode = htmlCode + "</tr>"
     			$('.segments-list').append(htmlCode)
	 		}

	 		//addAlert(1, "<strong> Success! </strong> Recording Segments fetch has been completed.", true, 1000)
     }

     function displayRecordingTimeline(recordingSegments){
     		console.log("we should be showing timeline now...")

     		$('#recording_timeline').empty() 

     		var container = document.getElementById('recording_timeline');

     		var groups = [{
			    id: 1,
			    content: 'ECG'
			  },
			  {
			  	id: 2, 
			  	content: 'ACC'
			  }
			];

			style = "background-color: red; "
  			// Create a DataSet (allows two way data-binding)
  			var dataSetItems = []
  			var id = 1
  			for (index in recordingSegments){
  				segment = recordingSegments[index]
  				dataSetItem = {
  					id : segment.id,
  					content: '',
  					group: segment.type,
  					style: style,
  					start: new Date(segment.start * 1000),
  					end: new Date(segment.end * 1000),
  					title: segment.identifier,
  					type: 'range',

  				}
  				dataSetItems.push(dataSetItem)
  				id = id + 1
  			}
  			console.log(dataSetItems)
			 var items = new vis.DataSet(dataSetItems);

  			// Configuration for the Timeline
  		    var options = {stack: false };

  			// Create a Timeline
  			var timeline = new vis.Timeline(container, items, groups, options);
     }

     function showSourceOptions(sources){

     		$('.source-button-options').empty()
     		htmlCode = "<p class='h5 mt-1 mr-3'> <strong> Source </strong></p>"
     		for (index in sources){
     				htmlCode = htmlCode + "<label class='btn btn-success'>"
     				htmlCode = htmlCode + "<input class='source-option' type='radio' name='options' id='source-" + sources[index]['id'] + "'autocomplete='off'>"
     				htmlCode = htmlCode + sources[index]['name'] + "</label>"
     		}
     		$('.source-button-options').append(htmlCode)

     		$('#source-' + self.sourceId).attr('checked',true);
     		$('#source-' + self.sourceId).parent().addClass("active")
     } 

    function showSegmentsFetchAlert(){
     	$('.alerts').empty() 

     	//addAlert(0, "<strong>Message:</strong> Timeline view of recording segments is under-construction.", false, 0)
		//addAlert(0, "<strong>Message:</strong> Accelerometer signal view will be available later.", false, 0)

     	self.segmentsFetchWaitAlert = addAlert(0, "<strong> Hang On! </strong> We are fetching the recording segments for you....", false, 0)
     	$('.segments-count').html("0 segments")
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