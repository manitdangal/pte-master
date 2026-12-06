/* PTE Master — core helpers: API, audio, exam recorder, timers, result rendering */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const h = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };

const API = {
  async get(p) { const r = await fetch(p); if (!r.ok) throw new Error(await r.text()); return r.json(); },
  async post(p, body) {
    const r = await fetch(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({ error: "bad response" }));
    if (!r.ok) throw new Error(j.error || r.statusText); return j;
  },
};

function toast(msg, ms = 2500) { const t = $("#toast"); t.textContent = msg; t.classList.add("show"); setTimeout(() => t.classList.remove("show"), ms); }

let STATE = { bank: null, plan: null, guide: null, progress: null, strict: true };
let RUN = 0; // increments whenever the user leaves a task, cancelling timers/audio
let CURRENT_AUDIO = null;
let CURRENT_REC = null;
function cancelAll() {
  RUN++;
  if (CURRENT_AUDIO) { try { CURRENT_AUDIO.pause(); } catch (e) { } CURRENT_AUDIO = null; }
  if (typeof stopSound === "function") stopSound();
  if (CURRENT_REC) { try { CURRENT_REC.abort(); } catch (e) { } CURRENT_REC = null; }
  if (window.speechSynthesis) speechSynthesis.cancel();
}

/* ---------------- audio ---------------- */
let AC = null;
function ac() { if (!AC) AC = new (window.AudioContext || window.webkitAudioContext)(); return AC; }
async function beep(freq = 880, ms = 220) {
  const c = ac(); if (c.state === "suspended") await c.resume();
  const o = c.createOscillator(), g = c.createGain();
  o.frequency.value = freq; o.type = "sine"; g.gain.value = 0.18;
  o.connect(g); g.connect(c.destination); o.start(); await sleep(ms); o.stop();
}
function ttsUrl(text, voice = "af_heart", speed = 1) {
  return `/api/tts?voice=${encodeURIComponent(voice)}&speed=${speed}&text=${encodeURIComponent(text)}`;
}
function itemAudioUrl(item, fallbackText) {
  if (item.audio) return "/media/" + item.audio;
  return ttsUrl(fallbackText || item.text || item.script || item.question || item.situation || "", item.voice || "af_heart");
}
/** Play audio inside an exam-style audio box: countdown, playing, completed. Resolves when finished. */
async function playInBox(box, url, { countdown = 3, label = "Audio" } = {}) {
  const my = RUN;
  box.innerHTML = `<div class="lbl">${label}</div><div class="st">Status: Loading…</div><div class="bar"><i></i></div>`;
  const st = $(".st", box), bar = $(".bar>i", box);
  const a = new Audio(url); a.preload = "auto"; CURRENT_AUDIO = a;
  await new Promise(res => { a.oncanplaythrough = res; a.onerror = res; setTimeout(res, 20000); a.load(); });
  for (let i = countdown; i > 0; i--) { if (my !== RUN) return false; st.textContent = `Status: Beginning in ${i} second${i > 1 ? "s" : ""}`; await sleep(1000); }
  if (my !== RUN) return false;
  st.textContent = "Status: Playing";
  await new Promise(res => {
    a.ontimeupdate = () => { if (a.duration) bar.style.width = (100 * a.currentTime / a.duration) + "%"; };
    a.onended = res; a.onerror = () => { st.textContent = "Audio failed to load."; res(); };
    a.play().catch(res);
  });
  if (my !== RUN) return false;
  bar.style.width = "100%"; st.textContent = "Status: Completed";
  return true;
}
/* ---------------- one reliable sound player (Web Audio) ----------------
   Every "play" button goes through here: the file is downloaded and decoded once, the previous sound stops,
   a word segment plays exactly from start to end, and a failure shows a message instead of silence. */
const SND = { ctx: null, cache: new Map(), src: null, btn: null };
function soundCtx() {
  if (!SND.ctx) SND.ctx = new (window.AudioContext || window.webkitAudioContext)();
  if (SND.ctx.state === "suspended") SND.ctx.resume();
  return SND.ctx;
}
function loadSound(url) {
  if (SND.cache.has(url)) { const p = SND.cache.get(url); SND.cache.delete(url); SND.cache.set(url, p); return p; }
  const p = (async () => {
    let lastErr;
    for (let i = 0; i < 2; i++) {  // one retry: the voice engine can be busy for a moment
      try {
        const r = await fetch(url);
        if (!r.ok) throw new Error("server said " + r.status);
        const buf = await r.arrayBuffer();
        if (buf.byteLength < 100) throw new Error("empty sound");
        return await soundCtx().decodeAudioData(buf);
      } catch (e) { lastErr = e; await sleep(400); }
    }
    throw lastErr;
  })();
  SND.cache.set(url, p);
  p.catch(() => SND.cache.delete(url));
  while (SND.cache.size > 40) SND.cache.delete(SND.cache.keys().next().value);
  return p;
}
function stopSound() { try { SND.src && SND.src.stop(); } catch { } SND.src = null; if (SND.btn) SND.btn.classList.remove("playing"); SND.btn = null; }
/** Play url (optionally only start..end seconds). Resolves when the sound ends. */
async function playSound(url, start = 0, end = null, btn = null) {
  if (!url) return;
  stopSound();
  const ctx = soundCtx();
  if (btn) { SND.btn = btn; btn.classList.add("playing"); }
  try {
    const buf = await loadSound(url);
    if (SND.btn !== btn) return;  // another sound was started while this one loaded
    const st = Math.max(0, Math.min(start || 0, buf.duration - 0.05));
    const en = end == null ? buf.duration : Math.min(buf.duration, Math.max(end, st + 0.15));
    const src = ctx.createBufferSource(); src.buffer = buf; src.connect(ctx.destination);
    SND.src = src;
    await new Promise(res => { src.onended = res; src.start(0, st, en - st); });
  } catch (e) {
    toast("Could not play the sound (" + e.message + "). Try again.", 3500);
  } finally {
    if (SND.btn === btn && btn) btn.classList.remove("playing");
  }
}
function playOnce(url) { const btn = document.activeElement && document.activeElement.tagName === "BUTTON" ? document.activeElement : null; playSound(url, 0, null, btn); }

/* ---------------- timers ---------------- */
function fmt(s) { s = Math.max(0, Math.ceil(s)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; }
/** Countdown shown in a header timer element; resolves true when finished, false if cancelled or skipped */
function countdown(el, seconds, onTick) {
  const my = RUN;
  return new Promise(res => {
    const end = Date.now() + seconds * 1000;
    const tick = () => {
      if (my !== RUN) return res(false);
      const left = (end - Date.now()) / 1000;
      if (el) el.textContent = fmt(left);
      onTick && onTick(left);
      if (left <= 0) return res(true);
      setTimeout(tick, 200);
    };
    tick();
  });
}

/* ---------------- exam recorder ----------------
   Mimics the PTE recorder: "Beginning in N" -> beep -> Recording (progress bar) -> Completed.
   Strict mode: microphone closes after 3 s of silence (and if you don't start within 3 s). */
let MIC = null;
async function getMic() {
  if (MIC && MIC.active) return MIC;
  MIC = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
  return MIC;
}
class ExamRecorder {
  constructor(box, { prep = 0, max = 40, beep: useBeep = true, label = "Recorded Answer", onPrepSkip = true } = {}) {
    Object.assign(this, { box, prep, max, useBeep, label });
    this.aborted = false; this.skipPrep = false;
  }
  abort() { this.aborted = true; try { this.mr && this.mr.state !== "inactive" && this.mr.stop(); } catch (e) { } }
  render() {
    this.box.innerHTML = `<div class="lbl">${this.label}</div><div class="st">Status: —</div>
      <div class="bar"><i></i></div><div class="meter"><i></i></div>
      <div class="row" style="justify-content:center;margin-top:10px">
        <button class="btn small ghost" data-act="skip" style="display:none">Start now</button>
        <button class="btn small" data-act="stop" style="display:none">Next / Stop</button></div>`;
    this.st = $(".st", this.box); this.bar = $(".bar>i", this.box); this.meter = $(".meter>i", this.box);
    this.bSkip = $("[data-act=skip]", this.box); this.bStop = $("[data-act=stop]", this.box);
    this.bSkip.onclick = () => this.skipPrep = true;
    this.bStop.onclick = () => this.finish("You stopped the recording.");
  }
  /** returns {blob, reason} or null if cancelled */
  async run() {
    CURRENT_REC = this; const my = RUN; this.render();
    let stream;
    try { stream = await getMic(); } catch (e) { this.st.textContent = "Microphone blocked. Allow microphone access and try again."; return null; }
    // prep countdown
    if (this.prep > 0) {
      this.bSkip.style.display = "";
      const end = Date.now() + this.prep * 1000;
      while (Date.now() < end && !this.skipPrep) {
        if (my !== RUN || this.aborted) return null;
        this.st.textContent = `Status: Beginning in ${Math.ceil((end - Date.now()) / 1000)} seconds`;
        await sleep(200);
      }
      this.bSkip.style.display = "none";
    }
    if (my !== RUN || this.aborted) return null;
    if (this.useBeep) await beep();
    // record
    const chunks = [];
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "";
    this.mr = new MediaRecorder(stream, mime ? { mimeType: mime } : {});
    this.mr.ondataavailable = e => e.data.size && chunks.push(e.data);
    const stopped = new Promise(r => this.mr.onstop = r);
    // level meter + silence detection
    const c = ac(); if (c.state === "suspended") await c.resume();
    const src = c.createMediaStreamSource(stream); const an = c.createAnalyser(); an.fftSize = 2048; src.connect(an);
    const buf = new Float32Array(an.fftSize);
    this.mr.start(250); this.bStop.style.display = "";
    const t0 = Date.now(); let lastVoice = Date.now(), spoke = false, reason = "Time is up.";
    // Voice detection that works on any mic and speaker setup:
    // - the background-noise level is the quiet end (20th percentile) of the last 3 s, updated all the time,
    //   so the beep echo (late on Bluetooth/HDMI audio) or a noisy start cannot set it too high for good;
    // - a low minimum (0.004) so quiet webcam/laptop mics still count as voice.
    const hist = [];
    this.reason = null;
    while (this.mr.state === "recording") {
      if (my !== RUN || this.aborted) { this.mr.stop(); await stopped; return null; }
      an.getFloatTimeDomainData(buf); let s = 0; for (const v of buf) s += v * v; const rms = Math.sqrt(s / buf.length);
      hist.push(rms); if (hist.length > 50) hist.shift();
      const noise = hist.length >= 10 ? [...hist].sort((a, b) => a - b)[Math.floor(hist.length * 0.2)] : 0.002;
      const loud = rms > Math.max(0.004, Math.min(0.03, noise * 2.5));
      this.meter.style.width = Math.min(100, rms * 900) + "%";
      this.meter.classList.toggle("voice", loud);
      if (loud) { lastVoice = Date.now(); spoke = true; }
      const el = (Date.now() - t0) / 1000;
      this.bar.style.width = Math.min(100, 100 * el / this.max) + "%";
      this.st.textContent = `Status: Recording… ${fmt(this.max - el)} left`;
      if (el >= this.max) { reason = "Time is up."; break; }
      if (STATE.strict && (Date.now() - lastVoice) > 3000) {
        reason = spoke ? "Microphone closed: you were silent for 3 seconds (exam rule)." : "Microphone closed: you did not start speaking within 3 seconds (exam rule).";
        break;
      }
      if (this.reason) { reason = this.reason; break; }
      await sleep(60);
    }
    if (this.mr.state === "recording") this.mr.stop();
    await stopped; src.disconnect();
    this.bStop.style.display = "none"; this.meter.style.width = "0";
    this.st.textContent = "Status: Completed — " + reason;
    CURRENT_REC = null;
    return { blob: new Blob(chunks, { type: "audio/webm" }), reason, spoke, seconds: (Date.now() - t0) / 1000 };
  }
  finish(r) { this.reason = r; }
}

async function sendSpeech(task, item, blob, defer) {
  const fd = new FormData();
  fd.append("audio", blob, "answer.webm"); fd.append("task", task); fd.append("item", JSON.stringify(item));
  if (defer) fd.append("defer", "1");
  const r = await fetch("/api/speak", { method: "POST", body: fd });
  const j = await readJson(r); if (!r.ok) throw new Error(j.error || "scoring failed"); return j;
}
/* never crash on a non-JSON reply (e.g. a plain-text server error): show its text instead */
async function readJson(r) {
  const t = await r.text();
  try { return JSON.parse(t); } catch (e) { return { error: `Server error ${r.status}: ${t.slice(0, 300)}. Details are in data\\server.log.` }; }
}
/* second half of a deferred answer: the AI examiner marks content while the speech scores are already on screen */
async function finishContent(task, item, res) {
  const r = await fetch("/api/content", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ task, item, result: { transcript: res.transcript, pronunciation: res.pronunciation, fluency: res.fluency, words: res.words } }) });
  const j = await readJson(r); if (!r.ok) throw new Error(j.error || "content check failed");
  if (j.zero_rule) {  // content 0: PTE does not score pronunciation and fluency either
    res.tips = [j.zero_note, ...(res.tips || [])];
    j.pronunciation = Object.assign({}, res.pronunciation, j.pronunciation);
    j.fluency = Object.assign({}, res.fluency, j.fluency);
  }
  delete j.zero_note;
  return Object.assign(res, j);
}

/* ---------------- results rendering ---------------- */
function band(v, max) { const f = v / max; return f >= .8 ? "ok" : f >= .55 ? "warn" : "bad"; }
function scoreBox(k, v, max, big) {
  const val = (v === null || v === undefined) ? "–" : (Math.round(v * 10) / 10);
  return `<div class="score ${big ? "big" : ""}"><div class="k">${k}</div><div class="v">${val}<small>${max ? " / " + max : ""}</small></div></div>`;
}
function renderSpeakingResult(el, res, item) {
  if (res.error) { el.innerHTML = `<div class="card"><b>Error:</b> ${esc(res.error)}</div>`; return; }
  const c = res.content || {};
  const cval = c.pending ? "…" : (c.score !== undefined ? c.score : c.content);
  const silent = !String(res.transcript || "").trim();
  let html = `<div class="card results"><h3 style="margin-top:0">Your result</h3>
    ${silent ? `<p><span class="pill bad">No speech heard</span> The computer heard nothing. Start speaking within 3 seconds of the beep, and check that the headset microphone is selected in Windows sound settings and sits two fingers from your mouth.</p>` : ""}<div class="scores">
    ${scoreBox(c.pending ? "Estimated score (so far)" : "Estimated score (10–90)", res.estimate90, "", true)}
    ${res.task === "answer_short_question" ? scoreBox("Answer", res.answer?.correct ? "✔" : "✘", "") : scoreBox("Content", cval, c.max)}
    ${scoreBox("Pronunciation" + (res.pronunciation?.band ? ` · ${res.pronunciation.band}` : ""), res.pronunciation?.score, 5)}
    ${scoreBox("Oral fluency" + (res.fluency?.band ? ` · ${res.fluency.band}` : ""), res.fluency?.score, 5)}</div>`;
  const LEG = `<div class="legend"><span class="w s-good">80+ clear</span> <span class="w s-fair">60-79 ok</span> <span class="w s-poor">under 60</span> <span class="w misheard">heard another word</span> <span class="w missed">missed</span> — <b>tap any word</b> to hear it, see its sounds and play your own voice</div>`;
  if (res.rows) {
    html += `<h4>Your words${res.pronunciation?.sounds != null ? ` · sound accuracy <b>${res.pronunciation.sounds}/100</b>` : ""}</h4>${LEG}${wordChipsHTML(res.rows, "res")}`;
    const mis = res.rows.filter(r => r.status === "misheard" && r.tips);
    if (mis.length) html += `<h4>How to fix the misheard words</h4><ul class="tips">${mis.slice(0, 8).map(r => `<li><b>${esc(r.word)}</b> → heard “${esc(r.heard)}”: ${r.tips.map(esc).join(" ")}</li>`).join("")}</ul>`;
  } else if (res.words?.some(w => w.score != null)) {
    html += `<h4>Your words · sound accuracy <b>${res.pronunciation?.sounds ?? "–"}/100</b></h4>${LEG}${wordChipsHTML(res.words.filter(w => w.score != null || w.p != null), "res")}`;
  }
  html += `<h4>What the computer heard</h4><div class="passage" style="font-size:16px">${esc(res.transcript) || "<i>(nothing)</i>"}</div>`;
  if (res.answer) html += `<p>${res.answer.correct ? '<span class="pill ok">Correct</span>' : '<span class="pill bad">Not correct</span>'} Accepted answer: <b>${esc((item.answers || [])[0] || "")}</b> ${esc(res.answer.why || "")}</p>`;
  if (c.pending) html += `<h4>Content feedback (local AI examiner)</h4><p><span class="spinner"></span>The AI examiner is checking what you said. Your pronunciation and fluency scores are ready below — content and the final estimate appear in a few seconds.</p>`;
  if (c.feedback || c.covered) {
    html += `<h4>Content feedback (local AI examiner)</h4>`;
    if (c.covered?.length) html += `<p><span class="pill ok">Covered</span> ${c.covered.map(esc).join("; ")}</p>`;
    if (c.missed?.length) html += `<p><span class="pill bad">Missed</span> ${c.missed.map(esc).join("; ")}</p>`;
    if (c.wrong_facts?.length) html += `<p><span class="pill warn">Wrong facts</span> ${c.wrong_facts.map(esc).join("; ")}</p>`;
    if (c.feedback) html += `<p>${esc(c.feedback)}</p>`;
    if (c.better_answer) html += `<div class="model"><b>Model answer:</b> ${esc(c.better_answer)} <button class="btn small ghost" data-play="${esc(c.better_answer)}">▶ Listen</button></div>`;
  }
  html += `<h4>Speaking coach</h4><ul class="tips">${(res.tips || []).map(t => `<li>${esc(t)}</li>`).join("")}</ul>`;
  if (res.fluency) html += `<p class="sub">Speed: ${res.fluency.rate || 0} words/min · pauses: ${(res.fluency.pauses || []).length} short, ${(res.fluency.long_pauses || []).length} long · fillers: ${(res.fluency.fillers || []).length} · start delay: ${res.fluency.start_delay ?? "–"}s</p>`;
  html += `<div class="row"><button class="btn small ghost" data-rec="${esc(res.recording)}">▶ My recording</button>
    ${item.text ? `<button class="btn small ghost" data-play="${esc(item.text)}">▶ Model reading</button><button class="btn small ghost" data-play-slow="${esc(item.text)}">▶ Model (slow)</button>` : ""}</div>
    <p class="sub" style="margin-top:10px;font-size:13px">Scores are practice estimates from an offline speech recogniser + local AI, designed to behave like the PTE computer (if it mishears you, PTE probably will too). They are not official Pearson scores.</p></div>`;
  el.innerHTML = html;
  wireResultButtons(el);
  wireWordChips(el, res.recording);
}
function wireResultButtons(el) {
  $$("[data-say]", el).forEach(s => s.onclick = () => playOnce(ttsUrl(s.dataset.say, "af_heart", 0.85)));
  $$("[data-play]", el).forEach(b => b.onclick = () => playOnce(ttsUrl(b.dataset.play)));
  $$("[data-play-slow]", el).forEach(b => b.onclick = () => playOnce(ttsUrl(b.dataset.playSlow, "af_heart", 0.8)));
  $$("[data-rec]", el).forEach(b => b.onclick = () => playOnce(b.dataset.rec));
}
function renderFixes(list) {
  if (!list || !list.length) return "";
  return `<table class="fixes">${list.map(e => `<tr><td class="e">${esc(e.error)}</td><td class="f">${esc(e.fix)}</td><td>${esc(e.rule)}</td></tr>`).join("")}</table>`;
}
function renderWritingResult(el, res, task) {
  if (res.error) { el.innerHTML = `<div class="card"><b>Error:</b> ${esc(res.error)}</div>`; return; }
  const g = res.llm || {};
  let s = `<div class="card results"><h3 style="margin-top:0">Your result</h3><div class="scores">${scoreBox("Estimated score (10–90)", res.estimate90, "", true)}`;
  if (task === "write_essay") s += scoreBox("Content", g.content, 6) + scoreBox("Structure & coherence", g.development_structure_coherence, 6) + scoreBox("Grammar", g.grammar, 2) + scoreBox("Range", g.general_linguistic_range, 6) + scoreBox("Vocabulary", g.vocabulary, 2) + scoreBox("Form", res.form, 2) + scoreBox("Spelling", res.spelling_score, 2);
  else if (task === "summarize_written_text") s += scoreBox("Content", g.content, 4) + scoreBox("Form", res.form, 1) + scoreBox("Grammar", g.grammar, 2) + scoreBox("Vocabulary", g.vocabulary, 2);
  else s += scoreBox("Content", g.content, 4) + scoreBox("Form", res.form, 2) + scoreBox("Grammar", g.grammar, 2) + scoreBox("Vocabulary", g.vocabulary, 2) + scoreBox("Spelling", res.spelling_score, 2);
  s += `</div><p>Words: <b>${res.words}</b>${res.sentences !== undefined ? ` · Sentences: <b>${res.sentences}</b>` : ""}${res.paragraphs !== undefined ? ` · Paragraphs: <b>${res.paragraphs}</b>` : ""}</p>`;
  if (res.form_problem) s += `<p><span class="pill bad">Form</span> ${esc(res.form_problem)}</p>`;
  if (res.spelling?.length) s += `<p><span class="pill warn">Spelling</span> ${res.spelling.map(x => `<b>${esc(x.word)}</b> → ${esc(x.suggest || "?")}`).join(", ")}</p>`;
  if (g.grammar_errors?.length) s += `<h4>Grammar fixes (${g.grammar_errors.length})</h4>${renderFixes(g.grammar_errors)}`;
  else if (g.proofread) s += `<p><span class="pill ok">Grammar</span> No grammar mistakes found. Excellent!</p>`;
  const M = g.measures || {};
  if (M.linkers) s += `<p><span class="pill ${M.linkers.length >= 6 ? "ok" : "warn"}">Linking words: ${M.linkers.length}</span> ${M.linkers.length ? M.linkers.map(esc).join(", ") : "none — use Firstly, However, For example, As a result, In conclusion"}</p>`;
  if (M.academic_words) s += `<p><span class="pill ${M.academic_words.length >= 8 ? "ok" : "warn"}">Academic words: ${M.academic_words.length}</span> ${M.academic_words.slice(0, 20).map(esc).join(", ") || "try words like significant, impact, benefit, crucial, consequently"}</p>`;
  if (g.proofread && g.grammar_errors?.length) s += `<details><summary><b>See your text with the corrections made</b></summary><div class="passage" style="font-size:15px;white-space:pre-wrap">${esc(g.proofread)}</div></details>`;
  if (g.missed_points?.length) s += `<p><span class="pill bad">Missed points</span> ${g.missed_points.map(esc).join("; ")}</p>`;
  if (g.strengths?.length) s += `<p><span class="pill ok">Strengths</span> ${g.strengths.map(esc).join("; ")}</p>`;
  if (g.improve?.length) s += `<p><span class="pill warn">Improve</span> ${g.improve.map(esc).join("; ")}</p>`;
  if (g.feedback) s += `<p>${esc(g.feedback)}</p>`;
  if (g.model_answer) s += `<div class="model"><b>Model answer:</b> ${esc(g.model_answer)}</div>`;
  if (!res.llm && task !== "write_from_dictation") s += `<p class="sub">Content/grammar marking needs the local AI (Ollama). Form and spelling were still checked.</p>`;
  s += `</div>`;
  el.innerHTML = s;
}
function wordCount(t) { return (t.match(/[A-Za-z][A-Za-z'\-]*/g) || []).length; }
function shuffle(a) { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1));[a[i], a[j]] = [a[j], a[i]]; } return a; }
function today() { return new Date().toISOString().slice(0, 10); }
async function refreshProgress() { STATE.progress = await API.get("/api/progress"); return STATE.progress; }
