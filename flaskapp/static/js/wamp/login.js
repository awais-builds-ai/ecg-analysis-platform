

connection.onopen = function( session, details){
     console.log("Connected to WAMP Network");
    

     handleCodeAlert()

     sessionId = Cookies.get('session_id')
     if (sessionId !== undefined){
          authenticate()
     }

     function authenticate(){
          session.call(sessionStatusCheckUri,[sessionId]).then(
               function(response){
                    if (response['status'] == true) {
                         $(location).attr('href','/home')
                    } 
               },
               function(error){
                    console.log(error)
               }
          );
      }

     

     function handleCodeAlert(){
         var urlParams = new URLSearchParams(window.location.search);
         code = urlParams.get('code')
         if (code !== undefined) {
               message = ""
                if (code == -1){
                    message = "You have been logged out because of inactivity. "
                    addAlert(2, message, false, 0 )
                } else if (code == -2){
                    message = "You have been logged out successfully."
                    addAlert(1, message, false, 0 )
                } else if (code == -3){
                    message = "Session is not active."
                    addAlert(2, message, false, 0 )
                }
         }
         
     }

     function handleRedirect(){
          var urlParams = new URLSearchParams(window.location.search);
          code = urlParams.get('code')
          if (code == -3){
               redirectUrl = Cookies.get('redirect_url')
               if (redirectUrl !== undefined){
                    $(location).attr("href", redirectUrl)                               
               } else {
                     $(location).attr("href", baseAppUrl + "home")  
               }  
          } else {
              $(location).attr("href", baseAppUrl + "home")   
          }
          Cookies.remove('redirect_url')
     }

     $('#login-to-wamp').click(function(){	
     			username = $('#username').val()
     			password = $('#password').val() 

     			session.call(sessionOpenUri,[username, password]).then(
     				function (response){



                              $('.alerts').empty() 

     					resultMessage = response['status']['result_msg']
     				
     					if (response['status']['result_code'] == 200){
                                   addAlert(2, resultMessage, false, 0)
     						return
                              }

                              addAlert(1, resultMessage, false, 0)

     					payload = response['payload']

     					console.log(payload['session_id'])
     					Cookies.set('session_id', payload['session_id'])
     					Cookies.set('request_url', payload['request_url'])
                              Cookies.set('response_url', payload['response_url'])
                              Cookies.set('notification_url', payload['notification_url'])

                              connection.close() 

                              handleRedirect()
                              
     				
     		},
     		function (err){
     			console.log(err)
     		});
     			
     });
 }



