"""Local LLM (Ollama + Gemma 3 4B) for content/grammar grading and new practice items."""
import json, re, httpx

OLLAMA = "http://127.0.0.1:11434"
MODEL = "gemma3:4b"


def available():
    try:
        r = httpx.get(OLLAMA + "/api/tags", timeout=2)
        return any(m["name"].startswith(MODEL.split(":")[0]) for m in r.json().get("models", []))
    except Exception:
        return False


def ask_json(system, user, temperature=0.2, timeout=180, schema=None):
    body = {"model": MODEL, "stream": False, "format": schema or "json", "keep_alive": "30m",
            "options": {"temperature": temperature, "num_ctx": 8192},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    r = httpx.post(OLLAMA + "/api/chat", json=body, timeout=timeout)
    r.raise_for_status()
    txt = r.json()["message"]["content"]
    for bad, good in (("â€™", "'"), ("â€œ", "'"), ("â€“", "-"), ("â€”", "-"),
                      ("â€", "'"), ("â€", "'"), ("’", "'"), ("‘", "'")):
        txt = txt.replace(bad, good)
    try:
        return json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0)) if m else {"error": "bad json", "raw": txt}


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
            "Return JSON: {\"content\": number 0-6, \"covered\": [key points covered], \"missed\": [key points missed], "
            "\"wrong_facts\": [any incorrect facts], \"feedback\": \"2-4 short sentences of advice\", "
            "\"better_answer\": \"a model answer the student could say in the time limit, simple clear English\"}")
    arr = {"type": "array", "items": {"type": "string"}}
    schema = {"type": "object", "required": ["content", "covered", "missed", "wrong_facts", "feedback", "better_answer"],
              "properties": {"content": {"type": "number"}, "covered": arr, "missed": arr, "wrong_facts": arr,
                             "feedback": {"type": "string"}, "better_answer": {"type": "string"}}}
    out = ask_json(EXAMINER, user, schema=schema)
    if not out.get("better_answer"):  # small models sometimes put the answer in a key
        longk = [k for k in out if isinstance(k, str) and len(k) > 60]
        if longk:
            out["better_answer"] = longk[0]
    out = {k: v for k, v in out.items() if len(str(k)) <= 40}
    out["content"] = clamp(out.get("content", 0), 0, 6)
    return out


def check_short_answer(question, answers, transcript):
    t = transcript.lower()
    for a in answers:
        if re.search(r"\b" + re.escape(a.lower()) + r"\b", t):
            return {"correct": True, "matched": a}
    out = ask_json(EXAMINER, f"Question: {question}\nAccepted answers: {answers}\nStudent said: \"{transcript}\"\n"
                   "Is the student's answer correct (same meaning as an accepted answer, one or a few words)? "
                   "Return JSON {\"correct\": true/false, \"why\": \"short\"}")
    return {"correct": bool(out.get("correct")), "why": out.get("why", "")}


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


def grade_essay(prompt, essay, words):
    user = (f"ESSAY PROMPT:\n{prompt}\n\nSTUDENT ESSAY ({words} words):\n{essay}\n\n"
            "Score like PTE Write Essay: content 0-6 (answers ALL parts of the prompt, clear position, relevant examples), "
            "development_structure_coherence 0-6 (intro, 2 body paragraphs, conclusion, topic sentences, linking words), "
            "grammar 0-2, general_linguistic_range 0-6, vocabulary 0-2.\n"
            "Return JSON {\"content\":n,\"development_structure_coherence\":n,\"grammar\":n,\"general_linguistic_range\":n,\"vocabulary\":n,"
            "\"grammar_errors\":[{\"error\":\"exact wrong phrase\",\"fix\":\"corrected\",\"rule\":\"simple explanation\"}],"
            "\"strengths\":[\"...\"],\"improve\":[\"...\"],\"feedback\":\"3-4 sentences\"}")
    out = ask_json(EXAMINER, user, timeout=300)
    for k, hi in (("content", 6), ("development_structure_coherence", 6), ("grammar", 2), ("general_linguistic_range", 6), ("vocabulary", 2)):
        out[k] = clamp(out.get(k, 0), 0, hi)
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
