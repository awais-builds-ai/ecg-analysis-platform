
connection.onopen = function( session, details){
	 console.log("Connected to WAMP Network");
   authenticate() 

   function getParameters(){

     var urlParams = new URLSearchParams(window.location.search);
     self.locationId = urlParams.get('location')
     self.sourceId = urlParams.get('source')
     self.patientId = urlParams.get('patient')
     self.segmentId = urlParams.get('segment')

     if (self.locationId == undefined || self.sourceId == undefined || self.patientId == undefined || self.segmentId == undefined) {
       $(location).attr('href', '/home')
     }

      $('.patients-location').attr('href','/patients?location='+self.locationId)
      $('.patient-name').attr('href','/patient_recording_segments?location='+self.locationId+'&source='+self.sourceId+'&patient='
        +self.patientId)
   }
	 
	 function authenticate(){
	 	session.call(sessionStatusCheckUri,[sessionId]).then(
	 		function(response){

	 			 if (response['status'] == false) {
            connection.close() 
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

          self.recordingWindowDuration = 7.1 // In Seconds. 

          self.requestId = String(Math.floor(Math.random() * 10000))
          session.subscribe(self.responseUrl + "." + self.requestId, onReceiveResponse)
          session.subscribe(self.notificationUrl, onReceiveNotification)
          doApiRequestWrapper(true)

          self.resultsWaitAlert = addAlert(0, "<strong> Hang on!</strong> We are retreiving results, alarm and pipeline config options for you....", false, 0)
  
         // addAlert(0, "<strong>Message:</strong> ECG Recording Zoom feature will be available later...." , false, 0)
         // addAlert(2, "<strong>Message:</strong> Alarm Overlay is in Beta... Please report if you see any bug...", false, 0)
        
	 		},
	 		function(error){
	 			console.log(error)
	 		}
	 	);
	 }

	 $('#logout_from_wamp').click(function(){
	 		if (!isSessionIdPresent){
	 			redirectUserToLoginPage() 
	 			return
	 		}
	 		session.call(sessionCloseUri,[sessionId]).then(
	 			function(response){
	 				console.log(response)
	 				redirectUserToLoginPage() 
	 			},
	 			function(error){
	 				console.log(error)
	 			}
	 		);
	 });

   // doAPI Request Wrapper 

   function doApiRequestWrapper(metadata){
      parameters = {'location_id': self.locationId, 'segment_id': self.segmentId, 'patient_id': self.patientId, 'metadata': metadata}
      doApiRequest(session, self.requestId, "fetch_patient_recording_segment_analysis", parameters )
   }

   // API Response 

   function onReceiveResponse(payload) {
      key = payload[0]
      response = payload[1]
      if (key == "patient_recording_segment_analysis"){
          displayAnalysis(response["analysis"]) 
      }

      if (key == "alarms"){
          setupRangeSlider() 
          displayAlarms(response['alarms'])
      }

      if (key == "pipelines_status"){
          self.pipelines = response['status']
          loadPipelinesStatus() 
      }

      if (key == "stream_frame"){
         handleRecordStreamingFrame(response.recording)
      }

      if (key == "metadata"){
        self.patient = response['patient_info']
        setPatientName(self.patient['nick_name'])

        self.segment = response['segment_info']
        setLabels() 

        self.accSegment = response['acc_segment_info']

        // Extract Global Common Information from segment information data structure.
        windowSize = Math.floor(self.recordingWindowDuration * self.segment.sampling_frequency)
        limit = self.segment.size 
        fs = self.segment.sampling_frequency

        if (self.accSegment != null) {
          accFs = self.accSegment.sampling_frequency
          accWindowSize = Math.floor(self.recordingWindowDuration * accFs)
          accLimit = self.accSegment.size 
        }

        setTimeout(function(){
            endOfFrame = Math.floor(30 * fs);
            if (limit < endOfFrame) {
                fetchRecordStreamingFrame(0, limit, shouldfetchAlarms = true )
             } else {
                fetchRecordStreamingFrame(0, endOfFrame, shouldfetchAlarms = true)
            }
        }, 1500);
        
      }

      if (key == "analysis_request_status"){
        addAlert(1, response['message'], true, 2000)
        hideAlert(self.requestWaitAlert)
      }
   }

   // On Receive Notification 

   function onReceiveNotification(payload){
        notification = payload[0]
       
        if (notification['code'] == -1){
           redirectUserToLoginPage(-1)
        } else {
           if (notification['code'] == -400){
             handleNoAnalysisCase() 
           }
           addAlert(notification['type'], notification['message'], notification['timeout'], notification['timeoutValue'])
        }
   }

   // Main Click/Touch Event Handlers. 
	 
     $(document).on('click','.request-analysis',function(){
            
            pipelineKeys = []
            for(index in self.pipelines){
                key = self.pipelines[index]['key']
                if (self.pipelines[index]['display'] == true){
                    status = $('#' + key + '-pipeline').prop('checked');
                    if (status == 'true'){
                      pipelineKeys.push(key)
                    }
                } else {
                  pipelineKeys.push(key)
                }
            }
           
            parameters = {'segment_id': segmentId, 'pipeline_keys': pipelineKeys}
            doApiRequest(session, self.requestId, "pipeline_analysis_request" , parameters )
            self.requestWaitAlert = addAlert(0, '<strong> Hang on! </strong> We are sending your request to backend system.....', false,0 )
          
      });


     $(document).on('click','[class*="alarm-card-"]', function(){
            $('.alarm-card').removeClass("bg-dark")
            $(this).addClass("bg-dark")

            d3.selectAll("rect.alarm-overlay").remove()

            alarmStart = parseInt($(this).attr("start"))
            alarmEnd = parseInt($(this).attr("end"))
            alarmType = parseInt($(this).attr("type"))
            handleAlarmOverlay()
            isAlarmActive = true 

            if (isPlayingForward == false && isPlayingBackward == false){
                isMoveToAlarmOverlay = true 
                isAccMoveToAlarmOverlay = true 
                moveToAlarmOverlay()
            }
      })

     isPlayingForward = false 
     isPlayingBackward = false 

     $('.play-forward').click(function(){
          if (isPlayingForward == true){
              stopPlayingForward() 
          } else {
               playForward()
          }
     })
     $('.play-backward').click(function(){

          if (isPlayingBackward == true){
              stopPlayingBackward()
          } else {
              playBackward()
          }
     })

     // Helper Functions 

     function playForward(){
          if (frameEnd == limit && windowEnd == frameSize){
              return 
          }

          isPlayingForward = true 
          playRecording(1)
          $('.play-backward').attr("disabled", true)
          $('.forward-play-img').attr("src", "/static/images/svg_glyphs/si-glyph-square.svg")
     }

     function stopPlayingForward(){
          isPlayingForward = false 
          $('.play-backward').attr("disabled", false)
          $('.forward-play-img').attr("src", "/static/images/svg_glyphs/si-glyph-triangle-right.svg")
     }

     function playBackward(){

          if (frameStart == 0 && windowStart == 0){
              return 
          } 

          isPlayingBackward = true 
          playRecording(-1)
          $('.play-forward').attr("disabled", true)
          $('.backward-play-img').attr("src", "/static/images/svg_glyphs/si-glyph-square.svg")
     }

     function stopPlayingBackward(){
          isPlayingBackward = false
          $('.play-forward').attr("disabled", false)
          $('.backward-play-img').attr("src", "/static/images/svg_glyphs/si-glyph-triangle-left.svg")
     }

     function handleNoAnalysisCase(){
        hideAlert(self.resultsWaitAlert)

        for (i = 4; i <= 6; i++){
            $('#accordion' + i).hide()
        }
     }

     function setLabels(){
        $('.data-identifier').html(self.segment['identifier'])
        $('.segment-start-label').html(convertUnixTimeStampToDateTimeFormat(self.segment['start']))
        $('.segment-end-label').html(convertUnixTimeStampToDateTimeFormat(self.segment['end']))
        $('.duration-label').html(formatSeconds(self.segment['duration']))
        $('.datarate-label').html(self.segment['sampling_frequency'] + "Hz")

        $('.segment-start-end').html(convertUnixTimeStampToTime(self.segment['start']) + " - " + convertUnixTimeStampToTime(self.segment['end']))
     }

     function loadPipelinesStatus(){

        $('.pipelines').empty()
        for (index in self.pipelines){
            if (pipelines[index]['display'] == true){
                checkedStatus = ""
                if (pipelines[index]['status'] == true) {
                   checkedStatus = "checked"
                }
                html = "<div class='col-sm-6 mb-2' style='display:inline-block;'><div class='input-group'><span class='input-group-addon'>"
                html = html + "<input type='checkbox' " + checkedStatus + " id='" + self.pipelines[index]['key'] + "-pipeline'></span>"
                html = html + "<span class='input-group-addon'>" + self.pipelines[index]['name'] + "</span>"
                html = html + "</div></div>"
                $('.pipelines').append(html)
            }
        }

        addAlert(1, "<strong> Success !</strong> Pipeline Config Options Retreival : Completed", true, 2000)
     }

     // Alarm Notification Range Filter 
     
     var alarms; 
     function setupRangeSlider(){
        $("#range").ionRangeSlider({
              from: 80.0,
              type: "single",
              max: 100.0,
              min: 0.0,
              step: 5.0,
              postfix: "%",
              onChange: function (data) {
                  addAlarmCards(data["from"])
              }
         });
     }

     function addAlarmCards(threshold){
        $('.alarm-cards-body').empty()
        alarmCount = [0,0,0]

        for (index in self.alarms){
            background = ""
            if (self.alarms[index]["missing_percentage"] < threshold) {
                continue; 
            }
            if (self.alarms[index]['type'] == 0){
                background = "bg-danger"
                alarmCount[0] = alarmCount[0] + 1
            } else if (self.alarms[index]['type'] == 1){
                background = "bg-warning"
                alarmCount[1] = alarmCount[1] + 1
            } else if (self.alarms[index]['type'] == 2){
                background = "bg-success"
                alarmCount[2] = alarmCount[2] + 1
            }

             html = "<div class='col-lg-2'><div class='card text-white alarm-card alarm-card-" + index + " " + background + " ' style='max-width: 20rem; height:80px; cursor:pointer;'"
             html = html + "start=" + self.alarms[index]['marker'][0] + " end=" + self.alarms[index]['marker'][1]
             html = html + " type=" + self.alarms[index]['type'] + ">"
             html = html + "<div class='card-header' style='max-height:40px;'>" + self.alarms[index]['name'] + " (" + self.alarms[index]['missing_percentage'] + "%)</div>"
             html = html + "<div class='card-body'>"
             html = html + "<h6 class='card-title'>" + convertUnixTimeStampToTime(self.alarms[index]['window'][0]) + " - " + convertUnixTimeStampToTime(self.alarms[index]['window'][1]) + "</h6>"
             html = html + "</div></div></div>"
             $('.alarm-cards-body').append(html)
        }

        $('.red-alarms-count').html(alarmCount[0] + " Red")
        $('.yellow-alarms-count').html(alarmCount[1] + " Yellow")
        $('.green-alarms-count').html(alarmCount[2] + " Green")
     }

     function displayAlarms(alarms){

        self.alarms = alarms
        addAlert(1, "<strong> Success !</strong> Alarm Retreival : Completed", true, 2000)
        addAlarmCards(80.0)
     }


     // ECG and ACC recording stream handler Functions Space
     // Challenging Javascript (D3.js) 

     // Global Variables 

     var isFirstFrame = false 
     var leads = [[],[],[]]
     var ecgCharts = []
     var accCharts = []
     var leadGraphIds = ['es-lead-signal','as-lead-signal','ae-lead-signal']
     var ecgChartLegendTitles = ['ECG - ES Lead','ECG - AS Lead','ECG - AE Lead']
     var accSignal = [[]]
     var accSignalGraphIds = ['acc-signal']
     var accChartLegendTitle = ['ACC Signal']
     var windowStart = 0 
     var windowEnd = 0 
     var windowSize = 0 
     var fs = 0 
     var frameSize = 0 
     var frameStart = 0 
     var frameEnd = 0 

     var accFrameStart = 0 
     var accFrameEnd = 0
     var accFrameSize = 0 
     var accWindowStart = 0
     var accWindowSize = 0 
     var accWindowEnd = 0
     var accFs = 0 

     var graphRender = false 
     var isMoveToAlarmOverlay = false
     var isAccMoveToAlarmOverlay = false 
     var refreshFrame = true 
     var accRefreshFrame = true 

     var isFetchInProgress = false 

     var isAlarmActive = false
     var isOverlayVisible = false 
     var overlayStart;
     var overlayEnd;
     var alarmStart;
     var alarmEnd;
     var alarmType;
     

     // Handling Funtions

    function fetchRecordStreamingFrame(start, end, shouldfetchAlarms = false){
        $('.fetch-recording-frame').show()
        isFetchInProgress = true
        parameters = {'segment_id': self.segmentId, 'source_id': self.sourceId, 'start': start , 'end': end , 'should_fetch_alarms': shouldfetchAlarms}
        doApiRequest(session, self.requestId, "fetch_record_streaming_frame", parameters)
    }

    function constructLeadData(recording, startTime){
        data = [[],[],[]]
        for (index in recording.ES){
            x = new Date(startTime * 1000)
            if (recording.ES[index] != null){
               data[0].push({time: x, amplitude: recording.ES[index]})
            } else{
               data[0].push({time: x, amplitude: NaN})
            }
            if (recording.AS[index] != null){
               data[1].push({time: x, amplitude: recording.AS[index]})
            } else{
               data[1].push({time: x, amplitude: NaN})
            }
            if (recording.AE[index] != null){
               data[2].push({time: x, amplitude: recording.AE[index]})
            } else{
               data[2].push({time: x, amplitude: NaN})
            }
            startTime = startTime + (1/fs) 
        }
        return data
    }

    function constructAccData(recording, startTime){
       data = [[]]
       for (index in recording.acc){
          x = new Date(startTime * 1000)
          if (recording.acc[index] != null){
               data[0].push({time: x, amplitude: recording.acc[index]})
            } else{
               data[0].push({time: x, amplitude: NaN})
            }
            startTime = startTime + (1/accFs)
       }
       return data
    }

    function moveToAlarmOverlay(){

        if (isOverlayVisible == true){
            value = Math.floor(-1 * (overlayStart - windowStart - fs * 2.5))
            scrollRecording(value, 0)

            if (self.accSegment != null){
                accWindowStart = windowStart / (fs/accFs)
                accWindowEnd = windowEnd / (fs/accFs)
                moveSignalWindow(accSignal, accCharts, accWindowStart, accWindowEnd)
            }
            
        } else {
            start = Math.floor(alarmStart - Math.floor((fs * 30.0)/2))
            end = start + Math.floor((fs * 30.0))
            if (end > limit){
              end = limit 
            }
            refreshFrame = true 
            accRefreshFrame = true 
            fetchRecordStreamingFrame(start, end)
        }
    }

    function checkOverlayVisibilityStatus(){
          
         // console.log("Frame ", frameStart, frameEnd)
         // console.log("Alarm ", alarmStart, alarmEnd)
          if((alarmEnd > frameEnd && alarmStart > frameEnd) || (alarmStart < frameStart && alarmEnd < frameStart)){
              return false 
          } else {
              return true
          } 
    }

    function handleAlarmOverlay(){

          isOverlayVisible = checkOverlayVisibilityStatus()
          console.log("Overlay Visible", isOverlayVisible)

          if (isOverlayVisible == true){
              if (frameStart >= alarmStart){
                 overlayStart = 0 
              } else {
                 overlayStart = alarmStart - frameStart - 1
              }

              if (frameEnd <= alarmEnd){
                 overlayEnd = frameEnd - frameStart - 1
              } else {
                 overlayEnd = alarmEnd - frameStart
              }
          
              //console.log("Alarm " , alarmStart, alarmEnd, alarmType)
              //console.log("Overlay " , overlayStart, overlayEnd )
              drawAlarmOverlay(leads, ecgCharts, overlayStart, overlayEnd, alarmType)
          }  
    }

    function handleLeads(recording){
          
          startTime = self.segment.start  + (recording.start * (1/fs))

          if (refreshFrame == true  ){
              refreshFrame = false 
              frameStart = recording.start 
              frameEnd = recording.end
              frameSize = recording.ES.length
              
              leads = constructLeadData(recording, startTime) 
              
              windowStart = 0
              windowEnd = windowSize

              if (graphRender == true){
                  changeGraphData(leads, ecgCharts, windowStart, windowEnd, "ecg")
              }

          } else {

              data = constructLeadData(recording, startTime)

              var forward = false 
              if (minX(data[0]) > maxX(leads[0])){
                forward = true 
              } else if (maxX(data[0]) < minX(leads[0])){
                forward = false 
              }

              if (forward == true){
                  for(index in leads){
                      leads[index].push(...data[index])
                      leads[index] = leads[index].slice(data[index].length, leads[index].length)
                  }
                  windowStart = windowStart - data[0].length
                  windowEnd = windowEnd - data[0].length
                  frameStart = frameStart + data[0].length
                  frameEnd = frameEnd + data[0].length
              } else {
                  for (index in leads){
                      leads[index].unshift(...data[index])
                      leads[index] = leads[index].slice(0, leads[index].length - data[index].length)
                  }
                  windowStart = windowStart + data[0].length
                  windowEnd = windowEnd + data[0].length
                  frameStart = frameStart - data[0].length
                  frameEnd = frameEnd - data[0].length
              }

              frameSize = leads[0].length

              changeGraphData(leads, ecgCharts, windowStart, windowEnd, "ecg")
              
              //console.log(minX(leads[0]), maxX(leads[0]))
              //console.log(minX(leads[1]), maxX(leads[1]))
              //console.log(minX(leads[2]), maxX(leads[2]))
          }

          if (isAlarmActive == true){
              handleAlarmOverlay()
              if (isMoveToAlarmOverlay == true){
                moveToAlarmOverlay()
                isMoveToAlarmOverlay = false 
              }
          } 
    }

    function handleAccSignal(recording){

        startTime = self.segment.start  + (recording.start * (1/fs))

        if (accRefreshFrame == true  ){
              accRefreshFrame = false 

              accFrameSize = recording.acc.length
              accSignal = constructAccData(recording, startTime) 
            
              accWindowStart = 0
              accWindowEnd = accWindowSize

              if (graphRender == true){
                  changeGraphData(accSignal, accCharts, accWindowStart, accWindowEnd, "acc")
              }

          } else {

              data = constructAccData(recording, startTime)

              var forward = false 
              if (minX(data[0]) > maxX(accSignal[0])){
                forward = true 
              } else if (maxX(data[0]) < minX(accSignal[0])){
                forward = false 
              }

              if (forward == true){
                 accSignal[0].push(...data[0])
                 accSignal[0] = accSignal[0].slice(data[0].length, accSignal[0].length)
                 accWindowStart = accWindowStart - data[0].length
                 accWindowEnd = accWindowEnd - data[0].length
              } else {
                 accSignal[0].unshift(...data[0])
                 accSignal[0] = accSignal[0].slice(0, accSignal[0].length - data[0].length)
                 accWindowStart = accWindowStart + data[0].length
                 accWindowEnd = accWindowEnd + data[0].length
              }

              accFrameSize = accSignal[0].length 

              changeGraphData(accSignal, accCharts, accWindowStart, accWindowEnd, "acc")
              
              //console.log(minX(leads[0]), maxX(leads[0]))
              //console.log(minX(leads[1]), maxX(leads[1]))
              //console.log(minX(leads[2]), maxX(leads[2]))
          }

           if (isAlarmActive == true){
              if (isAccMoveToAlarmOverlay == true){
                moveToAlarmOverlay() 
                isAccMoveToAlarmOverlay = false 
              }
          } 
    }

    function handleRecordStreamingFrame(data){
        recording = data.recording
        //console.log(self.segment.id)
        handleLeads(recording)

        if (self.accSegment != null) {
            handleAccSignal(recording)
        }
        

        //console.log("NEW FRAME: ", recording.start, recording.end)

        if (graphRender == false){

            for (index in leadGraphIds){
                ecgCharts.push(renderGraph(leadGraphIds[index], windowSize, leads[index], ecgChartLegendTitles[index], index, "ecg" ,onRecordingDragged))
            }

            if (self.accSegment != null){
                 accCharts.push(renderGraph(accSignalGraphIds[0], accWindowSize, accSignal[0], accChartLegendTitle[0], 0, "acc", onRecordingDragged))
            }
  
            graphRender = true 
            $('.play-forward').show()
            $('.play-backward').show()
        }

        isFetchInProgress = false 
        console.log("0/LULLL")
        $('.fetch-recording-frame').hide()
    }


    function playRecording(direction){

          scrollRecording(direction * -1 * fs * 0.09, direction * -1 * accFs * 0.09)
          if (isPlayingBackward == true || isPlayingForward == true){
               setTimeout(function(){
               playRecording(direction)
              }, 90); 
          } 
    }

    function onRecordingDragged(){
        scrollRecording(d3.event.dx, d3.event.dx/(fs/accFs))
    }

    function scrollRecording(scrollValue1, scrollValue2){

          //var 
          
          scrollingSpeed = 1.0
          windowStart = windowStart - scrollValue1
          windowEnd = windowEnd -  scrollValue1
         
          accWindowStart = accWindowStart - scrollValue2
          accWindowEnd = accWindowEnd - scrollValue2

          if (windowStart < 0){ 
            windowStart = 0; 
            windowEnd = windowSize
            accWindowStart = 0 
            accWindowEnd = accWindowSize
          }

          if (windowEnd > frameSize){ 
            windowStart = frameSize - windowSize; 
            windowEnd = frameSize;
            accWindowStart = accFrameSize - accWindowSize
            accWindowEnd = accFrameSize
          }

          moveSignalWindow(leads, ecgCharts, windowStart, windowEnd)

          if (self.accSegment != null) {
               moveSignalWindow(accSignal, accCharts, accWindowStart, accWindowEnd)
          }
         

          if (isOverlayVisible == true){
            drawAlarmOverlay(leads, ecgCharts, overlayStart, overlayEnd, alarmType)
          }

          if (isPlayingBackward == true){
                if(frameStart == 0 && windowStart == 0 ){
                    stopPlayingBackward()
                }
          } else if (isPlayingForward == true){
                if(frameEnd == limit && windowEnd == frameSize){
                    stopPlayingForward()
                }
          }

          magic(scrollValue1)
          
    }

    function magic(scrollValue){
        //console.log(windowStart, windowEnd, frameSize, frameStart, frameEnd)

        if (scrollValue < 0){
           // Forward Scrolling
           if (windowEnd >= frameSize * 0.5 && isFetchInProgress == false && frameEnd != limit){
                var nextFrameEnd = frameEnd + Math.floor(fs * 5)
                if (nextFrameEnd > limit){
                       //console.log("FETCH Next Frame", frameEnd , limit)
                       fetchRecordStreamingFrame(frameEnd , limit)
                } else{
                       //console.log("FETCH Next Frame", frameEnd , nextFrameEnd)
                       fetchRecordStreamingFrame(frameEnd , nextFrameEnd)
                }
            }
        } else if(scrollValue > 0){
            // Backend Scrolling
            if (windowStart <= frameSize * 0.5 && isFetchInProgress == false && frameStart != 0){
                var nextFrameStart = frameStart - Math.floor(fs * 5);
                if (nextFrameStart < 0){
                    //console.log("FETCH Previous Frame", 0 , frameStart)
                    fetchRecordStreamingFrame(0, frameStart)
                } else {
                    //console.log("FETCH Previous Frame", nextFrameStart , frameStart)
                    fetchRecordStreamingFrame(nextFrameStart, frameStart)
                }
            }
        }

        

    }

      ////////////////////////////////////////////////////////////
     

     function displayAnalysis(data){

            $('.analysis-updated-label').html(convertUnixTimeStampToDateTimeFormat(data['updated']))
            
            response = JSON.parse(data['analysis'])

            results = response['results']
            tachogram = results['rrintervals']['signal']

            if ('hrvfeatures' in results){
                 displayHRVFeatures(results['hrvfeatures'])
            } else {
                $('#accordion6').hide()
            }

            displayTachogram(tachogram)
            displayPoincareChart(tachogram)

            addAlert(1, "<strong> Success !</strong> Analysis Result Retreival Completed", true, 5000)
            hideAlert(self.resultsWaitAlert)
     }

     // Chart And Analysis Display Functions

     function displayTachogram(tachogram){

         	dataSeries = []
         	count = 0 
         	for (value in tachogram){
         		dataSeries.push([count, tachogram[count]])
         		count = count + 1
         	}

         	yMax = Math.max.apply(null, tachogram)
         	
         	 var myChart = echarts.init(document.getElementById('tachogramchart'));
        	 var option = {
                   title:{show:false, padding:0 },
                   legend: {},
                   grid:{
                   	show:true
                   },
                   xAxis: [{ show:true, 
                   	type:'value',
                   	max: tachogram.length
                   }],
                   yAxis: [{show: true, type:'value',max:(yMax + 0.2).toFixed(1)}], 
                   series:[{
                   	  type:'line',
                   	  data: dataSeries,
                   	  showSymbol:false,
                   	  lineStyle:{
                   	  	normal:{
                   	  		color:'#ff0000',
                   	  		width:1.5
                   	  	}
                   	  }
                   }],
                   dataZoom:[
                   	{
                   		type:'slider',
                   		realtime:true,
                   		show:true,
                   		start:0,
                   		end:100
                   	},
                   	{
                   		type:'inside',
                   		realtime:true,
                   		show:true,
                   		start:0,
                   		end:100
                   	}

                   ]
                  
          
              };
         	myChart.setOption(option);
     }

     function displayPoincareChart(tachogram){

           	dataSeries = []
           	evenSeries = []
           	oddSeries = []
           	for (i = 0; i < tachogram.length - 1; i+=2) { 
         			 dataSeries.push([tachogram[i], tachogram[i+1]])
      		  }


           	 var myChart = echarts.init(document.getElementById('poincare-chart'));
          	 var option = {
          	 	   title: {show:false},
                     legend: {},
                     grid:{
                     	show:true
                     },
                     xAxis: [{ show:true, 
                     	type:'value'
                     }],
                     yAxis: [{show: true, type:'value'}], 
                     series:[{
                     	  type:'scatter',
                     	  data: dataSeries,
                     	  
                     }]
                    
            
                };
           	myChart.setOption(option);

     }

     function displayHRVFeatures(hrvFeatures){
           	featuresList = hrvFeatures['features']


           	htmlCode = ""
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 1 </th> <th scope='row'> Mean </th><th>" + featuresList['mean'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 2 </th> <th scope='row'> Standard Deviation </th><th>" + featuresList['stdrr'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 3 </th> <th scope='row'> Ratio of Powers (LF/HF)</th><th>" + featuresList['LFHF'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 4 </th> <th scope='row'> Spectral entropy </th><th>" + featuresList['SPentr'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 5 </th> <th scope='row'> Dominant Frequency </th><th>" + featuresList['DF'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 6 </th> <th scope='row'> Standard Deviation (Nearest RR Intervals)  </th><th>" + featuresList['sdnn'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 7 </th> <th scope='row'> Root Mean Square (Standard Deviation)  </th><th>" + featuresList['rmssd'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 8 </th> <th scope='row'> SD1  </th><th>" + featuresList['SD1'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 9 </th> <th scope='row'> SD2  </th><th>" + featuresList['SD2'].toFixed(3) + " </th> </tr>"
           	htmlCode  = htmlCode + "<tr> <th scope='row'> 10 </th> <th scope='row'> SD1/SD2  </th><th>" + featuresList['SD1_SD2'].toFixed(3) + " </th> </tr>"

           	$('.features-list').append(htmlCode)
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