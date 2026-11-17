// Formula references are to the user PDF (45 pages), not new physical laws.
function cncQuantitativeValues(data,sequence,index,channel) {
 const valid=x=>typeof x==="number"&&Number.isFinite(x);
 const s=data.force_summary?.[channel]||{};
 const mean=valid(s.mean)?s.mean:null,rms=valid(s.rms)?s.rms:null;
 const std=valid(s.std)?s.std:mean!==null&&rms!==null?Math.sqrt(Math.max(0,rms*rms-mean*mean)):null;
 const p2p=valid(s.p2p)?s.p2p:valid(s.max)&&valid(s.min)?s.max-s.min:null;
 const crest=valid(s.crest_abs)?s.crest_abs:valid(s.max)&&valid(s.min)&&rms!==null?
  Math.max(Math.abs(s.max),Math.abs(s.min))/(rms+1e-12):null;
 const shown=sequence.length?sequence.slice(0,index+1):[data];
 const pairs=shown.filter(r=>valid(r.estimated_wear_um)&&valid(r.reference_wear_um));
 const errors=pairs.map(r=>r.estimated_wear_um-r.reference_wear_um);
 return {mean,rms,std,p2p,crest_abs:crest,max:valid(s.max)?s.max:null,n_samples:data.n_samples??null,
  std_from_moments:!valid(s.std)&&std!==null,n_metrics:pairs.length,
  mae:errors.length?errors.reduce((a,b)=>a+Math.abs(b),0)/errors.length:null,
  rmse:errors.length?Math.sqrt(errors.reduce((a,b)=>a+b*b,0)/errors.length):null,
  current_error:valid(data.estimated_wear_um)&&valid(data.reference_wear_um)?
   data.estimated_wear_um-data.reference_wear_um:null};
}

function initQuantitativePanel(ctx) {
 const panel=document.getElementById("quantPanel");if(!panel)return {update:()=>{}};
 panel.innerHTML='<h3>Công thức và kết quả định lượng</h3><p>Đối chiếu PDF: Bảng 1 trang 18; Eq19 trang 29; Eq20 trang 32; Eq21 trang 33. Số bên dưới lấy từ cut/phần dữ liệu đã phát, không tạo phép đo.</p>'+
 '<label style="font-size:12px">Kênh lực <select id="formulaChannel"><option value="Fx_N">Fx</option><option value="Fy_N">Fy</option><option value="Fz_N">Fz</option><option value="Fxy_N">Fxy · tính</option></select></label> <span id="formulaSampleCount" class="qsource"></span>'+
 '<div class="quantgrid">'+
 '<article class="qcard"><h4>Trung bình</h4><div class="qformula">μ = (1/N) Σxᵢ</div><div id="qMean" class="qvalue">—</div><div class="qsource">PDF tr.18, Eq2 · N</div></article>'+
 '<article class="qcard"><h4>Độ lệch chuẩn</h4><div class="qformula">σ = √[(1/N) Σ(xᵢ−μ)²]</div><div id="qStd" class="qvalue">—</div><div id="qStdNote" class="qsource">PDF tr.18, Eq3 · ddof=0</div></article>'+
 '<article class="qcard"><h4>RMS</h4><div class="qformula">RMS = √[(1/N) Σxᵢ²]</div><div id="qRms" class="qvalue">—</div><div class="qsource">PDF tr.18, Eq7 · N</div></article>'+
 '<article class="qcard"><h4>Peak-to-peak</h4><div class="qformula">P2P = max(x) − min(x)</div><div id="qP2P" class="qvalue">—</div><div class="qsource">PDF tr.18, Eq6 · N</div></article>'+
 '<article class="qcard"><h4>Lực tổng hợp XY</h4><div class="qformula">Fxy = √(Fx²+Fy²)</div><div id="qFxy" class="qvalue">—</div><div class="qsource">PDF tr.29, Eq19. Offline dùng RMS(Fxy)=√(RMS(Fx)²+RMS(Fy)²), không suy mean/min/max Fxy.</div></article>'+
 '<article class="qcard"><h4>Crest tuyệt đối · dự án</h4><div class="qformula">CFabs = max|x| / (RMS+ε)</div><div id="qCrest" class="qvalue">—</div><div class="qsource">Biến thể MVP, ε=10⁻¹². Bài gốc Eq8 dùng max(x)/RMS; không đồng nhất hai quy ước.</div></article>'+
 '<article class="qcard"><h4>MAE phần đã phát</h4><div class="qformula">MAE = (1/M) Σ|ŷᵢ−yᵢ|</div><div id="qMae" class="qvalue">—</div><div id="qMetricsCount" class="qsource">PDF tr.32, Eq20 · µm; bỏ warmup/giá trị thiếu.</div></article>'+
 '<article class="qcard"><h4>RMSE phần đã phát</h4><div class="qformula">RMSE = √[(1/M) Σ(ŷᵢ−yᵢ)²]</div><div id="qRmse" class="qvalue">—</div><div class="qsource">PDF tr.33, Eq21 · µm. Không chuyển thành accuracy%.</div></article></div>'+
 '<p id="qCurrentError"></p><details class="mathdetails"><summary>LSTM, wear và giới hạn công thức</summary><p>PDF tr.20–21, Eq11–17: iₜ=σ(Wᵢxₜ+Rᵢhₜ₋₁+bᵢ); fₜ=σ(Wfxₜ+Rfhₜ₋₁+bf); gₜ=tanh(Wgxₜ+Rghₜ₋₁+bg); cₜ=fₜ⊙cₜ₋₁+iₜ⊙gₜ; hₜ=oₜ⊙tanh(cₜ). MVP có Linear→ReLU→Dropout→Linear sau hidden, nên hₜ không trực tiếp là µm. Không hiển thị số gate khi chưa xuất nội bộ mạng.</p><p>Target dự án y=(wear_flute1+wear_flute2+wear_flute3)/3, khác VBmax bài gốc. Skew/kurt cần moment3/4, không suy từ summary. Eq10 STFT trong bản gốc có ký hiệu số mũ cần thận trọng; không dùng nó để tạo số liệu ở đây. Không có luật mòn theo click trong PDF.</p><p>Đường trái tim là công thức hình vẽ bổ sung của dự án: x(t)=16sin³t; y(t)=13cost−5cos2t−2cos3t−cos4t, 0≤t≤2π; chuẩn hóa vào phôi minh họa. Không là quỹ đạo PHM hoặc định luật vật lý.</p></details>';
 function update(){
  const d=ctx.getData(),seq=ctx.getSequence(),i=ctx.getIndex(),channel=document.getElementById("formulaChannel").value;
  const value=cncQuantitativeValues(d,seq,i,channel),fmt=ctx.format;
  for(const [id,key,unit]of [["qMean","mean"," N"],["qStd","std"," N"],["qRms","rms"," N"],["qP2P","p2p"," N"],["qCrest","crest_abs",""],["qMae","mae"," µm"],["qRmse","rmse"," µm"]])
   document.getElementById(id).textContent=fmt(value[key])+(value[key]===null?"":unit);
  document.getElementById("qFxy").textContent=fmt(d.force_summary?.Fxy_N?.rms)+(Number.isFinite(d.force_summary?.Fxy_N?.rms)?" N RMS":"");
  document.getElementById("formulaSampleCount").textContent="N mẫu raw trong cut: "+fmt(value.n_samples)+"; không phải số điểm preview.";
  document.getElementById("qStdNote").textContent=value.std_from_moments?"Suy từ √max(RMS²−μ²,0), chịu roundoff summary; đơn vị N.":"PDF tr.18 Eq3; std đã cache, ddof=0, đơn vị N.";
  document.getElementById("qMae").parentElement.querySelector("h4").textContent=seq.length?"MAE phần đã phát":"MAE cut hiện tại";
  document.getElementById("qRmse").parentElement.querySelector("h4").textContent=seq.length?"RMSE phần đã phát":"RMSE cut hiện tại";
  document.getElementById("qMetricsCount").textContent="PDF tr.32 Eq20 · M="+value.n_metrics+" cut đủ prediction/reference; loại warmup."+(seq.length?"":" Chỉ snapshot hiện tại; sai số lịch sử ở giao diện bên ngoài.");
  document.getElementById("qCurrentError").textContent="Sai số tại cut đang xem (AI − reference): "+fmt(value.current_error)+(value.current_error===null?"":" µm")+". Công thức đặc trưng không tự tính trực tiếp ra wear.";
  window.__CNC_QUANTITATIVE__={channel,...value};
 }
 document.getElementById("formulaChannel").onchange=update;update();return {update};
}
