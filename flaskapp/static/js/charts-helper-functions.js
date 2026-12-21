

function renderGraph(graphId, windowSize, lead, legendTitle, index, key, onScrollCallback){
	
		var margin = {top: 5, right: 5, bottom: 25, left: 20};
		var width = $("#" + graphId).width() - margin.left - margin.right;
		var height = 150 - margin.top - margin.bottom;

		data = lead.slice(0, windowSize)

		var x = d3.scaleTime().domain([minX(data), maxX(data)]).range([0, width])

	    var y = d3.scaleLinear()
		    .domain([minY(data),maxY(data)])
		    .range([height, 0]);

		var line = d3.line()
            .defined(function(d) { return d.amplitude; })
	        .x(function(d) {  return x(d.time); })
	        .y(function(d) {  return y(d.amplitude); });

        d3.select('#' + graphId + ".g").remove()
	       
	    var graph = d3.select('#' + graphId)
	    			.append("g")
	    			.attr("transform", "translate(20,5)");

	    graph.append("defs").append("clipPath")
			    .attr("id", "clip-" + key + "-" + index)
			    .append("rect")
			    .attr("width", width)
			    .attr("height", height);

		var xAxis = d3.axisBottom(x)
		xAxis.ticks(d3.timeSecond.every(1)).tickFormat(d3.timeFormat("%H:%M:%S"));

	    var xAxisLine = graph.append("g")
			    .attr("class", "x-axis")
			    .attr("transform", "translate(0," + (height) + ")")
			    .call(xAxis)

		var yAxis = d3.axisLeft(y)
		yAxis.ticks(4).tickFormat(d3.format(",.0f"))

		var yAxisLine = graph.append("g")
			    .attr("class", "y-axis")
			    .call(yAxis.ticks(4));

		var container = graph.append("g")
                             .attr("clip-path", "url(#clip-" + key + "-" + index + ")")
                             .append("g");

        var path = container.append("path")
                .data([lead])
                .attr("class", "line line-" + key + "-" + index)
                .attr("d", line);

        var legendBox = graph.append("g")
        				.attr("class", "legend")

        legendBox.append("rect")
        		 .attr("x", width - 115)
            	 .attr("y", 10)
             	 .attr("width", 105)
             	 .attr("height", 20)
             	 .style("stroke", "red")
                 .style("fill", 'red')
                 .style("opacity", 0.5)

		legendBox.append("text")
        	  .attr("x", width - 105)
        	  .attr("y", 25)
        	  .style("font-size", "12px")
        	  .style("font-weight", "bold")
        	  .style("fill", "white")
        	  .text(legendTitle)


       d3.select('#' + graphId).call(d3.drag().on("drag",onScrollCallback))

	   return {'x':x, 'y':y, 'line': line, 'path' :path , 'xAxisLine': xAxisLine, 'yAxisLine': yAxisLine, 'container': container, 'xAxis': xAxis , 'yAxis': yAxis, 'height':height};
}


function animateYAxis(yAxisLine, yAxis,dur){
		  yAxisLine.transition()
	  	  	   .duration(dur)
               .ease(d3.easeLinear)
               .call(yAxis);
}

function animateXAxis(xAxisLine,xAxis,dur){
	  	  xAxisLine.transition()
	  	  	   .duration(dur)
               .ease(d3.easeLinear)
               .call(xAxis);
 }

 function animateLine(path,line,dur){
	  	    path.attr("d", line)
                .transition()
                .duration(dur)
                .ease(d3.easeLinear)
  }

 function changeGraphData(leads, charts, windowStart, windowEnd, key){

 	for (index in charts){
 		d3.selectAll('path.line-' + key + "-" + index).remove() 
 		charts[index].path = charts[index].container.append("path")
 							 .data([leads[index]])
 							 .attr("class", "line line-" + key + "-" + index)
 							 .attr("d", charts[index].line)
 	}
 	//moveSignalWindow(leads, charts, windowStart, windowEnd)
 }



 function moveSignalWindow(leads, charts, windowStart, windowEnd){

 		for (index in charts){
 			data = leads[index].slice(windowStart, windowEnd)
 			charts[index].x.domain([minX(data), maxX(data)])
 			animateXAxis(charts[index].xAxisLine, charts[index].xAxis, 0)
 			charts[index].y.domain([minY(data), maxY(data)])
 			animateYAxis(charts[index].yAxisLine, charts[index].yAxis, 0)
 			animateLine(charts[index].path, charts[index].line, 0)
 		} 
 }



 function drawAlarmOverlay(leads, charts,  start, end, type){

 		color = ""
        if (type == 0){
          color = "red"
        } else if (type == 1){
          color = "yellow"
        } else if (type == 2){
          color = "green"
        }

        d3.selectAll("rect.alarm-overlay").remove();

        for (index in charts){
        	 width = charts[index].x(leads[index][end].time) - charts[index].x(leads[index][start].time)
        	 charts[index].container.append("g")
             .append("rect")
             .attr("class","alarm-overlay alarm-overlay-" + index)
             .attr("x", charts[index].x(leads[index][start].time))
             .attr("y", 0)
             .attr("width", width)
             .attr("height", charts[index].height)
             .style("fill",color)
             .style("opacity", 0.2)
        }
 		
 }

 function meanY(data){
        return d3.mean(data, function(d) { return d.amplitude }) 
 }
 function deviationY(data){
        return d3.deviation(data, function(d){return d.amplitude})
 }


 function minY(data){
        return d3.min(data, function(d){ return d.amplitude })
 }

 function maxY(data){
        return d3.max(data, function(d){ return d.amplitude })
 }

 function minX(data){
 	    return d3.min(data, function(d) {return d.time})
 }

 function maxX(data){
 		return d3.max(data, function(d) {return d.time})
 }