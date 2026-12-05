"use strict";
/* KreyòlDub front-end: plain JS, no build step. All AI work happens on the server. */

const $ = (sel) => document.querySelector(sel);
const S = { status: null, job: null, voices: [], voiceProvider: null, dirty: false, poll: null, lastSegSig: "" };
const LS_JOB = "kreyoldub.job";

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "value") el.value = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false)
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  return el;
}

async function api(path, opts = {}) {
  const o = { headers: {}, ...opts };
  if (o.json !== undefined) { o.body = JSON.stringify(o.json); o.headers["Content-Type"] = "application/json"; delete o.json; }
  const r = await fetch(path, o);
  let body = null;
  try { body = await r.json(); } catch (_) { /* non-JSON */ }
  if (r.status === 401 && S.status && S.status.auth_enabled) { location.href = "/login"; throw new Error("Please sign in."); }
  if (!r.ok) {
    const e = new Error((body && body.error) || `Request failed (${r.status})`);
    e.notConfigured = !!(body && body.not_configured); e.status = r.status; throw e;
  }
  return body;
}

const fmtT = (t) => { t = Math.max(0, +t || 0); const m = Math.floor(t / 60); return `${m}:${(t - m * 60).toFixed(1).padStart(4, "0")}`; };
const fmtMB = (b) => `${(b / 1048576).toFixed(1)} MB`;
function msg(el, text, bad = false) { el.textContent = text || ""; el.style.color = bad ? "#ff9aa7" : ""; }

/* Rough Kreyòl syllable count: vowel groups (an/en/on/ou/oi... count once). */
function syllables(text) {
  const m = (text || "").toLowerCase().match(/[aeiouyàèòéê]+/g);
  return m ? m.length : 0;
}
const SPS = 5.5;

/* ---------------- status / providers ---------------- */
async function loadStatus() {
  S.status = await api("/api/status");
  const f = S.status.features;
  const names = { transcription: "Transcription", translation: "Translation", tts: "Kreyòl voice",
    voice_cloning: "Voice cloning", lipsync: "Lip sync", separation: "Background keep", render: "MP4 render" };
  const box = $("#providers"); box.replaceChildren();
  for (const [k, label] of Object.entries(names)) {
    const on = f[k] && f[k].configured;
    box.append(h("span", { class: `prov ${on ? "on" : "off"}`, title: on ? `${label}: ready` : `${label}: not configured — needs ${f[k].needs}` }, label));
  }
  if (S.status.auth_enabled) $("#logout").classList.remove("hidden");
  const missing = Object.entries(names).filter(([k]) => !f[k].configured).map(([k, l]) => `${l} (${f[k].needs})`);
  const banner = $("#banner");
  if (!S.status.ffmpeg) { banner.textContent = "FFmpeg is not installed on the server — video processing cannot run."; banner.classList.remove("hidden"); }
  else if (missing.length) {
    banner.replaceChildren(h("strong", {}, "Not configured: "), missing.join(" · "),
      ". These steps will be clearly marked and skipped — no fake results are produced.");
    banner.classList.remove("hidden");
  }
  // stepper skeleton
  const st = $("#stepper"); st.replaceChildren();
  for (const s of S.status.stages) st.append(h("li", { id: `st-${s.key}`, class: "pending" },
    h("div", { class: "t" }, h("span", { class: "dot" }), `${s.step}. ${s.label}`), h("div", { class: "m" }, ""), h("div", { class: "pbar hidden" }, h("div"))));
  // voice providers
  const sel = $("#tts-provider"); sel.replaceChildren();
  const provs = f.tts.providers;
  if (!provs.length) sel.append(h("option", { value: "" }, "Not configured"));
  for (const p of provs) sel.append(h("option", { value: p }, p === "elevenlabs" ? `ElevenLabs (${f.tts.elevenlabs_model}) — recommended` : `OpenAI (${f.tts.openai_model}) — accent not validated`));
  if (f.tts.default) sel.value = f.tts.default;
  // lip sync
  const lm = $("#ls-model"); lm.replaceChildren();
  for (const m of S.status.lipsync_options.models) lm.append(h("option", { value: m }, m));
  lm.value = f.lipsync.model;
  $("#ls-enabled").checked = f.lipsync.configured;
  $("#ls-note").textContent = f.lipsync.configured ? "" : "Lip sync is not configured on the server (SYNC_API_KEY). The dub will still render, clearly marked as not lip-synced.";
  $("#ls-note").classList.toggle("bad", !f.lipsync.configured);
  $("#clone-box").classList.toggle("hidden", !f.voice_cloning.configured);
  $("#library-box").classList.toggle("hidden", !f.voice_cloning.configured);
}

/* ---------------- jobs list ---------------- */
async function loadJobs() {
  const { jobs } = await api("/api/jobs");
  const ul = $("#job-list"); ul.replaceChildren();
  if (!jobs.length) ul.append(h("li", {}, h("span", { class: "muted" }, "No projects yet.")));
  for (const j of jobs) {
    ul.append(h("li", { class: S.job && S.job.id === j.id ? "active" : "" },
      h("div", {}, h("div", {}, j.filename), h("div", { class: "meta" },
        `${new Date(j.created * 1000).toLocaleString()} · ${(j.info && j.info.duration || 0).toFixed(0)} s · ${j.status}`)),
      h("button", { class: "btn ghost small", type: "button", onclick: () => openJob(j.id) }, "Open")));
  }
}

async function openJob(id) {
  try {
    S.job = null; S.dirty = false; S.lastSegSig = "";
    const job = await api(`/api/jobs/${id}`);
    localStorage.setItem(LS_JOB, id);
    applyJob(job, true);
    loadJobs();
  } catch (e) { localStorage.removeItem(LS_JOB); }
}

/* ---------------- upload ---------------- */
function setupUpload() {
  const dz = $("#dropzone"), input = $("#file-input");
  input.addEventListener("change", () => input.files[0] && upload(input.files[0]));
  ["dragenter", "dragover"].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.remove("drag"); }));
  dz.addEventListener("drop", (e) => e.dataTransfer.files[0] && upload(e.dataTransfer.files[0]));
}

function upload(file) {
  const m = $("#upload-msg");
  const ext = (file.name.split(".").pop() || "").toLowerCase();
  if (!["mp4", "mov"].includes(ext)) return msg(m, "Please choose an MP4 or MOV video.", true);
  const lim = S.status.limits.max_upload_mb;
  if (file.size > lim * 1048576) return msg(m, `This file is ${fmtMB(file.size)}; the limit is ${lim} MB.`, true);
  const bar = $("#upload-progress"), fill = bar.firstElementChild;
  bar.classList.remove("hidden"); fill.style.width = "0%";
  msg(m, `Uploading ${file.name} (${fmtMB(file.size)})…`);
  const fd = new FormData(); fd.append("file", file);
  const xhr = new XMLHttpRequest();
  xhr.open("POST", "/api/jobs");
  xhr.upload.onprogress = (e) => { if (e.lengthComputable) fill.style.width = `${(e.loaded / e.total) * 100}%`; };
  xhr.onload = async () => {
    let body = {}; try { body = JSON.parse(xhr.responseText); } catch (_) { }
    if (xhr.status === 401) { location.href = "/login"; return; }
    if (xhr.status >= 400) { bar.classList.add("hidden"); return msg(m, body.error || `Upload failed (${xhr.status}).`, true); }
    fill.style.width = "100%";
    msg(m, "Uploaded. Analysing…");
    S.dirty = false; S.lastSegSig = "";
    localStorage.setItem(LS_JOB, body.id);
    applyJob(body, true);
    try { applyJob(await api(`/api/jobs/${body.id}/analyze`, { method: "POST", json: { context: $("#context").value } })); }
    catch (e) { msg(m, e.message, true); }
    setTimeout(() => bar.classList.add("hidden"), 800);
    loadJobs();
  };
  xhr.onerror = () => { bar.classList.add("hidden"); msg(m, "Network error during upload.", true); };
  xhr.send(fd);
}

/* ---------------- job rendering ---------------- */
function applyJob(job, fresh = false) {
  const prev = S.job;
  S.job = job;
  const busy = job.status === "analyzing" || job.status === "rendering";
  // status pill
  const pill = $("#job-status");
  const labels = { uploaded: "Uploaded", analyzing: "Analysing…", review: "Ready for review", rendering: "Rendering…", done: "Done", error: "Failed" };
  pill.textContent = labels[job.status] || job.status;
  pill.className = `pill ${busy ? "busy" : job.status === "done" ? "done" : job.status === "error" ? "err" : ""}`;
  // stepper
  for (const [k, st] of Object.entries(job.stages)) {
    const li = $(`#st-${k}`); if (!li) continue;
    li.className = st.status;
    li.querySelector(".m").textContent = st.message || ({ pending: "", waiting: "Waiting for you" }[st.status] ?? st.status.replace("_", " "));
    const pb = li.querySelector(".pbar");
    if (st.status === "running" && typeof st.progress === "number") { pb.classList.remove("hidden"); pb.firstElementChild.style.width = `${st.progress * 100}%`; }
    else pb.classList.add("hidden");
  }
  const err = $("#job-error");
  if (job.error) { err.textContent = job.error; err.classList.remove("hidden"); } else err.classList.add("hidden");
  // original preview
  const ov = $("#original-video");
  if (fresh || !prev || prev.id !== job.id) {
    ov.src = `/api/jobs/${job.id}/files/preview.mp4`;
    $("#original-empty").classList.add("hidden");
    const i = job.info;
    $("#original-info").textContent = `${job.filename} · ${i.width}×${i.height} · ${i.duration.toFixed(1)} s · ${i.video_codec}${i.fps ? ` · ${i.fps} fps` : ""}`;
    if (job.settings && job.settings.context) $("#context").value = job.settings.context;
    applySettings(job.settings);
  }
  // language
  const lang = job.language;
  $("#lang-name").textContent = lang ? lang.name : busy ? "Detecting…" : "—";
  const lm = [];
  if (lang && lang.confidence) lm.push(`confidence ${(lang.confidence * 100).toFixed(0)}%`);
  if (job.transcription) lm.push(`transcribed by ${job.transcription.provider} ${job.transcription.model}`);
  if (job.translation) lm.push(`translated by ${job.translation.model}`);
  if (job.separation) lm.push(job.separation.ok ? "background separated" : "no separation");
  $("#lang-meta").textContent = lm.join(" · ");
  // editor (don't clobber unsaved edits)
  const sig = JSON.stringify(job.segments.map((s) => [s.id, s.kreyol, s.text, s.start, s.end, s.speaker, s.emotion, s.fit && s.fit.status]));
  if (!S.dirty && sig !== S.lastSegSig) { renderEditor(job); S.lastSegSig = sig; }
  setEditable(!busy);
  renderSpeakers(false);
  renderFinal(job);
  $("#delete-job").disabled = busy;
  $("#render").disabled = busy || !job.segments.length;
  // polling
  clearTimeout(S.poll);
  if (busy) S.poll = setTimeout(async () => {
    try { applyJob(await api(`/api/jobs/${job.id}`)); } catch (e) { S.poll = setTimeout(() => applyJob(S.job), 3000); }
  }, 1500);
  else if (prev && (prev.status === "analyzing" || prev.status === "rendering")) loadJobs();
  if (!busy && /Analysing/.test($("#upload-msg").textContent)) msg($("#upload-msg"), job.status === "error" ? "Analysis failed — see the error above." : "Analysis finished.");
}

function setEditable(on) {
  for (const el of document.querySelectorAll("#editor textarea, #editor input, #editor select, #add-line, #save-lines, #retranslate, #reanalyze"))
    el.disabled = !on;
}

function applySettings(rs) {
  if (!rs) return;
  if (rs.tts_provider && [...$("#tts-provider").options].some((o) => o.value === rs.tts_provider)) $("#tts-provider").value = rs.tts_provider;
  $("#style").value = rs.style || "natural";
  $("#max-speed").value = rs.max_speedup || 1.3;
  $("#bg-gain").value = rs.background_gain ?? 1;
  $("#duck").value = rs.duck_db || 0;
  if (rs.lipsync) {
    $("#ls-enabled").checked = rs.lipsync.enabled && S.status.features.lipsync.configured;
    if (rs.lipsync.model) $("#ls-model").value = rs.lipsync.model;
    $("#ls-mode").value = rs.lipsync.sync_mode || "cut_off";
  }
  sliderLabels();
}

function sliderLabels() {
  $("#speed-val").textContent = `${(+$("#max-speed").value).toFixed(2)}×`;
  $("#bg-val").textContent = `${Math.round(+$("#bg-gain").value * 100)}%`;
  $("#duck-val").textContent = `${$("#duck").value} dB`;
}

/* ---------------- editor ---------------- */
function speakerKeys() {
  const keys = new Set(Object.keys((S.job && S.job.speakers) || {}));
  for (const row of document.querySelectorAll(".seg")) keys.add(row.querySelector(".spk").value);
  if (!keys.size) keys.add("A");
  return [...keys].sort();
}

function renderEditor(job) {
  const box = $("#editor"); box.replaceChildren();
  if (!job.segments.length) {
    box.append(h("div", { class: "empty" }, job.status === "analyzing" ? "Transcribing…" :
      job.status === "uploaded" ? "Analysis has not run yet." : "No dialogue lines. Use “+ Add line” to type them manually."));
    return;
  }
  for (const s of job.segments) box.append(segRow(s, job));
}

function segRow(s, job) {
  const spkSel = h("select", { class: "spk", "aria-label": "Speaker", onchange: markDirty });
  const keys = new Set([...Object.keys(job.speakers || {}), s.speaker]);
  for (const k of [...keys].sort()) spkSel.append(h("option", { value: k }, (job.speakers[k] && job.speakers[k].label) || `Speaker ${k}`));
  spkSel.append(h("option", { value: "__new" }, "+ New speaker"));
  spkSel.value = s.speaker;
  spkSel.addEventListener("change", () => {
    if (spkSel.value !== "__new") return renderSpeakers();
    const used = speakerKeys().filter((k) => k !== "__new");
    let n = 0; let key; do { key = String.fromCharCode(65 + n++); } while (used.includes(key) && n < 26);
    S.job.speakers[key] = { voice: "", label: `Speaker ${key}` };
    for (const sel of document.querySelectorAll(".spk")) if (![...sel.options].some((o) => o.value === key))
      sel.insertBefore(h("option", { value: key }, `Speaker ${key}`), sel.lastElementChild);
    spkSel.value = key; renderSpeakers();
  });
  const emo = h("select", { class: "emo", "aria-label": "Emotion", onchange: markDirty });
  for (const e of S.status.emotions) emo.append(h("option", { value: e }, e[0].toUpperCase() + e.slice(1)));
  emo.value = s.emotion || "neutral";
  const start = h("input", { class: "start", type: "number", step: "0.1", min: "0", value: s.start, "aria-label": "Start (s)", oninput: markDirty });
  const end = h("input", { class: "end", type: "number", step: "0.1", min: "0", value: s.end, "aria-label": "End (s)", oninput: markDirty });
  const orig = h("textarea", { class: "orig", rows: 3, "aria-label": "Original text", oninput: markDirty }); orig.value = s.text;
  const kre = h("textarea", { class: "kreyol", rows: 3, lang: "ht", spellcheck: "false", "aria-label": "Haitian Creole text", placeholder: "Ekri liy kreyòl la isit…" }); kre.value = s.kreyol;
  const budget = h("span", { class: "budget" });
  const upd = () => {
    const secs = Math.max(0.2, (+end.value || 0) - (+start.value || 0));
    const max = Math.max(2, Math.round(secs * SPS)), n = syllables(kre.value);
    budget.textContent = `~${n}/${max} syllables`;
    budget.className = `budget ${n <= max ? "ok" : n <= max * S_MAXSPEED() ? "warn" : "bad"}`;
    budget.title = n <= max ? "Fits naturally" : n <= max * S_MAXSPEED() ? "Will be slightly sped up" : "Probably too long — shorten it for good lip sync";
  };
  kre.addEventListener("input", () => { markDirty(); upd(); });
  start.addEventListener("input", upd); end.addEventListener("input", upd);
  upd();
  const audio = h("audio", { controls: true, class: "hidden", preload: "none" });
  const play = h("button", { class: "btn small", type: "button", title: "Hear this line in Kreyòl" }, "▶ Hear");
  play.addEventListener("click", () => previewLine(row, play, audio));
  const del = h("button", { class: "btn ghost small icon", type: "button", title: "Delete line", "aria-label": "Delete line",
    onclick: () => { row.remove(); markDirty(); } }, "✕");
  let fit = null;
  if (s.fit) {
    const lbl = { ok: "Fits naturally", sped_up: `Sped up ${s.fit.speed}×`, too_long: `Too long by ${s.fit.overflow}s — shorten` }[s.fit.status];
    fit = h("div", { class: `fit ${s.fit.status}` }, `Last render: ${lbl} (voice ${s.fit.clip_seconds}s / slot ${s.fit.room}s)`);
  }
  const row = h("div", { class: `seg ${s.fit ? s.fit.status : ""}`, "data-id": s.id },
    h("div", { class: "times" },
      h("button", { class: "jump", type: "button", title: "Play from here", onclick: () => { const v = $("#original-video"); v.currentTime = +start.value || 0; v.play(); } }, `#${s.id} ▸ ${fmtT(s.start)}`),
      start, end),
    h("div", {}, h("div", { class: "lab" }, h("span", {}, `Original${S.job.language ? ` (${S.job.language.name})` : ""}`)), orig),
    h("div", { class: "kre" }, h("div", { class: "lab" }, h("span", {}, "Kreyòl Ayisyen"), budget), kre, audio, fit),
    h("div", { class: "side" }, h("label", { class: "small muted" }, "Speaker"), spkSel, h("label", { class: "small muted" }, "Emotion"), emo,
      h("div", { class: "btns" }, play, del)));
  return row;
}
const S_MAXSPEED = () => +$("#max-speed").value || 1.3;

function markDirty() { S.dirty = true; msg($("#editor-msg"), "Unsaved edits."); }

function collectSegments() {
  return [...document.querySelectorAll(".seg")].map((row) => ({
    id: +row.dataset.id || 0, start: +row.querySelector(".start").value, end: +row.querySelector(".end").value,
    speaker: row.querySelector(".spk").value, emotion: row.querySelector(".emo").value,
    text: row.querySelector(".orig").value, kreyol: row.querySelector(".kreyol").value,
  }));
}

function collectSpeakers() {
  const out = {};
  for (const el of document.querySelectorAll(".speaker")) {
    out[el.dataset.key] = { label: el.querySelector(".slabel").value, voice: el.querySelector(".svoice").value };
  }
  return out;
}

async function saveEdits(quiet = false) {
  if (!S.job) return;
  const m = $("#editor-msg");
  try {
    const job = await api(`/api/jobs/${S.job.id}/segments`, { method: "PUT", json: { segments: collectSegments(), speakers: collectSpeakers() } });
    S.dirty = false; S.lastSegSig = ""; applyJob(job);
    if (!quiet) msg(m, "Saved.");
    return true;
  } catch (e) { msg(m, e.message, true); return false; }
}

function addLine() {
  if (!S.job) return;
  const segs = collectSegments();
  const last = segs[segs.length - 1];
  const start = last ? Math.min(last.end + 0.2, S.job.info.duration - 0.5) : 0;
  const id = Math.max(0, ...segs.map((s) => s.id)) + 1;
  const s = { id, start: +start.toFixed(2), end: +Math.min(start + 3, S.job.info.duration).toFixed(2), speaker: last ? last.speaker : "A", text: "", kreyol: "", emotion: "neutral" };
  if (!S.job.speakers[s.speaker]) S.job.speakers[s.speaker] = { voice: "", label: `Speaker ${s.speaker}` };
  const box = $("#editor"); const empty = box.querySelector(".empty"); if (empty) empty.remove();
  box.append(segRow(s, S.job)); markDirty(); renderSpeakers();
}

async function retranslate() {
  if (!S.job) return;
  if (S.dirty && !(await saveEdits(true))) return;
  if (!confirm("Replace every Kreyòl line with a fresh machine translation of the original text?")) return;
  try { applyJob(await api(`/api/jobs/${S.job.id}/translate`, { method: "POST", json: { context: $("#context").value } })); }
  catch (e) { msg($("#editor-msg"), e.message, true); }
}

async function previewLine(row, btn, audio) {
  const key = row.querySelector(".spk").value;
  const voiceSel = document.querySelector(`.speaker[data-key="${CSS.escape(key)}"] .svoice`);
  const voice = voiceSel ? voiceSel.value : "";
  const m = $("#editor-msg");
  if (!voice) return msg(m, "Choose a voice for this speaker in “Voice selection” first.", true);
  btn.disabled = true; btn.textContent = "…";
  try {
    const r = await api(`/api/jobs/${S.job.id}/preview-line`, { method: "POST", json: {
      segment_id: +row.dataset.id, text: row.querySelector(".kreyol").value, voice, provider: $("#tts-provider").value,
      emotion: row.querySelector(".emo").value, style: $("#style").value } });
    audio.src = r.url; audio.classList.remove("hidden"); audio.play().catch(() => { });
    const secs = (+row.querySelector(".end").value) - (+row.querySelector(".start").value);
    msg(m, `Line #${row.dataset.id}: voice ${r.duration}s for a ${secs.toFixed(1)}s slot.`);
  } catch (e) { msg(m, e.message, true); }
  finally { btn.disabled = false; btn.textContent = "▶ Hear"; }
}

/* ---------------- voices ---------------- */
async function loadVoices() {
  const p = $("#tts-provider").value;
  const note = $("#voice-note");
  if (!p) {
    S.voices = []; note.classList.add("bad");
    note.textContent = "Voice generation is not configured. Add ELEVENLABS_API_KEY (recommended for authentic Haitian voices) or OPENAI_API_KEY on the server.";
    return renderSpeakers();
  }
  note.classList.remove("bad");
  note.textContent = p === "elevenlabs"
    ? "For an authentic Haitian sound, use a voice recorded from a native Haitian speaker: pick one marked 🇭🇹, add one from the Voice Library, or create one from a consenting speaker's sample below."
    : "OpenAI voices are prompted to speak with a Haitian accent, but they are not native Haitian voices — listen carefully before using them.";
  try {
    const r = await api(`/api/voices?provider=${encodeURIComponent(p)}`);
    S.voices = r.voices; S.voiceProvider = p;
  } catch (e) { S.voices = []; note.classList.add("bad"); note.textContent = e.message; }
  renderSpeakers();
}

function renderSpeakers(force = true) {
  const box = $("#speakers");
  if (!S.job) { box.replaceChildren(h("div", { class: "muted small" }, "Speakers appear after the video is analysed.")); return; }
  const sigNow = JSON.stringify([S.job.id, speakerKeys(), S.voices.map((v) => v.id), S.job.speakers]);
  if (!force && sigNow === S.spkSig) return;
  S.spkSig = sigNow;
  const saved = S.job.speakers || {};
  const current = {};
  for (const el of document.querySelectorAll(".speaker")) current[el.dataset.key] = { label: el.querySelector(".slabel")?.value, voice: el.querySelector(".svoice")?.value };
  const keys = speakerKeys().filter((k) => k !== "__new");
  box.replaceChildren();
  for (const k of keys) {
    const cur = current[k] || saved[k] || { label: `Speaker ${k}`, voice: "" };
    const sel = h("select", { class: "svoice", "aria-label": `Voice for ${cur.label}`, onchange: () => { markDirty(); showVoicePreview(); } });
    sel.append(h("option", { value: "" }, S.voices.length ? "— choose a voice —" : "No voices available"));
    for (const v of S.voices) {
      const tags = [v.labels && v.labels.gender, v.labels && v.labels.accent, v.category].filter(Boolean).join(", ");
      sel.append(h("option", { value: v.id }, `${v.haitian ? "🇭🇹 " : ""}${v.name}${tags ? ` (${tags})` : ""}`));
    }
    if (cur.voice) sel.value = cur.voice;
    if (cur.voice && sel.value !== cur.voice) sel.append(h("option", { value: cur.voice, selected: true }, `Saved voice ${cur.voice.slice(0, 8)}…`));
    const prevAudio = h("audio", { controls: true, preload: "none", class: "hidden" });
    const showVoicePreview = () => {
      const v = S.voices.find((x) => x.id === sel.value);
      if (v && v.preview_url) { prevAudio.src = v.preview_url; prevAudio.classList.remove("hidden"); } else prevAudio.classList.add("hidden");
      delBtn.classList.toggle("hidden", !(v && v.category === "cloned"));
    };
    const delBtn = h("button", { class: "btn danger small hidden", type: "button", title: "Delete this cloned voice from ElevenLabs",
      onclick: async () => {
        if (!confirm("Delete this cloned voice from your ElevenLabs account? This cannot be undone.")) return;
        try { await api(`/api/voices/${encodeURIComponent(sel.value)}`, { method: "DELETE" }); await loadVoices(); }
        catch (e) { alert(e.message); }
      } }, "Delete voice");
    box.append(h("div", { class: "speaker", "data-key": k },
      h("label", { class: "field" }, h("span", {}, `Speaker ${k} name`), h("input", { class: "slabel", value: cur.label, maxlength: 60, oninput: markDirty })),
      h("label", { class: "field" }, h("span", {}, "Haitian Creole voice"), sel),
      delBtn, prevAudio));
    showVoicePreview();
  }
}

async function searchLibrary() {
  const ul = $("#lib-results"); ul.replaceChildren(h("li", {}, "Searching…"));
  try {
    const r = await api(`/api/voices/library?q=${encodeURIComponent($("#lib-q").value)}&gender=${$("#lib-gender").value}`);
    ul.replaceChildren();
    if (!r.voices.length) ul.append(h("li", {}, "No voices found. Try “haitian”, “kreyol” or “creole”."));
    for (const v of r.voices) {
      const add = h("button", { class: "btn small", type: "button" }, "Add");
      add.addEventListener("click", async () => {
        add.disabled = true;
        try { await api("/api/voices/library/add", { method: "POST", json: { owner_id: v.owner_id, voice_id: v.id, name: v.name } });
          add.textContent = "Added ✓"; await loadVoices(); } catch (e) { add.disabled = false; alert(e.message); }
      });
      ul.append(h("li", {}, h("div", {}, h("strong", {}, v.name), h("div", { class: "muted" },
        [v.gender, v.accent, v.language].filter(Boolean).join(" · ")), h("div", { class: "muted" }, v.description)),
        v.preview_url ? h("audio", { controls: true, preload: "none", src: v.preview_url }) : null, add));
    }
  } catch (e) { ul.replaceChildren(h("li", {}, e.message)); }
}

async function cloneVoice(ev) {
  ev.preventDefault();
  const form = ev.target, m = $("#clone-msg");
  const fd = new FormData(form);
  if (fd.get("consent") !== "yes") return msg(m, "You must confirm the speaker's consent.", true);
  msg(m, "Creating voice…");
  const btn = form.querySelector("button"); btn.disabled = true;
  try {
    const r = await api("/api/voices/clone", { method: "POST", body: fd });
    msg(m, r.requires_verification ? "Voice created, but ElevenLabs requires verification before use." : "Voice created ✓ — it is now in the voice list.");
    form.reset(); await loadVoices();
  } catch (e) { msg(m, e.message, true); } finally { btn.disabled = false; }
}

/* ---------------- render / final ---------------- */
function renderSettings() {
  return { tts_provider: $("#tts-provider").value, style: $("#style").value, max_speedup: +$("#max-speed").value,
    background_gain: +$("#bg-gain").value, duck_db: +$("#duck").value, context: $("#context").value,
    lipsync: { enabled: $("#ls-enabled").checked, model: $("#ls-model").value, sync_mode: $("#ls-mode").value } };
}

async function startRender() {
  if (!S.job) return;
  const m = $("#render-msg");
  if (!(await saveEdits(true))) return msg(m, $("#editor-msg").textContent, true);
  msg(m, "");
  try { applyJob(await api(`/api/jobs/${S.job.id}/render`, { method: "POST", json: renderSettings() })); msg(m, "Rendering… you can follow every stage above."); $("#progress-card").scrollIntoView({ behavior: "smooth" }); }
  catch (e) { msg(m, e.message, true); }
}

function renderFinal(job) {
  const fv = $("#final-video"), dl = $("#download"), info = $("#final-info"), warn = $("#final-warnings");
  warn.replaceChildren(...(job.warnings || []).map((w) => h("div", { class: "warn-box" }, w)));
  const done = job.status === "done" && job.outputs && job.outputs.final;
  if (!done) {
    if (fv.getAttribute("src")) { fv.removeAttribute("src"); fv.load(); }
    $("#final-empty").classList.remove("hidden");
    dl.classList.add("disabled"); dl.setAttribute("aria-disabled", "true"); dl.href = "#";
    info.replaceChildren();
    return;
  }
  const o = job.outputs;
  const src = `/api/jobs/${job.id}/files/final.mp4?v=${Math.round(o.rendered)}`;
  if (fv.getAttribute("src") !== src) fv.src = src;
  $("#final-empty").classList.add("hidden");
  dl.href = `/api/jobs/${job.id}/files/final.mp4?download=1`; dl.classList.remove("disabled"); dl.removeAttribute("aria-disabled");
  info.replaceChildren(h("dl", {},
    h("dt", {}, "Resolution"), h("dd", {}, `${o.width}×${o.height}`),
    h("dt", {}, "File size"), h("dd", {}, fmtMB(o.size_bytes)),
    h("dt", {}, "Lip sync"), h("dd", {}, o.lipsynced ? "Yes (sync.so)" : "No — audio dub only"),
    h("dt", {}, "Video"), h("dd", {}, o.video_mode === "copy" && !o.lipsynced ? "Original stream kept (no quality loss)" : "Re-encoded"),
    h("dt", {}, "Voice"), h("dd", {}, job.settings.tts_provider),
    h("dt", {}, "Background"), h("dd", {}, job.separation && job.separation.ok ? "Preserved (separated stem)" : "Original audio ducked")),
    h("p", {}, "Extra downloads: ",
      h("a", { href: `/api/jobs/${job.id}/files/dialogue.wav?download=1` }, "Kreyòl dialogue (WAV)"), " · ",
      h("a", { href: `/api/jobs/${job.id}/files/mix.wav?download=1` }, "Full mix (WAV)")));
}

async function deleteJob() {
  if (!S.job || !confirm("Permanently delete this video and every processed file from the server?")) return;
  try {
    await api(`/api/jobs/${S.job.id}`, { method: "DELETE" });
    localStorage.removeItem(LS_JOB);
    location.reload();
  } catch (e) { alert(e.message); }
}

/* ---------------- diagnostics ---------------- */
async function runDiagnostics() {
  const panel = $("#diag-panel"), btn = $("#diag");
  panel.classList.remove("hidden"); panel.replaceChildren(h("strong", {}, "Testing API keys…"));
  btn.disabled = true;
  try {
    const r = await api("/api/diagnostics");
    const names = { openai: "OpenAI", elevenlabs: "ElevenLabs", sync: "Sync (lip sync)", local: "Server" };
    panel.replaceChildren(h("div", { class: "card-head" }, h("strong", {}, "API key test"),
      h("button", { class: "btn ghost small", type: "button", onclick: () => panel.classList.add("hidden") }, "Close")),
      h("ul", {}, Object.entries(r).map(([k, v]) => h("li", {},
        h("span", { class: v.ok === true ? "ok" : v.ok === null ? "unk" : "bad" }, `${v.ok === true ? "✓" : v.ok === null ? "?" : "✕"} ${names[k] || k}`),
        h("span", {}, v.detail)))));
  } catch (e) { panel.replaceChildren(h("span", { class: "bad" }, e.message)); }
  finally { btn.disabled = false; }
}

async function reanalyze() {
  if (!S.job) return;
  if (S.job.segments.length && !confirm("Run transcription and translation again? This replaces all current lines and your edits.")) return;
  S.dirty = false; S.lastSegSig = "";
  try { applyJob(await api(`/api/jobs/${S.job.id}/analyze`, { method: "POST", json: { context: $("#context").value } })); }
  catch (e) { msg($("#editor-msg"), e.message, true); }
}

/* ---------------- boot ---------------- */
async function boot() {
  try { await loadStatus(); } catch (e) { $("#banner").textContent = e.message; $("#banner").classList.remove("hidden"); return; }
  setupUpload();
  $("#add-line").addEventListener("click", addLine);
  $("#reanalyze").addEventListener("click", reanalyze);
  $("#diag").addEventListener("click", runDiagnostics);
  $("#save-lines").addEventListener("click", () => saveEdits());
  $("#retranslate").addEventListener("click", retranslate);
  $("#render").addEventListener("click", startRender);
  $("#delete-job").addEventListener("click", deleteJob);
  $("#tts-provider").addEventListener("change", loadVoices);
  $("#refresh-voices").addEventListener("click", loadVoices);
  $("#lib-search").addEventListener("click", searchLibrary);
  $("#clone-form").addEventListener("submit", cloneVoice);
  for (const id of ["#max-speed", "#bg-gain", "#duck"]) $(id).addEventListener("input", sliderLabels);
  $("#ls-enabled").addEventListener("change", () => {
    if ($("#ls-enabled").checked && !S.status.features.lipsync.configured) { $("#ls-enabled").checked = false; alert("Lip sync is not configured on the server (SYNC_API_KEY)."); }
  });
  $("#logout").addEventListener("click", async () => { await api("/api/logout", { method: "POST" }); location.href = "/login"; });
  window.addEventListener("beforeunload", (e) => { if (S.dirty) { e.preventDefault(); e.returnValue = ""; } });
  sliderLabels();
  renderSpeakers();
  await loadVoices();
  await loadJobs();
  const last = localStorage.getItem(LS_JOB);
  if (last) await openJob(last);
}
boot();
