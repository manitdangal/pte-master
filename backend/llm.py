"""Local LLM (Ollama + Gemma 3 4B) for content/grammar grading and new practice items."""
import json, re, httpx

OLLAMA = "http://127.0.0.1:11434"
try:
    import config
    MODEL = config.get()["llm_model"]
except Exception:
    MODEL = "gemma3:4b"


def available():
    try:
        r = httpx.get(OLLAMA + "/api/tags", timeout=2)
        global MODEL
        names = [m["name"] for m in r.json().get("models", [])]
        if MODEL in names:
            return True
        same = [n for n in names if n.split(":")[0] == MODEL.split(":")[0]]
        if same:  # e.g. gemma3:1b installed instead of gemma3:4b -> use what is there
            MODEL = sorted(same)[-1]
            return True
        return False
    except Exception:
        return False


def _ask_once(system, user, temperature, timeout, schema, num_predict=2048):
    body = {"model": MODEL, "stream": False, "format": schema or "json", "keep_alive": "30m",
            "options": {"temperature": temperature, "num_ctx": 8192, "num_predict": num_predict},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    r = httpx.post(OLLAMA + "/api/chat", json=body, timeout=timeout)
    r.raise_for_status()
    txt = r.json()["message"]["content"]
    txt = re.sub(r"<(start|end)_of_[a-z_]+>", " ", txt)
    txt = re.sub(r"[“”](\s*[,}\]:])", r'"\1', txt)  # a curly quote that closes a JSON string
    for bad, good in (("â€™", "'"), ("â€œ", "'"), ("â€“", "-"), ("â€”", "-"),
                      ("â€", "'"), ("’", "'"), ("‘", "'"), ("“", "'"), ("”", "'")):
        txt = txt.replace(bad, good)
    try:
        return json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0))  # raises if still broken -> caller retries


def ask_text(system, user, temperature=0, timeout=90, num_predict=1024):
    """Plain-text answer (no JSON), for tasks like proofreading where JSON quoting breaks easily."""
    body = {"model": MODEL, "stream": False, "keep_alive": "30m",
            "options": {"temperature": temperature, "num_ctx": 8192, "num_predict": num_predict, "repeat_penalty": 1.05},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    r = httpx.post(OLLAMA + "/api/chat", json=body, timeout=timeout)
    r.raise_for_status()
    txt = re.sub(r"<(start|end)_of_[a-z_]+>", " ", r.json()["message"]["content"]).strip()
    return txt.replace("’", "'").replace("‘", "'")


def ask_json(system, user, temperature=0.2, timeout=180, schema=None, num_predict=2048):
    """Ask the local model for JSON. A small model sometimes breaks the JSON: retry once, a little warmer."""
    last = None
    for attempt in range(2):
        try:
            return _ask_once(system, user, temperature if attempt == 0 else max(0.3, temperature), timeout, schema, num_predict)
        except httpx.HTTPError:
            raise
        except Exception as e:
            last = e
    raise ValueError(f"the AI examiner returned unreadable output ({last})")


EXAMINER = ("You are a strict but kind PTE Academic examiner and English teacher. The student is a Nepali speaker "
            "with intermediate English. Use simple English in feedback. Always reply with valid JSON only.")


def clamp(v, lo, hi):
    try:
        return max(lo, min(hi, float(v)))
    except Exception:
        return lo


# ------------------------------------------------------------------ speaking content
def grade_speaking_content(task, prompt_info, keypoints, transcript):
    rubric = {
        "describe_image": "Content 0-6: 6 = describes the title/main topic, ALL key features (highest, lowest, trends, comparisons) with correct numbers, and a conclusion. 3 = some key features. 0 = unrelated or memorised filler only.",
        "retell_lecture": "Content 0-6: 6 = main topic plus all key points and their relationships, accurately paraphrased, with a conclusion. 3 = topic and some points. 0 = unrelated.",
        "summarize_group_discussion": "Content 0-6: 6 = states the main topic, the main ideas, says WHICH speaker said what, where they agree/disagree, and the conclusion, accurately. Penalise wrong facts, mixing up speakers, or just listing words.",
        "respond_to_situation": "Content 0-6 (appropriacy): 6 = speaks directly to the person in first person, covers EVERY key point of the situation without changing any detail (dates, times, names), uses the right tone/politeness for the listener, has a natural opening and closing. Penalise summarising the situation, memorised templates, changing details, or giving opinions.",
    }.get(task, "Content 0-6.")
    user = (f"TASK: {task}\nPROMPT / SOURCE:\n{prompt_info}\n\nKEY POINTS THE ANSWER SHOULD COVER:\n- " + "\n- ".join(keypoints) +
            f"\n\nSTUDENT ANSWER (speech-to-text transcript, so ignore punctuation):\n\"{transcript}\"\n\nRUBRIC: {rubric}\n\n"
            "First decide on_topic: true only if the answer talks about THIS image / lecture / discussion / situation.\n"
            "Return JSON: {\"on_topic\": true/false, \"content\": number 0-6, \"covered\": [key points covered], \"missed\": [key points missed], "
            "\"wrong_facts\": [any incorrect facts], \"feedback\": \"2-4 short sentences of advice\", "
            "\"better_answer\": \"a model answer the student could say in the time limit, simple clear English\"}")
    arr = {"type": "array", "items": {"type": "string"}}
    schema = {"type": "object", "required": ["on_topic", "content", "covered", "missed", "wrong_facts", "feedback", "better_answer"],
              "properties": {"on_topic": {"type": "boolean"}, "content": {"type": "number"}, "covered": arr, "missed": arr, "wrong_facts": arr,
                             "feedback": {"type": "string"}, "better_answer": {"type": "string"}}}
    out = ask_json(EXAMINER, user, schema=schema)
    if not out.get("better_answer"):  # small models sometimes put the answer in a key
        longk = [k for k in out if isinstance(k, str) and len(k) > 60]
        if longk:
            out["better_answer"] = longk[0]
    out = {k: v for k, v in out.items() if len(str(k)) <= 40}
    out["content"] = clamp(out.get("content", 0), 0, 6)
    # measured relevance: how many of the student's content words come from the source / key points
    src = set(_cwords(prompt_info + " " + " ".join(keypoints)))
    said = _cwords(transcript)
    overlap = sum(1 for w in said if w in src) / max(1, len(said))
    out["relevance"] = round(overlap, 2)
    off = out.get("on_topic") is False
    if len(said) >= 8 and overlap < 0.08:
        off = True
    if off:
        out["content"] = 0 if (overlap < 0.05 or (out.get("on_topic") is False and overlap < 0.12)) else min(out["content"], 1)
        out["feedback"] = ("Your answer does not talk about this question, so content scores (almost) zero - and in PTE that "
                           "makes the whole answer score very low. Describe what you actually see or hear. ") + (out.get("feedback") or "")
    elif not out.get("covered"):
        out["content"] = min(out["content"], 2)
    return out


_STOP = set("""the a an and or but of to in on at for with from by as is are was were be been being this that these those it its
there their they them he she we you i my our your his her which who what when where how than then so such also very more most
much many some any all can could will would should may might must do does did not no have has had about into over after before
just like one two three first second really well okay ok um uh er""".split())


def _cwords(t):
    out = []
    for w in re.findall(r"[a-z]+", t.lower()):
        if len(w) > 2 and w not in _STOP:
            out.append(w[:-1] if w.endswith("s") and len(w) > 4 else w)  # crude singular
    return out


_NUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                         "fifteen sixteen seventeen eighteen nineteen twenty".split())}
_NUM.update({"thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "hundred": "100", "a hundred": "100", "one hundred": "100",
             "thousand": "1000", "a thousand": "1000", "one thousand": "1000", "dozen": "12", "a dozen": "12"})


def _norm_answer(t):
    t = " " + re.sub(r"[^a-z0-9 ]", " ", t.lower()) + " "
    for w in sorted(_NUM, key=len, reverse=True):
        t = t.replace(" " + w + " ", " " + _NUM[w] + " ")
    t = re.sub(r"\b(a|an|the)\b", " ", t)
    return " ".join(t.split())


def check_short_answer(question, answers, transcript):
    t = _norm_answer(transcript)
    for a in answers:
        na = _norm_answer(a)
        if na and re.search(r"(^| )" + re.escape(na) + r"s?( |$)", t):
            return {"correct": True, "matched": a}
    if not available():
        return {"correct": False, "why": "Not one of the accepted answers."}
    try:
        out = ask_json(EXAMINER, f"Question: {question}\nAccepted answers: {answers}\nStudent said: \"{transcript}\"\n"
                       "Is the student's answer correct (same meaning as an accepted answer, one or a few words)? "
                       "Return JSON {\"correct\": true/false, \"why\": \"short\"}", temperature=0)
        return {"correct": bool(out.get("correct")), "why": out.get("why", "")}
    except Exception:
        return {"correct": False, "why": "Not one of the accepted answers."}


# ------------------------------------------------------------------ writing
def grade_swt(passage, response, words, sentences):
    user = (f"PASSAGE:\n{passage}\n\nSTUDENT SUMMARY (must be ONE sentence, 5-75 words):\n{response}\n\n"
            f"Word count: {words}. Sentence count: {sentences}.\n"
            "Score like PTE Summarize Written Text: content 0-4 (main idea + key supporting points, paraphrased or reused accurately), "
            "grammar 0-2 (one correct complex sentence, good use of connectors), vocabulary 0-2.\n"
            "Return JSON {\"content\":n,\"grammar\":n,\"vocabulary\":n,\"grammar_errors\":[{\"error\":\"...\",\"fix\":\"...\",\"rule\":\"simple explanation\"}],"
            "\"feedback\":\"short advice\",\"model_answer\":\"one-sentence model summary, 30-50 words\"}")
    out = ask_json(EXAMINER, user)
    out["content"] = clamp(out.get("content", 0), 0, 4)
    out["grammar"] = clamp(out.get("grammar", 0), 0, 2)
    out["vocabulary"] = clamp(out.get("vocabulary", 0), 0, 2)
    return out


ESSAY_SCHEMA = {"type": "object", "properties": {
    "content": {"type": "integer"}, "development_structure_coherence": {"type": "integer"}, "grammar": {"type": "integer"},
    "general_linguistic_range": {"type": "integer"}, "vocabulary": {"type": "integer"},
    "grammar_errors": {"type": "array", "items": {"type": "object", "properties": {"error": {"type": "string"}, "fix": {"type": "string"}, "rule": {"type": "string"}}, "required": ["error", "fix", "rule"]}},
    "strengths": {"type": "array", "items": {"type": "string"}}, "improve": {"type": "array", "items": {"type": "string"}},
    "feedback": {"type": "string"}},
    "required": ["content", "development_structure_coherence", "grammar", "general_linguistic_range", "vocabulary", "grammar_errors", "strengths", "improve", "feedback"]}


def grade_essay(prompt, essay, words):
    user = (f"ESSAY PROMPT:\n{prompt}\n\nSTUDENT ESSAY ({words} words):\n{essay}\n\n"
            "Score like the PTE Academic computer, using these bands:\n"
            "content 0-6: 6 = fully answers every part of the prompt with a clear position and relevant, developed examples; "
            "4 = answers the prompt but one part is thin; 2 = only partly on topic; 0 = off topic or memorised text.\n"
            "development_structure_coherence 0-6: 6 = introduction, body paragraphs with topic sentences, conclusion, clear linking words; "
            "3 = some organisation but weak paragraphing or linking; 0 = no structure.\n"
            "grammar 0-2: 2 = consistent control, errors are rare and small; 1 = several errors but meaning is always clear; 0 = errors often block meaning.\n"
            "general_linguistic_range 0-6: 6 = varied sentence types and precise expression; 3 = simple but adequate; 0 = very limited.\n"
            "vocabulary 0-2: 2 = good range of academic words used correctly; 1 = adequate everyday words with some wrong word choices; 0 = very limited.\n"
            "List ONLY real mistakes in grammar_errors (copy the exact wrong words). Do not invent errors. A correct sentence is not an error.")
    out = ask_json(EXAMINER, user, timeout=300, schema=ESSAY_SCHEMA)
    for k, hi in (("content", 6), ("development_structure_coherence", 6), ("grammar", 2), ("general_linguistic_range", 6), ("vocabulary", 2)):
        out[k] = clamp(out.get(k, 0), 0, hi)
    # drop "errors" the model could not quote from the essay (small models invent them)
    low = essay.lower()
    out["grammar_errors"] = [e for e in out.get("grammar_errors", []) if isinstance(e, dict) and e.get("error")
                             and e["error"].strip().lower() in low and e.get("fix", "").strip().lower() != e["error"].strip().lower()]
    n = len(out["grammar_errors"])
    if n == 0:
        out["grammar"] = 2
    elif n >= 6:
        out["grammar"] = min(out["grammar"], 1)
    return out


def grade_sst(script, response, words):
    user = (f"LECTURE TRANSCRIPT:\n{script}\n\nSTUDENT SUMMARY ({words} words, required 50-70):\n{response}\n\n"
            "Score like PTE Summarize Spoken Text: content 0-4 (main topic + key points of the lecture), grammar 0-2, vocabulary 0-2.\n"
            "Return JSON {\"content\":n,\"grammar\":n,\"vocabulary\":n,\"missed_points\":[...],"
            "\"grammar_errors\":[{\"error\":\"...\",\"fix\":\"...\",\"rule\":\"...\"}],\"feedback\":\"short\",\"model_answer\":\"50-70 words\"}")
    out = ask_json(EXAMINER, user)
    out["content"] = clamp(out.get("content", 0), 0, 4)
    out["grammar"] = clamp(out.get("grammar", 0), 0, 2)
    out["vocabulary"] = clamp(out.get("vocabulary", 0), 0, 2)
    return out


def grammar_coach(text):
    user = (f"Student text:\n{text}\n\nCorrect every grammar, article, preposition, tense, subject-verb agreement, plural and spelling error. "
            "Return JSON {\"corrected\":\"full corrected text\",\"errors\":[{\"error\":\"...\",\"fix\":\"...\",\"rule\":\"simple explanation with a Nepali-speaker tip if useful\"}],"
            "\"level\":\"A2/B1/B2/C1 estimate\",\"tip\":\"one most important thing to improve\"}")
    return ask_json(EXAMINER, user)


# ------------------------------------------------------------------ new practice items
GEN = {
    "read_aloud": "Write ONE academic paragraph of 45-60 words for PTE Read Aloud (topics: science, history, environment, education, business, health). Spell out all numbers as words. Return JSON {\"text\":\"...\"}",
    "repeat_sentence": "Write ONE sentence of 9-15 words that a university lecturer or administrator might say (PTE Repeat Sentence). No numbers. Return JSON {\"text\":\"...\"}",
    "write_from_dictation": "Write ONE academic sentence of 8-13 words for PTE Write From Dictation. Use common academic vocabulary, plurals and past tense. No numbers or names. Return JSON {\"text\":\"...\"}",
    "answer_short_question": "Write ONE general-knowledge question for PTE Answer Short Question that is answered by one or a few words. Return JSON {\"question\":\"...\",\"answers\":[\"main answer\",\"other accepted forms\"]}",
    "respond_to_situation": "Write ONE everyday university/workplace situation for PTE Respond to a Situation, 40-60 words, ending with a question like 'What would you say to ...?'. It must include 2-3 specific details (a time, a day, a reason). Return JSON {\"situation\":\"...\",\"keypoints\":[\"each thing the answer must say\"],\"register\":\"formal/informal\"}",
    "write_essay": "Write ONE PTE Write Essay prompt (2-3 sentences, argumentative or discuss-both-sides, on a common social topic). Return JSON {\"prompt\":\"...\"}",
    "summarize_written_text": "Write ONE academic passage of 180-250 words for PTE Summarize Written Text, with a clear main idea and 3 supporting points. Return JSON {\"passage\":\"...\",\"keypoints\":[\"main idea\",\"point 1\",\"point 2\",\"point 3\"]}",
    "retell_lecture": "Write ONE short university lecture script (150-190 words, spoken style) on an academic topic for PTE Retell Lecture, with a clear topic, 3-4 key points and a conclusion. Spell out numbers. Return JSON {\"title\":\"...\",\"script\":\"...\",\"keypoints\":[\"...\"]}",
}


def generate(kind, avoid=""):
    if kind not in GEN:
        raise ValueError(kind)
    return ask_json("You write original PTE Academic practice questions. Reply with valid JSON only.",
                    GEN[kind] + (f"\nDo NOT reuse these topics: {avoid}" if avoid else ""), temperature=0.9)
