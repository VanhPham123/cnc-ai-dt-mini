const data=JSON.parse(document.getElementById("scene-data").textContent);
const $=id=>document.getElementById(id);
const channels=["Fx_N","Fy_N","Fz_N","Fxy_N"];
const colors={Fx_N:"#ff8b80",Fy_N:"#72d6ae",Fz_N:"#77b5ff",Fxy_N:"#e1adff"};
const format=v=>v===null||v===undefined||!Number.isFinite(v)?"—":new Intl.NumberFormat("vi-VN",{maximumFractionDigits:3}).format(v);
const sequence=data.cut_sequence||[];
let sequenceIndex=0,sequencePlaying=false,sequenceTimer=null;
if(sequence.length)Object.assign(data,sequence[0]);
let statistic=sequence.length?"rms":"mean",spinning=false,showLabels=true,selectedPart=null;
$("statistic").value=statistic;
const enabled=new Set(["Fx_N","Fy_N","Fz_N"]);
$("cutter").textContent=data.cutter_id.toUpperCase();$("cut").textContent=format(data.cut_id);
$("aiWear").textContent=format(data.estimated_wear_um);$("refWear").textContent=format(data.reference_wear_um);
$("sourceNote").textContent=data.source_note;
const notices={
 no_data:"CHƯA CÓ DỮ LIỆU ĐO · Bạn vẫn có thể khám phá máy 3D. Các ô lực/mòn để trống; không tự tạo số liệu.",
 PHM2010:"DỮ LIỆU PHM PHÁT LẠI · Hình học, chuyển động và kích thước tương đối chỉ minh họa; không tái hiện quỹ đạo CNC thật.",
 synthetic_fixture:"KIỂM THỬ PHẦN MỀM BẰNG DỮ LIỆU TỔNG HỢP · Không phải dữ liệu PHM hoặc kết quả khoa học."
};
$("notice").textContent=notices[data.mode];
$("mode").textContent=data.mode==="PHM2010"?"PHM · dữ liệu đã ghi":data.mode==="synthetic_fixture"?"Fixture kiểm thử":"Chưa có tín hiệu";
$("viewStatus").textContent="Hình học minh họa";
function updateForces(){
 for(const channel of channels){const node=$(channel);if(node)node.textContent=format(data.force_summary[channel]?.[statistic]);}
 if(selectedPart)showPopup(selectedPart);
}
$("statistic").addEventListener("change",e=>{statistic=e.target.value;updateForces();});
for(const button of document.querySelectorAll("[data-channel]")){
 button.onclick=()=>{const channel=button.dataset.channel;if(enabled.has(channel))enabled.delete(channel);else enabled.add(channel);button.setAttribute("aria-pressed",String(enabled.has(channel)));drawChart();};
}
const partInfo={
 tool:["Dao cắt","Hình học dao tự dựng để quan sát. Wear tham chiếu được tách khỏi đầu vào AI."],
 workpiece:["Phôi gia công","Lưới ô minh họa có thể bóc theo đường trái tim. Không tính lực tiếp xúc, ứng suất hoặc quỹ đạo PHM."],
 sensor:["Cảm biến lực","Fx/Fy/Fz lấy từ kênh tín hiệu trong cut. Fxy = √(Fx²+Fy²) là giá trị tính, không là cảm biến thứ tư."],
 spindle:["Cụm trục chính","Chuyển động quay chỉ minh họa, không là RPM đo hoặc lệnh điều khiển CNC."]
};
function popupRow(label,value){
 const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=label;dd.textContent=value;$("popupValues").append(dt,dd);
}
function showPopup(part){
 selectedPart=part;$("popup").hidden=false;$("popupTitle").textContent=partInfo[part][0];$("popupNote").textContent=partInfo[part][1];$("popupValues").replaceChildren();
 for(const channel of channels)popupRow(channel.replace("_N","")+(channel==="Fxy_N"?" · tính":""),format(data.force_summary[channel]?.[statistic])+" N");
 popupRow("Thống kê",({mean:"Trung bình",rms:"RMS",min:"Nhỏ nhất",max:"Lớn nhất"})[statistic]);
 popupRow("AI ước tính",format(data.estimated_wear_um)+" µm");popupRow("Mòn đo",format(data.reference_wear_um)+" µm");
}
$("closePopup").onclick=()=>{$("popup").hidden=true;selectedPart=null;};
for(const node of document.querySelectorAll("[data-part]"))node.onclick=()=>showPopup(node.dataset.part);
updateForces();
$("plotNote").textContent=data.waveform.length
 ?data.waveform.length+" mẫu preview · trục ngang là số mẫu gốc"+(data.sample_rate_hz?" · tần số nguồn "+format(data.sample_rate_hz)+" Hz":"")
 :"Trục ngang: số mẫu ghi trong cut · chưa có tín hiệu, không tự sinh số liệu";

// The chart never synthesizes samples; gaps remain gaps.
function drawChart(){
 if(sequence.length){drawWearChart();return;}
 const canvas=$("forceChart"),rect=canvas.getBoundingClientRect(),ratio=Math.min(devicePixelRatio||1,2);
 canvas.width=Math.max(1,Math.round(rect.width*ratio));canvas.height=Math.max(1,Math.round(rect.height*ratio));
 const ctx=canvas.getContext("2d");ctx.scale(ratio,ratio);
 const w=rect.width,h=rect.height,left=48,right=12,top=10,bottom=25;
 ctx.clearRect(0,0,w,h);
 const rows=data.waveform,values=[];
 for(const row of rows)for(const channel of enabled){if(Number.isFinite(row[channel]))values.push(row[channel]);}
 $("emptyPlot").style.display=rows.length&&values.length?"none":"flex";
 $("emptyPlot").textContent=rows.length&&!values.length?"Chọn một kênh lực để xem đồ thị.":"Chưa có mẫu tín hiệu. Không tự sinh thông số lực.";
 if(!rows.length||!values.length)return;
 let low=Math.min(...values),high=Math.max(...values);
 if(low===high){const pad=Math.max(1,Math.abs(low)*.05);low-=pad;high+=pad;}
 else{const pad=(high-low)*.08;low-=pad;high+=pad;}
 const first=rows[0].sample_index,last=rows.at(-1).sample_index;
 const x=index=>left+(w-left-right)*(index-first)/Math.max(last-first,1);
 const y=value=>top+(h-top-bottom)*(high-value)/(high-low);
 ctx.font="10px system-ui";ctx.lineWidth=1;ctx.fillStyle="#819db2";
 for(let i=0;i<4;i++){const value=low+(high-low)*i/3,py=y(value);ctx.strokeStyle="#253d4f";ctx.beginPath();ctx.moveTo(left,py);ctx.lineTo(w-right,py);ctx.stroke();ctx.textAlign="right";ctx.fillText(format(value),left-7,py+3);}
 ctx.textAlign="left";ctx.fillText(String(first),left,h-7);ctx.textAlign="right";ctx.fillText(String(last)+" mẫu",w-right,h-7);
 for(const channel of enabled){ctx.strokeStyle=colors[channel];ctx.lineWidth=1.4;ctx.beginPath();let started=false;
  for(const row of rows){if(!Number.isFinite(row[channel])){started=false;continue;}if(!started){ctx.moveTo(x(row.sample_index),y(row[channel]));started=true;}else ctx.lineTo(x(row.sample_index),y(row[channel]));}
  ctx.stroke();
 }
}
for(const node of document.querySelectorAll(".channel"))node.onclick=()=>{
 const channel=node.dataset.channel;if(enabled.has(channel))enabled.delete(channel);else enabled.add(channel);
 node.setAttribute("aria-pressed",String(enabled.has(channel)));drawChart();
};

// World units below are drawing proportions, never measured machine dimensions.
const canvas=$("stage"),viewport=canvas.parentElement;
let renderer,scene,camera,toolCarrier,tableAssembly,workpieceMesh,cncProcess;
let inspectionActive=false;
let yaw=.76,pitch=.43,radius=10.4,dirty=true,lastFrame=0,lastAnimate=0;
const target=new THREE.Vector3(0,2.35,0),pickables=[];
const labels=[["toolLabel",null,new THREE.Vector3(.35,-.9,.1)],["workLabel",null,new THREE.Vector3(.85,.35,.8)],["sensorLabel",null,new THREE.Vector3(-.9,-.25,.9)]];
function material(color,metalness=.3,roughness=.45){return new THREE.MeshStandardMaterial({color,metalness,roughness});}
const mat={body:material(0x526c7d,.65,.35),panel:material(0x1c3d51,.5,.5),dark:material(0x132b3a,.6,.5),steel:material(0xadc1ca,.82,.22),gold:material(0xe8b858,.75,.28),sensor:material(0x278e9e,.55,.33),phoi:material(0xa7b5bc,.8,.36),black:material(0x15222d,.4,.55)};
function box(parent,x,y,z,sx,sy,sz,matl,part){
 const mesh=new THREE.Mesh(new THREE.BoxGeometry(sx,sy,sz),matl);mesh.position.set(x,y,z);parent.add(mesh);if(part){mesh.userData.part=part;pickables.push(mesh);}return mesh;
}
function cylinder(parent,x,y,z,top,bottom,height,matl,part,segments=24){
 const mesh=new THREE.Mesh(new THREE.CylinderGeometry(top,bottom,height,segments),matl);mesh.position.set(x,y,z);parent.add(mesh);if(part){mesh.userData.part=part;pickables.push(mesh);}return mesh;
}
function buildMachine(){
 const machine=new THREE.Group();scene.add(machine);
 box(machine,0,.38,0,5.7,.7,3.8,mat.dark);
 box(machine,0,.83,0,5.35,.3,3.45,mat.body);
 for(const x of [-2.15,2.15])box(machine,x,.1,0,.65,.2,2.7,mat.black);
 // Rear enclosure and structural columns, with the front open for observation.
 box(machine,0,2.9,-1.47,5.2,4.25,.18,mat.panel);
 for(const x of [-2.35,2.35])box(machine,x,2.8,-.85,.45,4.2,.9,mat.body);
 box(machine,0,4.94,-.85,5.12,.42,1.05,mat.body);
 box(machine,-2.64,2.73,-.55,.12,4.05,1.8,mat.panel);
 box(machine,2.64,2.73,-.55,.12,4.05,1.8,mat.panel);
 // Work table, vise/dynamometer and workpiece.
 tableAssembly=new THREE.Group();machine.add(tableAssembly);
 box(tableAssembly,0,1.12,.1,4.75,.32,2.85,mat.steel);
 for(let i=-3;i<=3;i++)box(tableAssembly,i*.56,1.288,.1,.035,.012,2.6,mat.dark);
 box(tableAssembly,0,1.46,.1,2.65,.3,1.95,mat.dark);
 const sensor=box(tableAssembly,0,1.65,.1,2.25,.16,1.64,mat.sensor,"sensor");
 for(const x of [-.95,.95])for(const z of [-.56,.76])cylinder(tableAssembly,x,1.755,z,.052,.052,.08,mat.steel,"sensor",12);
 box(tableAssembly,0,1.82,.1,2.05,.18,1.55,mat.steel,"workpiece");
 const work=box(tableAssembly,0,2.12,.1,1.64,.43,1.15,mat.phoi,"workpiece");
 workpieceMesh=work;
 // Fine surface lines denote a material surface, not reconstructed cut paths.
 for(let i=-3;i<=3;i++)box(tableAssembly,i*.20,2.339,.1,.006,.006,1.0,mat.body,"workpiece");
 for(const z of [-.7,.9])box(tableAssembly,0,1.99,z,2.05,.3,.2,mat.body,"workpiece");
 const screw=cylinder(tableAssembly,1.37,1.85,.1,.12,.12,.8,mat.steel,"workpiece");screw.rotation.z=Math.PI/2;
 // Z guide, saddle and spindle.
 for(const x of [-.7,.7])box(machine,x,3.55,-1.1,.12,2.3,.18,mat.steel,"spindle");
 box(machine,0,3.8,-.95,1.8,1.35,.4,mat.dark,"spindle");
 toolCarrier=new THREE.Group();toolCarrier.position.set(0,3.66,.1);machine.add(toolCarrier);
 box(toolCarrier,0,.37,-.34,1.35,1.22,1.1,mat.body,"spindle");
 cylinder(toolCarrier,0,.22,.05,.42,.45,.98,mat.steel,"spindle");
 cylinder(toolCarrier,0,-.30,.05,.31,.25,.25,mat.dark,"spindle");
 const rotating=new THREE.Group();rotating.name="rotating-tool";toolCarrier.add(rotating);
 cylinder(rotating,0,-.64,.05,.105,.105,.51,mat.steel,"tool");
 cylinder(rotating,0,-1.06,.05,.14,.14,.40,mat.gold,"tool");
 const ball=new THREE.Mesh(new THREE.SphereGeometry(.14,20,12),mat.gold);ball.position.set(0,-1.26,.05);rotating.add(ball);ball.userData.part="tool";pickables.push(ball);
 for(let flute=0;flute<3;flute++){
  const points=[];for(let i=0;i<=25;i++){const p=i/25,a=flute*2*Math.PI/3+p*2.7;points.push(new THREE.Vector3(.144*Math.cos(a),-1.26+p*.40,.05+.144*Math.sin(a)));}
  const line=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points),28,.022,5,false),mat.dark);rotating.add(line);line.userData.part="tool";pickables.push(line);
 }
 // Axis arrows represent directions, not measured force lengths.
 const origin=new THREE.Vector3(1.55,1.85,1.15);
 scene.add(new THREE.ArrowHelper(new THREE.Vector3(1,0,0),origin,.85,0xff8b80,.14,.08));
 scene.add(new THREE.ArrowHelper(new THREE.Vector3(0,0,-1),origin,.85,0x72d6ae,.14,.08));
 scene.add(new THREE.ArrowHelper(new THREE.Vector3(0,1,0),origin,.85,0x77b5ff,.14,.08));
 labels[0][1]=toolCarrier;labels[1][1]=work;labels[2][1]=sensor;
 return rotating;
}
let rotating;
function placeCamera(){camera.position.set(target.x+radius*Math.cos(pitch)*Math.sin(yaw),target.y+radius*Math.sin(pitch),target.z+radius*Math.cos(pitch)*Math.cos(yaw));camera.lookAt(target);window.__CNC_CAMERA_STATE__={yaw,pitch,radius};dirty=true;}
function updateLabels(){
 for(const [id,object,offset]of labels){const node=$(id);if(!object){node.style.display="none";continue;}const point=object.localToWorld(offset.clone()).project(camera);node.style.display=showLabels&&point.z<1&&point.z>-1?"block":"none";node.style.left=(point.x*.5+.5)*viewport.clientWidth+"px";node.style.top=(-point.y*.5+.5)*viewport.clientHeight+"px";}
}
function resize(){
 if(renderer){const w=viewport.clientWidth,h=viewport.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();dirty=true;}
 drawChart();
}
try{
 renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:"low-power"});
 renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));renderer.setClearColor(0x0a1924);
 renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.22;
 scene=new THREE.Scene();scene.fog=new THREE.Fog(0x0a1924,14,26);
 camera=new THREE.PerspectiveCamera(36,1,.1,50);
 scene.add(new THREE.HemisphereLight(0xd0e8ff,0x173340,2.2));
 const sun=new THREE.DirectionalLight(0xffedcf,3.1);sun.position.set(3,7,4);scene.add(sun);
 const rim=new THREE.DirectionalLight(0x75c9e7,2);rim.position.set(-5,4,-3);scene.add(rim);
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(40,40),material(0x0a1b26,.1,.85));floor.rotation.x=-Math.PI/2;floor.position.y=-.04;scene.add(floor);
 const grid=new THREE.GridHelper(12,24,0x294b60,0x183343);grid.position.y=-.025;scene.add(grid);
 rotating=buildMachine();placeCamera();resize();
 const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
 function partAt(event){const rect=canvas.getBoundingClientRect();pointer.set((event.clientX-rect.left)/rect.width*2-1,-(event.clientY-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera);return raycaster.intersectObjects(pickables,false)[0]?.object.userData.part;}
 let down=null;
 canvas.addEventListener("pointerdown",e=>{down={x:e.clientX,y:e.clientY,yaw,pitch};canvas.setPointerCapture(e.pointerId);canvas.style.cursor="grabbing";});
 canvas.addEventListener("pointermove",e=>{if(down){yaw=down.yaw-(e.clientX-down.x)*.008;pitch=Math.max(.12,Math.min(1.14,down.pitch+(e.clientY-down.y)*.006));placeCamera();}else canvas.style.cursor=partAt(e)?"pointer":"grab";});
 canvas.addEventListener("pointerup",e=>{if(down&&Math.hypot(e.clientX-down.x,e.clientY-down.y)<5){const part=partAt(e);if(part)showPopup(part);}down=null;canvas.style.cursor="grab";});
 canvas.addEventListener("pointercancel",()=>{down=null;});
 canvas.addEventListener("wheel",e=>{e.preventDefault();radius=Math.max(inspectionActive?2.1:6.3,Math.min(15,radius*Math.exp(e.deltaY*.001)));placeCamera();},{passive:false});
 $("resetView").onclick=()=>{inspectionActive=false;target.set(0,2.35,0);cncProcess?.setInspection(false);$("inspectionPanel").hidden=true;$("labels").setAttribute("aria-pressed","false");yaw=.76;pitch=.43;radius=10.4;placeCamera();};
 $("spin").onclick=()=>{spinning=!spinning;$("spin").setAttribute("aria-pressed",String(spinning));$("spin").textContent=spinning?"❚❚ Dừng hoạt cảnh":"▶ Quay dao minh họa";$("viewStatus").textContent=spinning?"Đang quay minh họa":"Hình học minh họa";dirty=true;};
 $("labelToggle").onclick=()=>{showLabels=!showLabels;$("labelToggle").setAttribute("aria-pressed",String(showLabels));dirty=true;};
 function animate(time){
  requestAnimationFrame(animate);if(time-lastFrame<33)return;
  const dt=Math.min((time-lastFrame)/1000,.1);lastFrame=time;
  if(spinning){rotating.rotation.y+=dt*2.2;dirty=true;}
  if(cncProcess?.update(dt,time))dirty=true;
  if(dirty){renderer.render(scene,camera);updateLabels();dirty=false;}
 }
 requestAnimationFrame(animate);
 window.__CNC_DIAGNOSTICS__={webgl:true,mode:data.mode,waveform_points:data.waveform.length,mesh_count:pickables.length,illustrative_motion:true};
}catch(error){
 $("webglError").hidden=false;$("webglError").textContent="Trình duyệt chưa khởi tạo được WebGL. Thông số dữ liệu bên cạnh vẫn dùng được. Hãy thử trình duyệt hỗ trợ WebGL.";
 for(const [id]of labels)$(id).style.display="none";
 window.__CNC_DIAGNOSTICS__={webgl:false,error:String(error),mode:data.mode,waveform_points:data.waveform.length};
}
new ResizeObserver(resize).observe(viewport);
new ResizeObserver(drawChart).observe($("forceChart").parentElement);
drawChart();window.__CNC_VIEWER_READY__=true;
