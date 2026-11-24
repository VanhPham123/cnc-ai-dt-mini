// Presentation features never modify the frozen model or recorded PHM values.
let quantitativePanel=initQuantitativePanel({getData:()=>data,getSequence:()=>sequence,
 getIndex:()=>sequenceIndex,format});
let datasetPanel=null;
if(typeof initDatasetPanel==="function")datasetPanel=initDatasetPanel({data,sequence,
 getData:()=>data,getIndex:()=>sequenceIndex,format});
function refreshPresentation(){
 quantitativePanel.update();datasetPanel?.update?.(sequenceIndex);
 if(inspectionActive&&cncProcess)cncProcess.setInspection(true);
}
window.__CNC_DATA_CHANGED__=refreshPresentation;

if(renderer&&scene&&workpieceMesh&&typeof createCncProcess==="function"){
 let heartLinked=false;
 window.__CNC_TIMELINE_CHANGED__=()=>{
  if(heartLinked&&cncProcess)cncProcess.seekProgress(sequenceIndex/Math.max(1,sequence.length-1),sequencePlaying);
 };
 window.__CNC_TIMELINE_PAUSED__=()=>{if(heartLinked)cncProcess?.pauseCut();};
 function inspectionReadout(info){
  $("inspectionPanel").hidden=!info.visible;$("labels").setAttribute("aria-pressed",String(info.visible));
  $("inspectionValues").replaceChildren();
  const rows=[["Snapshot",String(info.scan_count)],["Cut đã ghi",format(info.cut_id)],
   ["Wear tham chiếu",format(info.measured_reference_um)+" µm"],
   ["AI ước tính",format(info.ai_estimate_um)+" µm"],
   ["Hình dao dùng",({measured_reference:"Wear đo tham chiếu",ai_estimate:"Wear AI ước tính",unavailable:"Chưa có wear"})[info.wear_source]],
   ["Hệ số hình vẽ",format(info.visual_gain)+"× · minh họa"]];
  for(const [key,value]of rows){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=key;dd.textContent=value;$("inspectionValues").append(dt,dd);}
  $("scanNote").textContent=sequence.length?"Mỗi click chuyển mốc PHM đã ghi; không tạo ảnh hoặc phép đo camera mới.":"Snapshot tại cut hiện tại; đổi cut ở bộ phát bên ngoài để xem wear thay đổi.";
  if(info.visible&&!inspectionActive){
   inspectionActive=true;target.set(info.focus[0],info.focus[1]+.15,info.focus[2]);
   yaw=.45;pitch=.15;radius=4.8;placeCamera();
  }else if(!info.visible)inspectionActive=false;
 }
 cncProcess=createCncProcess({THREE,scene,camera,renderer,toolCarrier,rotating,tableAssembly,
  workpiece:workpieceMesh,pickables,materials:mat,requestRender:()=>{dirty=true;},getData:()=>data,
  externalClock:()=>heartLinked,
  onScanAdvance:()=>{
   if(sequence.length){pauseSequence();const stride=Number($("scanStride").value);applyCut(Math.min(sequence.length-1,sequenceIndex+stride));}
  },
  onInspection:inspectionReadout,
  onStatus:info=>{
   $("stockNumber").textContent="Phôi #"+info.stock_id;
   $("heartStatus").textContent=({idle:"Sẵn sàng",cutting:"Đang cắt minh họa",paused:"Tạm dừng",completed:"Đã hoàn tất trái tim"})[info.status]+" · "+Math.round(info.progress*100)+"%";
   $("removedCells").textContent=info.removed_cell_count+" / "+info.cell_count+" ô mô hình đã tác động";
   $("heartProgress").style.width=(info.progress*100)+"%";
   $("stockReplace").disabled=!info.completed;$("heartStart").disabled=info.completed;
   $("stockHistory").textContent="Đã hoàn tất "+info.history.length+" phôi trước. Thay phôi chỉ sau hoàn tất; không thay đổi dữ liệu/nhãn PHM.";
   $("viewStatus").textContent=info.status==="cutting"?"Đang cắt trái tim · minh họa":info.completed?"Biên dạng đã xong · minh họa":"Hình học minh họa";
  }
 });
 $("labels").onclick=()=>{
  spinning=false;$("spin").setAttribute("aria-pressed","false");$("spin").textContent="▶ Quay dao minh họa";
  selectedPart=null;$("popup").hidden=true;cncProcess.pauseCut();cncProcess.scanTool();
  $("scanFlash").replaceChildren();const line=document.createElement("div");line.className="scanflash";$("scanFlash").append(line);
 };
 $("closeInspection").onclick=()=>$("resetView").click();
 $("heartStart").onclick=()=>{
  $("resetView").click();spinning=false;
  $("spin").setAttribute("aria-pressed","false");$("spin").textContent="▶ Quay dao minh họa";
  if(sequence.length){
   if(!heartLinked){pauseSequence();cncProcess.resetCut();applyCut(0);heartLinked=true;}
   playSequence();
  }else cncProcess.startCut();
 };
 $("heartPause").onclick=()=>{if(heartLinked)pauseSequence();cncProcess.pauseCut();};
 $("heartReset").onclick=()=>{heartLinked=false;if(sequence.length){pauseSequence();applyCut(0);}cncProcess.resetCut();$("resetView").click();};
 $("stockReplace").onclick=()=>{if(cncProcess.replaceStock()){heartLinked=false;if(sequence.length){pauseSequence();applyCut(0);}}$("resetView").click();};
 window.__CNC_PROCESS_API__=cncProcess;
 window.__CNC_PROCESS_DIAGNOSTICS__=()=>cncProcess.diagnostics();
}
