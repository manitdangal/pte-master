/* Word-level pronunciation: score chips, word card (IPA, correct audio, your audio, sounds), Word Coach page. */

const IPA_HINT = { "θ": "th in think", "ð": "th in this", "ʃ": "sh in ship", "ʒ": "s in vision", "tʃ": "ch in chair", "dʒ": "j in jam",
  "ŋ": "ng in sing", "ɹ": "r in red", "j": "y in yes", "w": "w in wet (round lips)", "v": "v in very (teeth on lip)", "z": "z in zoo (buzz)",
  "iː": "ee in see (long)", "i": "y in happy", "ɪ": "i in sit (short)", "ɛ": "e in bed", "æ": "a in cat", "ɑː": "a in father", "ɑ": "o in hot (US)",
  "ɔː": "aw in saw", "ɔ": "o in more", "ʊ": "oo in book (short)", "uː": "oo in food (long)", "ʌ": "u in cup", "ə": "a in about (weak)",
  "ɚ": "er in teacher", "ɜː": "ir in bird", "eɪ": "ay in day", "aɪ": "i in time", "ɔɪ": "oy in boy", "aʊ": "ow in now", "oʊ": "o in go",
  "ɾ": "quick t/d in water", "ᵻ": "weak i in roses", "ˈ": "STRESS: say the next syllable louder", "ˌ": "second stress" };
function ipaKey(ipa) {
  if (!ipa) return "";
  const seen = []; const sy = Object.keys(IPA_HINT).sort((a, b) => b.length - a.length);
  for (let i = 0; i < ipa.length;) { const m = sy.find(k => ipa.startsWith(k, i)); if (m) { if (!seen.includes(m)) seen.push(m); i += m.length; } else i++; }
  return seen.length ? `<div class="ipakey">${seen.map(k => `<span><b>${esc(k)}</b> ${esc(IPA_HINT[k])}</span>`).join("")}</div>` : "";
}
function wband(s) { return s == null ? "na" : s >= 80 ? "good" : s >= 60 ? "fair" : "poor"; }

/** Build clickable chips. list = reference rows (word,status,heard,score,...) or open-task words (w,score,...). */
function wordChipsHTML(list, key) {
  WORDSETS[key] = list;
  return `<div class="words">${list.map((r, i) => {
    const word = r.word || r.w; const sc = r.score;
    const cls = r.status === "missed" ? "missed" : r.status === "misheard" ? "misheard" : sc != null ? "s-" + wband(sc) : (r.status || "ok");
    return `<span class="w ${cls}" data-ws="${key}" data-wi="${i}" title="Click: hear it, see the sounds, play yourself">${r.status === "misheard" ? `<span class="heard">${esc(r.heard)}</span>` : ""}${esc(word)}${sc != null && r.status !== "missed" ? `<sup class="ws">${sc}</sup>` : ""}</span>`;
  }).join(" ")}</div>`;
}
const WORDSETS = {};
function wireWordChips(el, recUrl) {
  $$("[data-ws]", el).forEach(c => c.onclick = () => openWordCard(WORDSETS[c.dataset.ws][+c.dataset.wi], recUrl));
}

let _segAudio = null;
function playSegment(url, start, end) {
  if (!url || start == null) return;
  if (_segAudio) _segAudio.pause();
  const a = new Audio(url); _segAudio = a;
  const s = Math.max(0, start - 0.08), e = (end ?? start + 0.6) + 0.12;
  a.addEventListener("loadedmetadata", () => { a.currentTime = s; a.play().catch(() => { }); });
  a.addEventListener("timeupdate", () => { if (a.currentTime >= e) a.pause(); });
}

function phonesHTML(phones) {
  if (!phones || !phones.length) return "";
  return `<div class="phones">${phones.map(p => `<span class="ph ${p.st}"><b>${esc(p.exp)}</b><small>${p.st === "ok" ? "✓" : p.st === "close" ? "≈ " + esc(p.got) : p.st === "missing" ? "not heard" : "you: " + esc(p.got)}</small></span>`).join("")}</div>`;
}

async function openWordCard(r, recUrl) {
  const word = (r.word || r.w || "").replace(/[^A-Za-z'\-]/g, "");
  let ov = $("#wordcard"); if (ov) ov.remove();
  ov = document.createElement("div"); ov.id = "wordcard"; ov.className = "overlay";
  const sc = r.status === "missed" ? 0 : r.score;
  ov.innerHTML = `<div class="wcard">
    <button class="x" title="Close">✕</button>
    <div class="row" style="align-items:baseline;gap:14px"><h2 style="margin:0">${esc(word)}</h2><span class="ipa">${r.ipa ? "/" + esc(r.ipa) + "/" : ""}</span><span class="spacer"></span>
      ${sc != null ? `<div class="bigscore ${wband(sc)}">${sc}<small>/100</small></div>` : ""}</div>
    <div class="ipakeyslot">${ipaKey(r.ipa)}</div>
    <p class="sub" style="margin:4px 0 10px">${r.status === "missed" ? "You did not say this word (or it was not heard)." : r.status === "misheard" ? `The computer heard <b>“${esc(r.heard)}”</b> instead.` : sc == null ? "" : sc >= 80 ? "Clear — the computer understood this word well." : sc >= 60 ? "Understandable, but some sounds were not right." : "Hard to understand — practise the red sounds below."}</p>
    <div class="row" style="flex-wrap:wrap;gap:8px">
      <button class="btn small" data-a="n">▶ Correct</button><button class="btn small ghost" data-a="s">🐢 Slow</button>
      ${recUrl && r.start != null && r.status !== "missed" ? `<button class="btn small ghost" data-a="me">▶ You said it</button>` : ""}
      <button class="btn small ghost" data-a="rec">🎙 Practise this word</button></div>
    ${r.phones?.length ? `<h4>Sound by sound</h4>${phonesHTML(r.phones)}<p class="sub" style="font-size:12.5px">Green = correct sound · amber = close · red = a different sound · grey = sound missing</p>` : ""}
    ${(r.ptips || []).length || (r.tips || []).length ? `<h4>How to fix it</h4><ul class="tips">${[...(r.ptips || []), ...(r.tips || [])].map(t => `<li>${esc(t)}</li>`).join("")}</ul>` : ""}
    <div class="recbox" style="display:none"></div><div class="wres"></div></div>`;
  document.body.appendChild(ov);
  ov.onclick = e => { if (e.target === ov) ov.remove(); };
  $(".x", ov).onclick = () => ov.remove();
  $("[data-a=n]", ov).onclick = () => playOnce(ttsUrl(word, "af_heart", 1));
  $("[data-a=s]", ov).onclick = () => playOnce(ttsUrl(word, "af_heart", 0.7));
  const me = $("[data-a=me]", ov); if (me) me.onclick = () => playSegment(recUrl, r.start, r.end);
  if (!r.ipa) API.get("/api/ipa?words=" + encodeURIComponent(word)).then(x => { const i = x[word.toLowerCase()]; if (i) { $(".ipa", ov).textContent = "/" + i + "/"; $(".ipakeyslot", ov).innerHTML = ipaKey(i); } }).catch(() => { });
  $("[data-a=rec]", ov).onclick = async () => {
    const box = $(".recbox", ov); box.style.display = ""; const strict = STATE.strict; STATE.strict = true;
    const rec = new ExamRecorder(box, { prep: 0, max: 4, label: "Say: " + word });
    const out = await rec.run(); STATE.strict = strict; if (!out) return;
    const w = $(".wres", ov); w.innerHTML = `<span class="spinner"></span>Checking your sounds…`;
    try {
      const res = await sendSpeech("pron_drill", { text: word }, out.blob);
      const t = (res.rows || [])[0] || {};
      const s2 = t.status === "missed" ? 0 : t.score;
      w.innerHTML = `<div class="row" style="gap:12px;margin-top:10px"><div class="bigscore ${wband(s2)}">${s2 ?? "–"}<small>/100</small></div>
        <div>Computer heard: <b>${esc(res.transcript || "(nothing)")}</b><br><button class="btn small ghost" id="mytry">▶ Your try</button></div></div>
        ${phonesHTML(t.phones)}${(t.ptips || []).length ? `<ul class="tips">${t.ptips.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
        <p class="sub">${s2 >= 80 ? "Great! Say it 3 more times the same way." : "Listen to the slow version, copy the mouth position and try again."}</p>`;
      $("#mytry", w).onclick = () => playOnce(res.recording);
    } catch (e) { w.innerHTML = `<p class="pill bad">${esc(e.message)}</p>`; }
  };
}

/* ---------------- Word Coach page: hear, tap, say, get every word scored ---------------- */
PAGES.coach = async (main) => {
  const sents = [];
  (STATE.bank.read_aloud || []).forEach(x => x.text.split(/(?<=[.!?])\s+/).forEach(s => { if (s.split(" ").length >= 5) sents.push(s); }));
  (STATE.bank.repeat_sentence || []).forEach(x => sents.push(x.text));
  (STATE.bank.write_from_dictation || []).forEach(x => sents.push(x.text));
  let order = shuffle([...sents]), idx = 0, voice = "af_heart";
  const weak = Object.entries(STATE.progress?.weak_words || {}).sort((a, b) => b[1] - a[1]).slice(0, 30).map(x => x[0]);
  async function show() {
    cancelAll();
    const s = order[idx % order.length];
    const words = s.split(/\s+/);
    main.innerHTML = `<h2>Word Coach</h2><p class="sub">Listen to the sentence, tap any word to hear it and see its sounds, then say the whole sentence. Every word gets its own pronunciation score — tap it to compare <b>your</b> voice with the <b>correct</b> one.</p>
      <div class="card"><div class="row" style="gap:8px;flex-wrap:wrap">
        <button class="btn" id="play">▶ Play sentence</button><button class="btn ghost" id="slow">🐢 Slow</button>
        <select id="voice"><option value="af_heart">US female</option><option value="am_michael">US male</option><option value="bf_emma">UK female</option><option value="bm_george">UK male</option></select>
        <span class="spacer"></span><button class="btn ghost" id="prev">← Previous</button><button class="btn ghost" id="next">Next sentence →</button></div>
        <div class="coach-sent">${words.map((w, i) => `<span class="cw" data-i="${i}"><span class="cwt">${esc(w)}</span><span class="cwi"></span></span>`).join(" ")}</div>
        <div class="row"><button class="btn" id="say">🎙 Say the sentence</button><span class="sub" style="margin-left:10px">Sentence ${idx % order.length + 1} of ${order.length}</span></div>
        <div class="recbox" style="display:none"></div></div>
      <div id="cres"></div>
      ${weak.length ? `<div class="card"><h3 style="margin-top:0">Your problem words (from your practice)</h3><div class="lab-words">${weak.map(w => `<span class="lab-word" data-pw="${esc(w)}">${esc(w)}</span>`).join("")}</div></div>` : ""}`;
    $("#voice", main).value = voice;
    $("#voice", main).onchange = e => voice = e.target.value;
    $("#play", main).onclick = () => playOnce(ttsUrl(s, voice, 1));
    $("#slow", main).onclick = () => playOnce(ttsUrl(s, voice, 0.75));
    $("#next", main).onclick = () => { idx++; show(); };
    $("#prev", main).onclick = () => { idx = Math.max(0, idx - 1); show(); };
    $$("[data-pw]", main).forEach(c => c.onclick = () => openWordCard({ word: c.dataset.pw }, null));
    // IPA under every word
    const clean = words.map(w => w.replace(/[^A-Za-z'\-]/g, "")).filter(Boolean);
    API.get("/api/ipa?words=" + encodeURIComponent(clean.join(","))).then(ipa => {
      $$(".cw", main).forEach(c => { const w = words[+c.dataset.i].replace(/[^A-Za-z'\-]/g, "").toLowerCase(); const i = ipa[w]; if (i) $(".cwi", c).textContent = "/" + i + "/"; });
    }).catch(() => { });
    $$(".cw", main).forEach(c => c.onclick = () => openWordCard({ word: words[+c.dataset.i] }, null));
    $("#say", main).onclick = async () => {
      const box = $(".recbox", main); box.style.display = "";
      const rec = new ExamRecorder(box, { prep: 0, max: Math.max(6, words.length * 0.7 + 3), label: "Say the sentence" });
      const out = await rec.run(); if (!out) return;
      const r = $("#cres", main); r.innerHTML = `<div class="card"><span class="spinner"></span>Checking every sound…</div>`;
      try {
        const res = await sendSpeech("pron_drill", { text: s }, out.blob);
        const rows = res.rows || [];
        const scored = rows.filter(x => x.score != null);
        const avg = res.pronunciation?.sounds ?? (scored.length ? Math.round(scored.reduce((a, b) => a + b.score, 0) / scored.length) : null);
        const worst = scored.filter(x => x.score < 70).sort((a, b) => a.score - b.score).slice(0, 5);
        r.innerHTML = `<div class="card results"><div class="row" style="gap:14px"><div class="bigscore ${wband(avg)}">${avg ?? "–"}<small>/100</small></div>
          <div><b>Pronunciation accuracy</b><br><span class="sub">Average of your word scores. Aim for 80+ on every word.</span></div><span class="spacer"></span>
          <button class="btn small ghost" id="mine">▶ My recording</button><button class="btn small ghost" id="model">▶ Correct</button></div>
          <div class="legend"><span class="w s-good">80+ clear</span> <span class="w s-fair">60-79 ok</span> <span class="w s-poor">under 60</span> <span class="w misheard">heard another word</span> <span class="w missed">missed</span> — tap a word</div>
          ${wordChipsHTML(rows, "coach")}
          ${worst.length ? `<h4>Practise these first</h4><p>${worst.map(x => `<b>${esc(x.word)}</b> (${x.score})`).join(", ")}</p>` : `<p class="pill ok">Every word was clear. Try the next sentence!</p>`}
          <p class="sub">Computer heard: “${esc(res.transcript || "")}”</p></div>`;
        wireWordChips(r, res.recording);
        $("#mine", r).onclick = () => playOnce(res.recording);
        $("#model", r).onclick = () => playOnce(ttsUrl(s, voice, 1));
      } catch (e) { r.innerHTML = `<div class="card"><b>Error:</b> ${esc(e.message)}</div>`; }
    };
  }
  show();
};
