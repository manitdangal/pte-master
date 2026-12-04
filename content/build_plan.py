"""30-day plan (single source for the app's Today page and the PDF). Run: python content/build_plan.py"""
import json
from pathlib import Path

INTRO = ("Six focused hours a day for 30 days. Speaking comes first every morning (your biggest weakness and the biggest score), "
         "reading and listening in the afternoon, review in the evening. Weeks 1-2 build skills, week 3 builds speed under exam timing, "
         "week 4 is mock tests and fixing weak points. If a day is busy, do the CORE blocks (marked ★) - about 3 hours.")

DAILY = [
    {"time": "06:30-06:45", "what": "★ Warm-up", "detail": "Mouth/tongue exercises + Pronunciation Lab sound of the day (say each word until the app shows ✅ 3 times)."},
    {"time": "06:45-07:15", "what": "★ Shadowing", "detail": "30 sentences: listen, then copy the same rhythm, stress and speed. Record and compare."},
    {"time": "07:15-08:15", "what": "★ Speaking block 1", "detail": "Repeat Sentence (20-30) + Read Aloud (5). Never stop, never self-correct."},
    {"time": "08:15-08:30", "what": "Break", "detail": "Walk, water. No phone scrolling."},
    {"time": "08:30-09:45", "what": "★ Speaking block 2", "detail": "Describe Image (6-8) + Retell Lecture (3) + Summarize Group Discussion (2) + Respond to a Situation (2) + Answer Short Question (5)."},
    {"time": "09:45-11:00", "what": "Writing block", "detail": "Summarize Written Text (2, 10 min each) + Essay (1, 20 min, typed) + fix every grammar error in Grammar Coach."},
    {"time": "11:00-13:00", "what": "Lunch & rest", "detail": "Rest your voice. Listen to an English podcast or news while eating."},
    {"time": "13:00-14:15", "what": "★ Reading block", "detail": "Reading FIB dropdown (10) + drag-and-drop (10) + Re-order (3) + MCQ (2). Write every new word/collocation in your notebook."},
    {"time": "14:15-15:30", "what": "★ Listening block", "detail": "Write From Dictation (20) + Highlight Incorrect Words (5) + Listening FIB (5) + SST (1) + other listening (2 each)."},
    {"time": "19:00-19:30", "what": "Review", "detail": "Pronunciation Lab: drill 'Your problem words'. Revise notebook: spellings, collocations, templates."},
    {"time": "19:30-20:00", "what": "Free speaking", "detail": "Talk for 2 minutes about your day / a topic and record it. Listen back: find 3 sounds to fix tomorrow."},
]

SOUNDS = ["v_w", "th", "z_j", "sh_s", "f_p", "short_long", "endings", "clusters", "stress", "schwa"]
SOUND_NAMES = {"v_w": "V vs W vs B", "th": "TH sounds", "z_j": "Z vs J vs S", "sh_s": "SH vs S", "f_p": "F vs P", "short_long": "short i vs long ee",
               "endings": "word endings -s/-ed", "clusters": "consonant clusters", "stress": "word stress", "schwa": "weak forms & linking"}


def B(time, what, detail="", task=None, page=None):
    d = {"time": time, "what": what, "detail": detail}
    if task: d["task"] = task
    if page: d["page"] = page
    return d


def std_day(n, title, focus, extra_tips, speak1, speak2, write, read, listen, sound):
    return {"title": title, "focus": focus, "tips": extra_tips, "blocks": [
        B("06:30-06:45", f"★ Warm-up: {SOUND_NAMES[sound]}", "Pronunciation Lab - get ✅ 3 times on every word.", page=f"lab/{sound}"),
        B("06:45-07:15", "★ Shadowing (30 sentences)", "Copy rhythm, stress and speed exactly.", page="shadow"),
        B("07:15-08:15", f"★ {speak1[0]}", speak1[1], task=speak1[2]),
        B("08:30-09:45", f"★ {speak2[0]}", speak2[1], task=speak2[2]),
        B("09:45-11:00", write[0], write[1], task=write[2]),
        B("13:00-14:15", f"★ {read[0]}", read[1], task=read[2]),
        B("14:15-15:30", f"★ {listen[0]}", listen[1], task=listen[2]),
        B("19:00-20:00", "Review + free speaking", "Drill your problem words, revise templates and notebook, record a 2-minute talk."),
    ]}


DAYS = []
# ---------------- WEEK 1: foundations
DAYS.append(std_day(1, "Know the test + your starting point", "Learn the 22 tasks and scoring; record your baseline.",
    ["Content 0 = whole question 0 (speaking, writing). Form 0 = whole question 0 (SWT, SST, Essay).",
     "Pronunciation is judged on CLARITY, not accent. You do not need an Australian or American accent.",
     "Fluency: no 'umm', no repeating, no self-correction, no pause over 1 second. Silence of 3 seconds closes the mic."],
    ("Baseline: Read Aloud ×5", "Do 5 without practice and note your scores - this is your starting point.", "read_aloud"),
    ("Baseline: Repeat Sentence ×15", "Speak immediately after the beep. Say as much as you can in the same order.", "repeat_sentence"),
    ("Read the Techniques guide: all speaking tasks", "Open Techniques & Templates and read Read Aloud, Repeat Sentence, Describe Image.", None),
    ("Reading FIB dropdown ×10", "Read the full sentence before choosing. Never leave a blank empty.", "r_fib_dropdown"),
    ("Write From Dictation ×20", "Try the initials note method (first letter of each word, in a column).", "write_from_dictation"), "v_w"))
DAYS.append(std_day(2, "Fluency basics: chunking and pausing", "Read in meaning groups; pause only at punctuation and between chunks.",
    ["Chunk long sentences into meaningful groups: 'If countries can specialise in certain goods, / they can benefit from economies of scale / and lower average costs.'",
     "Pause 0.5 s at commas, up to 1 s at full stops. Never pause inside a group.",
     "Start sentences with a higher pitch and finish with a falling pitch."],
    ("Read Aloud ×8 with chunk marks", "Prep time: read it aloud once, break hard words into syllables (photo-syn-the-sis).", "read_aloud"),
    ("Repeat Sentence ×25", "Listen in chunks. If you miss part, say the rest as a smooth chunk with falling pitch.", "repeat_sentence"),
    ("Grammar Coach: 10 of your own sentences", "Write about your day, correct every error, read the corrected version aloud.", None),
    ("Reading FIB drag-and-drop ×10", "Find the missing part of speech first (verb? noun? adjective?).", "r_fib_drag"),
    ("Write From Dictation ×20 + Highlight Incorrect Words ×3", "WFD: capital letter + full stop. HIW: follow with the mouse, click only when 100% sure.", "write_from_dictation"), "th"))
DAYS.append(std_day(3, "Describe Image template", "Memorise ONE 5-sentence structure and use it on every chart type.",
    ["DI = 1 intro + 3 body + 1 conclusion. Speak 35-37 s. Never start a new sentence after 35 s.",
     "Sentence 2: categories/axes only (no numbers). Sentences 3-4: category + number. Sentence 5: two categories + title again.",
     "Choose your numbers in the 25 s prep. Deciding while speaking breaks fluency."],
    ("Repeat Sentence ×25", "Speak at one steady speed, even when you know the sentence.", "repeat_sentence"),
    ("Describe Image ×8", "Say the template out loud 10 times first, then use it on every image.", "describe_image"),
    ("Summarize Written Text ×2", "Find the topic sentence + 2-3 main ideas; join with and / but / so / which. ONE full stop.", "summarize_written_text"),
    ("Reading FIB dropdown ×10", "Use collocations: pay attention, make a decision, take advantage.", "r_fib_dropdown"),
    ("Write From Dictation ×20", "Check plurals (-s) and past tense (-ed) before you press Next.", "write_from_dictation"), "z_j"))
DAYS.append(std_day(4, "Repeat Sentence + listening memory", "RS is worth ~16% of speaking AND listening. Train chunk memory.",
    ["Never take notes in Repeat Sentence - looking down for 3 s stops the mic.",
     "All words = 3 content points; at least 50% in order = 2. Never add your own words.",
     "Same sentences repeat in the exam: when you know one, do not rush."],
    ("Repeat Sentence ×30", "Close your eyes while listening. Repeat in chunks with natural rhythm.", "repeat_sentence"),
    ("Describe Image ×6 + Retell Lecture ×2", "RL: phrase or sentence notes, never single keywords.", "describe_image"),
    ("Essay structure: write 1 essay (no time limit)", "Intro 3 sentences, Body 1: 4, Body 2: 4, Conclusion 2. 200-300 words.", "write_essay"),
    ("Re-order Paragraphs ×4 + Reading FIB ×6", "RO: topic sentence first (no pronoun, no 'However'), then pairs.", "reorder"),
    ("Write From Dictation ×20 + Listening FIB ×3", "L-FIB: number the blanks on paper before the audio; Tab jumps to the next blank.", "write_from_dictation"), "sh_s"))
DAYS.append(std_day(5, "Note-taking: Retell Lecture & SST", "Key phrases and key sentences, organised and complete.",
    ["Main ideas are in the first 3-4 sentences, in repeated phrases, and after 'but / however'.",
     "Finish one note before writing the next. 7 complete notes beat 20 broken ones.",
     "RL: speak 30-36 s using the 5-line template. SST: 50-70 words, one paragraph."],
    ("Repeat Sentence ×25", "Record yourself; listen for robotic word-by-word speech.", "repeat_sentence"),
    ("Retell Lecture ×4", "Template: 'The audio lecture provided information related to …' Speak at least 30 s.", "retell_lecture"),
    ("Summarize Spoken Text ×1 + SWT ×1", "Use the full 10 minutes. Last 2 minutes = spelling check.", "summarize_spoken_text"),
    ("Reading FIB drag-and-drop ×10", "Grammar rule: modal (can/should) + base verb; 'one of the' + plural noun.", "r_fib_drag"),
    ("Write From Dictation ×20 + HIW ×4", "Type the full sentence within 1 minute.", "write_from_dictation"), "f_p"))
DAYS.append(std_day(6, "Summarize Group Discussion", "The newest and one of the most valuable speaking tasks (2 minutes).",
    ["Notes: big plus sign - speaker 1, 2, 3 in three corners, topic + agree/disagree in the 4th.",
     "Speak 1 min 15 s to 1 min 30 s. Say the topic, each speaker's points, who agreed/disagreed, and a conclusion.",
     "Pearson: do not just list words - connect ideas in full sentences and do not mix up speakers."],
    ("Repeat Sentence ×25", "Focus on word endings (-s, -ed).", "repeat_sentence"),
    ("Summarize Group Discussion ×2 + RTS ×3", "RTS: speak TO the person, first person, greeting first, cover every detail.", "summarize_group_discussion"),
    ("Essay ×1 (20 min timer)", "Plan 3 min, type 14 min, proofread 3 min.", "write_essay"),
    ("Reading FIB dropdown ×10 + MCQ ×2", "MCMA: mark only the answers you are sure about (wrong answers lose marks).", "r_fib_dropdown"),
    ("Write From Dictation ×20 + SMW ×2 + HCS ×2", "SMW: repeated words are usually the answer.", "write_from_dictation"), "short_long"))
DAYS.append(std_day(7, "Week 1 review + mini mock", "Check your progress against Day 1.",
    ["Compare today's Read Aloud / Repeat Sentence scores with Day 1.",
     "Look at 'Your problem words' in the Pronunciation Lab - those are tomorrow's warm-up words.",
     "Rest your voice in the evening. Sleep 7-8 hours."],
    ("Mini mock: speaking only", "Mock Test → Mini mock. Treat it like the real exam.", None),
    ("Fix: re-do your 3 lowest speaking tasks", "Open My Progress, find the lowest averages, practise those.", None),
    ("Grammar Coach: rewrite 2 old essay paragraphs", "Fix articles (a/an/the), plurals, subject-verb agreement.", None),
    ("Reading FIB both types ×8 each", "Speed target: dropdown 2 min, drag-and-drop 1.5 min each.", "r_fib_drag"),
    ("Write From Dictation ×25", "Spelling list: write down every word you misspelled.", "write_from_dictation"), "endings"))
for d in DAYS[-1:]:
    d["blocks"][2]["page"] = "mock"; d["blocks"][3]["page"] = "progress"; d["blocks"][4]["page"] = "grammar"
DAYS[0]["blocks"][4]["page"] = "guide"
DAYS[1]["blocks"][4]["page"] = "grammar"

# ---------------- WEEK 2: master every task
W2 = [
    ("Describe Image - every chart type", "Bar, line, pie, table, process, map, photo. Same template, real content.", "describe_image", "clusters"),
    ("Retell Lecture + SGD speed", "Note-taking speed: 6-7 phrases per lecture, 3-5 notes per speaker.", "retell_lecture", "stress"),
    ("Respond to a Situation", "Formal vs informal greeting; purpose (request, apology, suggestion); every detail kept.", "respond_to_situation", "schwa"),
    ("Writing: SWT paraphrasing", "Change 4-5 words to exact synonyms with the same grammar form.", "summarize_written_text", "v_w"),
    ("Essay depth", "Each body paragraph: point → 'This is primarily because' → 'For example' → 'Therefore'.", "write_essay", "th"),
    ("Reading speed", "Dropdown 2 min, drag 1.5 min, RO 1 min, MCQ 1 min. Section card.", "r_fib_dropdown", "z_j"),
    ("Week 2 review + full mock", "First full-format mock test.", None, "endings"),
]
for i, (title, focus, task, sound) in enumerate(W2):
    n = 8 + i
    d = std_day(n, title, focus,
        ["Keep ONE steady speaking speed: template parts and content parts at the same pace.",
         "If you make a mistake, keep going as if nothing happened - corrections cost more than mistakes.",
         "Write new words, collocations and misspellings in your notebook every day."],
        ("Repeat Sentence ×25 + Read Aloud ×5", "Aim: 3/3 content on short sentences, smooth chunks on long ones.", "repeat_sentence"),
        (f"{title} ×6-8", focus, task or "describe_image"),
        ("SWT ×2 or Essay ×1 (alternate days)", "Always timed. Check form first: SWT one sentence 5-75 words; essay 200-300.", "summarize_written_text" if i % 2 == 0 else "write_essay"),
        ("Reading FIB ×10 each type + RO ×3", "Review every wrong answer: why was it wrong? (grammar / collocation / meaning)", "r_fib_dropdown"),
        ("WFD ×20 + HIW ×4 + L-FIB ×3 + SST ×1", "Listening section 2: save 5-6 minutes for Write From Dictation.", "write_from_dictation"), sound)
    if task is None:
        d["blocks"][3] = B("08:30-11:00", "★ Full-format mock test", "Mock Test → Full-format mock. No pauses.", page="mock")
        d["blocks"][4] = B("11:00-11:30", "Mock review", "List your 3 weakest tasks; they are next week's priority.", page="progress")
    DAYS.append(d)

# ---------------- WEEK 3: exam timing, speed, accuracy
W3 = [
    ("Speaking under exam pressure", "Turn ON the 3-second rule. Do whole speaking sets without stopping.", "v_w"),
    ("Template fluency", "Say DI, RL, SGD, RTS templates out loud 5 times each from memory, then use them.", "th"),
    ("Accuracy day: reading", "Untimed first, then timed: why is each answer right?", "sh_s"),
    ("Accuracy day: listening & spelling", "Dictation 40 sentences; build your personal spelling list.", "endings"),
    ("Writing precision", "Essay + 2 SWT + 1 SST. Zero spelling errors goal.", "stress"),
    ("Weak-task day", "Spend the speaking blocks on your 2 lowest tasks from My Progress.", "clusters"),
    ("Week 3 full mock", "Second full mock. Compare with Day 14.", "schwa"),
]
for i, (title, focus, sound) in enumerate(W3):
    n = 15 + i
    d = std_day(n, title, focus,
        ["Exam timing now: never pause the timers, never redo an item straight away - review AFTER the set.",
         "Describe Image and Summarize Group Discussion are the biggest speaking scores - do them every day.",
         "Reading FIB (both types) and Write From Dictation are the biggest reading/listening scores."],
        ("Repeat Sentence ×30 + Read Aloud ×6", "Full exam timing, 3-second rule ON.", "repeat_sentence"),
        ("DI ×6 + RL ×3 + SGD ×2 + RTS ×2 + ASQ ×5", "Complete speaking set in exam order.", "describe_image"),
        ("Essay ×1 + SWT ×1", "Timed. Then fix every error with Grammar Coach.", "write_essay"),
        ("Reading set: FIB ×12 each + RO ×4 + MCQ ×3", "Use the section time card.", "r_fib_dropdown"),
        ("Listening set: SST + MCQ + L-FIB + HCS + SMW + HIW + WFD ×25", "Exam order. Save 5-6 min for WFD.", "write_from_dictation"), sound)
    if i == 6:
        d["blocks"][3] = B("08:30-11:00", "★ Full-format mock test", "Compare every task with Day 14.", page="mock")
        d["blocks"][4] = B("11:00-11:30", "Mock review", "Update your weak-task list.", page="progress")
    DAYS.append(d)

# ---------------- WEEK 4: mocks and polishing (days 22-28)
W4 = [
    ("Mock day", True, "v_w"), ("Fix weak tasks", False, "th"), ("Speaking polish", False, "endings"),
    ("Mock day", True, "stress"), ("Fix weak tasks", False, "schwa"), ("Speed + accuracy", False, "z_j"), ("Final full mock", True, "sh_s"),
]
for i, (title, mock, sound) in enumerate(W4):
    n = 22 + i
    d = std_day(n, title, "Full mock + review" if mock else "Target the tasks that lost the most marks in the last mock.",
        ["Same routine every day now - the exam should feel normal.",
         "Practise with background noise (YouTube 'PTE background noise') - the test room is noisy.",
         "Microphone: 2 fingers from your mouth, between lips and chin, to the side - never in front of your nose."],
        ("Repeat Sentence ×30 + Read Aloud ×5", "Warm-up speed and clarity.", "repeat_sentence"),
        ("Weakest 2 speaking tasks ×8 each", "From My Progress → lowest 'Last 5 average'.", "describe_image"),
        ("Essay ×1 or SWT ×2", "Timed, then Grammar Coach.", "write_essay"),
        ("Reading FIB ×10 each", "Speed and accuracy.", "r_fib_dropdown"),
        ("WFD ×25 + HIW ×4", "Every word, every capital, every full stop.", "write_from_dictation"), sound)
    if mock:
        d["blocks"][3] = B("08:30-11:00", "★ Full-format mock test", "Real exam conditions: noise in the background, no breaks.", page="mock")
        d["blocks"][4] = B("11:00-11:30", "Mock review", "Note the 3 weakest tasks.", page="progress")
    DAYS.append(d)

# ---------------- Days 29-30
DAYS.append({"title": "Light revision", "focus": "Templates, problem words, spelling list. No heavy practice.", "tips": [
    "Say every template once, slowly and clearly.", "Drill your problem words until ✅.", "Prepare documents: original passport. Check the test centre location and travel time."],
    "blocks": [B("07:00-07:30", "★ Pronunciation Lab: problem words", "", page="lab"), B("07:30-08:30", "★ Repeat Sentence ×20 + DI ×4", "Relaxed, steady speed.", task="repeat_sentence"),
               B("09:00-10:00", "Templates out loud", "DI, RL, SGD, RTS, essay structure, SWT joining words.", page="guide"),
               B("13:00-14:00", "Reading FIB ×6 + WFD ×15", "Light.", task="r_fib_dropdown"), B("Evening", "Rest", "Early sleep.")]})
DAYS.append({"title": "Day before the exam", "focus": "Rest, confidence, logistics.", "tips": [
    "Arrive 30 minutes early. Bring your original passport.", "Before speaking starts, use the mic check: record, listen, adjust.",
    "In the exam: start speaking within 1 second of the beep; never stop; never correct yourself.", "Use every minute of SWT, Essay and SST for proofreading - do not press Next early."],
    "blocks": [B("Morning", "★ 15 min shadowing + 10 Repeat Sentence", "Just to warm up the voice.", page="shadow"), B("Afternoon", "Read the Exam-day checklist", "", page="guide"),
               B("Evening", "Rest", "No new material. Sleep 8 hours.")]})

assert len(DAYS) == 30, len(DAYS)
out = {"intro": INTRO, "daily_template": DAILY, "days": DAYS}
Path(__file__).with_name("plan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("plan.json written", len(DAYS), "days")
