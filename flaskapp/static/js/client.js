
$(function(){


  var dataRR = [];
  var rrIndex = -1, startWinIndexRR = -1, rrSamples = 300;
  var xRR, yRR, graphRR , lineRR, pathRR, pvcMarkersRR, rrXAxis, afibMarkersRR;

  var minXRR = 0, maxXRR = rrSamples, minYRR = 0.1, maxYRR = 1.9;
  var scrollRR = false;

  var wRR = 1100, hRR = 200;
  var chX = 40, chY = 10
  var viewBoxXRR = 1150, viewBoxYRR = 250;
  
  var graphIdRR = "rr_interval_signal";
  var xLabelRR = "RR Intervals (i = 1,2,...n)";

  var div = d3.select("body").append("div") 
              .attr("class", "tooltip")       
              .style("opacity", 0);
  
  function onScroll(){

        if(minXRR != 0 || rrIndex > rrSamples){

               scrollRR = true;
               minXRR = minXRR - d3.event.dx;
               maxXRR = maxXRR - d3.event.dx;

               if(minXRR < 0){
                  minXRR = 0;
                  maxXRR = rrSamples;
               
               }

               if(maxXRR > rrIndex){
                  maxXRR = rrIndex;
                  minXRR = rrIndex - rrSamples + 1;
                  scrollRR = false;
               }

               subDataRR = dataRR.slice(minXRR,maxXRR + 1);
               
               minYRR = d3.min(subDataRR, function(d){ return d.y;});
               maxYRR = d3.max(subDataRR, function(d){ return d.y;});

               changeYdomain(yRR,minYRR - 0.1,maxYRR + 0.1)

               xRR.domain([minXRR, maxXRR]);
               animateXAxis(rrXAxis,xRR,0);
               animateYAxis(graphRR,yRR,0);
               animateLine2(pathRR,lineRR,0);

               if (pipelineKeys.indexOf('pvcevents') > -1){
                  drawPvcMarkers(pvcMarkersRR,xRR,yRR,pvcEvents,minYRR,div);
               }

               if(pipelineKeys.indexOf('afibevents') > -1){
                  drawAfibMarkers(afibMarkersRR,xRR,yRR,afibEvents,minYRR,div);
               }
            } 
  }

  function updateRRPlot(){

        if(scrollRR == false){

            var winDataRR = dataRR;
            if (rrIndex > rrSamples){
                
                minXRR = rrIndex - rrSamples + 1;
                maxXRR = rrIndex;
                xRR.domain([minXRR, maxXRR]);
                animateXAxis(rrXAxis,xRR,0);  

                startWinIndexRR ++;
                winDataRR = dataRR.slice(startWinIndexRR);
                //console.log(winDataRR.length);
            }

            minYRR = d3.min(winDataRR, function(d){ return d.y;});
            maxYRR = d3.max(winDataRR, function(d){ return d.y;});

            changeYdomain(yRR,minYRR - 0.1,maxYRR + 0.1) 
            animateLine2(pathRR,lineRR,0);
            animateYAxis(graphRR,yRR,0);
                   
        }
              
  }

  function renderTachogram(){


         $(".tachogram-plot").empty()
         var mode = 1;
         chX = 40;
         chY = 10;
         ret =  setupGraphStructure(mode,[minXRR,maxXRR],[minYRR,maxYRR],[wRR,hRR], [chX, chX], [viewBoxXRR , viewBoxYRR], graphIdRR ,[xLabelRR,""],[10,5],"clip");
         xRR = ret[0], yRR = ret[1], graphRR = ret[2], lineRR = ret[3], rrXAxis = ret[4];

         var container = graphRR.append("g")
                                .attr("clip-path", "url(#clip)")
                                .append("g");

         var drag = d3.behavior.drag()
                               .on("drag", onScroll)

         graphRR.call(drag);

         pathRR = container.append("g")
                           .attr("clip-path", "url(#clip)")
                           .append("path")
                           .data([dataRR])
                           .attr("class", "line")
                           .style("stroke","blue")
                           .attr("d", lineRR);

         pvcMarkersRR = container.append("g")
                                .attr("clip-path", "url(#clip)")
                                .attr("class","pvcEventMarker")

         afibMarkersRR = container.append("g")
                                .attr("clip-path", "url(#clip)")
                                .attr("class","afibEventMarker")

  }

  //renderTachogram()
  var eventMarkers = []
  ///////////////////////////////////////////////////
  var pvcEventIndices = [];
  var pvcEvents = [];
  ///////////////////////////////////////////////////
  var afibEvents = [];
  var afibEventIndices = [];

  ///////////////////////////////

  var poincarePoints = [];
  var xPP, yPP, graphPP, circlesPP, pathPP, ellipsePP, linePP; 

  var wPP = 300, hPP = 300;
  var chX = 50, chY = 10;
  var viewBoxXPP = 335, viewBoxYPP = 320;
  var graphIdPP = "poincare_plot"
  var xLabelPP = "RR (i)", yLabelPP = "RR (i + 1)";

  var ellipseW = 0, ellipseH = 0; 
  var scalingPP = 1; 


  var poincarePoints = [], rrEven = [], rrOdd = [];
  

  function onPoincareZoom(){

         if(rrOdd.length != 0){

               if(d3.event.scale == 1){
                   xPP.domain([0,2.0])
                   yPP.domain([0,2.0])
               }

               scalingPP = d3.event.scale;

               graphPP.select(".x.axis").call(d3.svg.axis().scale(xPP).orient("bottom").ticks(5));
               graphPP.select(".y.axis").call(d3.svg.axis().scale(yPP).orient("left").ticks(5));

               if (pipelineKeys.indexOf('rrintervals') > -1){
                 drawCirclesOnPoincarePlot(circlesPP,xPP,yPP,poincarePoints,pvcEventIndices,afibEventIndices);
                 drawLinesOnPoincarePlot(pathPP,linePP,rrEven,rrOdd);
               }

               if (pipelineKeys.indexOf('hrvfeatures') > -1){
                 drawEllipseOnPoincarePlot(ellipsePP,xPP,yPP,d3.mean(rrEven),d3.mean(rrOdd),ellipseH * d3.event.scale,ellipseW * d3.event.scale);                                      
               }      
         }
  }

  function renderPoincarePlot(){

         var mode = 2; 

         ret =  setupGraphStructure(mode,[0.0,2.0],[0.0,2.0],[wPP,hPP], [chX, chY], [viewBoxXPP , viewBoxYPP], graphIdPP ,[xLabelPP,yLabelPP],[5,5],"poincareclip");
         xPP = ret[0], yPP = ret[1], graphPP = ret[2], linePP = ret[3];

         var zoom = d3.behavior.zoom()
                       .x(xPP)
                       .y(yPP)
                       .scaleExtent([1, 30])
                       .on("zoom", onPoincareZoom);

         var container = graphPP.append("g")
                                .attr("class","poincaregraph");

         graphPP.call(zoom);

         circlesPP = container.append("g")
                              .attr("clip-path", "url(#poincareclip)")
                              .attr("class","circles");

         pathPP = container.append("g")
                           .attr("clip-path", "url(#poincareclip)")
                           .attr("class","lines");

         ellipsePP = container.append("g")
                              .attr("clip-path", "url(#poincareclip)")
                              .attr("class","ellipse");
                
  }

  renderPoincarePlot()

  var dataS = [];
  var sIndex = -1, startWinIndexS = -1, sSamples = 3600;
  var xS, yS, graphS , lineS, pathS, sXAxis;

  var minXS = 0, maxXS = sSamples, minYS = 0, maxYS = 1000;
  var scrollS = false;

  var wS = 600, hS = 200;
  var chX = 60, chY = 10
  var viewBoxXS = 650, viewBoxYS = 250;
  
  var graphIdS = "ecg_signal_ch1";
  var xLabelS = "samples"
  var yLabelS = ""

  function onScrollEcg(){

        /*if(minXS != 0 || sIndex > sSamples){

               scrollS = true;
               minXS = minXS - d3.event.dx;
               maxXS = maxXS - d3.event.dx;

               if(minXS < 0){
                  minXS = 0;
                  maxXS = sSamples;
               }

               if(maxXS > sIndex){
                  maxXS = sIndex;
                  minXS = sIndex - sSamples + 1;
                  scrollS = false;
               }

               subDataS = dataS.slice(minXS,maxXS + 1);
               
               minYS = d3.min(subDataS, function(d){ return d.y;});
               maxYS = d3.max(subDataS, function(d){ return d.y;});

               changeYdomain(yS,minYS - 0.1,maxYS + 0.1)

               xS.domain([minXS, maxXS]);
               animateXAxis(sXAxis,xS,0);
               animateYAxis(graphS,yS,0);
               animateLine2(pathS,lineS,0);
            }  */
  }


  function updateEcgSignal(){

     if(scrollS == false){

            var winDataS = dataS;
            if (sIndex > sSamples){
                
                minXS = sIndex - sSamples + 1;
                maxXS = sIndex;
                xS.domain([minXS, maxXS]);
                animateXAxis(sXAxis,xS,0);  

                startWinIndexS++;
                winDataS = dataS.slice(startWinIndexS);
                //console.log(winDataS.length);
            }

            minYS = d3.min(winDataS, function(d){ return d.y;});
            maxYS = d3.max(winDataS, function(d){ return d.y;});

            changeYdomain(yS,minYS - 0.1,maxYS + 0.1) 
            animateLine2(pathS,lineS,0);
            animateYAxis(graphS,yS,0);
                   
      }
  }

  function renderEcgGraph(){

       var mode = 3; 
       $(".ecg-plot").empty()
       chX = 60, chY = 10
       ret =  setupGraphStructure(mode,[minXS,maxXS],[minYS,maxYS],[wS,hS], [chX, chY], [viewBoxXS , viewBoxYS], graphIdS ,[xLabelS,yLabelS],[5,5],"ecgclip");
       xS = ret[0], yS = ret[1], graphS = ret[2], lineS = ret[3], sXAxis = ret[4];

       var container = graphS.append("g")
                              .attr("clip-path", "url(#ecgclip)")
                              .append("g");

       var drag = d3.behavior.drag()
                             .on("drag", onScrollEcg)

       graphS.call(drag);

       pathS = container.append("g")
                        .attr("clip-path", "url(#ecgclip)")
                        .append("path")
                        .data([dataS])
                        .attr("class", "line")
                        .style("stroke","blue")
                        .attr("d", lineS);

  }


  function loadAnalysisVisualOutput(results){

         try {

             var result = results['results']
             console.log(result)
             var markerGIndex = 0;

             $('.info-block').show();

             $('#eventmarkers').empty()

             $('#sessionId').text(results['sessionId']);
             $('#processingTime').text(d3.round(result['processing_time'],3) + " secs");
             $('#timeStamp').text(results['time_stamp']);

             //
            
             samples = results['ecg']['ch1'].length;
             tSecs = samples / 360; 
             duration = d3.round(tSecs / 3600) +  "h:"  + (tSecs % 3600) / 60 + "m:" +  (tSecs % 3600) % 60 +  "s"
             $('#duration').text(duration);

             if (pipelineKeys.indexOf('rrintervals') > -1){
                
                var tachogram = result['rrintervals']['signal'];
                var rrOddIndex = -1, rrEvenIndex = -1, poincareIndex = -1;
                var rrEvenFlag = false, rrOddFlag = false;

                dataRR = []
                rrIndex = -1;
                startWinIndexRR = -1;
                poincarePoints = []
                rrEven = []
                scrollRR = false
                rrOdd = []
                pvcEvents = []
                pvcEventIndices = []
                minXRR = 0, maxXRR = rrSamples, minYRR = 0.1, maxYRR = 1.9;
                renderTachogram()
                
                for(var value in tachogram){

                    dataRR.push({x:value, y : tachogram[value]});
                    rrIndex++;

                    if(value % 2 == 0){
                        rrOdd.push(tachogram[value]);
                        rrOddFlag = true;
                        rrOddIndex = rrIndex;
                    }  else {
                        rrEven.push(tachogram[value]);
                        rrEvenFlag = true;
                        rrEvenIndex = rrIndex;
                    }

                    if(rrEvenFlag && rrOddFlag){

                       rrEvenFlag = false;
                       rrOddFlag = false;
                       poincareIndex += 1;
                       poincarePoints.push({'odd':rrOdd[poincareIndex],'even':rrEven[poincareIndex],'oddIndex':rrOddIndex,'evenIndex':rrEvenIndex})
                    }
                 }

                 updateRRPlot();

                 $('.tachogram-block').show()
                 $('.poincare-block').show()
             }

             
             if (pipelineKeys.indexOf('pvcevents') > -1){
               var pvcEventLocs = result['pvcevents']['locs'];
               for(var loc in pvcEventLocs){
                    pvcEvents.push({counter:parseInt(loc) + 1,index:pvcEventLocs[loc] - 1,value:d3.round(tachogram[pvcEventLocs[loc]],3)})  
                    pvcEventIndices.push(pvcEventLocs[loc]); 
               }
               drawPvcMarkers(pvcMarkersRR,xRR,yRR,pvcEvents,minYRR,div);


                var markers = result['pvcevents']['markers'];
                for(var i in markers){
                    eventMarkers.push({index: markerGIndex, start:markers[i][0], end:markers[i][1], name: 'PVC Event'})
                    var index = parseInt(i) + parseInt(1);
                    var text = "<li class = 'markerId' id = '" + markerGIndex + "'>  PVC Event - " + index  + "</li> "
                    $('#eventmarkers').append(text)
                    markerGIndex++;
                }
                $('.ecg-signal-block').show()
                //console.log(JSON.stringify(eventMarkers))
             }

             if (pipelineKeys.indexOf('afibevents') > -1){
               var afibEventLocs = result['afibevents']['locs'];
               for(var loc in afibEventLocs){
                    afibEvents.push({counter:parseInt(loc) + 1,index:afibEventLocs[loc] - 1,value:d3.round(tachogram[afibEventLocs[loc]],3)})  
                    afibEventIndices.push(afibEventLocs[loc]); 
               }
               //console.log(JSON.stringify(afibEvents))
               drawAfibMarkers(afibMarkersRR,xRR,yRR,afibEvents,minYRR,div);

               var markers = result['afibevents']['markers'];
                for(var i in markers){
                    eventMarkers.push({index: markerGIndex, start:markers[i][0], end:markers[i][1], name: 'PVC Event'})
                    var index = parseInt(i) + parseInt(1);
                    var text = "<li class = 'markerId' id = '" + markerGIndex + "'>  AFIB Event - " + index + "</li> "
                    $('#eventmarkers').append(text)
                    markerGIndex++;
                }
                $('.ecg-signal-block').show()
             }

             if(pipelineKeys.indexOf('rrintervals') > -1){
                 drawCirclesOnPoincarePlot(circlesPP,xPP,yPP,poincarePoints,pvcEventIndices,afibEventIndices);
                 drawLinesOnPoincarePlot(pathPP,linePP,rrEven,rrOdd);
             }
             
             if (pipelineKeys.indexOf('hrvfeatures') > -1){

                 features = result['hrvfeatures']['features'];

                 $('#hrvfeature-mean').text(d3.round(features['mean'],3));
                 $('#hrvfeature-sd').text(d3.round(features['stdrr'],3));
                 $('#hrvfeature-lfhf').text(d3.round(features['LFHF'],3));
                 $('#hrvfeature-spentr').text(d3.round(features['SPentr'],3));
                 $('#hrvfeature-df').text(d3.round(features['DF'],3));
                 $('#hrvfeature-sdnn').text(d3.round(features['sdnn'],3));
                 $('#hrvfeature-rmssd').text(d3.round(features['rmssd'],3));
                 $('#hrvfeature-sd1').text(d3.round(features['SD1'],3));
                 $('#hrvfeature-sd2').text(d3.round(features['SD2'],3));
                 $('#hrvfeature-sd1sd2').text(d3.round(features['SD1_SD2'],3)); 

                 ellipseW = features['SD2'] * (wPP/4);
                 ellipseH = features['SD1'] * (hPP/4); 

                 if( pipelineKeys.indexOf('rrintervals') > -1){
                    drawEllipseOnPoincarePlot(ellipsePP,xPP,yPP,d3.mean(rrEven),d3.mean(rrOdd),ellipseH * scalingPP,ellipseW * scalingPP);
                 }
                
                 $('.hrv-features-block').show()

             } else if(pipelineKeys.indexOf('rrintervals') > -1){
                 ellipsePP.selectAll("ellipse.hrvellipse").remove();
             }
             

         } catch(err){
             console.log(err.Message);
         }

         $('.markerId').on('click',function () {
              var id = $(this).attr('id')
              var start = eventMarkers[id]['start'];
              var end = eventMarkers[id]['end'];

              // Load ECG Signal into window. 
              dataS = []
              sSamples = 3600;
              sIndex = -1
              scrollS = false
              startWinIndexS = -1
              minXS = start - 100, maxXS = end + 100, minYS = 0, maxYS = 1200;

              ecgSignal = results['ecg']['ch1'].slice(start - 100,end + 100);

              xVal = start - 100;
              for(var value in ecgSignal){
                 dataS.push({x: xVal, y : ecgSignal[value]});
                 sIndex ++;
                 xVal ++;
              }

              renderEcgGraph();
              updateEcgSignal();

         });
  }


  var realmName = "ospp-engine"                         // realm-name 
  
  var wampRouterUrl;
      if(document.location.origin == "file://"){
        wampRouterUrl = "ws:127.0.0.1:8080/ws";
      } else {
        wampRouterUrl = (document.location.protocol === "http:" ? "ws:" : "wss:") + "//" + document.location.host + "/ws";
      }

  console.log("WSURI : " + wampRouterUrl);

  var openUrl = "com.connector.interface.open"
  var fileIdListUrl = "com.fileid.list.request"

  var supportedKeys = ['rpeaks','rrintervals','pvcevents','afibevents','hrvfeatures']
  var pipelineKeys = []

  console.log("Hello Demo !");
  console.log("Waiting for connection to OSPP Network...");
  console.log(wampRouterUrl);

  var connection = new autobahn.Connection({
        url: wampRouterUrl,
        realm : realmName
  });

  connection.open();

  connection.onopen = function( session, details){
     console.log("Connected to OSPP Network.");

      function onReceiveResults(data){

         $('.message').text('Analysis Results are received.');
         $('.message').css('color','green');
         $('.message').show();

         $('.loading-icon').hide();

         //console.log(JSON.stringify(data[0]))
         loadAnalysisVisualOutput(data[0]);
         $('#request').attr('disabled',false);
      }

      session.call(fileIdListUrl,[]).then(
      function (res) {
            for(i = 0 ; i < res.length; i++){
                $('#file-list').append("<option value = '" + res[i] + "'> File ID : " + res[i] + "</option")
            }
            $('#request').attr('disabled',false);
      },
      function (err) {
           // if no remote procedure is registered on Open URL, then this type of error is expected. 
           // if it happens, display the error message
            if (err.error !== 'wamp.error.no_such_procedure') {
               console.log('Fild ID List request Failed.');
            }
       });


       $('#request').click(function(){
             
             $('#request').attr('disabled',true);
             
             var clear = true
             var fileId = $('#file-list').val()

             if (fileId == 0){

                console.log("Please select any file..")

                $('.message').text('Please select any File ID.');
                $('.message').css('color','red');
                $('.message').show();

                clear = false; 
                $('#request').attr('disabled',false);
             }

             var count = 0
             pipelineKeys = []
             if (clear == true){

                for(i = 1; i <= 5; i++){
                   if($('#key' + i).is(":checked")){
                      pipelineKeys.push(supportedKeys[i - 1])
                      if (i == 3 || i == 4){
                         if (pipelineKeys.indexOf("rrintervals") == -1){
                            pipelineKeys.push("rrintervals")
                         }
                      }
                      count++;
                   }
                }

                console.log(pipelineKeys)

                if(count == 0){
                  clear = false;
                  $('#request').attr('disabled',false);

                  $('.message').text('Please select any Pipeline Key.');
                  $('.message').css('color','red');
                  $('.message').show();
                }
   
             }

             if (clear == true){
               session.call(openUrl, [fileId,pipelineKeys]).then(
                function (res) {
                    outputUrl = res['outputUrl']
                    console.log("OutputURL: " + outputUrl)
                    session.subscribe(outputUrl,onReceiveResults);      // Subscribe to the Results. 

                    $('.ecg-signal-block').hide();
                    $('.hrv-features-block').hide();
                    $('.tachogram-block').hide()
                    $('.poincare-block').hide()
                    $('.info-block').hide()

                    $('.message').text('File Data Analysis is in progress .....');
                    $('.message').css('color','orange');
                    $('.message').show();

                    $('.loading-icon').show();
                },
                function (err) {
                   // if no remote procedure is registered on Open URL, then this type of error is expected. 
                   // if it happens, display the error message
                    if (err.error !== 'wamp.error.no_such_procedure') {
                       console.log('Interface open request failed.');
                    }
                }
               );

             }

             
       });


       

  };


      
});