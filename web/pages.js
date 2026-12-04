/* PTE Master — pages & router */
const SKILL_OF = {
  read_aloud: ["Speaking", "Reading"], repeat_sentence: ["Speaking", "Listening"], describe_image: ["Speaking"], retell_lecture: ["Speaking", "Listening"],
  answer_short_question: ["Speaking", "Listening"], summarize_group_discussion: ["Speaking", "Listening"], respond_to_situation: ["Speaking"],
  summarize_written_text: ["Writing", "Reading"], write_essay: ["Writing"], r_fib_dropdown: ["Reading", "Writing"], r_mcma: ["Reading"], reorder: ["Reading"],
  r_fib_drag: ["Reading"], r_mcsa: ["Reading"], summarize_spoken_text: ["Listening", "Writing"], l_mcma: ["Listening"], l_fib: ["Listening", "Writing"],
  hcs: ["Listening", "Reading"], l_mcsa: ["Listening"], smw: ["Listening"], hiw: ["Listening", "Reading"], write_from_dictation: ["Listening", "Writing"],
  pron_drill: ["Speaking"], shadowing: ["Speaking"],
};
const PAGES = {};

/* ---------------- Today ---------------- */
/* merge the two meal times into a day's schedule by time; meals get index -1 (not checklist items) */
function withMeals(blocks) {
  const rows = blocks.map((b, i) => [b, i]);
  if (!blocks.every(b => /^\d\d:\d\d/.test(b.time || ""))) return rows;
  (STATE.plan.meals || []).forEach(m => rows.push([m, -1]));
  return rows.sort((a, b) => a[0].time.localeCompare(b[0].time));
}
PAGES.home = async (main) => {
  const p = await refreshProgress();
  const plan = STATE.plan;
  if (!p.start_date) {
    main.innerHTML = `<h2>Welcome! Let's get you exam-ready in 30 days.</h2><p class="sub">This app follows your 30-day plan and checks your speaking like the PTE computer does.</p>
      <div class="card"><h3 style="margin-top:0">When do you start Day 1?</h3><div class="row"><input type="date" id="sd" value="${today()}" style="max-width:220px" class="blank"><button class="btn" id="go">Start my 30 days</button></div>
      <p class="sub" style="margin-top:12px">Before you start: allow the microphone when asked, use a headset with a microphone if you can, and sit in a quiet room.</p></div>`;
    $("#go").onclick = async () => { await API.post("/api/progress", { start_date: $("#sd").value }); route(); };
    return;
  }
  const dayN = Math.min(30, Math.max(1, Math.floor((new Date(today()) - new Date(p.start_date)) / 86400000) + 1));
  const day = plan.days[dayN - 1] || plan.days[0];
  const done = (p.plan_done[dayN] || []);
  const todays = p.attempts.filter(a => a.date === today());
  const bySkill = skillAverages(p.attempts.filter(a => (Date.now() / 1000 - a.ts) < 7 * 86400));
  main.innerHTML = `<div class="row"><div><h2>Day ${dayN} of 30 — ${esc(day.title)}</h2><p class="sub">${esc(day.focus || "")}</p></div><span class="spacer"></span>
      <div class="kpi" style="text-align:right"><div class="big-num">${todays.length}</div><div class="k">attempts today</div></div></div>
    <div class="grid g4">${["Speaking", "Writing", "Reading", "Listening"].map(s => `<div class="card kpi"><div class="k">${s} (last 7 days)</div><div class="big-num" style="font-size:30px">${bySkill[s] ? Math.round(bySkill[s]) : "–"}</div></div>`).join("")}</div>
    <div class="card"><h3 style="margin-top:0">Today's schedule</h3><div class="blocks">${withMeals(day.blocks || []).map(([b, i]) => i < 0 ? `
      <div class="block meal"><div class="time">${esc(b.time)}</div><div><b>${esc(b.what)}</b>${b.detail ? ` — ${esc(b.detail)}` : ""}</div></div>` : `
      <div class="block"><div class="time">${esc(b.time)}</div><div><label class="check ${done.includes(i) ? "done" : ""}"><input type="checkbox" data-i="${i}" ${done.includes(i) ? "checked" : ""}><span><b>${esc(b.what)}</b>${b.detail ? ` — ${esc(b.detail)}` : ""}</span></label>
      ${b.task ? `<button class="btn small ghost" data-open="${b.task}">Open ${esc(TASK[b.task]?.name || b.task)}</button>` : ""}${b.page ? `<button class="btn small ghost" data-page="${b.page}">Open</button>` : ""}</div></div>`).join("")}</div></div>
    ${day.tips ? `<div class="card"><h3 style="margin-top:0">Today's key technique</h3>${day.tips.map(t => `<p>• ${esc(t)}</p>`).join("")}</div>` : ""}
    <div class="row"><button class="btn ghost small" id="reset">Change start date</button></div>`;
  $$("input[type=checkbox][data-i]", main).forEach(c => c.onchange = async () => {
    const pd = { ...p.plan_done }; const s = new Set(pd[dayN] || []); c.checked ? s.add(+c.dataset.i) : s.delete(+c.dataset.i); pd[dayN] = [...s];
    await API.post("/api/progress", { plan_done: pd }); c.closest(".check").classList.toggle("done", c.checked);
  });
  $$("[data-open]", main).forEach(b => b.onclick = () => location.hash = "#/task/" + b.dataset.open);
  $$("[data-page]", main).forEach(b => b.onclick = () => location.hash = "#/" + b.dataset.page);
  $("#reset").onclick = async () => { await API.post("/api/progress", { start_date: null }); route(); };
};
function skillAverages(atts) {
  const acc = {};
  atts.forEach(a => { if (typeof a.score !== "number") return; (SKILL_OF[a.task] || []).forEach(s => { acc[s] = acc[s] || []; acc[s].push(a.score); }); });
  return Object.fromEntries(Object.entries(acc).map(([k, v]) => [k, v.reduce((x, y) => x + y, 0) / v.length]));
}

/* ---------------- Plan ---------------- */
PAGES.plan = async (main) => {
  const p = await refreshProgress();
  const dayN = p.start_date ? Math.floor((new Date(today()) - new Date(p.start_date)) / 86400000) + 1 : 0;
  main.innerHTML = `<h2>Your 30-Day Plan</h2><p class="sub">${esc(STATE.plan.intro || "")}</p>
    ${STATE.plan.daily_template ? `<div class="card"><h3 style="margin-top:0">Daily time table (every day)</h3><div class="blocks">${STATE.plan.daily_template.map(b => `<div class="block"><div class="time">${esc(b.time)}</div><div><b>${esc(b.what)}</b> ${esc(b.detail || "")}</div></div>`).join("")}</div></div>` : ""}
    <div class="card" style="padding:0">${STATE.plan.days.map((d, i) => { const n = i + 1; const dn = (p.plan_done[n] || []).length; const all = (d.blocks || []).length;
      return `<div class="day ${n === dayN ? "today" : ""} ${all && dn >= all ? "done" : ""}"><div class="n">Day ${n}${all && dn >= all ? " ✔" : ""}</div><div><b>${esc(d.title)}</b> <span class="sub">— ${esc(d.focus || "")}</span><br><span style="font-size:14px">${(d.blocks || []).map(b => esc(b.what)).join(" · ")}</span></div></div>`; }).join("")}</div>`;
};

/* ---------------- Practice grid ---------------- */
PAGES.practice = async (main) => {
  const p = await refreshProgress();
  const best = {}; p.attempts.forEach(a => { if (typeof a.score === "number") best[a.task] = Math.max(best[a.task] || 0, a.score); });
  const cnt = {}; p.attempts.forEach(a => cnt[a.task] = (cnt[a.task] || 0) + 1);
  main.innerHTML = `<h2>Practice — all 22 question types</h2><p class="sub">Same order, timings and rules as the real PTE Academic (2025+ format, including Summarize Group Discussion and Respond to a Situation).</p>` +
    ["Speaking", "Writing", "Reading", "Listening"].map(sec => `<div class="section-title">${sec}</div><div class="grid g3">${TASKS.filter(t => t.sec === sec).map(t => `
      <div class="tile" data-k="${t.key}">${best[t.key] ? `<span class="best">best ${best[t.key]}</span>` : ""}<b>${t.name}</b><span>${(STATE.bank[t.key] || []).length} items${t.gen ? " + unlimited AI" : ""} · done ${cnt[t.key] || 0}×</span></div>`).join("")}</div>`).join("");
  $$(".tile", main).forEach(t => t.onclick = () => location.hash = "#/task/" + t.dataset.k);
};

/* ---------------- Pronunciation Lab ---------------- */
const LAB = [
  { id: "v_w", name: "V vs W vs B", why: "Nepali has one sound between V and W, so 'very' can sound like 'wery' or 'bery'. The computer then hears the wrong word.",
    mouth: "V: top teeth gently on the lower lip, then push voice through — you should feel a buzz on your lip. W: NO teeth — round your lips like a kiss ('oo'), then open. B: both lips close and pop.",
    words: ["very", "vine", "west", "wine", "vest", "best", "vote", "boat", "village", "wonder", "evidence", "development", "however", "available", "environment", "variety", "woman", "vowel", "invest", "awareness"],
    sentences: ["We visited a very old village in the west.", "Various views were voiced about the new vaccine.", "The woman will invest in a wide variety of ventures."] },
  { id: "th", name: "TH (think / this)", why: "Saying 'think' as 'tink' or 'this' as 'dis' changes the word for the computer.",
    mouth: "Put the tip of your tongue lightly between your teeth. For 'think', just blow air (no voice). For 'this', add voice (buzz).",
    words: ["think", "three", "through", "thousand", "method", "theory", "growth", "both", "this", "that", "there", "although", "other", "whether", "therefore", "health", "wealth", "thirteen", "thirty", "author"],
    sentences: ["They think the three theories are both worth testing.", "Although the method is new, there is growth in other areas.", "Thirty thousand authors gathered there."] },
  { id: "z_j", name: "Z vs J vs S", why: "'Zero' as 'jero' or 'is' as 'iss' — the buzz of Z is often lost.",
    mouth: "Z is S with voice: keep your tongue behind the top teeth, let air hiss, then turn on your voice — 'zzzz' like a bee. Do not touch the roof of your mouth (that makes J).",
    words: ["zero", "zone", "zoo", "size", "realize", "organization", "visit", "reason", "busy", "lazy", "result", "position", "design", "because", "is", "was", "has", "examples", "causes", "analysis"],
    sentences: ["The organization realized the size of the zone was zero.", "There is a reason the results were surprising.", "Visitors were busy because of the design."] },
  { id: "sh_s", name: "SH vs S", why: "'She sells' — mixing SH and S changes words ('sip/ship', 'save/shave').",
    mouth: "SH: push your lips forward (like 'shh!' to a child) and pull the tongue back a little. S: smile, tongue near the top teeth.",
    words: ["she", "see", "ship", "sip", "shell", "sell", "show", "so", "fashion", "nation", "decision", "pressure", "issue", "social", "special", "station", "sure", "machine", "efficient", "sustain"],
    sentences: ["She is sure the social issue needs special attention.", "The nation made a decision under pressure.", "Efficient machines sustain the station."] },
  { id: "f_p", name: "F vs P (PH)", why: "'Fine' can sound like 'pine' or 'phine'.",
    mouth: "F: top teeth on lower lip, blow air with NO voice. P: both lips closed, then a pop of air.",
    words: ["fine", "pine", "fast", "past", "fact", "pact", "full", "pull", "effect", "profit", "physical", "phase", "photograph", "office", "affect", "focus", "perform", "fifty", "prefer", "philosophy"],
    sentences: ["The physical effects were felt fifty years later.", "Profit fell fast in the final phase.", "Photographs prefer focus on faces."] },
  { id: "short_long", name: "Short i vs long ee", why: "'Ship/sheep', 'live/leave', 'fill/feel' — vowel length changes the word.",
    mouth: "Short i (ship): relaxed mouth, very short. Long ee (sheep): smile wide, make it longer.",
    words: ["ship", "sheep", "live", "leave", "fill", "feel", "sit", "seat", "bit", "beat", "still", "steal", "rich", "reach", "it", "eat", "is", "ease", "will", "wheel"],
    sentences: ["Please leave the seat if you live near the ship.", "We feel it is easy to reach the rich region.", "Fill the bin with these green leaves."] },
  { id: "endings", name: "Word endings: -s, -ed, -t, -d", why: "Dropping final sounds changes grammar: 'increase' vs 'increased', 'result' vs 'results'. PTE counts each word.",
    mouth: "Finish every word. -ed after t/d = /id/ (wanted). After voiceless sounds = /t/ (worked, increased). Otherwise /d/ (played, changed). -s: hiss or buzz clearly at the end.",
    words: ["increased", "developed", "changed", "wanted", "decided", "worked", "results", "students", "years", "countries", "costs", "tests", "asked", "helped", "used", "based", "most", "world", "first", "old"],
    sentences: ["The students asked for the results of the tests.", "Costs increased in most countries last year.", "The researchers developed and tested new methods."] },
  { id: "clusters", name: "Consonant clusters (no extra vowel)", why: "Adding a vowel ('istation', 'sukool', 'filim') adds an extra word sound for the computer.",
    mouth: "Start directly with the S — do not say 'i' before it. Keep the consonants together: st-, sp-, str-, sk-, -lm, -sts.",
    words: ["station", "school", "study", "student", "strategy", "structure", "spring", "speak", "skill", "screen", "film", "street", "specific", "statistics", "strong", "smart", "space", "scheme", "split", "spread"],
    sentences: ["Students study specific strategies at school.", "Strong structures spread across the street.", "Statistics show smart scheme skills."] },
  { id: "stress", name: "Word stress (long words)", why: "Wrong stress makes long words unrecognisable. Say the stressed syllable LOUDER and LONGER.",
    mouth: "Stressed syllable in CAPITALS: de-VEL-op-ment, en-VI-ron-ment, ECO-nomy → e-CON-o-my, e-co-NOM-ic, PHO-to-graph → pho-TOG-ra-phy, tech-NOL-o-gy, pop-u-LA-tion, sig-NIF-i-cant, ac-a-DEM-ic, u-ni-VER-si-ty.",
    words: ["development", "environment", "economy", "economic", "photograph", "photography", "technology", "population", "significant", "academic", "university", "particularly", "comfortable", "vegetable", "interesting", "temperature", "communication", "responsibility", "infrastructure", "opportunity"],
    sentences: ["Technology is particularly significant for economic development.", "The university offers academic opportunities to the population.", "Communication infrastructure is a public responsibility."] },
  { id: "schwa", name: "Weak forms & linking (natural rhythm)", why: "Natural English reduces small words: 'a', 'the', 'of', 'to', 'and' become short /ə/. Saying every word equally loud sounds robotic and hurts fluency.",
    mouth: "Make content words (nouns, verbs, numbers) strong; make small words quick and soft. Link a consonant to the next vowel: 'an_apple', 'one_of_the', 'pick_it_up'.",
    words: ["a lot of", "one of the", "in front of", "as well as", "at the end of", "it is important to", "there are a number of", "on the other hand", "as a result", "in terms of"],
    sentences: ["One of the most important parts of the process is at the end of the year.", "As a result, a number of students went to the library.", "On the other hand, there are a lot of advantages as well."] },
];
PAGES.lab = async (main, arg) => {
  const p = await refreshProgress();
  const weak = Object.entries(p.weak_words || {}).sort((a, b) => b[1] - a[1]).slice(0, 40);
  if (!arg) {
    main.innerHTML = `<h2>Pronunciation Lab</h2><p class="sub">Fix the exact problem you described: you say one word and the computer hears another. Each drill: listen → say it → see what the computer heard.</p>
      ${weak.length ? `<div class="card"><h3 style="margin-top:0">Your problem words (the computer misheard these in your practice)</h3><div class="lab-words">${weak.map(([w, n]) => `<span class="lab-word badw" data-w="${esc(w)}">${esc(w)} <small>×${n}</small></span>`).join("")}</div><p class="sub" style="margin-top:8px">Click a word to drill it.</p></div>` : ""}
      <div class="grid g2">${LAB.map(g => `<div class="tile" data-g="${g.id}"><b>${esc(g.name)}</b><span>${esc(g.why)}</span></div>`).join("")}</div>`;
    $$(".tile", main).forEach(t => t.onclick = () => location.hash = "#/lab/" + t.dataset.g);
    $$("[data-w]", main).forEach(t => t.onclick = () => drillWord(main, t.dataset.w));
    return;
  }
  const g = LAB.find(x => x.id === arg);
  main.innerHTML = `<div class="row"><a href="#/lab">← Lab</a></div><h2>${esc(g.name)}</h2><p class="sub">${esc(g.why)}</p>
    <div class="mouth"><b>Mouth position:</b> ${esc(g.mouth)}</div>
    <div class="card"><h3 style="margin-top:0">Words — click to practise</h3><div class="lab-words">${g.words.map(w => `<span class="lab-word" data-w="${esc(w)}">${esc(w)}</span>`).join("")}</div></div>
    <div class="card"><h3 style="margin-top:0">Sentences</h3>${g.sentences.map(s => `<p class="row"><span style="flex:1;font-size:17px">${esc(s)}</span><button class="btn small ghost" data-s="${esc(s)}">Practise</button></p>`).join("")}</div>
    <div id="drill"></div>`;
  $$("[data-w]", main).forEach(t => t.onclick = () => drillWord($("#drill", main), t.dataset.w, t));
  $$("[data-s]", main).forEach(b => b.onclick = () => drillWord($("#drill", main), b.dataset.s));
};
async function drillWord(container, text, chip) {
  cancelAll();
  container.innerHTML = `<div class="card"><h3 style="margin-top:0">Say: “${esc(text)}”</h3>
    <div class="row"><button class="btn small ghost" id="l1">▶ Listen</button><button class="btn small ghost" id="l2">▶ Listen slowly</button><button class="btn small" id="go">🎙 Record</button></div>
    <div class="recbox" style="display:none"></div><div id="dres"></div></div>`;
  container.scrollIntoView({ behavior: "smooth", block: "nearest" });
  $("#l1", container).onclick = () => playOnce(ttsUrl(text, "af_heart", 1));
  $("#l2", container).onclick = () => playOnce(ttsUrl(text, "af_heart", 0.75));
  $("#go", container).onclick = async () => {
    const box = $(".recbox", container); box.style.display = ""; const strict = STATE.strict; STATE.strict = true;
    const rec = new ExamRecorder(box, { prep: 0, max: Math.max(4, text.split(" ").length * 0.8 + 3), label: "Your try" });
    const out = await rec.run(); STATE.strict = strict; if (!out) return;
    const r = $("#dres", container); r.innerHTML = `<span class="spinner"></span>Listening…`;
    const res = await sendSpeech("pron_drill", { text }, out.blob);
    const allOk = res.rows && res.rows.every(x => x.status === "ok");
    r.innerHTML = `<p style="font-size:20px">${allOk ? "✅" : "❌"} Computer heard: <b>${esc(res.transcript || "(nothing)")}</b></p>
      <div class="words">${(res.rows || []).map(x => `<span class="w ${x.status}">${x.status === "misheard" ? `<span class="heard">${esc(x.heard)}</span>` : ""}${esc(x.word)}</span>`).join(" ")}</div>
      ${(res.rows || []).filter(x => x.tips).map(x => `<p>• <b>${esc(x.word)}</b>: ${x.tips.map(esc).join(" ")}</p>`).join("")}
      <p class="sub">${allOk ? "Great — now say it 3 more times at normal speed, then use it inside a sentence." : "Listen slowly, copy the mouth position, then try again. Repeat until you get ✅ three times in a row."}</p>`;
    if (chip) chip.classList.toggle("good", allOk), chip.classList.toggle("badw", !allOk);
  };
}

/* ---------------- Shadowing ---------------- */
PAGES.shadow = async (main) => {
  const pool = [...(STATE.bank.repeat_sentence || []), ...(STATE.bank.write_from_dictation || [])];
  let i = Math.floor(Math.random() * pool.length);
  const draw = () => {
    cancelAll(); const it = pool[i % pool.length];
    main.innerHTML = `<h2>Shadowing</h2><p class="sub">Listen to a native speaker, then copy the SAME rhythm, stress and speed. This is the fastest way to sound clear and natural. Do 15 minutes every day.</p>
      <div class="card"><p class="passage">${esc(it.text)}</p>
      <div class="row"><button class="btn small ghost" id="a">▶ Listen (normal)</button><button class="btn small ghost" id="b">▶ Listen (slow)</button><button class="btn small ghost" id="c">▶ British voice</button><button class="btn small" id="go">🎙 Shadow it</button><span class="spacer"></span><button class="btn small ghost" id="n">Next sentence →</button></div>
      <div class="recbox" style="display:none"></div></div><div id="result"></div>`;
    $("#a").onclick = () => playOnce(ttsUrl(it.text)); $("#b").onclick = () => playOnce(ttsUrl(it.text, "af_heart", 0.8)); $("#c").onclick = () => playOnce(ttsUrl(it.text, "bm_george"));
    $("#n").onclick = () => { i++; draw(); };
    $("#go").onclick = async () => {
      const box = $(".recbox", main); box.style.display = "";
      const rec = new ExamRecorder(box, { prep: 0, max: 15, label: "Your shadowing" }); const out = await rec.run(); if (!out) return;
      $("#result").innerHTML = `<div class="card"><span class="spinner"></span>Checking…</div>`;
      const res = await sendSpeech("shadowing", it, out.blob); renderSpeakingResult($("#result"), res, it);
    };
  };
  draw();
};

/* ---------------- Grammar coach ---------------- */
PAGES.grammar = async (main) => {
  main.innerHTML = `<h2>Grammar Coach</h2><p class="sub">Type any English — a sentence you want to say, an essay paragraph, a message. The local AI corrects it and explains each rule simply.</p>
    <div class="card"><textarea id="g" style="min-height:160px" placeholder="Example: Yesterday I go to university and I meet my friend who are studying the engineering."></textarea>
    <div class="row" style="margin-top:10px"><button class="btn" id="go">Check my grammar</button><button class="btn ghost" id="say">▶ Hear the corrected version</button></div></div><div id="gr"></div>
    ${STATE.guide.grammar ? `<div class="card guide"><h3 style="margin-top:0">Grammar rules for PTE</h3>${STATE.guide.grammar.map(g => `<h4>${esc(g.title)}</h4>${g.points.map(p => `<p>• ${esc(p)}</p>`).join("")}`).join("")}</div>` : ""}`;
  let corrected = "";
  $("#go").onclick = async () => {
    const t = $("#g").value.trim(); if (!t) return; $("#gr").innerHTML = `<div class="card"><span class="spinner"></span>Checking…</div>`;
    try { const r = await API.post("/api/grammar", { text: t }); corrected = r.corrected || "";
      $("#gr").innerHTML = `<div class="card"><h3 style="margin-top:0">Corrected</h3><div class="model">${esc(r.corrected)}</div>${renderFixes(r.errors)}<p>${r.level ? `<span class="pill">Level ${esc(r.level)}</span> ` : ""}${esc(r.tip || "")}</p></div>`;
    } catch (e) { $("#gr").innerHTML = `<div class="card">AI not available: ${esc(e.message)}</div>`; }
  };
  $("#say").onclick = () => corrected && playOnce(ttsUrl(corrected));
};

/* ---------------- Mock test ---------------- */
const MOCK_FULL = [
  ["read_aloud", 3], ["repeat_sentence", 4], ["describe_image", 2], ["retell_lecture", 1], ["answer_short_question", 3], ["summarize_group_discussion", 1], ["respond_to_situation", 1],
  ["summarize_written_text", 1], ["write_essay", 1],
  ["r_fib_dropdown", 2], ["r_mcma", 1], ["reorder", 2], ["r_fib_drag", 2], ["r_mcsa", 1],
  ["summarize_spoken_text", 1], ["l_mcma", 1], ["l_fib", 1], ["hcs", 1], ["l_mcsa", 1], ["smw", 1], ["hiw", 1], ["write_from_dictation", 3],
];
const MOCK_SPEAK = [["read_aloud", 3], ["repeat_sentence", 5], ["describe_image", 2], ["retell_lecture", 1], ["answer_short_question", 3], ["summarize_group_discussion", 1], ["respond_to_situation", 2]];
PAGES.mock = async (main) => {
  main.innerHTML = `<h2>Mock Test</h2><p class="sub">Tasks run one after another in the real exam order with real timings. Your score report appears at the end.</p>
    <div class="grid g2"><div class="tile" id="m1"><b>Mini mock — Speaking only (~20 min)</b><span>${MOCK_SPEAK.map(([k, n]) => `${TASK[k].name} ×${n}`).join(", ")}</span></div>
    <div class="tile" id="m2"><b>Full-format mock (~75 min)</b><span>All 22 task types, fewer items than the real test.</span></div></div>`;
  $("#m1").onclick = () => runMock(MOCK_SPEAK); $("#m2").onclick = () => runMock(MOCK_FULL);
};
async function runMock(spec) {
  const seq = []; spec.forEach(([k, n]) => { const pool = shuffle(STATE.bank[k] || []); for (let i = 0; i < n && i < pool.length; i++) seq.push([k, pool[i]]); });
  const t0 = Date.now() / 1000; let i = 0;
  const step = async () => {
    if (i >= seq.length) return mockReport(t0);
    const [k, item] = seq[i];
    await openTask(k, (STATE.bank[k] || []).indexOf(item));
    const bar = h(`<div class="card row" style="margin-top:10px"><b>Mock test: question ${i + 1} of ${seq.length}</b><span class="spacer"></span><button class="btn" id="mnext">${i + 1 < seq.length ? "Next question →" : "Finish & see report"}</button></div>`);
    $("#main").prepend(bar); $("#mnext").onclick = () => { i++; step(); };
  };
  step();
}
// Approximate share of each skill that every task type feeds (integrated scoring, 2025 format).
// Built from teacher score guides; Pearson does not publish exact weights, so treat as estimates.
const SKILL_WEIGHT = {
  read_aloud: { Speaking: .13, Reading: .22 }, repeat_sentence: { Speaking: .16, Listening: .20 }, describe_image: { Speaking: .29 },
  retell_lecture: { Speaking: .10, Listening: .10 }, answer_short_question: { Speaking: .03, Listening: .06 },
  summarize_group_discussion: { Speaking: .18, Listening: .16 }, respond_to_situation: { Speaking: .11 },
  summarize_written_text: { Writing: .18, Reading: .08 }, write_essay: { Writing: .27 }, r_fib_dropdown: { Reading: .28, Writing: .17 },
  r_mcma: { Reading: .04 }, reorder: { Reading: .08 }, r_fib_drag: { Reading: .16 }, r_mcsa: { Reading: .02 },
  summarize_spoken_text: { Listening: .08, Writing: .11 }, l_mcma: { Listening: .03 }, l_fib: { Listening: .08, Writing: .07 },
  hcs: { Listening: .02, Reading: .02 }, l_mcsa: { Listening: .02 }, smw: { Listening: .02 }, hiw: { Listening: .08, Reading: .10 },
  write_from_dictation: { Listening: .15, Writing: .20 },
};
function examScores(atts) {
  const acc = {}; // skill -> {sum, w}
  const byTask = {};
  atts.forEach(a => { if (typeof a.score !== "number" || !SKILL_WEIGHT[a.task]) return; (byTask[a.task] = byTask[a.task] || []).push(a.score); });
  Object.entries(byTask).forEach(([t, arr]) => {
    const avg = arr.reduce((x, y) => x + y, 0) / arr.length;
    Object.entries(SKILL_WEIGHT[t]).forEach(([sk, w]) => { acc[sk] = acc[sk] || { sum: 0, w: 0 }; acc[sk].sum += w * avg; acc[sk].w += w; });
  });
  const skills = {}; ["Speaking", "Writing", "Reading", "Listening"].forEach(sk => { if (acc[sk]) skills[sk] = Math.round(Math.max(10, Math.min(90, acc[sk].sum / acc[sk].w))); });
  const vals = Object.values(skills);
  const overall = vals.length ? Math.round(vals.reduce((x, y) => x + y, 0) / vals.length) : null;
  const tasks = Object.entries(byTask).map(([t, arr]) => ({ t, avg: Math.round(arr.reduce((x, y) => x + y, 0) / arr.length), n: arr.length,
    impact: Object.values(SKILL_WEIGHT[t]).reduce((x, y) => x + y, 0) })).sort((a, b) => (a.avg - 90) * a.impact - (b.avg - 90) * b.impact);
  return { skills, overall, tasks };
}
function scoreReportHTML(title, R, note) {
  const band = v => v >= 79 ? "Expert (C2)" : v >= 65 ? "Very good (C1)" : v >= 50 ? "Good (B2)" : v >= 36 ? "Fair (B1)" : "Basic";
  return `<h2>${esc(title)}</h2><p class="sub">${esc(note || "Laid out like the official PTE Academic score report.")}</p>
    <div class="card"><div class="row" style="gap:34px;align-items:center">
      <div class="overall-ring" style="--p:${R.overall ? (R.overall - 10) / 80 * 100 : 0}"><span>${R.overall ?? "–"}<small>OVERALL</small></span></div>
      <div style="flex:1;min-width:300px"><h3 style="margin:0 0 4px">Communicative skills</h3><p class="sub" style="margin:0 0 10px">${R.overall ? band(R.overall) + " · scale 10–90" : "Do some questions first"}</p>
        <div class="skillbars">${["Listening", "Reading", "Speaking", "Writing"].map(sk => `<div class="skillbar"><span>${sk}</span><div class="track"><i style="width:${R.skills[sk] ? (R.skills[sk] - 10) / 80 * 100 : 0}%"></i></div><span>${R.skills[sk] ?? "–"}</span></div>`).join("")}</div></div></div></div>
    <div class="card"><h3 style="margin-top:0">Where you lose the most points</h3><p class="sub">Tasks are sorted by how much they pull your skill scores down (low score × high weight). Practise from the top.</p>
      <table class="hist"><tr><th>Question type</th><th>Your average</th><th>Questions</th><th>Feeds</th></tr>${R.tasks.map(x => `<tr><td><a href="#/task/${x.t}">${esc(TASK[x.t]?.name || x.t)}</a></td><td><b>${x.avg}</b></td><td>${x.n}</td><td>${Object.keys(SKILL_WEIGHT[x.t]).join(" + ")}</td></tr>`).join("")}</table>
      <p class="sub" style="margin-top:10px;font-size:13px">Estimate only: built from your answers in this app with approximate task weights. Real Pearson scores can differ.</p></div>`;
}
async function mockReport(t0) {
  cancelAll(); const p = await refreshProgress(); const atts = p.attempts.filter(a => a.ts >= t0);
  $("#main").innerHTML = scoreReportHTML("Mock test score report", examScores(atts));
}

/* ---------------- Guide ---------------- */
PAGES.guide = async (main, arg) => {
  const G = STATE.guide;
  if (!G.tasks) { main.innerHTML = `<h2>Techniques & Templates</h2><div class="card">The guide is being prepared.</div>`; return; }
  if (!arg) {
    main.innerHTML = `<h2>Techniques & Templates</h2><p class="sub">${esc(G.intro || "Methods from experienced PTE teachers, merged per task.")}</p>
      ${G.general ? `<div class="card guide"><h3 style="margin-top:0">Most important rules</h3>${G.general.map(x => `<p>• ${esc(x)}</p>`).join("")}</div>` : ""}
      <div class="grid g3">${G.tasks.map((t, i) => `<div class="tile" data-i="${i}"><b>${esc(t.name)}</b><span>${esc(t.summary || "")}</span></div>`).join("")}</div>`;
    $$(".tile", main).forEach(t => t.onclick = () => location.hash = "#/guide/" + t.dataset.i);
    return;
  }
  const t = G.tasks[+arg];
  main.innerHTML = `<div class="row"><a href="#/guide">← All techniques</a><span class="spacer"></span>${t.key && TASK[t.key] ? `<button class="btn small" id="pr">Practise ${esc(t.name)}</button>` : ""}</div>
    <h2>${esc(t.name)}</h2><p class="sub">${esc(t.facts || "")}</p>
    <div class="card guide">${(t.sections || []).map(s => `<h4>${esc(s.title)}</h4>${s.template ? `<div class="tpl">${esc(s.template)}</div>` : ""}${(s.points || []).map(p => `<p>• ${esc(p)}</p>`).join("")}`).join("")}</div>`;
  if ($("#pr")) $("#pr").onclick = () => location.hash = "#/task/" + t.key;
  $$(".tpl", main).forEach(el => { const b = h(`<button class="btn small ghost" style="margin:4px 0 10px">▶ Listen to this template</button>`); b.onclick = () => playOnce(ttsUrl(el.textContent.slice(0, 1500))); el.after(b); });
};

/* ---------------- Progress ---------------- */
PAGES.progress = async (main) => {
  const p = await refreshProgress();
  const by = {}; p.attempts.forEach(a => { if (typeof a.score === "number") (by[a.task] = by[a.task] || []).push(a); });
  const days = {}; p.attempts.forEach(a => { days[a.date] = days[a.date] || []; if (typeof a.score === "number") days[a.date].push(a.score); });
  const dk = Object.keys(days).sort();
  const recent = p.attempts.filter(a => a.ts >= Date.now() / 1000 - 14 * 86400);
  main.innerHTML = `${scoreReportHTML("My predicted PTE score", examScores(recent), "Your last 14 days of practice, combined the way PTE combines task scores into the four skills.")}
    <div class="row"><p class="sub" style="margin:0">${p.attempts.length} attempts in total.</p><span class="spacer"></span>
      <button class="btn small ghost" id="undoReset">↩ Undo last reset</button><button class="btn small danger" id="resetAll">🗑 Reset all progress</button></div>
    <div class="card"><h3 style="margin-top:0">Average score per day</h3><canvas class="chart" id="ch" width="1000" height="220"></canvas></div>
    <div class="card"><h3 style="margin-top:0">By task</h3><table class="hist"><tr><th>Task</th><th>Attempts</th><th>Average</th><th>Last 5 average</th><th>Best</th></tr>
    ${TASKS.filter(t => by[t.key]).map(t => { const s = by[t.key].map(a => a.score); const l5 = s.slice(-5); return `<tr><td><a href="#/task/${t.key}">${esc(t.name)}</a></td><td>${s.length}</td><td>${Math.round(s.reduce((a, b) => a + b, 0) / s.length)}</td><td>${Math.round(l5.reduce((a, b) => a + b, 0) / l5.length)}</td><td>${Math.max(...s)}</td></tr>`; }).join("") || `<tr><td colspan=5>No attempts yet.</td></tr>`}</table></div>`;
  $("#resetAll").onclick = async () => {
    if (!confirm("Reset ALL progress?\n\nThis clears every score, your 30-day checklist, your problem words, your start date and your saved recordings.\n\nA backup is kept, so you can undo this with 'Undo last reset'.")) return;
    const r = await API.post("/api/reset", {}); STATE.progress = null;
    toast(`Progress reset (${r.recordings_removed} recordings removed). Starting fresh!`, 3500); location.hash = "#/home";
  };
  $("#undoReset").onclick = async () => {
    try { const r = await API.post("/api/reset/undo", {}); if (r.error) throw new Error(r.error); toast("Your progress was restored.", 3000); route(); }
    catch (e) { toast("Nothing to restore: " + e.message, 3000); }
  };
  const c = $("#ch").getContext("2d"); const W = 1000, H = 220; c.clearRect(0, 0, W, H);
  c.strokeStyle = "#e3e7ee"; c.fillStyle = "#667085"; c.font = "12px Segoe UI";
  [10, 30, 50, 70, 90].forEach(v => { const y = H - 20 - (v - 10) / 80 * (H - 40); c.beginPath(); c.moveTo(40, y); c.lineTo(W - 10, y); c.stroke(); c.fillText(v, 10, y + 4); });
  if (dk.length) {
    c.strokeStyle = "#1f5fa8"; c.lineWidth = 3; c.beginPath();
    dk.forEach((d, i) => { const v = days[d].length ? days[d].reduce((a, b) => a + b, 0) / days[d].length : 10; const x = 50 + i * (W - 80) / Math.max(1, dk.length - 1); const y = H - 20 - (v - 10) / 80 * (H - 40); i ? c.lineTo(x, y) : c.moveTo(x, y); });
    c.stroke();
  }
};

/* ---------------- router ---------------- */
async function route() {
  cancelAll();
  const [, page, arg] = (location.hash || "#/home").split("/");
  $$("nav.side a").forEach(a => a.classList.toggle("active", a.dataset.nav === (page === "task" ? "practice" : page)));
  const main = $("#main"); main.innerHTML = `<p class="loading"><span class="spinner"></span>Loading…</p>`;
  if (page === "task") return openTask(arg, 0);
  const fn = PAGES[page] || PAGES.home;
  try { await fn(main, arg); } catch (e) { console.error(e); main.innerHTML = `<div class="card">Error: ${esc(e.message)}</div>`; }
  window.scrollTo(0, 0);
}
/* ---------- updates from GitHub ---------- */
async function checkUpdate(force) {
  const v = $("#ver");
  try {
    const u = await API.get("/api/update" + (force ? "?force=1" : ""));
    v.innerHTML = `Version ${esc(u.current)} · <a href="#" id="chkupd">${u.newer ? "<b>update available</b>" : "check for updates"}</a>`;
    $("#chkupd").onclick = e => { e.preventDefault(); checkUpdate(true).then(r => { if (r && !r.newer) toast(r.error || "You have the latest version."); }); };
    if (u.newer) showUpdateBanner(u);
    return u;
  } catch (e) { v.textContent = ""; }
}
function showUpdateBanner(u) {
  if ($("#updbar") || sessionStorage.getItem("upd-later") === u.latest) return;
  const bar = h(`<div id="updbar" class="updbar"><b>🎉 New version ${esc(u.latest)} is available</b> (you have ${esc(u.current)}).
    <span class="spacer"></span>${u.notes ? `<button class="btn small ghost" id="updnotes">What's new</button>` : ""}
    <button class="btn small" id="updget">⬇ Download update</button><button class="btn small ghost" id="updlater">Later</button></div>`);
  document.body.prepend(bar);
  $("#updget", bar).onclick = () => { window.open(u.installer || u.url, "_blank"); toast("The installer is downloading in your browser. Close PTE Master, then run it — your progress is kept.", 7000); };
  $("#updlater", bar).onclick = () => { sessionStorage.setItem("upd-later", u.latest); bar.remove(); };
  if ($("#updnotes", bar)) $("#updnotes", bar).onclick = () => alert(u.notes);
}
async function pollStatus() {
  try { const s = await API.get("/api/status");
    const W = s.warm || {}; const speechReady = W.speech_done || (W.whisper && W.sounds && W.voice);
    const n = ["whisper", "sounds", "voice"].filter(k => W[k]).length;
    $("#status").innerHTML = `<div><span class="status-dot ${speechReady ? "on" : "off"}"></span>Speech checker ${speechReady ? "ready" : `warming up (${n}/3)…`}</div><div><span class="status-dot ${s.llm ? "on" : "off"}"></span>AI examiner ${s.llm ? (W.ai || W.ai_done ? "ready" : "warming up…") : "offline"}</div>`;
    setTimeout(pollStatus, speechReady && (W.ai || W.ai_done || !s.llm) ? 30000 : 2500);
  } catch (e) { setTimeout(pollStatus, 3000); }
}
(async function init() {
  [STATE.bank, STATE.plan, STATE.guide] = await Promise.all([API.get("/api/bank"), API.get("/api/plan"), API.get("/api/guide")]);
  window.addEventListener("hashchange", route); route(); pollStatus(); checkUpdate(false);
})();
