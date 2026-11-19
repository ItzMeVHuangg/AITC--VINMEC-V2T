/* V2T web — conversation → draft → per-field review → AITC export. No external JS deps.
 * All server strings are inserted with textContent (transcripts are untrusted data). */
"use strict";

const $ = (id) => document.getElementById(id);
const BASELINE_S = 8.5 * 60;
const GROUPS = {
  symptoms: "Triệu chứng", neuro_exam: "Khám thần kinh", history: "Tiền sử", paraclinical: "Cận lâm sàng",
  assessment: "Đánh giá", red_flags: "Dấu hiệu cảnh báo", medication_safety: "An toàn thuốc",
};
const STATUS = { positive: "Có", negative: "Không", present: "Có giá trị", not_assessed: "Chưa khám" };
const WARN = {
  LOW_ASR_CONFIDENCE: "Nghe lại", MIXED_MENTIONS: "Nói nhiều lần khác nhau",
  LLM_UNAVAILABLE: "Không gọi được mô hình ngôn ngữ", EMPTY_TRANSCRIPT: "Không nhận được lời nói",
};
const ICONS = {
  accept: "M4 12.5l5 5L20 6.5",
  edit: "M4 20h4L19 9l-4-4L4 16v4zM13.5 6.5l4 4",
  reject: "M6 6l12 12M18 6L6 18",
};

const state = {
  health: null, catalog: {}, result: null, decisions: new Map(), selected: null,
  audioBlob: null, audioName: null, audioUrl: null, startedAt: null, exportRaw: null,
  recorder: null, recChunks: [], recStart: 0, stopAt: null, meter: null,
};

function el(tag, attrs = {}, ...children) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") n.className = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined) n.append(c instanceof Node ? c : String(c));
  return n;
}
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", ICONS[name]);
  svg.append(p);
  return svg;
}
const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const valueText = (v) => (v === null || v === undefined || v === "" ? "" : String(v));

async function api(path, opts = {}) {
  const r = await fetch(path, opts);
  let body = null;
  try { body = await r.json(); } catch { /* non-JSON */ }
  if (!r.ok) {
    let msg = body && body.detail;
    if (Array.isArray(msg)) msg = msg.map((d) => d.msg).join("; ");
    throw new Error(msg || `HTTP ${r.status}`);
  }
  return body;
}

function notice(text, kind = "") {
  $("notices").append(el("div", { class: `notice ${kind}` }, text));
}

/* ---------------------------------------------------------------- boot */

async function boot() {
  const [health, catalog, samples] = await Promise.all([
    api("/health/ready"), api("/v2t/v1/catalog"), api("/v2t/v1/samples").catch(() => []),
  ]);
  state.health = health;
  for (const f of catalog) state.catalog[f.name] = f;
  if (health.cloud) $("cloud-banner").hidden = false;
  if (health.cloud && !health.credentials) $("cred-banner").hidden = false;
  if (!health.asr) {
    $("rec").disabled = true; $("file").disabled = true;
    document.querySelector(".upload").hidden = true;
    $("rec-label").textContent = "Chưa bật nhận dạng giọng nói";
    $("rec-hint").textContent = "Dán văn bản hội thoại bên dưới để thử.";
    showTextPanel(true);
  }
  const sel = $("sample");
  const styleVi = { C1: "rõ ràng", C2: "lộn xộn" };
  for (const s of samples) sel.append(el("option", { value: s.id }, `${s.topic} (${styleVi[s.style] || s.style})`));
  sel.addEventListener("change", () => {
    const s = samples.find((x) => x.id === sel.value);
    if (s) $("text").value = s.text;
  });
}

function showTextPanel(open) {
  $("text-panel").hidden = !open;
  $("toggle-text").setAttribute("aria-expanded", String(open));
  $("toggle-text").textContent = open ? "Ẩn ô văn bản" : "Dán văn bản";
}

/* ---------------------------------------------------------------- timer */

function startTimer() { if (!state.startedAt) state.startedAt = Date.now(); }
function elapsed() { return state.startedAt ? (Date.now() - state.startedAt) / 1000 : 0; }
setInterval(() => {
  const s = elapsed();
  $("timer").textContent = fmt(s);
  $("timer").classList.toggle("over", s > BASELINE_S);
  if (state.recorder) $("rec-time").textContent = fmt((Date.now() - state.recStart) / 1000);
}, 500);

function newCase() {
  state.result = null; state.decisions.clear(); state.selected = null; state.exportRaw = null;
  state.startedAt = null; setAudio(null, null);
  $("text").value = ""; $("sample").value = ""; $("notices").replaceChildren(); $("fill-status").textContent = "";
  $("review-card").hidden = true; $("export-card").hidden = true; $("dock").hidden = true;
  $("timer").textContent = "00:00";
  if (state.health && state.health.asr) $("rec-label").textContent = "Bấm để ghi âm buổi khám";
  window.scrollTo({ top: 0 });
}

/* ---------------------------------------------------------------- audio: record / upload / replay */

function setAudio(blob, name) {
  if (state.audioUrl) URL.revokeObjectURL(state.audioUrl);
  state.audioBlob = blob; state.audioName = name;
  state.audioUrl = blob ? URL.createObjectURL(blob) : null;
  $("audio-box").hidden = !blob;
  const p = $("player");
  if (blob) p.src = state.audioUrl; else p.removeAttribute("src");
}

function pickMime() {
  const cands = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
  return cands.find((m) => window.MediaRecorder && MediaRecorder.isTypeSupported(m)) || "";
}

/* live voice level → CSS --level on the ring (reassures that the mic hears the conversation) */
function startMeter(stream) {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    ctx.createMediaStreamSource(stream).connect(analyser);
    const buf = new Uint8Array(analyser.fftSize);
    const wrap = $("rec-wrap");
    const tick = () => {
      analyser.getByteTimeDomainData(buf);
      let sum = 0;
      for (const v of buf) { const x = (v - 128) / 128; sum += x * x; }
      wrap.style.setProperty("--level", Math.min(1, Math.sqrt(sum / buf.length) * 5).toFixed(3));
      state.meter.raf = requestAnimationFrame(tick);
    };
    state.meter = { ctx, raf: 0 };
    tick();
  } catch { state.meter = null; }
}
function stopMeter() {
  if (!state.meter) return;
  cancelAnimationFrame(state.meter.raf);
  state.meter.ctx.close().catch(() => {});
  state.meter = null;
  $("rec-wrap").style.setProperty("--level", "0");
}

async function toggleRecord() {
  if (state.recorder) { state.recorder.stop(); return; }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true } });
  } catch (e) {
    notice(`Không mở được micro (${e.message}). Cho phép trình duyệt dùng micro rồi bấm ghi âm lại.`, "error");
    return;
  }
  const mime = pickMime();
  const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : {});
  state.recChunks = [];
  rec.ondataavailable = (ev) => { if (ev.data.size) state.recChunks.push(ev.data); };
  rec.onstop = () => {
    stopMeter();
    stream.getTracks().forEach((t) => t.stop());
    const type = rec.mimeType || mime || "audio/webm";
    const ext = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
    setAudio(new Blob(state.recChunks, { type }), `dictation.${ext}`);
    state.recorder = null;
    $("rec").classList.remove("on"); $("rec").setAttribute("aria-pressed", "false"); $("rec").setAttribute("aria-label", "Ghi âm");
    $("rec-label").textContent = "Đã ghi xong. Bấm Điền form, hoặc ghi lại";
    $("rec-time").hidden = true; $("rec-hint").hidden = false;
  };
  startTimer();
  rec.start(250);
  startMeter(stream);
  state.recorder = rec; state.recStart = Date.now();
  $("rec-time").textContent = "00:00"; $("rec-time").hidden = false; $("rec-hint").hidden = true;
  $("rec").classList.add("on"); $("rec").setAttribute("aria-pressed", "true"); $("rec").setAttribute("aria-label", "Dừng ghi âm");
  $("rec-label").textContent = "Đang ghi, bấm để dừng";
}

function playSegment(seg) {
  const p = $("player");
  if (!state.audioUrl || !seg || state.result.asr_model === "text-input") return;
  p.currentTime = Math.max(0, seg.start_s - 0.2);
  state.stopAt = seg.end_s + 0.2;
  p.play().catch(() => {});
}
$("player").addEventListener("timeupdate", () => {
  const p = $("player");
  if (state.stopAt !== null && p.currentTime >= state.stopAt) { p.pause(); state.stopAt = null; }
});

/* ---------------------------------------------------------------- fill */

async function fill() {
  const caseId = $("case-id").value.trim();
  const text = $("text").value.trim();
  $("notices").replaceChildren();
  if (!caseId) { notice("Nhập mã ca ở góc trên.", "error"); return; }
  if (state.recorder) { notice("Dừng ghi âm trước khi điền form.", "error"); return; }
  if (!state.audioBlob && !text) { notice("Ghi âm, tải file audio hoặc dán văn bản trước khi điền form.", "error"); return; }
  startTimer();
  const btn = $("fill");
  btn.disabled = true;
  $("fill-status").textContent = state.audioBlob ? "Đang nghe và điền form…" : "Đang điền form…";
  try {
    let result;
    if (state.audioBlob) {
      const fd = new FormData();
      fd.append("case_id", caseId);
      fd.append("audio", state.audioBlob, state.audioName || "dictation.webm");
      result = await api("/v2t/v1/dictations", { method: "POST", body: fd });
    } else {
      result = await api("/v2t/v1/dictations/text", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ case_id: caseId, text }),
      });
    }
    state.result = result; state.decisions.clear(); state.selected = null; state.exportRaw = null;
    $("fill-status").textContent = "";
    showGlobalWarnings(result);
    render();
    $("export-card").hidden = true;
    $("review-card").hidden = false;
    $("dock").hidden = false;
    $("review-card").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    $("fill-status").textContent = "";
    notice(e.message, "error");
  } finally {
    btn.disabled = false;
  }
}

function showGlobalWarnings(result) {
  // Only what the doctor must act on; validator drops are logged server-side, not shown.
  for (const code of ["LLM_UNAVAILABLE", "EMPTY_TRANSCRIPT"]) {
    const w = result.warnings.find((x) => x.code === code);
    if (w) notice(`${WARN[code]}${w.detail ? ` (${w.detail})` : ""}.`, "error");
  }
  if (!result.draft.fields.length) notice("Không điền được trường nào. Kiểm tra lại bản ghi hoặc văn bản.", "error");
}

/* ---------------------------------------------------------------- review rendering */

function fieldWarnings(name) {
  const shown = new Set(["LOW_ASR_CONFIDENCE", "MIXED_MENTIONS"]);
  return [...new Set(state.result.warnings.filter((w) => w.field === name && shown.has(w.code)).map((w) => WARN[w.code]))];
}

function statusOptions(kind) {
  return kind === "finding" ? ["positive", "negative", "not_assessed"] : ["present", "not_assessed"];
}

function render() {
  const r = state.result;
  const byGroup = {};
  r.draft.fields.forEach((f, i) => {
    const g = state.catalog[f.name].group;
    (byGroup[g] = byGroup[g] || []).push([f, i]);
  });
  const form = $("form");
  form.replaceChildren();
  for (const g of Object.keys(GROUPS)) {
    if (!byGroup[g]) continue;
    form.append(el("section", { class: "group" }, el("h3", {}, GROUPS[g]), byGroup[g].map(([f, i]) => fieldRow(f, i))));
  }
  renderTranscript();
  updateCount();
}

function fieldRow(f, i) {
  const spec = state.catalog[f.name];
  const d = state.decisions.get(i);
  const status = d && d.action === "edit" ? d.status : f.status;
  const value = d && d.action === "edit" ? d.value : f.value;
  const row = el("div", {
    class: `row ${d && !d.editing ? d.action : ""} ${state.selected === i ? "sel" : ""}`, tabindex: "0",
    onclick: (e) => { if (e.target.closest("button, input, select")) return; select(i); },
    onkeydown: (e) => { if (e.key === "Enter" && !e.target.closest("button, input, select")) select(i); },
  },
    el("div", { class: "label" }, spec.label_vi),
    el("div", { class: "val" },
      el("div", { class: "val-line" },
        status !== "present" ? el("span", { class: `status ${status}` }, STATUS[status] || status) : null,
        valueText(value) ? el("span", { class: "value" }, valueText(value)) : null,
        d && d.action === "edit" && !d.editing ? el("span", { class: "tag-edited" }, "đã sửa") : null,
        fieldWarnings(f.name).map((w) => el("span", { class: "flag" }, w))),
      state.selected === i ? el("p", { class: "quote" }, f.evidence.map((e) => e.quote).join(" … ")) : null),
    d && d.editing ? null : actions(i, d),
  );
  if (d && d.editing) row.append(editor(f, i, spec, status, value));
  return row;
}

function actions(i, d) {
  const act = (action) => (e) => {
    e.stopPropagation();
    const cur = state.decisions.get(i);
    if (cur && cur.action === action && action !== "edit") state.decisions.delete(i);
    else if (action === "edit") state.decisions.set(i, { ...(cur && cur.action === "edit" ? cur : seedEdit(i)), editing: true });
    else state.decisions.set(i, { action });
    render();
  };
  const btn = (action, label) => el("button", {
    type: "button", class: `icon-btn ${action} ${d && d.action === action ? "on" : ""}`, onclick: act(action),
    title: label, "aria-label": label, "aria-pressed": String(Boolean(d && d.action === action)),
  }, icon(action));
  return el("div", { class: "acts" }, btn("accept", "Đồng ý"), btn("edit", "Sửa"), btn("reject", "Bỏ"));
}

function seedEdit(i) {
  const f = state.result.draft.fields[i];
  return { action: "edit", status: f.status, value: f.value };
}

function editor(f, i, spec, status, value) {
  const sel = el("select", { "aria-label": "Trạng thái" },
    statusOptions(spec.kind).map((s) => el("option", { value: s, selected: s === status }, STATUS[s])));
  const inp = el("input", { value: valueText(value), placeholder: spec.kind === "number" ? `${spec.min_value}–${spec.max_value}` : "Giá trị",
    inputmode: spec.kind === "number" ? "decimal" : null, "aria-label": "Giá trị" });
  const err = el("span", { class: "err", role: "alert" });
  const sync = () => { inp.disabled = sel.value === "not_assessed" || sel.value === "negative"; };
  sel.addEventListener("change", sync); sync();
  const save = (e) => {
    e.stopPropagation();
    let v = inp.disabled ? null : inp.value.trim() || null;
    if (sel.value === "present" && v === null) { err.textContent = "Nhập giá trị."; return; }
    if (spec.kind === "number" && v !== null) {
      const n = Number(v.replace(",", "."));
      if (!Number.isFinite(n) || (spec.min_value !== null && n < spec.min_value) || (spec.max_value !== null && n > spec.max_value)) {
        err.textContent = `Nhập số từ ${spec.min_value} đến ${spec.max_value}.`; return;
      }
      v = n;
    }
    state.decisions.set(i, { action: "edit", status: sel.value, value: v });
    render();
  };
  const cancel = (e) => {
    e.stopPropagation();
    const cur = state.decisions.get(i);
    if (cur && cur.editing && cur.status === f.status && cur.value === f.value) state.decisions.delete(i);
    else if (cur) state.decisions.set(i, { ...cur, editing: false });
    render();
  };
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") save(e); if (e.key === "Escape") cancel(e); });
  queueMicrotask(() => (inp.disabled ? sel : inp).focus());
  return el("div", { class: "editor" }, sel, inp,
    el("button", { type: "button", class: "btn-primary", onclick: save }, "Lưu"),
    el("button", { type: "button", class: "btn-quiet", onclick: cancel }, "Hủy"), err);
}

function renderTranscript() {
  const r = state.result;
  const hasAudio = Boolean(state.audioUrl) && r.asr_model !== "text-input";
  const low = new Set(r.warnings.filter((w) => w.code === "LOW_ASR_CONFIDENCE").map((w) => w.segment_id));
  const sel = state.selected !== null ? r.draft.fields[state.selected] : null;
  const quotesBySeg = {};
  if (sel) for (const e of sel.evidence) (quotesBySeg[e.segment_id] = quotesBySeg[e.segment_id] || []).push(e.quote);
  $("transcript").replaceChildren(...r.transcript.segments.map((s) => el("li", {
    class: `${quotesBySeg[s.segment_id] ? "sel" : ""} ${hasAudio ? "" : "no-time"}`,
    onclick: () => playSegment(s), title: s.raw_text ? `Nguyên văn: ${s.raw_text}` : null,
  },
    hasAudio ? el("span", { class: "t" }, fmt(s.start_s)) : null,
    el("span", {}, highlight(s.text, quotesBySeg[s.segment_id] || []),
      low.has(s.segment_id) ? el("span", { class: "flag low" }, "Nghe lại") : null))));
  const marked = $("transcript").querySelector("li.sel");
  if (marked) marked.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function highlight(text, quotes) {
  const frag = document.createDocumentFragment();
  const lower = text.toLocaleLowerCase("vi");
  let spans = [];
  for (const q of quotes) {
    const k = lower.indexOf(q.toLocaleLowerCase("vi"));
    if (k >= 0) spans.push([k, k + q.length]);
  }
  spans = spans.sort((a, b) => a[0] - b[0]);
  let cur = 0;
  for (const [a, b] of spans) {
    if (a < cur) continue;
    frag.append(text.slice(cur, a), el("mark", {}, text.slice(a, b)));
    cur = b;
  }
  frag.append(text.slice(cur));
  return frag;
}

function select(i) {
  state.selected = state.selected === i ? null : i;
  render();
  if (state.selected !== null) {
    const f = state.result.draft.fields[i];
    const seg = state.result.transcript.segments.find((s) => s.segment_id === f.evidence[0]?.segment_id);
    playSegment(seg);
  }
}

function updateCount() {
  const total = state.result.draft.fields.length;
  const done = [...state.decisions.values()].filter((d) => !d.editing).length;
  $("review-count").textContent = `Đã duyệt ${done}/${total} trường`;
  $("progress-bar").style.width = total ? `${(100 * done) / total}%` : "0";
}

/* ---------------------------------------------------------------- export */

async function exportJson() {
  const r = state.result;
  if (!r) return;
  const editing = [...state.decisions.values()].some((d) => d.editing);
  if (editing) { $("export-status").textContent = "Lưu hoặc hủy trường đang sửa trước khi xuất."; return; }
  const verifiedBy = $("verified-by").value.trim();
  if (!verifiedBy) { $("export-status").textContent = "Nhập tên bác sĩ duyệt ở góc trên."; return; }
  const decisions = [...state.decisions.entries()].map(([index, d]) =>
    d.action === "edit" ? { index, action: "edit", status: d.status, value: d.value } : { index, action: d.action });
  const btn = $("export");
  btn.disabled = true;
  try {
    const secs = elapsed();
    const out = await api("/v2t/v1/exports", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ draft: r.draft, review: { verified_by: verifiedBy, decisions }, elapsed_s: secs }),
    });
    state.exportRaw = out.aitc_raw;
    const s = out.stats;
    const faster = secs < BASELINE_S;
    const tally = (n, label, cls = "") => el("li", { class: cls }, el("b", {}, String(n)), el("span", {}, label));
    $("export-summary").replaceChildren(
      el("div", { class: "export-head" },
        el("h2", {}, "Đã xuất bản nháp cho AITC"),
        el("span", { class: "export-time" }, "Thời gian ca ", el("b", { class: faster ? "good" : "bad" }, fmt(secs)),
          `, ${faster ? "nhanh hơn" : "chậm hơn"} EForm ${fmt(Math.abs(BASELINE_S - secs))}`)),
      el("ul", { class: "tally" },
        tally(s.accepted, "đồng ý"), tally(s.edited, "đã sửa"), tally(s.rejected, "bỏ"),
        tally(s.undecided, "chưa duyệt, gửi ở trạng thái chưa xác nhận", s.undecided ? "undecided" : "")));
    $("export-json").textContent = JSON.stringify(out.aitc_raw, null, 2);
    $("export-status").textContent = "";
    $("export-card").hidden = false;
    $("export-card").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    $("export-status").textContent = e.message;
  } finally {
    btn.disabled = false;
  }
}

function download() {
  if (!state.exportRaw) return;
  const blob = new Blob([JSON.stringify(state.exportRaw, null, 2)], { type: "application/json" });
  const a = el("a", { href: URL.createObjectURL(blob), download: `${state.exportRaw.case_id}.aitc.json` });
  document.body.append(a); a.click(); a.remove();
}

/* ---------------------------------------------------------------- wiring */

$("rec").addEventListener("click", toggleRecord);
$("file").addEventListener("change", (e) => {
  const f = e.target.files[0];
  if (f) {
    setAudio(f, f.name); startTimer();
    $("rec-label").textContent = `Đã chọn ${f.name}. Bấm Điền form`;
  }
  e.target.value = "";
});
$("clear-audio").addEventListener("click", () => {
  setAudio(null, null);
  if (state.health && state.health.asr) $("rec-label").textContent = "Bấm để ghi âm buổi khám";
});
$("toggle-text").addEventListener("click", () => showTextPanel($("text-panel").hidden));
$("fill").addEventListener("click", fill);
$("export").addEventListener("click", exportJson);
$("download").addEventListener("click", download);
$("copy").addEventListener("click", () => {
  navigator.clipboard?.writeText($("export-json").textContent).then(() => { $("copy").textContent = "Đã sao chép"; });
});
$("new-case").addEventListener("click", newCase);
boot().catch((e) => notice(`Không tải được cấu hình: ${e.message}`, "error"));
