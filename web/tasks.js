/* PTE Master — the 22 PTE Academic task types (2025+ format) with real exam timings */
const TASKS = [
  // ---------- Part 1: Speaking & Writing
  { key: "read_aloud", name: "Read Aloud", sec: "Speaking", skills: "Speaking + Reading", gen: true, kind: "speak",
    instr: "Look at the text below. In 35 seconds, you must read this text aloud as naturally and clearly as possible. You have 40 seconds to read aloud." },
  { key: "repeat_sentence", name: "Repeat Sentence", sec: "Speaking", skills: "Speaking + Listening", gen: true, kind: "speak",
    instr: "You will hear a sentence. Please repeat the sentence exactly as you hear it. You will hear the sentence only once." },
  { key: "describe_image", name: "Describe Image", sec: "Speaking", skills: "Speaking", kind: "speak",
    instr: "Look at the image below. In 25 seconds, please speak into the microphone and describe in detail what the image is showing. You will have 40 seconds to give your response." },
  { key: "retell_lecture", name: "Retell Lecture", sec: "Speaking", skills: "Speaking + Listening", gen: true, kind: "speak",
    instr: "You will hear a lecture. After listening, in 10 seconds, please speak into the microphone and retell what you have just heard in your own words. You will have 40 seconds. Take notes while you listen." },
  { key: "answer_short_question", name: "Answer Short Question", sec: "Speaking", skills: "Listening + Speaking", gen: true, kind: "speak",
    instr: "You will hear a question. Please give a simple and short answer. Often just one or a few words is enough." },
  { key: "summarize_group_discussion", name: "Summarize Group Discussion", sec: "Speaking", skills: "Speaking + Listening", kind: "speak",
    instr: "You will hear three people having a discussion. When you hear the beep, summarize the whole discussion. You will have 10 seconds to prepare and 2 minutes to give your response. Take notes." },
  { key: "respond_to_situation", name: "Respond to a Situation", sec: "Speaking", skills: "Speaking", gen: true, kind: "speak",
    instr: "Listen to and read a description of a situation. You will have 10 seconds to think about your answer. Then you will hear a beep. You will have 40 seconds to answer the question. Speak as if you are talking to the person." },
  { key: "summarize_written_text", name: "Summarize Written Text", sec: "Writing", skills: "Writing + Reading", gen: true, kind: "write",
    instr: "Read the passage below and summarize it using one sentence. Type your response in the box. You have 10 minutes. Your response will be judged on the quality of your writing and on how well it presents the key points." },
  { key: "write_essay", name: "Write Essay", sec: "Writing", skills: "Writing", gen: true, kind: "write",
    instr: "You will have 20 minutes to plan, write and revise an essay about the topic below. Your response will be judged on how well you develop a position, organize your ideas, present supporting details, and control the elements of standard written English. Write 200–300 words." },
  // ---------- Part 2: Reading
  { key: "r_fib_dropdown", name: "Reading & Writing: Fill in the Blanks", sec: "Reading", skills: "Reading + Writing", kind: "obj",
    instr: "Below is a text with blanks. Select the appropriate answer choice for each blank." },
  { key: "r_mcma", name: "Multiple Choice, Multiple Answers", sec: "Reading", skills: "Reading", kind: "obj",
    instr: "Read the text and answer the question by selecting all the correct responses. More than one response is correct. Wrong answers lose marks." },
  { key: "reorder", name: "Re-order Paragraphs", sec: "Reading", skills: "Reading", kind: "obj",
    instr: "The text boxes in the left panel have been placed in a random order. Restore the original order by moving them to the right panel (click a box to move it; use ↑ ↓ to change order)." },
  { key: "r_fib_drag", name: "Reading: Fill in the Blanks", sec: "Reading", skills: "Reading", kind: "obj",
    instr: "In the text below some words are missing. Choose the right word from the box for each gap (click a word, then click a gap). There are more words than you need." },
  { key: "r_mcsa", name: "Multiple Choice, Single Answer", sec: "Reading", skills: "Reading", kind: "obj",
    instr: "Read the text and answer the multiple-choice question by selecting the correct response. Only one response is correct." },
  // ---------- Part 3: Listening
  { key: "summarize_spoken_text", name: "Summarize Spoken Text", sec: "Listening", skills: "Listening + Writing", kind: "write",
    instr: "You will hear a short lecture. Write a summary for a fellow student who was not present. You should write 50–70 words. You have 10 minutes to finish this task. Take notes while you listen." },
  { key: "l_mcma", name: "Multiple Choice, Multiple Answers (Listening)", sec: "Listening", skills: "Listening", kind: "obj",
    instr: "Listen to the recording and answer the question by selecting all the correct responses. More than one response is correct." },
  { key: "l_fib", name: "Fill in the Blanks (Listening)", sec: "Listening", skills: "Listening + Writing", kind: "obj",
    instr: "You will hear a recording. Type the missing words in each blank. Spelling must be correct." },
  { key: "hcs", name: "Highlight Correct Summary", sec: "Listening", skills: "Listening + Reading", kind: "obj",
    instr: "You will hear a recording. Click on the paragraph that best relates to the recording." },
  { key: "l_mcsa", name: "Multiple Choice, Single Answer (Listening)", sec: "Listening", skills: "Listening", kind: "obj",
    instr: "Listen to the recording and answer the multiple-choice question by selecting the correct response. Only one response is correct." },
  { key: "smw", name: "Select Missing Word", sec: "Listening", skills: "Listening", kind: "obj",
    instr: "You will hear a recording. At the end of the recording the last word or group of words has been replaced by a beep. Select the correct option to complete the recording." },
  { key: "hiw", name: "Highlight Incorrect Words", sec: "Listening", skills: "Listening + Reading", kind: "obj",
    instr: "You will hear a recording. Below is a transcription of the recording. Some words in the transcription differ from what the speaker said. Click on the words that are different. Wrong clicks lose marks." },
  { key: "write_from_dictation", name: "Write From Dictation", sec: "Listening", skills: "Listening + Writing", gen: true, kind: "write",
    instr: "You will hear a sentence. Type the sentence in the box below exactly as you hear it. Write as much of the sentence as you can. You will hear the sentence only once." },
];
const TASK = Object.fromEntries(TASKS.map(t => [t.key, t]));

/* --------- shared frame ---------- */
function frame(t, item, idx, total) {
  return h(`<div>
    <div class="row" style="margin-bottom:10px"><a href="#/practice">← All tasks</a><span class="spacer"></span>
      <span class="pill">${t.sec}</span><span class="pill">${t.skills}</span></div>
    <div class="exam"><div class="exam-head"><span class="t">${t.name}</span><span class="sub" style="color:#b9c6da;margin:0">${item.generated ? "AI-generated item" : `Item ${idx + 1} of ${total}`}${item.hf ? ` <span class="pill ok" title="Written in the real exam format on a topic that appears often in the real test">★ Exam-style topic</span>` : ""}</span><span class="timer" id="timer">–</span></div>
      <div class="exam-body"><p class="instr">${t.instr}</p><div id="task-area"></div></div></div>
    <div class="row" style="margin-top:12px">
      <button class="btn ghost small" id="prev">← Previous</button>
      <button class="btn ghost small" id="again">↻ Try again</button>
      <button class="btn ghost small" id="next">Next →</button>
      ${t.gen ? `<button class="btn ghost small" id="gen">✨ New question (AI)</button>` : ""}
      <span class="spacer"></span><label class="row" style="font-size:14px;gap:6px"><input type="checkbox" id="strict" ${STATE.strict ? "checked" : ""}> Exam rule: mic closes after 3 s silence</label>
    </div>
    <div id="result"></div></div>`);
}
function notesBox() { return `<div class="notes" style="margin-top:12px"><b style="font-size:14px">Notepad (erasable noteboard)</b><textarea placeholder="Write notes here while you listen — key phrases, numbers, speaker names (S1/S2/S3)"></textarea></div>`; }

/* --------- open a task ---------- */
async function openTask(key, idx = 0, genItem = null) {
  cancelAll();
  const t = TASK[key];
  const list = (STATE.bank[key] || []);
  const item = genItem || list[((idx % Math.max(1, list.length)) + list.length) % Math.max(1, list.length)];
  const main = $("#main"); main.innerHTML = "";
  if (!item) { main.innerHTML = `<div class="card">No items yet for ${t.name}. ${t.gen ? "Click ✨ New question to generate one." : ""}</div>`; }
  const f = frame(t, item || { generated: true }, idx, list.length); main.appendChild(f);
  $("#prev", f).onclick = () => openTask(key, idx - 1);
  $("#next", f).onclick = () => openTask(key, idx + 1);
  $("#again", f).onclick = () => openTask(key, idx, genItem);
  $("#strict", f).onchange = e => { STATE.strict = e.target.checked; };
  if ($("#gen", f)) $("#gen", f).onclick = async () => {
    $("#gen", f).disabled = true; $("#gen", f).innerHTML = `<span class="spinner"></span>Writing a new question…`;
    try { const it = await API.post("/api/generate", { kind: key }); openTask(key, idx, it); }
    catch (e) { toast("AI not available: " + e.message, 4000); $("#gen", f).disabled = false; $("#gen", f).textContent = "✨ New question (AI)"; }
  };
  if (!item) return;
  const area = $("#task-area", f), timer = $("#timer", f), result = $("#result", f);
  try { await RENDER[key](area, item, timer, result, t); }
  catch (e) { console.error(e); result.innerHTML = `<div class="card">Error: ${esc(e.message)}</div>`; }
}

/* --------- speaking flow helper ---------- */
async function speakFlow(task, item, box, timer, result, { prep, max, useBeep = true }) {
  const rec = new ExamRecorder(box, { prep, max, beep: useBeep });
  const my = RUN;
  // header timer follows the recorder
  (async () => { const end = Date.now() + (prep + max) * 1000; while (my === RUN && Date.now() < end && box.isConnected) { timer.textContent = fmt((end - Date.now()) / 1000); await sleep(250); } })();
  const out = await rec.run();
  if (!out || my !== RUN) return null;
  result.innerHTML = `<div class="card"><span class="spinner"></span>Checking your speech… (pronunciation and fluency take about a second)</div>`;
  try {
    const res = await sendSpeech(task, item, out.blob, true);
    if (my === RUN) renderSpeakingResult(result, res, item);
    if (res.content && res.content.pending) {
      try { await finishContent(task, item, res); }
      catch (e) { res.content = { score: null, max: 6, feedback: "AI content check failed: " + e.message }; }
      if (my === RUN && result.isConnected) renderSpeakingResult(result, res, item);
    }
    return res;
  }
  catch (e) { result.innerHTML = `<div class="card">Error while scoring: ${esc(e.message)}</div>`; }
}

/* --------- objective scoring helpers ---------- */
function logObjective(task, item, score, max) {
  const est = Math.round(10 + 80 * Math.max(0, score) / Math.max(1, max));
  API.post("/api/objective", { task, item_id: item.id, score, max, estimate90: est }).catch(() => { });
  return est;
}
function objResult(result, score, max, extraHtml = "") {
  const est = Math.round(10 + 80 * Math.max(0, score) / Math.max(1, max));
  result.innerHTML = `<div class="card results"><div class="scores">${scoreBox("Score", score, max, true)}${scoreBox("Estimated (10–90)", est)}</div>${extraHtml}</div>`;
}
function mcqBlock(item, multi) {
  const type = multi ? "checkbox" : "radio";
  return `<div class="opts">${item.options.map((o, i) => `<label class="opt"><input type="${type}" name="o" value="${i}"><span>${String.fromCharCode(65 + i)}. ${esc(o)}</span></label>`).join("")}</div>
    <div class="row" style="margin-top:12px"><button class="btn" id="submit">Submit</button></div>`;
}
function markMcq(area, item, multi) {
  const chosen = $$("input[name=o]:checked", area).map(i => +i.value);
  const correct = multi ? item.answers : [item.answer];
  $$(".opt", area).forEach((o, i) => { if (correct.includes(i)) o.classList.add("right"); else if (chosen.includes(i)) o.classList.add("wrong"); });
  if (!multi) return { score: chosen[0] === item.answer ? 1 : 0, max: 1 };
  let s = 0; chosen.forEach(c => s += correct.includes(c) ? 1 : -1);
  return { score: Math.max(0, s), max: correct.length };
}
function explainBlock(item) { return item.explain ? `<p><b>Why:</b> ${esc(item.explain)}</p>` : ""; }

/* --------- renderers ---------- */
const RENDER = {
  async read_aloud(area, item, timer, result) {
    area.innerHTML = `<div class="passage">${esc(item.text)}</div><div class="recbox"></div>
      <p class="sub" style="text-align:center">Tip: read in meaning groups (chunks). Pause briefly only at commas and full stops. Never stop to correct yourself.</p>`;
    await speakFlow("read_aloud", item, $(".recbox", area), timer, result, { prep: 35, max: 40 });
  },
  async repeat_sentence(area, item, timer, result) {
    area.innerHTML = `<div class="audiobox"></div><div class="recbox"></div>`;
    const ok = await playInBox($(".audiobox", area), itemAudioUrl(item), { countdown: 3 });
    if (!ok) return;
    await speakFlow("repeat_sentence", item, $(".recbox", area), timer, result, { prep: 0, max: 15 });
    result.insertAdjacentHTML("beforeend", `<div class="card"><b>The sentence was:</b> ${esc(item.text)}</div>`);
  },
  async describe_image(area, item, timer, result) {
    area.innerHTML = `<div style="text-align:center"><img src="/media/${esc(item.image)}" style="max-width:100%;max-height:420px;border:1px solid var(--line);border-radius:8px"></div><div class="recbox"></div>`;
    await speakFlow("describe_image", { ...item, prompt_info: item.description }, $(".recbox", area), timer, result, { prep: 25, max: 40 });
  },
  async retell_lecture(area, item, timer, result) {
    area.innerHTML = `${item.title ? `<p><b>${esc(item.title)}</b></p>` : ""}<div class="audiobox"></div>${notesBox()}<div class="recbox"></div>`;
    const ok = await playInBox($(".audiobox", area), itemAudioUrl(item, item.script), { countdown: 3, label: "Lecture" });
    if (!ok) return;
    await speakFlow("retell_lecture", { ...item, prompt_info: item.script }, $(".recbox", area), timer, result, { prep: 10, max: 40 });
    result.insertAdjacentHTML("beforeend", `<div class="card"><b>Lecture transcript:</b><p>${esc(item.script)}</p></div>`);
  },
  async answer_short_question(area, item, timer, result) {
    area.innerHTML = `<div class="audiobox"></div><div class="recbox"></div>`;
    const ok = await playInBox($(".audiobox", area), itemAudioUrl(item, item.question), { countdown: 3, label: "Question" });
    if (!ok) return;
    await speakFlow("answer_short_question", item, $(".recbox", area), timer, result, { prep: 0, max: 10, useBeep: false });
    result.insertAdjacentHTML("beforeend", `<div class="card"><b>Question:</b> ${esc(item.question)}<br><b>Answer:</b> ${esc(item.answers.join(" / "))}</div>`);
  },
  async summarize_group_discussion(area, item, timer, result) {
    area.innerHTML = `<p><b>Topic area:</b> academic discussion (3 speakers)</p><div class="audiobox"></div>${notesBox()}<div class="recbox"></div>`;
    const ok = await playInBox($(".audiobox", area), "/media/" + item.audio, { countdown: 3, label: "Group discussion" });
    if (!ok) return;
    await speakFlow("summarize_group_discussion", item, $(".recbox", area), timer, result, { prep: 10, max: 120 });
    result.insertAdjacentHTML("beforeend", `<div class="card"><b>Transcript:</b>${item.turns.map(t => `<p><b>${esc(t.speaker)}:</b> ${esc(t.text)}</p>`).join("")}</div>`);
  },
  async respond_to_situation(area, item, timer, result) {
    area.innerHTML = `<div class="passage">${esc(item.situation)}</div><div class="audiobox"></div><div class="recbox"></div>`;
    const ok = await playInBox($(".audiobox", area), itemAudioUrl(item, item.situation), { countdown: 3, label: "Situation" });
    if (!ok) return;
    await speakFlow("respond_to_situation", { ...item, prompt_info: item.situation + (item.register ? `\n(Register: ${item.register})` : "") }, $(".recbox", area), timer, result, { prep: 10, max: 40 });
  },
  async summarize_written_text(area, item, timer, result) {
    area.innerHTML = `<div class="passage" style="font-size:16px">${esc(item.passage)}</div>
      <textarea id="ans" style="margin-top:14px" placeholder="Type ONE sentence (5–75 words)."></textarea><div class="wc">Word count: <b id="wc">0</b></div>
      <div class="row"><button class="btn" id="submit">Submit</button></div>`;
    writingFlow("summarize_written_text", item, area, timer, result, 600);
  },
  async write_essay(area, item, timer, result) {
    area.innerHTML = `<div class="passage" style="font-size:17px">${esc(item.prompt)}</div>
      <textarea id="ans" style="margin-top:14px;min-height:340px" spellcheck="false" placeholder="Introduction → Body 1 → Body 2 → Conclusion (200–300 words). Leave a blank line between paragraphs."></textarea>
      <div class="wc">Word count: <b id="wc">0</b></div><div class="row"><button class="btn" id="submit">Submit</button></div>`;
    writingFlow("write_essay", item, area, timer, result, 1200);
  },
  async r_fib_dropdown(area, item, timer, result) {
    let i = 0;
    const html = esc(item.text).replace(/\{\{(\d+)\}\}/g, (_, n) => `<select class="blank" data-i="${n}"><option value=""></option>${item.blanks[n].options.map(o => `<option>${esc(o)}</option>`).join("")}</select>`);
    area.innerHTML = `<div class="passage">${html}</div><div class="row" style="margin-top:12px"><button class="btn" id="submit">Submit</button></div>`;
    readingTimer(timer, item.blanks.length * 60);
    $("#submit", area).onclick = () => {
      let s = 0; $$("select.blank", area).forEach(sel => { const b = item.blanks[sel.dataset.i]; const ok = sel.value === b.answer; s += ok; sel.style.background = ok ? "#e3f5ea" : "#fde7e8"; if (!ok) sel.insertAdjacentHTML("afterend", ` <b style="color:var(--ok)">(${esc(b.answer)})</b>`); });
      logObjective("r_fib_dropdown", item, s, item.blanks.length);
      objResult(result, s, item.blanks.length, item.blanks.map(b => b.why ? `<p>• <b>${esc(b.answer)}</b>: ${esc(b.why)}</p>` : "").join(""));
      $("#submit", area).disabled = true;
    };
  },
  async r_mcma(area, item, timer, result) {
    area.innerHTML = `<div class="passage" style="font-size:16px">${esc(item.passage)}</div><p><b>${esc(item.question)}</b></p>${mcqBlock(item, true)}`;
    readingTimer(timer, 150);
    $("#submit", area).onclick = () => { const r = markMcq(area, item, true); logObjective("r_mcma", item, r.score, r.max); objResult(result, r.score, r.max, explainBlock(item)); $("#submit", area).disabled = true; };
  },
  async r_mcsa(area, item, timer, result) {
    area.innerHTML = `<div class="passage" style="font-size:16px">${esc(item.passage)}</div><p><b>${esc(item.question)}</b></p>${mcqBlock(item, false)}`;
    readingTimer(timer, 120);
    $("#submit", area).onclick = () => { const r = markMcq(area, item, false); logObjective("r_mcsa", item, r.score, r.max); objResult(result, r.score, r.max, explainBlock(item)); $("#submit", area).disabled = true; };
  },
  async reorder(area, item, timer, result) {
    const ids = item.sentences.map((s, i) => i);
    let src = shuffle(ids); while (src.length > 1 && src.every((v, i) => v === i)) src = shuffle(ids);
    let tgt = [];
    const letter = i => String.fromCharCode(65 + src.concat(tgt).sort().indexOf(i));
    const draw = () => {
      area.innerHTML = `<div class="ro-wrap"><div class="ro-col" id="src"><h4>Source</h4>${src.map(i => `<div class="ro-item" data-i="${i}">${esc(item.sentences[i])}</div>`).join("")}</div>
        <div class="ro-col" id="tgt"><h4>Target</h4>${tgt.map((i, k) => `<div class="ro-item" data-i="${i}"><div class="row"><span style="flex:1">${esc(item.sentences[i])}</span><button class="btn small ghost" data-up="${k}">↑</button><button class="btn small ghost" data-down="${k}">↓</button></div></div>`).join("")}</div></div>
        <div class="row" style="margin-top:12px"><button class="btn" id="submit" ${tgt.length === ids.length ? "" : "disabled"}>Submit</button><span class="sub" style="margin:0">Tip: find the topic sentence first (no pronoun, no linking word), then look for pairs (this/these/however/for example).</span></div>`;
      $$("#src .ro-item", area).forEach(d => d.onclick = () => { const i = +d.dataset.i; src = src.filter(x => x !== i); tgt.push(i); draw(); });
      $$("#tgt .ro-item", area).forEach(d => d.ondblclick = () => { const i = +d.dataset.i; tgt = tgt.filter(x => x !== i); src.push(i); draw(); });
      $$("[data-up]", area).forEach(b => b.onclick = e => { e.stopPropagation(); const k = +b.dataset.up; if (k > 0) { [tgt[k - 1], tgt[k]] = [tgt[k], tgt[k - 1]]; draw(); } });
      $$("[data-down]", area).forEach(b => b.onclick = e => { e.stopPropagation(); const k = +b.dataset.down; if (k < tgt.length - 1) { [tgt[k + 1], tgt[k]] = [tgt[k], tgt[k + 1]]; draw(); } });
      const sb = $("#submit", area); if (sb) sb.onclick = () => {
        let s = 0; for (let k = 0; k < tgt.length - 1; k++) if (tgt[k + 1] === tgt[k] + 1) s++;
        logObjective("reorder", item, s, ids.length - 1);
        objResult(result, s, ids.length - 1, `<p><b>Correct order:</b></p><ol>${item.sentences.map(x => `<li>${esc(x)}</li>`).join("")}</ol>${explainBlock(item)}<p class="sub">Scoring: 1 point for every correct adjacent pair.</p>`);
      };
    };
    readingTimer(timer, 150); draw();
  },
  async r_fib_drag(area, item, timer, result) {
    const fill = Array(item.answers.length).fill(null); let sel = null;
    const words = shuffle(item.answers.concat(item.distractors));
    const draw = () => {
      const html = esc(item.text).replace(/\{\{(\d+)\}\}/g, (_, n) => `<span class="drop" data-i="${n}">${fill[n] ? esc(fill[n]) : "&nbsp;"}</span>`);
      area.innerHTML = `<div class="passage">${html}</div><div class="chips">${words.map(w => `<span class="chip ${sel === w ? "sel" : ""} ${fill.includes(w) ? "used" : ""}" data-w="${esc(w)}">${esc(w)}</span>`).join("")}</div>
        <div class="row" style="margin-top:12px"><button class="btn" id="submit">Submit</button></div>`;
      $$(".chip", area).forEach(c => c.onclick = () => { sel = c.dataset.w; draw(); });
      $$(".drop", area).forEach(d => d.onclick = () => { const i = +d.dataset.i; if (sel && !fill.includes(sel)) { fill[i] = sel; sel = null; } else fill[i] = null; draw(); });
      $("#submit", area).onclick = () => {
        let s = 0; $$(".drop", area).forEach(d => { const i = +d.dataset.i; const ok = fill[i] === item.answers[i]; s += ok; d.style.background = ok ? "#e3f5ea" : "#fde7e8"; if (!ok) d.insertAdjacentHTML("afterend", ` <b style="color:var(--ok)">(${esc(item.answers[i])})</b>`); });
        logObjective("r_fib_drag", item, s, item.answers.length); objResult(result, s, item.answers.length, explainBlock(item));
      };
    };
    readingTimer(timer, item.answers.length * 50); draw();
  },
  async summarize_spoken_text(area, item, timer, result) {
    area.innerHTML = `<div class="audiobox"></div>${notesBox()}<textarea id="ans" style="margin-top:12px;min-height:150px" placeholder="Write 50–70 words."></textarea><div class="wc">Word count: <b id="wc">0</b></div><div class="row"><button class="btn" id="submit">Submit</button></div>`;
    const tEnd = countdown(timer, 600);
    await playInBox($(".audiobox", area), itemAudioUrl(item, item.script), { countdown: 3, label: "Lecture" });
    writingFlow("summarize_spoken_text", item, area, null, result, 0, true);
    result.dataset.after = "1";
  },
  async l_mcma(area, item, timer, result) { await listenMcq("l_mcma", area, item, timer, result, true); },
  async l_mcsa(area, item, timer, result) { await listenMcq("l_mcsa", area, item, timer, result, false); },
  async hcs(area, item, timer, result) { await listenMcq("hcs", area, item, timer, result, false, true); },
  async smw(area, item, timer, result) {
    area.innerHTML = `<div class="audiobox"></div><p><b>Choose the option that best completes the recording.</b></p>${mcqBlock(item, false)}`;
    const url = itemAudioUrl(item, item.script);
    await playInBox($(".audiobox", area), url, { countdown: 3 }); await beep(1000, 700);
    $("#submit", area).onclick = () => { const r = markMcq(area, item, false); logObjective("smw", item, r.score, r.max); objResult(result, r.score, r.max, `<p><b>Full recording:</b> ${esc(item.script)} <u>${esc(item.options[item.answer])}</u></p>`); $("#submit", area).disabled = true; };
  },
  async l_fib(area, item, timer, result) {
    const words = item.script.split(/\s+/);
    const html = words.map((w, i) => item.blanks.includes(i) ? `<input class="blank" data-i="${i}" autocomplete="off" spellcheck="false">${esc(w.replace(/^[A-Za-z'’\-]+/, "").replace(/[A-Za-z'’\-]/g, ""))}` : esc(w)).join(" ");
    area.innerHTML = `<div class="audiobox"></div><div class="passage">${html}</div><div class="row" style="margin-top:12px"><button class="btn" id="submit">Submit</button></div>`;
    $("#submit", area).onclick = () => {
      let s = 0; $$("input.blank", area).forEach(inp => { const want = words[inp.dataset.i].replace(/[^A-Za-z'’\-]/g, ""); const ok = inp.value.trim().toLowerCase() === want.toLowerCase(); s += ok; inp.style.background = ok ? "#e3f5ea" : "#fde7e8"; if (!ok) inp.insertAdjacentHTML("afterend", ` <b style="color:var(--ok)">(${esc(want)})</b>`); });
      logObjective("l_fib", item, s, item.blanks.length); objResult(result, s, item.blanks.length, `<p class="sub">Every word must be spelled correctly. Type while you listen — write the first 2-3 letters if you are slow, then complete after the audio.</p>`);
      $("#submit", area).disabled = true;
    };
    await playInBox($(".audiobox", area), itemAudioUrl(item, item.script), { countdown: 5 });
  },
  async hiw(area, item, timer, result) {
    const shown = item.script.split(/\s+/); item.changes.forEach(c => shown[c.i] = c.shown);
    area.innerHTML = `<div class="audiobox"></div><div class="passage hiw">${shown.map((w, i) => `<span data-i="${i}">${esc(w)}</span>`).join(" ")}</div><div class="row" style="margin-top:12px"><button class="btn" id="submit">Submit</button></div>`;
    $$(".hiw span", area).forEach(s => s.onclick = () => s.classList.toggle("on"));
    $("#submit", area).onclick = () => {
      const wrongIdx = item.changes.map(c => c.i); let s = 0;
      $$(".hiw span", area).forEach(sp => { const i = +sp.dataset.i, on = sp.classList.contains("on"), bad = wrongIdx.includes(i);
        if (on && bad) { s++; sp.className = "right"; } else if (on && !bad) { s--; sp.className = "wrong"; } else if (bad) { sp.className = "missed"; sp.title = "Speaker said: " + item.script.split(/\s+/)[i]; } });
      s = Math.max(0, s);
      logObjective("hiw", item, s, wrongIdx.length);
      objResult(result, s, wrongIdx.length, `<p>Speaker actually said: ${item.changes.map(c => `<b>${esc(item.script.split(/\s+/)[c.i])}</b> (not “${esc(c.shown)}”)`).join(", ")}</p><p class="sub">Follow the text with your mouse pointer while listening and click immediately when a word sounds different.</p>`);
      $("#submit", area).disabled = true;
    };
    await playInBox($(".audiobox", area), itemAudioUrl(item, item.script), { countdown: 7 });
  },
  async write_from_dictation(area, item, timer, result) {
    area.innerHTML = `<div class="audiobox"></div><textarea id="ans" style="min-height:70px" spellcheck="false" placeholder="Type the sentence exactly."></textarea><div class="row" style="margin-top:10px"><button class="btn" id="submit">Submit</button></div>`;
    $("#submit", area).onclick = async () => {
      const text = $("#ans", area).value; $("#submit", area).disabled = true;
      const res = await API.post("/api/write", { task: "write_from_dictation", item, text });
      result.innerHTML = `<div class="card results"><div class="scores">${scoreBox("Words correct", res.score, res.max, true)}${scoreBox("Estimated (10–90)", res.estimate90)}</div>
        <div class="words">${res.rows.map(r => `<span class="w ${r.ok ? "ok" : "misheard"}" data-say="${esc(r.word)}" title="${r.ok ? "" : "you typed: " + esc(r.typed || "-")}">${r.ok ? "" : `<span class="heard">${esc(r.typed || "—")}</span>`}${esc(r.word)}</span>`).join(" ")}</div>
        ${(res.tips || []).map(t => `<p><span class="pill warn">Check</span> ${esc(t)}</p>`).join("")}
        <p><b>Sentence:</b> ${esc(item.text)} <button class="btn small ghost" data-play="${esc(item.text)}">▶ Listen again</button></p>
        <p class="sub">Each correct word = 1 point, no penalty for wrong words — so always write something for every word you heard. Check plurals (-s), past tense (-ed) and capital letter + full stop.</p></div>`;
      wireResultButtons(result);
    };
    await playInBox($(".audiobox", area), itemAudioUrl(item, item.text), { countdown: 5 });
    $("#ans", area).focus();
  },
};

async function listenMcq(task, area, item, timer, result, multi, summaries = false) {
  area.innerHTML = `<div class="audiobox"></div>${item.question ? `<p><b>${esc(item.question)}</b></p>` : ""}${mcqBlock(item, multi)}`;
  $("#submit", area).onclick = () => { const r = markMcq(area, item, multi); logObjective(task, item, r.score, r.max); objResult(result, r.score, r.max, `${explainBlock(item)}<details><summary>Transcript</summary><p>${esc(item.script)}</p></details>`); $("#submit", area).disabled = true; };
  await playInBox($(".audiobox", area), itemAudioUrl(item, item.script), { countdown: summaries ? 10 : 7 });
}

function readingTimer(timer, seconds) { countdown(timer, seconds); }

function writingFlow(task, item, area, timer, result, seconds, noTimer) {
  const ta = $("#ans", area), wc = $("#wc", area);
  ta.oninput = () => wc.textContent = wordCount(ta.value);
  if (!noTimer && timer) countdown(timer, seconds).then(done => { if (done && !$("#submit", area).disabled) { toast("Time is up — submitting."); $("#submit", area).click(); } });
  $("#submit", area).onclick = async () => {
    const text = ta.value.trim(); if (!text) return toast("Type your answer first.");
    $("#submit", area).disabled = true; cancelTimerOnly();
    result.innerHTML = `<div class="card"><span class="spinner"></span>Checking your writing with the local AI examiner… (about 20–60 seconds)</div>`;
    try { const res = await API.post("/api/write", { task, item, text }); renderWritingResult(result, res, task); }
    catch (e) { result.innerHTML = `<div class="card">Error: ${esc(e.message)}</div>`; $("#submit", area).disabled = false; }
    if (task === "summarize_spoken_text") result.insertAdjacentHTML("beforeend", `<div class="card"><b>Lecture transcript:</b> ${esc(item.script)}</div>`);
    if (task === "summarize_written_text" && item.sample) result.insertAdjacentHTML("beforeend", `<div class="card model"><b>Teacher-style model answer:</b> ${esc(item.sample)}</div>`);
  };
}
function cancelTimerOnly() { RUN++; }
