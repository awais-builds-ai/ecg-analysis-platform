

function renderEcgGraph(minX,maxX,minY,maxY,w,h, graphId, windowSize, data){

		

		var margin = {top: 10, right: 10, bottom: 20, left: 40};
		var width = w - margin.left - margin.right;
		var height = h - margin.top - margin.bottom;


		var x = d3.scale.linear()
			  .domain([minX, maxX])
	          .range([0, width]);

	    var y = d3.scale.linear()
		    .domain([minY,maxY])
		    .range([height, 0]);

		var line = d3.svg.line()
			.interpolate("basis")
	        .x(function(d, i) { return x(i);    })
	        .y(function(d, i) { return y(d);   });

	    var chX = 50;
	    var chY = 10;
	  
	    var graph = d3.select('#' + graphId)
	    			.append("g")
			  		.attr("transform", "translate(" + chX + "," + chY + ")");

	   
	    graph.append("defs").append("clipPath")
			    .attr("id", "clip")
			    .append("rect")
			    .attr("width", width)
			    .attr("height", height);

	    graph.append("g")
			    .attr("class", "x axis")
			    .attr("transform", "translate(10," + (height + 10) + ")")
			    .call(d3.svg.axis().scale(x).orient("bottom").ticks(12)); 

	    graph.append("g")
	       		.attr("class", "grid")
	       		.attr("transform", "translate(10," + height + ")")
	       		.call(d3.svg.axis().scale(x).orient("bottom").ticks(12)
		            .tickSize(-height, 0, 0)
		            .tickFormat("")
	        	)

	    x.domain([-windowSize,0]);

      graph.append("text")
         	 	  .attr("class","xlabel")
		       	  .attr("transform", "translate(" + (width / 2) + " ," + (height + margin.bottom + 25) + ")")
		       	  .style("text-anchor", "middle")
		          .text("Time (seconds)");

		  graph.append("g")
			    .attr("class", "y axis")
			    .call(d3.svg.axis().scale(y).orient("left").ticks(5));

 		  graph.append("g")            
		       .attr("class", "grid")
	           .attr("transform", "translate(10,0)")
	           .call(d3.svg.axis().scale(y).orient("left").ticks(5)
	            .tickSize(-width, 0, 0)
	            .tickFormat("")
	           )
						 

		  var path = graph.append("g")
		            .attr("clip-path", "url(#clip)")
		            .attr("transform","translate(10,0)")
		            .append("path")
		            .data([data])
		            .attr("class", "line")
		            .style("stroke","blue")
		            .attr("d", line);

		return [x,y,line,graph,path];
	   
	}

	function setupGraphStructure(mode, xLim, yLim, dim, ch, viewBox,graphId, labels, ticks, clipId){

          var margin = {top: 10, right: 10, bottom: 20, left: 40}; 
          var width = dim[0] - margin.left - margin.right;
          var height = dim[1] - margin.top - margin.bottom - 20;


          var x = d3.scale.linear().domain([xLim[0],xLim[1]]).range([0, width]);
          var y = d3.scale.linear().domain([yLim[0],yLim[1]]).range([height, 0]);

          var line = d3.svg.line().interpolate("basis")
                                  .x(function(d, i) { return x(d.x); })
                                  .y(function(d, i) { return y(d.y); });

          var xAxis = d3.svg.axis().scale(x).orient("bottom").ticks(ticks[0])
          var yAxis = d3.svg.axis().scale(y).orient("left").ticks(ticks[1])

          var graph =  d3.select("#" + graphId).append("svg")
                         .attr("id",graphId)      
                         .attr("viewBox","0 0 " + viewBox[0] + " " + viewBox[1])
                         .attr("preserveAspectRatio","xMidYMid")
                         .append("g")
                         .attr("transform", "translate(" + ch[0] + "," + ch[1] + ")");

          // Clip Path 

          graph.append("defs").append("clipPath")
               .attr("id", clipId)
               .append("rect")
               .attr("transform","translate(10,0)")
               .attr("width", width)
               .attr("height", height);

          graph.append("rect")
               .attr("width", width )
               .attr("height", height )
               .attr("transform","translate(10,0)")
               .style("fill", "none")
               .style("pointer-events", "all");

          // X-axis

          var xAxisLine = graph.append("g")
				               .attr("class", "x axis")
				               .attr("transform", "translate(10," + (height + 10) + ")")
				               .attr("style","font-size:15px")
				               .call(xAxis); 
          // X-axis grid

          graph.append("g")
               .attr("class", "grid")
               .attr("transform", "translate(10," + height + ")")
               .call(xAxis
               .tickSize(-height, 0, 0)
               .tickFormat("")
               )

          // xlabel Text

          graph.append("text")
               .attr("class","xlabel")
               .attr("x", width/2)
               .attr("y", height + margin.bottom + 25)
               .style("text-anchor", "middle")
               .style("font-size", "15px")
               .text(labels[0]);

          // Y-axis

          graph.append("g")
               .attr("class", "y axis")
               .attr("style","font-size:15px")
               .call(yAxis);

          // Y-Axis Label

          graph.append("text")
               .attr("class", "ylabel")
               .attr("transform", "rotate(-90)")
               .attr("x", -height/2)
               .attr("y", 0 - margin.left - 5)
               .attr("dy", ".71em")
               .style("font-size", "10px")
               .style("text-anchor", "middle")
               .text(labels[1]); 

          // Y-axis Grid

          graph.append("g")            
               .attr("class", "grid")
               .attr("transform", "translate(10,0)")
               .call(yAxis
                        .tickSize(-width, 0, 0)
                        .tickFormat("")
                      )

          return [x,y,graph,line, xAxisLine]

      }

      var timer;
      function hideTooltip(div){
         div.transition()    
            .duration(200)    
            .style("opacity", 0); 
      }

      function drawPvcMarkers(pvcMarkers,x,y, pvcEvents, minY, div){

              pvcMarkers.selectAll("circle.pvcEvent").remove();
              pvcMarkers.selectAll(".pvcEventMarker")
                 .data(pvcEvents)
                 .enter()
                 .append("circle")
                 .attr("class","pvcEvent")
                 .attr("r",3.5)
                 .style("fill","green")
                 .attr("cx",function(d){ return x(d.index);})
                 .attr("cy",function(d){ return y(minY - 0.05);})
                 .on("mouseover", function(d) {  
                      clearTimeout(timer); 
                      div.transition()    
                          .duration(200)    
                          .style("opacity", .9);    
                      div.html("<b>Serial </b>  --- " + d.counter + "<br/> <b>RR </b> --- " + d.value + "<br/> <b>Beat </b> --- " + d.index)  
                          .style("left", (d3.event.pageX + 10) + "px")   
                          .style("top", (d3.event.pageY - 28) + "px");  
                       timer = setTimeout(hideTooltip,2000,div);
                      }
                      )          
                  .on("mouseout", function(d) {   
                      div.transition()    
                          .duration(500)    
                          .style("opacity", 0); 
                  });
      }

      function drawAfibMarkers(afibMarkers,x,y, afibEvents, minY, div){

              afibMarkers.selectAll("circle.afibEvent").remove();
              afibMarkers.selectAll(".afibEventMarker")
                 .data(afibEvents)
                 .enter()
                 .append("circle")
                 .attr("class","afibEvent")
                 .attr("r",3.5)
                 .style("fill","red")
                 .attr("cx",function(d){ return x(d.index);})
                 .attr("cy",function(d){ return y(minY - 0.05);})
                 .on("mouseover", function(d) {  
                      clearTimeout(timer); 
                      div.transition()    
                          .duration(200)    
                          .style("opacity", .9);    
                      div.html("<b>Serial </b>  --- " + d.counter + "<br/> <b>RR </b> --- " + d.value + "<br/> <b>Beat </b> --- " + d.index)  
                          .style("left", (d3.event.pageX + 10) + "px")   
                          .style("top", (d3.event.pageY - 28) + "px");  
                       timer = setTimeout(hideTooltip,2000,div);
                      }
                      )          
                  .on("mouseout", function(d) {   
                      div.transition()    
                          .duration(500)    
                          .style("opacity", 0); 
                  });
      }

      function drawCirclesOnPoincarePlot(circles,x,y,points,pvcEvents,afibEvents){

          circles.selectAll("circle.hrvcircle").remove();
          circles.selectAll(".circles")
                 .data(points)
                 .enter()
                 .append("circle")
                 .attr("class","hrvcircle")
                 .attr("r",3.5)
                 .style("fill",function(d){ 
                    if(afibEvents.indexOf(d.oddIndex) != -1 || afibEvents.indexOf(d.evenIndex) != -1){ 
                      return "red"; 
                    } else if(pvcEvents.indexOf(d.oddIndex) != -1 || pvcEvents.indexOf(d.evenIndex) != -1){ 
                      return "green"; 
                    }
                    else {
                      return "blue";
                    } 
                  })
                 .attr("cx",function(d){ return x(d.odd);})
                 .attr("cy",function(d){ return y(d.even);})

      }

      function drawLinesOnPoincarePlot(path,line,rrEven,rrOdd){

          path.selectAll("path.hrvline").remove();
         
          values = rrOdd.sort(function(a, b){return a-b});
          oddMean = d3.mean(rrOdd);
          evenMean = d3.mean(rrEven);
         
          var data = []
           for ( i = 0; i < values.length; i++){
                data.push({x:values[i],y:(-1 * values[i]) + (oddMean + evenMean)});  
           }

          path
             .append("path")
             .data([data])
             .attr("class","hrvline")
             .style("stroke-dasharray", ("4,4"))
             .style("stroke","green")
             .attr("d",line)

          data = [];
          for (i = 0; i < values.length; i++){
                data.push({x:values[i],y:values[i] + (oddMean - evenMean) });
          }

          path
           .append("path")
           .data([data])
           .attr("class","hrvline")
           .style("stroke-dasharray", ("4,4"))
           .style("stroke","green")
           .attr("d",line)

      }

      function drawEllipseOnPoincarePlot(ellipse,x,y,cx,cy,rx,ry){

           ellipse.selectAll("ellipse.hrvellipse").remove();
           ellipse.append("ellipse")
             		.attr("cx",x(cx))
             		.attr("cy",y(cy))
            		.attr("rx",rx)
             		.attr("ry",ry)
             		.attr("transform","rotate(45," + x(cx) + "," + y(cy) + ")")
             		.attr("class","hrvellipse")

      }

	  function animateYAxis(graph,y,dur){

	      graph.selectAll(".y.axis")
	           .transition()
	           .duration(dur)
	           .ease("linear")
	           .call(d3.svg.axis().scale(y).orient("left").ticks(5));
	  }

	  function changeYdomain(y,minY,maxY){

	  	  y.domain([minY,maxY]);

	  }

	  function animateLine1(path,line,dur){

	  	  path.attr("d", line)
            .attr("transform", null)
            .transition()
            .duration(dur)
            .ease("linear")
            .attr("transform", "translate(" + (-0.9722222222222222 * 3) + ",0)")
	  }

	  function animateLine2(path,line,dur){

	  	    path
                .attr("d", line)
                .transition()
                .duration(dur)
                .ease("linear")
	  }

	  function animateXAxis(xAxis,x,dur){

	  	  xAxis.transition()
               .duration(dur)
               .ease("linear")
               .call(d3.svg.axis().scale(x).orient("bottom").ticks(10));
	  }
