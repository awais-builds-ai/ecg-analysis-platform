// Application Utility Shared Javascript Functions

function redirectUserToLoginPage(code){
	 Cookies.remove('session_id')
	 Cookies.remove('response_url')
   Cookies.remove('notification_url')
	 Cookies.remove('request_url')
	 $(location).attr("href",baseAppUrl + "?code=" + code)
}

 function setPatientLocation(location){
	  if (location == 1) {
	     	$('.patients-location').html('Indian Clinical Patients')
	  } else if(location == 2){
	        $('.patients-location').html('Oulu Clinical Patients')
	  } else if(location == 3){
          $('.patients-location').html('Varala Subjects')
    }
 }

 function setPatientName(nickName){
 		$('.patient-name').html("<strong>" + nickName + "</strong>")
 }

  // Mode: 0 -> Primary, Mode : 1 -> Success, Mode : 2 -> Error 
  // Alert Text : HTML Text to display on Alert 
  // Timeout : true or false: if alert is automatically dismissed after timeoutValue seconds elapsed 
  // TimeoutValue: timeout value in milliseconds. 

 function addAlert(mode, alertText, timeout, timeoutValue) {

 		  alertStyle = "alert-primary"
 		  if (mode == 1){
 		  	alertStyle = "alert-success"
 		  } else if(mode == 2){
 		  	alertStyle = "alert-danger"
 		  }

 		  rand = Math.floor(Math.random() * 10000)
 		  personalClass = "alert-" + rand

 		  html =  "<div class='alert " + alertStyle + " alert-dismissable show fade " + personalClass + "' role='alert'>"
 		  html =  html + alertText 
 		  html = html + "<button type='button' class='close' data-dismiss='alert' aria-label='Close'>"
 		  html = html + "<span aria-hidden='true'>&times;</span></button>"
 		  $('.alerts').append(html)

 		  if (timeout == true){
 		  		setTimeout(hideAlert, timeoutValue, personalClass)
 		  }
 		  return personalClass
     }

 function hideAlert(className){
 		$('.' + className).alert('close')
 }

 function convertUnixTimeStampToDateTimeFormat(timestamp){
     		var timestamp = moment.unix(timestamp);
     		return timestamp.format('YYYY-MM-DD HH:mm:ss')
  }

  function convertUnixTimeStampToTime(timestamp){
        var timestamp = moment.unix(timestamp);
        return timestamp.format('HH:mm:ss')
  }

  function formatSeconds(seconds){
     	minutes = Math.floor((seconds/60))
     	seconds = Math.floor((seconds%60))
     	return minutes + " m " + seconds + " s" 
  }

  function getType(type){
     if(type ==1) {return "ECG"}
     else if (type == 2){return "ACC"}
  }