"""PTE Master - local practice app server (FastAPI). Run: python server.py  -> http://127.0.0.1:8765"""
import os, sys, json, re, time, hashlib, tempfile, threading, datetime, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import scoring, llm

CONTENT = ROOT / "content"
DATA = ROOT / "data"
CACHE = DATA / "tts_cache"
for p in (DATA, CACHE, DATA / "recordings"):
    p.mkdir(parents=True, exist_ok=True)
PROGRESS = DATA / "progress.json"

app = FastAPI()

# ------------------------------------------------------------------ TTS (Kokoro, offline)
_tts = None
_tts_lock = threading.Lock()


def tts_engine():
    global _tts
    with _tts_lock:
        if _tts is None:
            from kokoro_onnx import Kokoro
            _tts = Kokoro(str(ROOT / "models" / "kokoro-v1.0.onnx"), str(ROOT / "models" / "voices-v1.0.bin"))
        return _tts


def synth(text, voice="af_heart", speed=1.0):
    import soundfile as sf
    key = hashlib.md5(f"{voice}|{speed}|{text}".encode()).hexdigest()
    out = CACHE / f"{key}.wav"
    if not out.exists():
        lang = "en-gb" if voice.startswith("b") else "en-us"
        with _tts_lock:
            s, sr = tts_engine().create(text, voice=voice, speed=speed, lang=lang)
        sf.write(out, s, sr)
    return out


@app.get("/api/tts")
def api_tts(text: str, voice: str = "af_heart", speed: float = 1.0):
    return FileResponse(synth(text[:2000], voice, speed), media_type="audio/wav")


# ------------------------------------------------------------------ bank / plan / status
def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


@app.get("/api/bank")
def api_bank():
    return load_json(CONTENT / "bank.json", {})


@app.get("/api/plan")
def api_plan():
    return load_json(CONTENT / "plan.json", {"days": []})


@app.get("/api/guide")
def api_guide():
    return load_json(CONTENT / "guide.json", {})


@app.get("/api/ipa")
def api_ipa(words: str = ""):
    import phonemes
    out = {}
    for w in words.split(",")[:80]:
        w = re.sub(r"[^A-Za-z'\-]", "", w).lower()
        if w and w not in out:
            try:
                out[w] = phonemes.ipa_with_stress(w)
            except Exception:
                pass
    return out


@app.get("/api/status")
def api_status():
    return {"llm": llm.available(), "whisper_loaded": scoring._model is not None,
            "bank": (CONTENT / "bank.json").exists()}


@app.post("/api/warmup")
def api_warmup():
    threading.Thread(target=scoring.model, daemon=True).start()
    return {"ok": True}


# ------------------------------------------------------------------ progress
_plock = threading.Lock()


def read_progress():
    p = load_json(PROGRESS, None)
    if not p:
        p = {"start_date": None, "attempts": [], "plan_done": {}, "vocab": []}
    return p


def write_progress(p):
    tmp = PROGRESS.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, PROGRESS)


def log_attempt(task, item_id, score90, summary, weak=None):
    with _plock:
        p = read_progress()
        if weak:
            ww = p.setdefault("weak_words", {})
            for w in weak:
                w = w.lower().strip(".,!?;:\"'")
                if len(w) > 1:
                    ww[w] = ww.get(w, 0) + 1
        p["attempts"].append({"ts": time.time(), "date": datetime.date.today().isoformat(), "task": task,
                              "item": item_id, "score": score90, "summary": summary})
        p["attempts"] = p["attempts"][-5000:]
        write_progress(p)


@app.get("/api/progress")
def api_progress():
    return read_progress()


@app.post("/api/progress")
async def api_progress_set(req: Request):
    body = await req.json()
    with _plock:
        p = read_progress()
        for k in ("start_date", "plan_done", "vocab", "settings", "weak_words"):
            if k in body:
                p[k] = body[k]
        write_progress(p)
    return p


# ------------------------------------------------------------------ speaking
@app.post("/api/speak")
async def api_speak(audio: UploadFile = File(...), task: str = Form(...), item: str = Form("{}")):
    it = json.loads(item or "{}")
    raw = tempfile.NamedTemporaryFile(delete=False, suffix=".webm")
    raw.write(await audio.read()); raw.close()
    wav = str(DATA / "recordings" / f"{task}_{int(time.time())}.wav")
    try:
        scoring.to_wav(raw.name, wav)
    finally:
        os.unlink(raw.name)
    try:
        if task in ("read_aloud", "repeat_sentence", "pron_drill", "shadowing"):
            ref = it.get("text", "")
            res = scoring.score_reference(task if task != "shadowing" else "repeat_sentence", ref, wav)
            if task == "shadowing":
                res["task"] = "shadowing"
        elif task == "answer_short_question":
            res = scoring.score_open(task, wav)
            res["answer"] = llm.check_short_answer(it.get("question", ""), it.get("answers", []), res["transcript"]) \
                if res["transcript"] else {"correct": False, "why": "No answer heard."}
            res["estimate90"] = 90 if res["answer"]["correct"] else 10
        else:
            rate = (1.9, 3.4)
            res = scoring.score_open(task, wav, rate)
            prompt_info = it.get("prompt_info") or it.get("description") or it.get("script") or it.get("situation") or ""
            if task == "summarize_group_discussion":
                prompt_info = "\n".join(f"{t['speaker']}: {t['text']}" for t in it.get("turns", []))
            if res["transcript"].strip() and llm.available():
                try:
                    res["content"] = llm.grade_speaking_content(task, prompt_info, it.get("keypoints", []), res["transcript"])
                    res["content"]["max"] = 6
                except Exception as e:
                    res["content"] = {"content": None, "feedback": f"LLM grading failed: {e}"}
            else:
                res["content"] = {"content": 0 if not res["transcript"].strip() else None, "max": 6,
                                  "feedback": "No speech detected." if not res["transcript"].strip() else "Start Ollama to get content scoring."}
            c = res["content"].get("content")
            cfrac = (c / 6) if isinstance(c, (int, float)) else 0.5
            res["content"]["score"] = c
            res["estimate90"] = scoring.to90(0.34 * cfrac + 0.33 * res["pronunciation"]["score"] / 5 + 0.33 * res["fluency"]["score"] / 5)
            if not res["transcript"].strip():
                res["estimate90"] = 10
        res["recording"] = "/recordings/" + Path(wav).name
        log_attempt(task, it.get("id"), res.get("estimate90"), {
            "pron": res.get("pronunciation", {}).get("score"), "flu": res.get("fluency", {}).get("score"),
            "content": res.get("content", {}).get("score") if isinstance(res.get("content"), dict) else None},
            weak=[r["word"] for r in res.get("rows", []) if r["status"] in ("misheard", "unclear")] +
                 [w["w"] for w in res.get("words", []) if w["p"] < 0.45 and "rows" not in res])
        return res
    except Exception as e:
        traceback.print_exc()
        return JSONResponse({"error": str(e)}, status_code=500)


# ------------------------------------------------------------------ writing / typing
_spell = None


def spell():
    global _spell
    if _spell is None:
        from spellchecker import SpellChecker
        _spell = SpellChecker()
    return _spell


def words_of(t):
    return re.findall(r"[A-Za-z][A-Za-z'\-]*", t)


def spelling_errors(text):
    ws = [w for w in words_of(text) if w.lower() == w or w.lower() not in spell()]
    bad = spell().unknown([w.lower().strip("'") for w in ws])
    return sorted([{"word": b, "suggest": spell().correction(b)} for b in bad if b], key=lambda x: x["word"])


def norm_words(t):
    return [w.lower().strip("'") for w in words_of(t)]


@app.post("/api/write")
async def api_write(req: Request):
    b = await req.json()
    task, it, text = b["task"], b.get("item", {}), b.get("text", "")
    wc = len(words_of(text))
    res = {"task": task, "words": wc}
    try:
        if task == "write_from_dictation":
            import difflib
            ref = norm_words(it["text"]); hyp = norm_words(text)
            got = 0; rows = []
            hyp_left = list(hyp)
            for w in ref:
                if w in hyp_left:
                    hyp_left.remove(w); got += 1; rows.append({"word": w, "ok": True})
                else:
                    close = difflib.get_close_matches(w, hyp_left, n=1, cutoff=0.6)
                    rows.append({"word": w, "ok": False, "typed": close[0] if close else ""})
            typed_wrong = {r.get("typed") for r in rows if not r["ok"]}
            res.update(score=got, max=len(ref), rows=rows, extra=[w for w in hyp_left if w not in typed_wrong])
            tips = []
            raw_ref, raw_hyp = words_of(it["text"]), words_of(text)
            if text.strip() and text.strip() == text.strip().upper() and len(raw_hyp) > 1:
                tips.append("Never type in BLOCK CAPITALS - the answer can score zero.")
            if raw_hyp and raw_ref and norm_words(raw_hyp[0])[:1] == norm_words(raw_ref[0])[:1] and raw_hyp[0][0].islower():
                tips.append(f"Start the sentence with a capital letter: '{raw_ref[0]}'.")
            hyp_case = {w.lower(): w for w in raw_hyp}
            for i, w in enumerate(raw_ref):
                if i > 0 and w[0].isupper() and w.lower() in hyp_case and hyp_case[w.lower()][0].islower():
                    tips.append(f"'{w}' needs a capital letter (names, days, months, places, titles like Professor Smith).")
            if text.strip() and not text.strip().endswith((".", "?", "!")):
                tips.append("End the sentence with a full stop.")
            if res["extra"]:
                tips.append("Extra words you typed that are not in the sentence: " + ", ".join(res["extra"]) + ". Never type two options.")
            res["tips"] = tips
            res["estimate90"] = scoring.to90(got / max(1, len(ref)))
        elif task == "summarize_written_text":
            sents = len([s for s in re.split(r"[.!?]+(?:\s|$)", text.strip()) if s.strip()])
            form = 1 if (5 <= wc <= 75 and sents == 1) else 0
            res.update(form=form, sentences=sents, spelling=spelling_errors(text))
            if form == 0:
                res["form_problem"] = "Must be exactly ONE sentence with 5-75 words (one full stop at the very end). Otherwise you score ZERO for everything."
            if llm.available() and wc:
                g = llm.grade_swt(it.get("passage", ""), text, wc, sents)
                res.update(llm=g)
                tot = (g["content"] / 4) * 0.5 + (g["grammar"] / 2) * 0.25 + (g["vocabulary"] / 2) * 0.25
                res["estimate90"] = scoring.to90(tot * form)
        elif task == "write_essay":
            form = 2 if 200 <= wc <= 300 else 1 if 120 <= wc <= 380 else 0
            paras = len([p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()])
            res.update(form=form, paragraphs=paras, spelling=spelling_errors(text))
            if form < 2:
                res["form_problem"] = f"{wc} words. Aim for 200-300 words. Under 120 or over 380 words scores ZERO."
            if llm.available() and wc > 30:
                g = llm.grade_essay(it.get("prompt", ""), text, wc)
                sp = max(0, 2 - len(res["spelling"]))
                res.update(llm=g, spelling_score=sp)
                tot = (g["content"] + g["development_structure_coherence"] + g["general_linguistic_range"] + g["grammar"] * 3 + g["vocabulary"] * 3 + form * 3 + sp * 3) / (6 + 6 + 6 + 6 + 6 + 6 + 6)
                res["estimate90"] = scoring.to90(tot if form else 0)
        elif task == "summarize_spoken_text":
            form = 2 if 50 <= wc <= 70 else 1 if 40 <= wc <= 100 else 0
            res.update(form=form, spelling=spelling_errors(text))
            if form < 2:
                res["form_problem"] = f"{wc} words. Write 50-70 words. Under 40 or over 100 scores ZERO."
            if llm.available() and wc:
                g = llm.grade_sst(it.get("script", ""), text, wc)
                sp = max(0, 2 - len(res["spelling"]))
                res.update(llm=g, spelling_score=sp)
                tot = (g["content"] / 4) * 0.4 + (g["grammar"] / 2) * 0.15 + (g["vocabulary"] / 2) * 0.15 + (form / 2) * 0.15 + (sp / 2) * 0.15
                res["estimate90"] = scoring.to90(tot if form else 0)
        elif task == "grammar":
            res.update(llm.grammar_coach(text))
        else:
            return JSONResponse({"error": "unknown task"}, status_code=400)
        if "estimate90" in res:
            log_attempt(task, it.get("id"), res["estimate90"], {"words": wc})
        return res
    except Exception as e:
        traceback.print_exc()
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/objective")
async def api_objective(req: Request):
    """Reading / listening auto-marked tasks: client computes score, server just logs it."""
    b = await req.json()
    log_attempt(b["task"], b.get("item_id"), b.get("estimate90"), {"score": b.get("score"), "max": b.get("max")})
    return {"ok": True}


# ------------------------------------------------------------------ generate new practice items
@app.post("/api/generate")
async def api_generate(req: Request):
    b = await req.json()
    kind = b["kind"]
    if not llm.available():
        return JSONResponse({"error": "The local AI (Ollama) is not running."}, status_code=503)
    try:
        it = llm.generate(kind, b.get("avoid", ""))
        it["id"] = f"gen-{kind}-{int(time.time())}"
        it["generated"] = True
        return it
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/grammar")
async def api_grammar(req: Request):
    b = await req.json()
    return llm.grammar_coach(b.get("text", ""))


# ------------------------------------------------------------------ static
app.mount("/media", StaticFiles(directory=str(CONTENT)), name="media")
app.mount("/recordings", StaticFiles(directory=str(DATA / "recordings")), name="recordings")
app.mount("/", StaticFiles(directory=str(ROOT / "web"), html=True), name="web")

if __name__ == "__main__":
    port = int(os.environ.get("PTE_PORT", "8765"))
    threading.Thread(target=scoring.model, daemon=True).start()  # load Whisper in the background
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
