/* Offline educational data provenance and retrospective weight comparison.
 * All dynamic text goes through textContent; charts reveal only the replay prefix.
 */
function initDatasetPanel({data, sequence = [], getIndex = () => 0, format} = {}) {
  const inputPanel = document.getElementById("inputDataPanel");
  const comparisonPanel = document.getElementById("comparisonPanel");
  if (!inputPanel || !comparisonPanel) return {update() {}};
  const payload = data?.training_comparison;
  const fmt = value => Number.isFinite(value)
    ? Number(value).toLocaleString("vi-VN", {maximumFractionDigits: 2}) : "—";
  function el(tag, text, parent, className) {
    const node = document.createElement(tag);
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (className) node.className = className;
    if (parent) parent.append(node);
    return node;
  }
  el("h3", "Dữ liệu đầu vào · mô hình thực sự nhận gì?", inputPanel);
  if (!payload) {
    el("p", "Chưa có artifact so sánh đã xác minh trong bản xem này. Không tự tạo sai số hoặc dữ liệu A–J.", inputPanel);
    el("h3", "LSTM trước và sau huấn luyện", comparisonPanel);
    el("p", "Cần dữ liệu PHM đã audit và kết quả checkpoint đóng băng. Chưa có kết quả để hiển thị.", comparisonPanel);
    return {update() {}};
  }
  const info = payload.dataset_info || {}, paper = payload.paper_aj || {};
  if (payload.fixture_notice) el("p", payload.fixture_notice, inputPanel, "warninline");
  const sourceLabel = el("label", "Nguồn đang xem: ", inputPanel);
  const sourceSelect = el("select", null, sourceLabel);
  sourceSelect.id = "datasetSourceSelect";
  sourceSelect.setAttribute("aria-label", "Chọn nguồn thông tin dữ liệu");
  const phmOption = el("option", `${info.name || "PHM"} · dữ liệu đang phát lại`, sourceSelect);
  phmOption.value = "phm";
  const paperOption = el("option", "Bài báo · chỉ tham số A–J", sourceSelect);
  paperOption.value = "paper";
  const phmSection = el("div", null, inputPanel), paperSection = el("div", null, inputPanel);
  paperSection.hidden = true;
  sourceSelect.addEventListener("change", () => {
    phmSection.hidden = sourceSelect.value !== "phm";
    paperSection.hidden = sourceSelect.value !== "paper";
  });
  el("p", `Tần số lấy mẫu ${fmt(info.sample_rate_hz)} Hz. ${info.feature_explanation || ""}`, phmSection);
  const channelTable = el("table", null, phmSection);
  channelTable.setAttribute("aria-label", "Kênh tín hiệu PHM và đơn vị");
  const channelHead = el("tr", null, el("thead", null, channelTable));
  ["Kênh tín hiệu", "Đơn vị", "Vai trò"].forEach(text => el("th", text, channelHead));
  const channelBody = el("tbody", null, channelTable);
  (info.channels || []).forEach(channel => {
    const row = el("tr", null, channelBody);
    [channel.name, channel.unit, "Đầu vào AI sau trích đặc trưng"].forEach(text => el("td", text, row));
  });
  const splitTable = el("table", null, phmSection);
  splitTable.setAttribute("aria-label", "Phân chia các dao, không trộn test vào train");
  const splitHead = el("tr", null, el("thead", null, splitTable));
  ["Dao", "Vai trò", "Số cut", "Số mẫu tín hiệu"].forEach(text => el("th", text, splitHead));
  const splitBody = el("tbody", null, splitTable);
  const roles = {train: "Huấn luyện", validation: "Chọn cấu hình", test: "Đánh giá sau đóng băng"};
  (info.records || []).forEach(record => {
    const row = el("tr", null, splitBody);
    [record.cutter_id.toUpperCase(), roles[record.role] || record.role, fmt(record.n_cuts), fmt(record.n_rows)]
      .forEach(text => el("td", text, row));
  });
  el("p", `Nhãn mòn (${info.target_unit || "µm"}): ${info.target || ""}`, phmSection);
  el("p", "Nhãn mòn không đi vào đầu vào dự đoán. Chương trình ghép tín hiệu và nhãn theo cut_id; nhãn chỉ dùng cho loss khi train hoặc đối chiếu sau dự đoán.", phmSection, "warninline");
  el("p", info.scaler, phmSection);
  const provenance = el("details", null, phmSection);
  el("summary", "Nguồn PHM, mirror và dấu vết dữ liệu", provenance);
  el("p", `Nguồn đã tải: ${info.source_kind || "—"}.`, provenance);
  (info.source_urls || []).forEach(url => el("p", url, provenance));
  el("p", `Trích dẫn nguồn công bố: PHM Society 2010 · ${info.original_publisher || ""}`, provenance);
  (info.archive_sha256 || []).forEach(hash => {
    const text = el("p", `Archive SHA256: ${hash}`, provenance);
    text.style.overflowWrap = "anywhere";
  });
  el("p", info.checksum_notice, provenance, "warninline");
  el("p", paper.title, paperSection);
  el("p", paper.data_status, paperSection, "warninline");
  const paperTable = el("table", null, paperSection);
  paperTable.setAttribute("aria-label", "Bảng 3 điều kiện thí nghiệm A đến J, không phải dữ liệu PHM");
  const paperHead = el("tr", null, el("thead", null, paperTable));
  (paper.columns || []).forEach(column => el("th", `${column.label}${column.unit ? ` (${column.unit})` : ""}`, paperHead));
  const paperBody = el("tbody", null, paperTable);
  (paper.rows || []).forEach(record => {
    const row = el("tr", null, paperBody);
    (paper.columns || []).forEach(column => {
      const value = record[column.key];
      const text = column.key === "fz" && Number.isFinite(value)
        ? value.toLocaleString("vi-VN", {minimumFractionDigits: 3, maximumFractionDigits: 3})
        : typeof value === "number" ? fmt(value) : value;
      el("td", text, row);
    });
  });
  el("p", `${paper.source_location || "Bảng 3"} · DOI ${paper.doi || ""}`, paperSection);
  el("p", paper.verification, paperSection);
  el("p", "Chọn bảng A–J chỉ đổi phần thông tin. Không biến các điều kiện cắt thành tín hiệu PHM và không huấn luyện trên bảng tham số này.", paperSection);
  el("h3", "LSTM trước / sau học trọng số", comparisonPanel);
  el("p", payload.label, comparisonPanel);
  el("p", payload.untrained_label, comparisonPanel);
  el("p", payload.trained_label, comparisonPanel);
  el("p", payload.training_rule, comparisonPanel);
  el("p", payload.notice, comparisonPanel, "warninline");
  const clarification = el("details", null, comparisonPanel);
  el("summary", "Vì sao epoch 0 không phải “chưa có bất kỳ dữ liệu nào”?", clarification);
  el("p", payload.epoch_zero_clarification, clarification);
  el("p", "Kiến trúc giống nhau, đầu vào và scaler giống nhau. Đường epoch 0 dùng trọng số ngẫu nhiên xác định bởi seed 42, không phải một bộ dự đoán hợp lệ về vật lý; giá trị âm vẫn được giữ để phản ánh đúng đầu ra.", clarification);
  el("p", "Không có đường trước/sau huấn luyện cho A–J vì chưa có tín hiệu và nhãn gốc A–J. Các con số của bài báo không phải kết quả của chương trình này.", clarification);
  const legend = el("p", null, comparisonPanel);
  [["#a63f9e", "● Epoch 0"], ["#087f73", "● Sau train C1"], ["#475569", "● Mòn đo tham chiếu"]]
    .forEach(([color, text]) => { const span = el("span", `${text}   `, legend); span.style.color = color; });
  const canvas = el("canvas", null, comparisonPanel);
  canvas.id = "trainingComparisonChart";
  canvas.setAttribute("aria-label", "Độ mòn đo, LSTM epoch 0 và LSTM đã huấn luyện đến cut hiện tại, đơn vị micromét");
  const progress = el("p", "", comparisonPanel);
  progress.id = "comparisonPrefixNote";
  const metricTable = el("table", null, comparisonPanel);
  const metricHead = el("tr", null, el("thead", null, metricTable));
  ["Chỉ các cut đã phát", "n", "MAE (µm)", "RMSE (µm)"].forEach(text => el("th", text, metricHead));
  const metricBody = el("tbody", null, metricTable);
  const metricNodes = {};
  ["untrained", "trained"].forEach(key => {
    const row = el("tr", null, metricBody);
    el("td", key === "untrained" ? "Epoch 0" : "Sau train C1", row);
    metricNodes[key] = [el("td", "—", row), el("td", "—", row), el("td", "—", row)];
  });
  const totals = el("details", null, comparisonPanel);
  el("summary", "Xem bảng sai số toàn C6 đã xuất (hồi cứu)", totals);
  el("p", payload.metrics_scope, totals);
  const totalTable = el("table", null, totals);
  const totalHead = el("tr", null, el("thead", null, totalTable));
  ["Mô hình", "n", "MAE (µm)", "RMSE (µm)"].forEach(text => el("th", text, totalHead));
  const totalBody = el("tbody", null, totalTable);
  [["untrained", "LSTM epoch 0"], ["trained", "LSTM sau train C1"], ["ridge", "Ridge đối chứng đã đóng băng"]]
    .forEach(([key, label]) => {
      const score = payload.metrics?.[key];
      if (!score) return;
      const row = el("tr", null, totalBody);
      [label, fmt(score.n_samples), fmt(score.mae_um), fmt(score.rmse_um)].forEach(text => el("td", text, row));
    });
  el("p", payload.conclusion, totals, "warninline");
  const values = payload.sequence || [];
  let currentIndex = getIndex();
  function update(index = getIndex()) {
    currentIndex = Number.isInteger(index) ? Math.max(0, index) : 0;
    const cutId = sequence[currentIndex]?.cut_id ?? data.cut_id;
    const prefix = values.filter(row => row.cut_id <= cutId);
    progress.textContent = `Đồ thị chỉ đến cut ${cutId ?? "—"}; ${prefix.filter(row => Number.isFinite(row.trained_um)).length} cửa sổ đủ dữ liệu. Trục ngang: cut; trục dọc: mòn (µm).`;
    ["untrained", "trained"].forEach(key => {
      const eligible = prefix.filter(row => Number.isFinite(row[`${key}_um`]) && Number.isFinite(row.reference_um));
      const error = eligible.map(row => row[`${key}_um`] - row.reference_um);
      const mae = error.length ? error.reduce((sum, item) => sum + Math.abs(item), 0) / error.length : null;
      const rmse = error.length ? Math.sqrt(error.reduce((sum, item) => sum + item * item, 0) / error.length) : null;
      [fmt(error.length), fmt(mae), fmt(rmse)].forEach((text, i) => {metricNodes[key][i].textContent = text;});
    });
    draw(prefix);
  }
  function draw(prefix) {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const width = Math.max(240, canvas.clientWidth), height = 180;
    canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
    const context = canvas.getContext("2d");
    if (!context) return;
    context.scale(ratio, ratio); context.clearRect(0, 0, width, height);
    const left = 48, right = width - 15, top = 15, bottom = height - 28;
    const all = prefix.flatMap(row => [row.untrained_um, row.trained_um, row.reference_um]).filter(Number.isFinite);
    let low = Math.min(0, ...all), high = Math.max(1, ...all);
    const padding = Math.max(1, (high - low) * .08); low -= padding; high += padding;
    const firstCut = values[0]?.cut_id || 1, lastCut = Math.max(firstCut + 1, prefix.at(-1)?.cut_id || firstCut);
    const x = cut => left + (cut - firstCut) / (lastCut - firstCut) * (right - left);
    const y = value => bottom - (value - low) / (high - low) * (bottom - top);
    context.font = "10px system-ui"; context.lineWidth = 1;
    for (let i = 0; i < 4; i++) {
      const value = low + (high - low) * i / 3, yy = y(value);
      context.strokeStyle = "#eadfe3"; context.beginPath(); context.moveTo(left, yy); context.lineTo(right, yy); context.stroke();
      context.fillStyle = "#806c77"; context.textAlign = "right"; context.fillText(fmt(value), left - 5, yy + 3);
    }
    context.textAlign = "left"; context.fillText("µm", 4, 10);
    context.fillText(String(firstCut), left, height - 8);
    context.textAlign = "right"; context.fillText(`${lastCut} · cut`, right, height - 8);
    [["untrained_um", "#a63f9e"], ["trained_um", "#087f73"], ["reference_um", "#475569"]]
      .forEach(([key, color]) => {
        context.strokeStyle = color; context.lineWidth = 1.8; context.beginPath();
        let started = false;
        prefix.forEach(row => {
          if (!Number.isFinite(row[key])) {started = false; return;}
          if (!started) {context.moveTo(x(row.cut_id), y(row[key])); started = true;}
          else context.lineTo(x(row.cut_id), y(row[key]));
        });
        context.stroke();
        const final = prefix.at(-1);
        if (final && Number.isFinite(final[key])) {
          context.fillStyle = color; context.beginPath(); context.arc(x(final.cut_id), y(final[key]), 2.8, 0, Math.PI * 2); context.fill();
        }
      });
  }
  window.addEventListener("resize", () => update(currentIndex));
  update(currentIndex);
  return {update};
}
