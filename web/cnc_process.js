// Educational geometry only. This module never changes PHM samples, labels,
// model estimates, cutter splits or a physical CNC. World units are drawing
// proportions. The heart path and removed cells are a separate demonstration.
function cncHeartPath(t) {
 const x=16*Math.pow(Math.sin(t),3);
 const y=13*Math.cos(t)-5*Math.cos(2*t)-2*Math.cos(3*t)-Math.cos(4*t);
 return {x:x/16*.62,z:-(y+2.5)/15*.43};
}

function createCncProcess(ctx) {
 const T=ctx.THREE;
 if(!T||!ctx.scene||!ctx.tableAssembly)throw new Error("CNC process requires the drawing scene/table.");
 const requestRender=typeof ctx.requestRender==="function"?ctx.requestRender:()=>{};
 const getData=typeof ctx.getData==="function"?ctx.getData:()=>({});
 const processState={status:"idle",progress:0,stock_id:1,removed_cell_count:0,
                     completed:false,history:[],illustrative:true};
 const nx=52,nz=38,width=1.64,depth=1.15,fullHeight=.43,remainingHeight=.105;
 const bottomY=1.905,centerZ=.1,cutRadius=.091;
 const duration=Number.isFinite(ctx.demoDurationSeconds)?Math.max(3,ctx.demoDurationSeconds):18;
 const heights=new Float32Array(nx*nz);
 const scratch=new T.Object3D();
 const stockMaterial=new T.MeshStandardMaterial({color:0xb4c6ce,metalness:.72,roughness:.36});
 const stockGeometry=new T.BoxGeometry(1,1,1);
 const stock=new T.InstancedMesh(stockGeometry,stockMaterial,nx*nz);
 stock.name="illustrative-heart-stock";
 stock.userData.part="workpiece";
 stock.instanceMatrix.setUsage(T.DynamicDrawUsage);
 ctx.tableAssembly.add(stock);
 const freshColor=new T.Color(0xaebfc9),grooveColor=new T.Color(0x42798f);
 let disposed=false,stockChanged=true,lastPathPoint=null,demoElapsed=0;
 const toolOrigin=ctx.toolCarrier?ctx.toolCarrier.position.clone():null;
 const originalWorkVisible=ctx.workpiece?ctx.workpiece.visible:null;
 if(ctx.workpiece)ctx.workpiece.visible=false;
 // Existing surface hatching belongs to the old intact solid; it must not
 // float across the visible groove. Parent may hide these explicitly as well.
 const hiddenHatching=[];
 for(const child of ctx.tableAssembly.children){
  const parameters=child.geometry?.parameters;
  if(child!==stock&&child!==ctx.workpiece&&parameters&&
     child.position.y>2.33&&parameters.height<.02&&parameters.depth>=.95){
   hiddenHatching.push([child,child.visible]);child.visible=false;
  }
 }
 if(Array.isArray(ctx.pickables))ctx.pickables.push(stock);

 const tracePoints=[];
 for(let i=0;i<=180;i++){
  const p=cncHeartPath(i/180*Math.PI*2);
  tracePoints.push(new T.Vector3(p.x,bottomY+fullHeight+.012,centerZ+p.z));
 }
 const traceGeometry=new T.BufferGeometry().setFromPoints(tracePoints);
 const traceMaterial=new T.LineBasicMaterial({color:0x74d7b1,transparent:true,opacity:.5});
 const trace=new T.Line(traceGeometry,traceMaterial);
 trace.name="illustrative-heart-guide";
 ctx.tableAssembly.add(trace);
 const movingMarker=new T.Mesh(new T.SphereGeometry(.047,12,8),
                               new T.MeshBasicMaterial({color:0xf1d07d}));
 movingMarker.name="illustrative-toolpath-marker";movingMarker.visible=false;
 ctx.tableAssembly.add(movingMarker);

 function cellCenter(index){
  const ix=index%nx,iz=Math.floor(index/nx);
  return {x:-width/2+(ix+.5)*width/nx,z:centerZ-depth/2+(iz+.5)*depth/nz};
 }
 function writeCell(index){
  const p=cellCenter(index),h=heights[index];
  scratch.position.set(p.x,bottomY+h/2,p.z);
  scratch.rotation.set(0,0,0);
  scratch.scale.set(width/nx+.0005,h,depth/nz+.0005);
  scratch.updateMatrix();stock.setMatrixAt(index,scratch.matrix);
  stock.setColorAt(index,h<fullHeight-.01?grooveColor:freshColor);
 }
 function flushStock(){
  if(!stockChanged)return;
  stock.instanceMatrix.needsUpdate=true;
  if(stock.instanceColor)stock.instanceColor.needsUpdate=true;
  stock.computeBoundingSphere();
  stockChanged=false;requestRender();
 }
 function fillStock(){
  heights.fill(fullHeight);
  for(let i=0;i<heights.length;i++)writeCell(i);
  stockChanged=true;processState.removed_cell_count=0;flushStock();
 }
 function emitStatus(){
  const value={...processState,history:processState.history.map(row=>({...row})),
               cell_count:nx*nz,path_name:"heart",demo_duration_seconds:duration,
               geometry_note:"Bóc vật liệu bằng lưới ô minh họa; không đo thể tích hoặc quỹ đạo PHM."};
  if(typeof ctx.onStatus==="function")ctx.onStatus(value);
  return value;
 }
 function stamp(point){
  let newlyRemoved=0;
  for(let i=0;i<heights.length;i++){
   const p=cellCenter(i);
   if(Math.hypot(p.x-point.x,p.z-centerZ-point.z)<=cutRadius&&heights[i]>remainingHeight+.001){
    heights[i]=remainingHeight;writeCell(i);newlyRemoved++;
   }
  }
  if(newlyRemoved){processState.removed_cell_count+=newlyRemoved;stockChanged=true;}
 }
 function stampBetween(a,b){
  if(!a){stamp(b);return;}
  const distance=Math.hypot(b.x-a.x,b.z-a.z);
  const steps=Math.max(1,Math.ceil(distance/(cutRadius*.4)));
  for(let i=1;i<=steps;i++)stamp({x:a.x+(b.x-a.x)*i/steps,z:a.z+(b.z-a.z)*i/steps});
 }
 function positionCutTool(point,finished=false){
  movingMarker.position.set(point.x,bottomY+remainingHeight+.035,centerZ+point.z);
  movingMarker.visible=!finished;
  if(ctx.toolCarrier&&toolOrigin){
   ctx.toolCarrier.position.set(ctx.tableAssembly.position.x+point.x,
     finished?toolOrigin.y+.2:bottomY+remainingHeight+1.4,
     ctx.tableAssembly.position.z+centerZ+point.z);
  }
 }
 function restoreTool(){
  if(ctx.toolCarrier&&toolOrigin)ctx.toolCarrier.position.copy(toolOrigin);
  movingMarker.visible=false;
 }
 function startCut(){
  if(disposed||processState.completed)return false;
  processState.status="cutting";
  traceMaterial.opacity=.35;
  const point=cncHeartPath(processState.progress*Math.PI*2);
  stampBetween(lastPathPoint,point);lastPathPoint=point;
  positionCutTool(point);flushStock();emitStatus();requestRender();return true;
 }
 function pauseCut(){
  if(processState.status==="cutting"){processState.status="paused";emitStatus();requestRender();}
 }
 function resetCut(){
  if(disposed)return;
  // Reset is explicitly a restart of this demonstrator, not physical healing.
  processState.status="idle";processState.progress=0;processState.completed=false;
  lastPathPoint=null;demoElapsed=0;traceMaterial.opacity=.5;restoreTool();fillStock();emitStatus();
 }
 function replaceStock(){
  if(disposed||!processState.completed)return false;
  processState.history.push({stock_id:processState.stock_id,path_name:"heart",
                            removed_cell_count:processState.removed_cell_count,
                            completed:true,illustrative:true});
  processState.stock_id+=1;resetCut();return true;
 }
 function seekProgress(progress,playing=false){
  if(disposed||!Number.isFinite(progress))return;
  const next=Math.max(0,Math.min(1,progress));
  let previous=processState.progress;
  if(next<previous){fillStock();previous=0;lastPathPoint=null;}
  const steps=Math.max(1,Math.ceil((next-previous)*720));
  for(let i=1;i<=steps;i++){
   const point=cncHeartPath((previous+(next-previous)*i/steps)*Math.PI*2);
   stampBetween(lastPathPoint,point);lastPathPoint=point;
  }
  processState.progress=next;demoElapsed=next*duration;
  processState.completed=next===1;
  processState.status=next===1?"completed":playing?"cutting":"paused";
  traceMaterial.opacity=next===1?.14:.35;
  positionCutTool(lastPathPoint,next===1);flushStock();emitStatus();requestRender();
 }

 // Enlarged inspection geometry is a conceptual drawing, not a reconstruction
 // of a camera image. Its mesh deformation is deliberately exaggerated.
 const inspectionGroup=new T.Group();
 inspectionGroup.name="illustrative-tool-inspection";
 inspectionGroup.position.set(0,3.1,2.65);inspectionGroup.visible=false;
 ctx.scene.add(inspectionGroup);
 const headGeometry=new T.CylinderGeometry(.52,.52,1.2,64,24,false);
 const basePositions=new Float32Array(headGeometry.attributes.position.array);
 const colors=new Float32Array(basePositions.length);
 headGeometry.setAttribute("color",new T.BufferAttribute(colors,3));
 const headMaterial=new T.MeshStandardMaterial({color:0xffffff,vertexColors:true,metalness:.7,roughness:.35});
 const head=new T.Mesh(headGeometry,headMaterial);head.position.y=-.35;inspectionGroup.add(head);
 const shankGeometry=new T.CylinderGeometry(.35,.35,1.05,36);
 const shankMaterial=new T.MeshStandardMaterial({color:0xb1c4d0,metalness:.85,roughness:.22});
 const shank=new T.Mesh(shankGeometry,shankMaterial);shank.position.y=.72;inspectionGroup.add(shank);
 const ghostBase=new T.CylinderGeometry(.535,.535,1.2,24,1);
 const ghostGeometry=new T.EdgesGeometry(ghostBase);
 const ghostMaterial=new T.LineBasicMaterial({color:0x80dcec,transparent:true,opacity:.24});
 const ghost=new T.LineSegments(ghostGeometry,ghostMaterial);ghost.position.y=-.35;inspectionGroup.add(ghost);
 const scanGeometry=new T.PlaneGeometry(1.7,2.5);
 const scanMaterial=new T.MeshBasicMaterial({color:0x60d9f1,transparent:true,opacity:.16,
                                           side:T.DoubleSide,depthWrite:false});
 const scanPlane=new T.Mesh(scanGeometry,scanMaterial);scanPlane.position.y=.1;scanPlane.visible=false;
 inspectionGroup.add(scanPlane);
 const scanBorderGeometry=new T.EdgesGeometry(scanGeometry);
 const scanBorderMaterial=new T.LineBasicMaterial({color:0x8af1ff,transparent:true,opacity:.85});
 const scanBorder=new T.LineSegments(scanBorderGeometry,scanBorderMaterial);
 scanPlane.add(scanBorder);
 const goldColor=new T.Color(0xd9ae53),wearColor=new T.Color(0xc16c49),scarColor=new T.Color(0x9fadb4);
 let inspectionVisible=false,scanCount=0,scanElapsed=0,scanActive=false;
 let inspectionState={visible:false,scan_count:0,wear_um:null,wear_source:"unavailable",
                      visual_level:0,illustrative:true};
 const visualGain=Number.isFinite(ctx.visualWearGain)?Math.max(.1,ctx.visualWearGain):4;
 function deformHead(level){
  const attribute=headGeometry.attributes.position;
  for(let i=0;i<attribute.count;i++){
   const offset=i*3,x=basePositions[offset],y=basePositions[offset+1],z=basePositions[offset+2];
   const a=Math.atan2(z,x),yn=(y+.6)/1.2;
   const flute=Math.pow(Math.max(0,Math.cos(3*a+yn*4.2)),6);
   const lower=Math.max(0,Math.min(1,(.84-yn)/.66));
   const flank=Math.pow(Math.max(0,Math.cos(3*a+yn*4.2-.28)),3);
   const angular=Math.atan2(Math.sin(a-.55),Math.cos(a-.55));
   const chip=Math.exp(-(angular*angular)/.075)*Math.exp(-Math.pow((yn-.12)/.17,2));
   const radiusFactor=Math.max(.47,1-.105*flute-level*(.34*flank*lower+.23*chip));
   attribute.array[offset]=x*radiusFactor;attribute.array[offset+1]=y;
   attribute.array[offset+2]=z*radiusFactor;
   const patch=Math.max(0,Math.min(1,level*(flank*lower*2.1+chip)));
   const color=goldColor.clone().lerp(wearColor,patch).lerp(scarColor,Math.max(0,patch-.45)*1.5);
   colors[offset]=color.r;colors[offset+1]=color.g;colors[offset+2]=color.b;
  }
  attribute.needsUpdate=true;headGeometry.attributes.color.needsUpdate=true;
  headGeometry.computeVertexNormals();headGeometry.computeBoundingSphere();requestRender();
 }
 function readWear(){
  const data=getData()||{};
  const reference=data.reference_wear_um,estimate=data.estimated_wear_um;
  const finiteNumber=value=>typeof value==="number"&&Number.isFinite(value);
  let value=null,source="unavailable";
  if(finiteNumber(reference)){value=reference;source="measured_reference";}
  else if(finiteNumber(estimate)){value=estimate;source="ai_estimate";}
  // 1 mm is a drawing reference only. Gain changes graphical deformation,
  // never the recorded wear. No failure threshold or physical wear law.
  const level=value===null?0:Math.min(.86,Math.max(0,value/1000*visualGain));
  return {wear_um:value,wear_source:source,visual_level:level,
          cut_id:data.cut_id??null,cutter_id:data.cutter_id??null,
          measured_reference_um:finiteNumber(reference)?reference:null,
          ai_estimate_um:finiteNumber(estimate)?estimate:null,
          visual_gain:visualGain,
          visual_scale_note:"Biến dạng phóng đại trên hình học tương đối; không theo kích thước vùng mòn µm thực."};
 }
 function notifyInspection(){
  const state={...inspectionState,focus:inspectionGroup.position.toArray(),illustrative:true,
               camera_note:"Quét minh họa/điểm dữ liệu ghi sẵn; không phát sinh phép đo camera mới."};
  if(typeof ctx.onInspection==="function")ctx.onInspection(state);
  return state;
 }
 function setInspection(enabled){
  inspectionVisible=Boolean(enabled);inspectionGroup.visible=inspectionVisible;
  inspectionState={...inspectionState,...readWear(),visible:inspectionVisible,scan_count:scanCount};
  if(inspectionVisible)deformHead(inspectionState.visual_level);
  else{scanActive=false;scanPlane.visible=false;}
  requestRender();return notifyInspection();
 }
 function scanTool(){
  if(disposed)return null;
  if(typeof ctx.onScanAdvance==="function")ctx.onScanAdvance();
  scanCount+=1;
  inspectionState={...inspectionState,...readWear(),visible:true,scan_count:scanCount};
  inspectionVisible=true;inspectionGroup.visible=true;
  deformHead(inspectionState.visual_level);
  scanElapsed=0;scanActive=true;scanPlane.visible=true;scanPlane.position.z=.85;
  inspectionGroup.rotation.y=(scanCount%3)*.055;
  requestRender();return notifyInspection();
 }
 function update(dt,time){
  if(disposed)return false;
  const step=Number.isFinite(dt)?Math.max(0,Math.min(.25,dt)):0;
  let changed=false;
  if(processState.status==="cutting"&&!ctx.externalClock?.()){
   demoElapsed=Math.min(duration,demoElapsed+step);
   const oldProgress=processState.progress;
   processState.progress=demoElapsed/duration;
   const point=cncHeartPath(processState.progress*Math.PI*2);
   stampBetween(lastPathPoint,point);lastPathPoint=point;positionCutTool(point);
   if(ctx.rotating)ctx.rotating.rotation.y+=step*4;
   if(processState.progress>=1){
    processState.status="completed";processState.completed=true;
    traceMaterial.opacity=.14;positionCutTool(point,true);
   }
   flushStock();changed=true;
   if(Math.floor(oldProgress*100)!==Math.floor(processState.progress*100)||processState.completed)emitStatus();
  }else if(processState.status==="cutting"&&lastPathPoint){
   positionCutTool(lastPathPoint);changed=true;
   if(processState.status==="cutting"&&ctx.rotating)ctx.rotating.rotation.y+=step*4;
  }
  if(scanActive){
   scanElapsed+=step;
   const p=Math.min(scanElapsed/1.1,1);
   scanPlane.position.z=.85-p*1.7;
   scanMaterial.opacity=.12+Math.sin(p*Math.PI)*.12;
   if(p>=1){scanActive=false;scanPlane.visible=false;}
   changed=true;
  }
  if(changed)requestRender();
  return changed;
 }
 function diagnostics(){
  return {status:processState.status,progress:processState.progress,stock_id:processState.stock_id,
          removed_cell_count:processState.removed_cell_count,total_cells:nx*nz,
          completed:processState.completed,history:processState.history.map(row=>({...row})),
          inspection:{...inspectionState,scan_active:scanActive},
          illustrative_motion:true,physical_volume_computed:false,
          stock_instanced_mesh_count:1,stock_surface_height_full:fullHeight,
          stock_surface_height_groove:remainingHeight,disposed};
 }
 function dispose(){
  if(disposed)return;disposed=true;
  ctx.tableAssembly.remove(stock,trace,movingMarker);ctx.scene.remove(inspectionGroup);
  if(Array.isArray(ctx.pickables)){const index=ctx.pickables.indexOf(stock);if(index>=0)ctx.pickables.splice(index,1);}
  for(const [child,visible]of hiddenHatching)child.visible=visible;
  if(ctx.workpiece&&originalWorkVisible!==null)ctx.workpiece.visible=originalWorkVisible;
  for(const geometry of [stockGeometry,traceGeometry,movingMarker.geometry,headGeometry,shankGeometry,
                         ghostBase,ghostGeometry,scanGeometry,scanBorderGeometry])geometry.dispose();
  for(const material of [stockMaterial,traceMaterial,movingMarker.material,headMaterial,shankMaterial,
                         ghostMaterial,scanMaterial,scanBorderMaterial])material.dispose();
  restoreTool();requestRender();
 }
 fillStock();deformHead(0);emitStatus();
 return {update,startCut,pauseCut,resetCut,replaceStock,seekProgress,scanTool,setInspection,diagnostics,dispose,
         inspectionGroup,stockMesh:stock,heartPath:cncHeartPath};
}
