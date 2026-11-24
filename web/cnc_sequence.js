// Optional prerecorded cut replay. All estimates are supplied by a frozen
// Python model; this file neither trains a model nor invents missing values.
function replayState(){
 window.__CNC_REPLAY_STATE__={index:sequenceIndex,cut_id:data.cut_id,total:sequence.length,
                            playing:sequencePlaying,visible_points:sequence.length?sequenceIndex+1:0};
}
function drawWearChart(){
 const canvas=$("forceChart"),rect=canvas.getBoundingClientRect(),ratio=Math.min(devicePixelRatio||1,2);
 canvas.width=Math.max(1,Math.round(rect.width*ratio));canvas.height=Math.max(1,Math.round(rect.height*ratio));
 const ctx=canvas.getContext("2d");ctx.scale(ratio,ratio);
 const w=rect.width,h=rect.height,left=48,right=12,top=10,bottom=25;
 // Axis bounds, reference values and prediction traces use only the prefix
 // already displayed. Never autoscale from hidden future reference values.
 const shown=sequence.slice(0,sequenceIndex+1),values=[];
 for(const row of shown)for(const key of ["estimated_wear_um","reference_wear_um"]){if(Number.isFinite(row[key]))values.push(row[key]);}
 ctx.clearRect(0,0,w,h);$("emptyPlot").style.display=values.length?"none":"flex";
 $("emptyPlot").textContent="Chưa có ước tính hoặc nhãn đo cho phần đã phát.";
 if(!values.length)return;
 let low=Math.min(...values),high=Math.max(...values);
 if(low===high){const pad=Math.max(1,Math.abs(low)*.04);low-=pad;high+=pad;}
 else{const pad=(high-low)*.08;low-=pad;high+=pad;}
 const first=shown[0].cut_id,last=shown.at(-1).cut_id;
 const x=cut=>left+(w-left-right)*(cut-first)/Math.max(last-first,1);
 const y=value=>top+(h-top-bottom)*(high-value)/(high-low);
 ctx.font="10px system-ui";ctx.lineWidth=1;ctx.fillStyle="#806c77";
 for(let i=0;i<4;i++){const value=low+(high-low)*i/3,py=y(value);ctx.strokeStyle="#eadfe3";ctx.beginPath();ctx.moveTo(left,py);ctx.lineTo(w-right,py);ctx.stroke();ctx.textAlign="right";ctx.fillText(format(value),left-7,py+3);}
 for(const [key,color]of [["reference_wear_um","#475569"],["estimated_wear_um","#c71343"]]){
  ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=1.7;ctx.beginPath();let started=false,lastPoint=null;
  for(const row of shown){const value=row[key];if(!Number.isFinite(value)){started=false;continue;}const px=x(row.cut_id),py=y(value);if(started)ctx.lineTo(px,py);else ctx.moveTo(px,py);started=true;lastPoint=[px,py];}ctx.stroke();
  if(lastPoint){ctx.beginPath();ctx.arc(lastPoint[0],lastPoint[1],2.6,0,2*Math.PI);ctx.fill();}
 }
 ctx.fillStyle="#806c77";ctx.textAlign="left";ctx.fillText(String(first),left,h-7);ctx.textAlign="right";ctx.fillText("cut "+last,w-right,h-7);
}
function applyCut(index){
 sequenceIndex=Math.max(0,Math.min(sequence.length-1,index));Object.assign(data,sequence[sequenceIndex]);
 $("cut").textContent=format(data.cut_id);$("aiWear").textContent=format(data.estimated_wear_um);$("refWear").textContent=format(data.reference_wear_um);
 $("cutSlider").value=String(sequenceIndex);$("sequencePosition").textContent=(sequenceIndex+1)+"/"+sequence.length+" cut";
 data.n_samples=sequence[sequenceIndex].n_samples??null;
 $("dataPlay").disabled=sequenceIndex===sequence.length-1;$("dataStep").disabled=sequenceIndex===sequence.length-1;
 updateForces();drawChart();replayState();window.__CNC_DATA_CHANGED__?.();window.__CNC_TIMELINE_CHANGED__?.();
}
function pauseSequence(){
 sequencePlaying=false;if(sequenceTimer!==null)clearInterval(sequenceTimer);sequenceTimer=null;
 $("playbackState").textContent=sequenceIndex===sequence.length-1?"Đã phát hết":"Tạm dừng";replayState();window.__CNC_TIMELINE_PAUSED__?.();
}
function playSequence(){
 if(sequenceIndex>=sequence.length-1)return;
 pauseSequence();sequencePlaying=true;$("playbackState").textContent="Đang phát "+$("dataSpeed").value+" cut/s";replayState();window.__CNC_TIMELINE_CHANGED__?.();
 const startIndex=sequenceIndex,startTime=performance.now(),speed=Number($("dataSpeed").value);
 sequenceTimer=setInterval(()=>{
  const next=Math.min(sequence.length-1,startIndex+Math.floor((performance.now()-startTime)*speed/1000));
  if(next!==sequenceIndex)applyCut(next);
  if(sequenceIndex>=sequence.length-1)pauseSequence();
 },Math.max(16,1000/speed));
}
if(sequence.length){
 $("sequenceControls").hidden=false;$("cutSlider").max=String(sequence.length-1);
 $("dataPlay").onclick=playSequence;$("dataPause").onclick=pauseSequence;
 $("dataStep").onclick=()=>{pauseSequence();if(sequenceIndex<sequence.length-1)applyCut(sequenceIndex+1);};
 $("dataReset").onclick=()=>{pauseSequence();applyCut(0);$("playbackState").textContent="Tạm dừng";};
 $("cutSlider").oninput=e=>{pauseSequence();applyCut(Number(e.target.value));};
 $("dataSpeed").onchange=()=>{if(sequencePlaying)playSequence();};
 document.querySelector(".plotname").firstChild.textContent="Độ mòn trên các lượt cắt đã phát";
 document.querySelector(".channels").hidden=true;$("wearLegend").hidden=false;
 $("plotNote").textContent="Chỉ phần đã phát · AI tính trước bằng model đóng băng · RMS lực là thống kê toàn cut, không phải lực tức thời";
 applyCut(0);
}
