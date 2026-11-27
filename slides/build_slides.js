// Dựng slide thuyết trình (.pptx) – số liệu đọc từ slides/slide_data.json (sinh bởi report/build_report.py)
// Chạy (từ thư mục gốc):  set NODE_PATH=slides\node_modules && node slides\build_slides.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "slide_data.json"), "utf8"));
const FIG = (f) => path.join(ROOT, "results", "figures", f);
const SKILL_THEME = process.env.APPLY_THEME_JS || path.join(__dirname, "apply_theme.js"); // áp màu theme sau khi ghi file

const THEME = {
  name: "GPU Scheduling",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1A1A1A", lt1: "FFFFFF", dk2: "0F1B2D", lt2: "F2F4F7",
    accent1: "2A78D6", accent2: "EB6834", accent3: "1BAF7A", accent4: "6250D6", accent5: "EDA100", accent6: "D03B3B",
    hlink: "2A78D6", folHlink: "6250D6",
  },
};
const HEX = { navy: "0F1B2D", line: "DDE2E8", muted: "5F6B7A", light: "F2F4F7" };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Tối ưu hóa lập lịch job AI trên cụm GPU dùng chung";
pres.subject = "Bài tập lớn cá nhân – Nhập môn Tối ưu hóa";
pres.author = "Phan Thanh Tú";
const C = pres.SchemeColor;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.25, w: 8.8, h: 1.55, fontSize: 34, bold: true,
      color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.95, w: 8.8, h: 0.9, fontSize: 16,
      color: "C9D3E0", valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  margin: [0.4, 0.5, 0.45, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.22, w: 9.0, h: 0.72, fontSize: 28, bold: true,
      color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { text: { text: "Nhập môn Tối ưu hóa · Lập lịch job AI trên cụm GPU dùng chung",
      options: { x: 0.5, y: 5.28, w: 6.5, h: 0.25, fontSize: 9, color: HEX.muted } } },
  ],
  slideNumber: { x: 9.0, y: 5.26, w: 0.5, h: 0.25, fontSize: 9, color: HEX.muted, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 8.8, h: 0.75, fontSize: 28, bold: true,
      color: C.background1, valign: "middle", align: "left" }, text: "" } },
  ],
  slideNumber: { x: 9.0, y: 5.26, w: 0.5, h: 0.25, fontSize: 9, color: "9AA7B8", align: "right" },
});

// ------------------------------------------------------------------ helpers
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function img(slide, file, x, y, w, h, name) {
  // đặt ảnh vừa khung (contain), căn giữa
  const s = pngSize(file);
  const r = s.w / s.h;
  let ww = w, hh = w / r;
  if (hh > h) { hh = h; ww = h * r; }
  slide.addImage({ path: file, x: x + (w - ww) / 2, y: y + (h - hh) / 2, w: ww, h: hh, objectName: name || path.basename(file),
    altText: name || path.basename(file) });
}
function card(slide, x, y, w, h, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill || C.background2 },
    line: { color: HEX.line, width: 0.75 }, rectRadius: 0.08, objectName: "card" });
}
function dot(slide, x, y, label, color) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: 0.42, h: 0.42, fill: { color }, line: { color, width: 0 }, objectName: "badge" });
  slide.addText(label, { x, y, w: 0.42, h: 0.42, fontSize: 13, bold: true, color: C.background1, align: "center",
    valign: "middle", margin: 0, isTextBox: true });
}
function stat(slide, x, y, w, value, label, color) {
  slide.addText(value, { x, y, w, h: 0.75, fontSize: 38, bold: true, color: color || C.accent1, align: "left",
    valign: "bottom", margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
  slide.addText(label, { x, y: y + 0.78, w, h: 0.62, fontSize: 12, color: C.text1, align: "left", valign: "top", margin: 0,
    isTextBox: true });
}
// markup: **đậm**, _{chỉ số dưới}, ^{chỉ số trên}
function rich(str, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|_\{[^}]+\}|\^\{[^}]+\})/g;
  let last = 0, m;
  while ((m = re.exec(str)) !== null) {
    if (m.index > last) out.push({ text: str.slice(last, m.index), options: { ...base } });
    const t = m[0];
    if (t.startsWith("**")) out.push({ text: t.slice(2, -2), options: { ...base, bold: true } });
    else if (t.startsWith("_{")) out.push({ text: t.slice(2, -1), options: { ...base, subscript: true } });
    else out.push({ text: t.slice(2, -1), options: { ...base, superscript: true } });
    last = m.index + t.length;
  }
  if (last < str.length) out.push({ text: str.slice(last), options: { ...base } });
  return out;
}
function bullets(slide, items, x, y, w, h, fontSize = 14, opts = {}) {
  const paras = items.map((t, i) => {
    const str = Array.isArray(t) ? t.map((r) => (r.bold ? `**${r.text}**` : r.text)).join("") : t;
    const runs = rich(str, { color: C.text1 });
    runs.forEach((r, k) => {
      if (k === 0) { r.options.bullet = opts.plain ? false : { indent: 15 }; r.options.paraSpaceAfter = 6; }
      if (k === runs.length - 1 && i < items.length - 1) r.options.breakLine = true;
    });
    return runs;
  });
  slide.addText(paras.flat(), { x, y, w, h, fontSize, valign: "top", margin: 0, isTextBox: true });
}
const f1 = (x) => (x == null ? "–" : x.toFixed(1));
const f2 = (x) => (x == null ? "–" : x.toFixed(2));
const f3 = (x) => (x == null ? "–" : x.toFixed(3));
const fmt = (x) => x.toLocaleString("en-US");
const M = D.main;
const T = (k) => D.tests[k] || {};
const pfmt = (p) => (p < 0.001 ? "< 0.001" : p.toFixed(3));

function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}

// ================================================================== 1. Tiêu đề
const GH = D.github_url, TAG = D.release_tag;
const ghShort = GH.replace(/^https?:\/\//, "");
const V = D.validation;
pres.addSection({ title: "Mở đầu" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Mở đầu" });
s.addText("Tối ưu hóa lập lịch job huấn luyện AI trên cụm GPU dùng chung", { placeholder: "title" });
s.addText("Simulated Annealing · GA · CP-SAT so với 7 luật điều phối trên dữ liệu thật Alibaba PAI GPU Trace 2020", { placeholder: "body" });
s.addText(`Bài tập lớn cá nhân · Nhập môn Tối ưu hóa · Khoa CNTT – Trường Đại học Văn Lang · LHP ${D.lhp}\n` +
  `SVTH: ${D.student.name} (MSSV ${D.student.mssv})   |   GVHD: ${D.gvhd}`,
  { x: 0.6, y: 4.1, w: 8.8, h: 0.6, fontSize: 12, color: "9AA7B8", margin: 0, isTextBox: true });
s.addText([{ text: "GitHub: ", options: { bold: true, color: "8FBDF2" } },
  { text: `${ghShort}  (release ${TAG})`, options: { color: "E8EDF3", hyperlink: { url: GH } } }],
  { x: 0.6, y: 4.75, w: 8.8, h: 0.35, fontSize: 13, margin: 0, isTextBox: true });
s.addNotes("30 giây: giới thiệu đề tài và link GitHub. Thông điệp chính: dùng tối ưu hóa để quyết định thứ tự chạy job trên cụm GPU, kiểm chứng trên log thật của Alibaba, so với baseline mạnh nhất.");

// ================================================================== 2. Bài toán & dữ liệu
s = content("Bài toán và dữ liệu thật", "Mở đầu");
const v = D.v100;
card(s, 0.5, 1.1, 2.85, 1.85); card(s, 3.575, 1.1, 2.85, 1.85); card(s, 6.65, 1.1, 2.85, 1.85);
stat(s, 0.75, 1.15, 2.45, `${f1(v.p90_thoi_luong_gio)} giờ`, "10% job V100 chạy lâu hơn mức này (trung vị " +
  `${Math.round(v.trung_vi_thoi_luong_phut)} phút)`, C.accent1);
stat(s, 3.825, 1.15, 2.45, `${Math.round(100 * v.ti_le_nhieu_gpu)}%`, "job V100 cần > 1 GPU cùng lúc (gang)", C.accent2);
stat(s, 6.9, 1.15, 2.45, "10–11h", "đỉnh nộp job trong ngày: nhu cầu vượt năng lực", C.accent3);
s.addText(rich("**Câu hỏi tối ưu:** khi cụm thiếu GPU, cho job nào chạy trước để **thời gian chờ trung bình nhỏ nhất** mà vẫn đúng ràng buộc năng lực? 100 job có 100! ≈ 9.3×10^{157} thứ tự.", { color: C.text1 }),
  { x: 0.5, y: 3.1, w: 9.0, h: 0.6, fontSize: 14, margin: 0, isTextBox: true });
const fu = D.funnel;
const steps = [["Job thô (Alibaba PAI 2020)", fu.jobs_raw], ["Job sạch, 1 loại GPU", fu.final_jobs], ["Cửa sổ thời gian thật", 40]];
steps.forEach(([lab, n], i) => {
  const x = 0.5 + i * 3.05;
  card(s, x, 3.8, 2.85, 0.85);
  s.addText(fmt(n), { x: x + 0.18, y: 3.83, w: 2.5, h: 0.45, fontSize: 20, bold: true, color: C.text2, margin: 0, isTextBox: true,
    fontFace: THEME.headFontFace });
  s.addText(lab, { x: x + 0.18, y: 4.27, w: 2.5, h: 0.3, fontSize: 11.5, color: HEX.muted, margin: 0, isTextBox: true });
});
s.addText("Trace công bố kèm bài báo NSDI'22 · SHA-256 khớp 100% · kiểm chứng độc lập 4,825 job · tách theo thời gian: tune ngày 6–20, test ngày 21–67",
  { x: 0.5, y: 4.78, w: 9.0, h: 0.35, fontSize: 11, color: HEX.muted, margin: 0, isTextBox: true });
s.addNotes("1 phút: bối cảnh và dữ liệu. Ba đặc điểm của dữ liệu thật làm bài toán khó; dữ liệu công bố kèm bài báo, đã kiểm chứng; tập tune/test tách theo thời gian để không rò rỉ.");

// ================================================================== 3. Mô hình hóa
pres.addSection({ title: "Mô hình hóa & phương pháp" });
s = content("Mô hình hóa: x, f(x), g(x) ≤ 0", "Mô hình hóa & phương pháp");
const cols = [
  ["x", "Biến quyết định", ["S = (S_{1}, …, S_{n}) ∈ ℤ^{n}: thời điểm bắt đầu", "Tìm kiếm trên hoán vị π, giải mã S = SGS(π)"], C.accent1],
  ["f", "Hàm mục tiêu", ["min f = (1/n) Σ (S_{j} − r_{j})", "= chờ trung bình ≡ min JCT trung bình"], C.accent2],
  ["g", "Ràng buộc", ["r_{j} − S_{j} ≤ 0 (chạy sau khi nộp)", "Σ_{đang chạy} g_{j} − G ≤ 0 tại mọi t", "Gang, không ngắt; công bằng: W_{j} − ε ≤ 0"], C.accent3],
];
cols.forEach(([k, head, items, col], i) => {
  const x = 0.5 + i * 3.05;
  card(s, x, 1.1, 2.85, 2.55);
  dot(s, x + 0.2, 1.25, k, col);
  s.addText(head, { x: x + 0.72, y: 1.25, w: 2.0, h: 0.42, fontSize: 16, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
  bullets(s, items, x + 0.22, 1.85, 2.45, 1.75, 13);
});
bullets(s, [
  "**Trade-off:** chờ trung bình ↔ chờ lớn nhất (ε-constraint) · chất lượng ↔ thời gian tính (ngân sách).",
  "**Serial SGS:** mọi π cho lịch khả thi và tập lịch sinh ra luôn chứa nghiệm tối ưu → tìm kiếm không ràng buộc, không mất tối ưu. Bài toán NP-khó (P|size_{j}, r_{j}|ΣC_{j}).",
], 0.5, 3.8, 9.0, 1.35, 13);
s.addNotes("1 phút: đọc rõ x, f(x), g(x) ≤ 0. Vì JCT = chờ + chạy, min chờ ≡ min JCT. G = 0.5 × nhu cầu đỉnh (kịch bản nghẽn). Biểu diễn hoán vị + SGS là mấu chốt mô hình hóa.");

// ================================================================== 4. Phương pháp & thiết kế TN
s = content("Phương pháp và thiết kế thực nghiệm", "Mô hình hóa & phương pháp");
const mcols = [
  ["Baseline (7 luật)", ["FIFO, FIFO/SJF/SAF + backfill (xếp cả cửa sổ qua SGS)", "FIFO/SJF/SAF **online**: chỉ xếp job đã đến – sát thực tế", "Luật tốt nhất chọn theo từng cửa sổ (mốc thận trọng)"]],
  ["Tối ưu", [`**SA** (chính): chèn/đổi chỗ, T0 = ${D.tuned.SA.T0}, bắt đầu từ SAF`, `GA (N = ${D.tuned.GA.pop_size}, OX), Random Search`, "CP-SAT: Cumulative, 60 s × 8 luồng và cùng thời gian"]],
  ["Protocol công bằng", [`Cùng SGS, cùng ${fmt(D.budget)} đánh giá, 20 seed`, "Tune: chỉnh tham số + **chọn phương pháp**; test chỉ xác nhận", "Wilcoxon + Holm; kiểm tra khả thi độc lập; log mọi lần chạy"]],
];
mcols.forEach(([head, items], i) => {
  const x = 0.5 + i * 3.05;
  card(s, x, 1.1, 2.85, 3.05);
  s.addText(head, { x: x + 0.2, y: 1.22, w: 2.5, h: 0.42, fontSize: 16, bold: true, color: C.text2, margin: 0, isTextBox: true });
  bullets(s, items, x + 0.2, 1.75, 2.5, 2.35, 13.5);
});
s.addText(`Tổng cộng ${fmt(D.total_runs)} lần chạy được lưu trong results/runs (CSV) – mọi bảng, hình, số liệu sinh lại được bằng code.`,
  { x: 0.5, y: 4.4, w: 9.0, h: 0.4, fontSize: 12.5, color: HEX.muted, margin: 0, isTextBox: true });
s.addNotes("1 phút: vì sao baseline đủ mạnh (có luật online), vì sao SA là phương pháp chính, và protocol tránh rò rỉ: phương pháp được chọn trên tập tune trước khi nhìn tập test.");

// ================================================================== 5. Kết quả chính
pres.addSection({ title: "Kết quả" });
s = content(`Kết quả: SA giảm ${Math.round(M.SA.red_on)}% chờ so với SAF online`, "Kết quả");
img(s, FIG("F03_main_dotplot.png"), 0.4, 1.0, 5.6, 4.2, "Kết quả chính");
card(s, 6.2, 1.05, 3.3, 4.1);
stat(s, 6.4, 1.05, 3.0, `−${f1(M.SA.red_on)}%`, `so với SAF online, thắng ${M.SA.wins_best}/10 cả luật tốt nhất từng cửa sổ (Holm p = ${pfmt(T("SA vs SAF online").p_holm)})`, C.accent2);
stat(s, 6.4, 2.4, 3.0, `−${f1(M.SA.red_saf)}%`, `so với SAF + backfill; −${Math.round(M.SA.red_fifo)}% so với FIFO + backfill`, C.accent1);
stat(s, 6.4, 3.65, 3.0, `${f2(M.SA.runtime)} s`, `mỗi lần chạy · 100% lịch khả thi · chọn trên tune (${f2(V.SA.ratio_on)}× SAF online, ${V.SA.wins_best}/5)`, C.accent3);
s.addNotes(`1.5 phút: SA được chọn trên tập tune; tập test xác nhận: giảm ${f1(M.SA.red_on)}% so với luật online mạnh nhất, ${f1(M.SA.red_best)}% so với luật tốt nhất từng cửa sổ, thắng 10/10. Con số 40.8% chỉ đúng khi so với SAF + backfill. SA lập lịch offline nên mức giảm so với luật online là cận trên.`);

// ================================================================== 6. Hội tụ & trade-off
s = content("Hội tụ, chi phí và trade-off hiệu quả – công bằng", "Kết quả");
img(s, FIG("F05s_convergence_slide.png"), 0.4, 1.0, 4.5, 2.95, "Hội tụ");
img(s, FIG("F14s_tradeoff_slide.png"), 5.1, 1.0, 4.5, 2.95, "Trade-off");
const cl = D.cpsat_long, tr = D.tradeoff;
bullets(s, [
  `SA vượt GA sau ~${fmt(D.cross_mean)} đánh giá; CV giữa seed ${f1(M.SA.cv)}%.`,
  `CP-SAT 60 s × 8 luồng chỉ tốt hơn SA ${Math.abs(T("CP-SAT (60 s) vs SA").med_rel).toFixed(1)}% (~1,000× CPU); CP-SAT ${cl.limit_s} s chứng minh tối ưu ${cl.optimal}/${cl.n} cửa sổ nhỏ, SA đúng tối ưu ở ${Math.round(100 * cl.sa_hit)}% seed.`,
], 0.5, 4.05, 4.4, 1.15, 11.5);
bullets(s, [
  `Tối ưu theo thứ tự (chờ-max rồi chờ TB) giảm chờ TB ${Math.round(tr.lex_red[0])}–${Math.round(tr.lex_red[1])}% so với min-max thuần ở cùng chờ-max.`,
  `GA + hàm phạt chỉ thỏa ε ở ${Math.round(100 * tr.ga_feas)}% lần chạy → dùng ràng buộc cứng khi cần SLA.`,
], 5.1, 4.05, 4.4, 1.15, 11.5);
s.addNotes("1.5 phút: hội tụ và chi phí (CH2), rồi trade-off (CH3). Nhấn mạnh: cực tiểu chờ-max có nhiều nghiệm nên phải tối ưu theo thứ tự ưu tiên.");

// ================================================================== 7. Thảo luận: khi nào không nên dùng
s = content("Độ bền và giới hạn: khi nào tối ưu không còn lợi?", "Kết quả");
img(s, FIG("F11_robustness.png"), 0.4, 1.0, 9.2, 2.65, "Robustness");
const n1 = D.noise["1"], c9 = D.capacity["0.9"];
bullets(s, [
  `**Dự báo thời lượng sai nhiều (σ = 1):** SAF online (${f2(n1["SAF-online"])}) tốt hơn SA (${f2(n1.SA)}) – luật online chỉ dùng thời lượng để xếp hạng.`,
  `**Cụm gần đủ GPU (κ = 0.9):** SA chỉ thắng SAF online ${c9.wins}/10 cửa sổ; lợi ích lớn nhất khi cụm thiếu GPU.`,
  `**Pool khác, không chỉnh lại tham số:** SA/SAF online = ${f2(D.gen.T4)} (T4), ${f2(D.gen.P100)} (P100).`,
  "**Hạn chế:** offline (biết trước job đến) → lợi ích là cận trên; G chuẩn hóa theo κ; chưa đặt job theo máy.",
], 0.5, 3.75, 9.0, 1.45, 12);
s.addNotes("1 phút: CH4 – điều kiện áp dụng và trường hợp thất bại. Trả lời thẳng: khi dự báo kém hoặc cụm không nghẽn thì dùng luật online.");

// ================================================================== 8. Quyết định & demo
pres.addSection({ title: "Kết luận" });
s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Kết luận" });
s.addText("Quyết định, demo và GitHub", { placeholder: "title" });
const rows8 = [
  ["Chọn", `**SA** (T0 = ${D.tuned.SA.T0}, chèn 50%, ${fmt(D.budget)} đánh giá ≈ ${f1(D.sa_s_100)} s / 100 job) – chọn trên tune, xác nhận trên test.`],
  ["Khi nào", "Cụm nghẽn và dự báo thời lượng tốt → SA tái tối ưu định kỳ. Dự báo kém hoặc cụm gần đủ GPU → SAF online. Cần SLA → CP-SAT + ràng buộc ε."],
  ["Demo", "streamlit run demo/app.py → chọn cửa sổ test d28, chạy SAF + backfill / SAF online / GA / SA → bảng chỉ số + khả thi, hội tụ, hồ sơ GPU, timeline."],
  ["GitHub", `${ghShort} · release ${TAG} · README, code, log CSV, báo cáo, cách chạy lại.`],
];
rows8.forEach(([h, t], i) => {
  const y = 1.15 + i * 0.98;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 8.8, h: 0.85, fill: { color: "1B2B44" }, line: { color: "2C3E5C", width: 0.75 }, rectRadius: 0.08 });
  s.addText(h, { x: 0.8, y, w: 1.4, h: 0.85, fontSize: 15, bold: true, color: i === 0 ? "F5A983" : "8FBDF2", valign: "middle", margin: 0, isTextBox: true });
  s.addText(rich(t, { color: "E8EDF3" }), { x: 2.2, y, w: 7.05, h: 0.85, fontSize: 12.5, valign: "middle", margin: 0, isTextBox: true });
});
s.addText("Cảm ơn thầy/cô – Hỏi & đáp", { x: 0.6, y: 5.0, w: 8.8, h: 0.35, fontSize: 13, bold: true, color: "C9D3E0", margin: 0, isTextBox: true });
s.addNotes("1 phút quyết định + 5–7 phút demo: thay đổi G, chạy SA/GA, chỉ ra ràng buộc active và vì sao nghiệm tốt. Phương án dự phòng: python demo/quick_demo.py.");

// ------------------------------------------------------------------ ghi file + theme
const out = path.join(__dirname, "Slide_BaiTapLon_LapLichGPU.pptx");
pres.writeFile({ fileName: out }).then(async () => {
  if (SKILL_THEME) {
    const { applyTheme, fixParagraphProps } = require(SKILL_THEME);
    await applyTheme(out, THEME);
    if (fixParagraphProps) await fixParagraphProps(out);
  }
  console.log("Wrote", out);
});
