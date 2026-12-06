"""PTE Master - local practice app server (FastAPI). Run: python server.py  -> http://127.0.0.1:8765"""
import os, sys, json, re, time, hashlib, tempfile, threading, datetime, traceback, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from fastapi import FastAPI, UploadFile, File, Form, Request, Body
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


@app.middleware("http")
async def _no_stale_ui(request: Request, call_next):
    """The app window must re-check its HTML/JS/CSS each time (cheap: ETag), so an update takes effect at once."""
    resp = await call_next(request)
    if request.url.path == "/" or request.url.path.endswith((".html", ".js", ".css")):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.exception_handler(Exception)
async def _json_errors(request: Request, exc: Exception):
    """Any unexpected error comes back as JSON with the real reason (not a plain-text 'Internal Server Error')."""
    traceback.print_exception(exc)
    return JSONResponse({"error": f"{type(exc).__name__}: {exc}"}, status_code=500)

# ------------------------------------------------------------------ TTS (Kokoro, offline)
_tts = None
_tts_lock = threading.RLock()  # re-entrant: synth() holds it while calling tts_engine()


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


WARM = {"whisper": False, "sounds": False, "voice": False, "ai": False}


def warm_all():
    """Load and run every model once, so the first real answer is as fast as the rest."""
    import numpy as np
    try:
        scoring.model()
        rng = np.random.default_rng(0)
        noise = (rng.standard_normal(16000 * 2) * 0.05).astype(np.float32)
        list(scoring.model().transcribe(noise, language="en", beam_size=1)[0])
        WARM["whisper"] = True
    except Exception:
        traceback.print_exc()
    try:
        synth("Hello, welcome to PTE Master.", "af_heart", 1.0)
        WARM["voice"] = True
    except Exception:
        traceback.print_exc()
    try:
        import phonemes
        if phonemes.available():
            phonemes.expected("hello"); phonemes.ipa_with_stress("hello")
            phonemes.recognise((np.random.default_rng(1).standard_normal(16000) * 0.05).astype(np.float32))
            WARM["sounds"] = True
    except Exception:
        traceback.print_exc()
    WARM["speech_done"] = True  # even if a part failed, stop showing "warming up"
    try:
        if llm.available():
            llm.ask_json("Reply with JSON.", 'Return {"ok": true}', timeout=120)
            WARM["ai"] = True
    except Exception:
        traceback.print_exc()
    WARM["ai_done"] = True


@app.get("/api/status")
def api_status():
    return {"llm": llm.available(), "whisper_loaded": scoring._model is not None, "warm": WARM,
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


REPO = "manitdangal/pte-master"
_upd = {"t": 0, "data": None}


def _ver(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:3]) or (0,)


@app.get("/api/update")
def api_update(force: int = 0):
    """Is there a newer release on GitHub? Cached for 6 hours. Works offline (just says no update)."""
    current = (ROOT / "VERSION").read_text(encoding="utf-8").strip() if (ROOT / "VERSION").exists() else "0"
    if force or not _upd["data"] or time.time() - _upd["t"] > 6 * 3600:
        try:
            import httpx
            hdr = {"User-Agent": "PTE-Master-App"}
            d = None
            # 1) the releases API (exact and up to date; limited to 60 checks an hour per internet connection)
            try:
                j = httpx.get(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=6, headers=hdr).json()
                if j.get("tag_name"):
                    tag = j["tag_name"].lstrip("v")
                    exe = next((a["browser_download_url"] for a in j.get("assets", []) if a["name"].lower().endswith(".exe")), None)
                    d = {"latest": tag, "url": j.get("html_url"), "installer": exe or j.get("html_url"),
                         "notes": (j.get("body") or "")[:1500], "name": j.get("name") or f"PTE Master v{tag}"}
            except Exception:
                pass
            # 2) fallback with no rate limit: the release page redirect .../releases/latest -> .../releases/tag/v1.2.0
            if d is None:
                r = httpx.get(f"https://github.com/{REPO}/releases/latest", timeout=8, headers=hdr, follow_redirects=False)
                m = re.search(r"/releases/tag/v?([\w.\-]+)$", r.headers.get("location", ""))
                if not m:
                    raise ValueError("no release found")
                tag = m.group(1)
                d = {"latest": tag, "url": f"https://github.com/{REPO}/releases/tag/v{tag}",
                     "installer": f"https://github.com/{REPO}/releases/download/v{tag}/PTE-Master-Setup-{tag}.exe", "notes": "", "name": f"PTE Master v{tag}"}
            _upd.update(t=time.time(), data=d)
        except Exception as e:
            return {"current": current, "newer": False, "error": f"Could not check for updates ({type(e).__name__}). Check your internet connection."}
    d = _upd["data"]
    return {"current": current, **d, "newer": _ver(d["latest"]) > _ver(current)}


@app.post("/api/reset")
def api_reset():
    """Start again from zero. A backup is kept so the reset can be undone."""
    with _plock:
        bdir = DATA / "backups"; bdir.mkdir(exist_ok=True)
        if PROGRESS.exists():
            shutil.copy(PROGRESS, bdir / f"progress-{datetime.datetime.now():%Y%m%d-%H%M%S}.json")
        write_progress({"start_date": None, "attempts": [], "plan_done": {}, "vocab": [], "weak_words": {}})
        removed = 0
        for f in (DATA / "recordings").glob("*.wav"):
            try:
                f.unlink(); removed += 1
            except OSError:
                pass
    return {"ok": True, "recordings_removed": removed}


@app.post("/api/reset/undo")
def api_reset_undo():
    bdir = DATA / "backups"
    backups = sorted(bdir.glob("progress-*.json")) if bdir.exists() else []
    if not backups:
        return JSONResponse({"error": "No backup to restore."}, status_code=404)
    with _plock:
        shutil.copy(backups[-1], PROGRESS)
    return {"ok": True, "restored": backups[-1].name}


@app.post("/api/progress")
def api_progress_set(body: dict = Body(...)):
    with _plock:
        p = read_progress()
        for k in ("start_date", "plan_done", "vocab", "settings", "weak_words"):
            if k in body:
                p[k] = body[k]
        write_progress(p)
    return p


# ------------------------------------------------------------------ speaking
def _prompt_info(task, it):
    if task == "summarize_group_discussion":
        return "\n".join(f"{t['speaker']}: {t['text']}" for t in it.get("turns", []))
    return it.get("prompt_info") or it.get("description") or it.get("script") or it.get("situation") or ""


def _grade_content(task, it, transcript):
    if not transcript.strip():
        return {"content": 0, "score": 0, "max": 6, "feedback": "No speech detected."}
    if not llm.available():
        return {"content": None, "score": None, "max": 6, "feedback": "Start the AI examiner (Ollama) to get content scoring."}
    try:
        c = llm.grade_speaking_content(task, _prompt_info(task, it), it.get("keypoints", []), transcript)
        c["max"] = 6; c["score"] = c.get("content")
        return c
    except Exception as e:
        return {"content": None, "score": None, "max": 6, "feedback": f"AI grading failed: {e}"}


def _content_zero(res):
    """PTE rule: content 0 (off-topic, memorised filler) -> not scored further."""
    c = res.get("content")
    if isinstance(c, dict) and c.get("score") == 0 and res.get("transcript", "").strip() and not res.get("zero_rule"):
        scoring.zero_rule(res, "the answer did not cover this question")


def _open_estimate(content, pron5, flu5, transcript):
    if not transcript.strip():
        return 10
    c = content.get("score") if content else None
    if c == 0:
        return 10
    cfrac = (c / 6) if isinstance(c, (int, float)) else 0.5
    return scoring.to90(0.34 * cfrac + 0.33 * pron5 / 5 + 0.33 * flu5 / 5)


def _weak_words(res):
    out = []
    for r in res.get("rows", []):
        if r["status"] in ("misheard", "unclear") or (r.get("score") is not None and r["score"] < 60 and r["status"] != "missed"):
            out.append(r["word"])
    if "rows" not in res:
        out += [w["w"] for w in res.get("words", []) if w.get("p", 1) < 0.45 or (w.get("score") is not None and w["score"] < 60)]
    return out


def _log_speaking(task, it, res):
    log_attempt(task, it.get("id"), res.get("estimate90"), {
        "pron": res.get("pronunciation", {}).get("score"), "flu": res.get("fluency", {}).get("score"),
        "content": res.get("content", {}).get("score") if isinstance(res.get("content"), dict) else None},
        weak=_weak_words(res))


@app.post("/api/speak")
def api_speak(audio: UploadFile = File(...), task: str = Form(...), item: str = Form("{}"), defer: str = Form("")):
    """Scores a spoken answer. With defer=1 the slow AI content grading is skipped here; the app then calls
    /api/content so the speech scores appear at once and the content feedback a few seconds later."""
    t0 = time.time()
    try:
        it = json.loads(item or "{}")
        raw = tempfile.NamedTemporaryFile(delete=False, suffix=".webm")
        raw.write(audio.file.read()); raw.close()
        wav = str(DATA / "recordings" / f"{task}_{int(time.time() * 1000)}.wav")
        try:
            scoring.to_wav(raw.name, wav)
        finally:
            os.unlink(raw.name)
        if task in ("read_aloud", "repeat_sentence", "pron_drill", "shadowing"):
            res = scoring.score_reference(task if task != "shadowing" else "repeat_sentence", it.get("text", ""), wav)
            if task == "shadowing":
                res["task"] = "shadowing"
        elif task == "answer_short_question":
            res = scoring.score_open(task, wav)
            res["answer"] = llm.check_short_answer(it.get("question", ""), it.get("answers", []), res["transcript"]) \
                if res["transcript"] else {"correct": False, "why": "No answer heard."}
            res["estimate90"] = 90 if res["answer"]["correct"] else 10
        else:
            res = scoring.score_open(task, wav, (1.9, 3.4))
            if defer and res["transcript"].strip() and llm.available():
                res["content"] = {"pending": True, "max": 6, "score": None}
            else:
                res["content"] = _grade_content(task, it, res["transcript"])
                _content_zero(res)
            res["estimate90"] = _open_estimate(res["content"], res["pronunciation"]["score"], res["fluency"]["score"], res["transcript"])
        res["recording"] = "/recordings/" + Path(wav).name
        res["seconds"] = round(time.time() - t0, 2)
        if not (isinstance(res.get("content"), dict) and res["content"].get("pending")):
            _log_speaking(task, it, res)
        return res
    except Exception as e:
        traceback.print_exc()
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/content")
def api_content(b: dict = Body(...)):
    """Second half of a deferred /api/speak: AI content grading + final estimate, then the attempt is saved."""
    task, it, res = b["task"], b.get("item", {}), b.get("result", {})
    content = _grade_content(task, it, res.get("transcript", ""))
    est = _open_estimate(content, res.get("pronunciation", {}).get("score", 0), res.get("fluency", {}).get("score", 0),
                         res.get("transcript", ""))
    res.update(content=content, estimate90=est)
    res.setdefault("pronunciation", {}); res.setdefault("fluency", {}); res.setdefault("tips", [])
    _content_zero(res)
    _log_speaking(task, it, res)
    out = {"content": content, "estimate90": est}
    if res.get("zero_rule"):
        out.update(pronunciation=res["pronunciation"], fluency=res["fluency"], zero_rule=True, zero_note=res["tips"][0])
    return out


# ------------------------------------------------------------------ writing / typing
_spell = None


def spell():
    global _spell
    if _spell is None:
        from spellchecker import SpellChecker
        _spell = SpellChecker()
        _spell.word_frequency.load_words(["apps", "app", "online", "email", "emails", "smartphone", "smartphones", "internet",
                                          "website", "websites", "wifi", "blog", "blogs", "covid", "laptop", "laptops", "selfie",
                                          "ebook", "ebooks", "podcast", "podcasts", "startup", "startups", "cyber", "cyberbullying"])
    return _spell


def words_of(t):
    return re.findall(r"[A-Za-z][A-Za-z'\-]*", t)


def spelling_errors(text):
    ws = [w for w in words_of(text) if w.lower() == w or w.lower() not in spell()]
    bad = spell().unknown([w.lower().strip("'") for w in ws])
    return sorted([{"word": b, "suggest": spell().correction(b)} for b in bad if b], key=lambda x: x["word"])


def norm_words(t):
    return [w.lower().strip("'") for w in words_of(t)]


def _grade_with_measures(task, grade_fn, text, weights):
    """Run the AI examiner and the measured analysis at the same time, then blend them."""
    from concurrent.futures import ThreadPoolExecutor
    import writing
    with ThreadPoolExecutor(2) as ex:
        f1 = ex.submit(grade_fn)
        f2 = ex.submit(writing.analyse, text, task)
        try:
            g = f1.result()
        except Exception as e:
            traceback.print_exc(); g = {"feedback": f"AI examiner error: {e}"}
        try:
            m = f2.result()
        except Exception:
            traceback.print_exc(); m = {}
    g = writing.blend(m, g, weights, text)
    g["measures"] = {k: m.get(k) for k in ("errors_per_100", "linkers", "academic_words", "avg_sentence_len", "paragraphs", "sentences") if k in m}
    if m.get("proofread"):
        g["proofread"] = m["proofread"]
    for k in ("content", "grammar", "vocabulary", "development_structure_coherence", "general_linguistic_range"):
        if k in g and g[k] is None:
            g[k] = 0
    return g


@app.post("/api/write")
def api_write(b: dict = Body(...)):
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
            t1 = re.sub(r"\b(e\.g|i\.e|etc|Dr|Mr|Mrs|Ms|Prof|vs|approx|U\.S|U\.K)\.", lambda m: m.group(0).replace(".", ""), text.strip(), flags=re.I)
            sents = len([s for s in re.split(r"[.!?]+(?:\s|$)", t1) if s.strip()])
            form = 1 if (5 <= wc <= 75 and sents == 1) else 0
            res.update(form=form, sentences=sents, spelling=spelling_errors(text))
            if form == 0:
                res["form_problem"] = "Must be exactly ONE sentence with 5-75 words (one full stop at the very end). Otherwise you score ZERO for everything."
            if llm.available() and wc:
                g = _grade_with_measures(task, lambda: llm.grade_swt(it.get("passage", ""), text, wc, sents), text,
                                         {"grammar": 1.0, "vocabulary": 0.5})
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
                g = _grade_with_measures(task, lambda: llm.grade_essay(it.get("prompt", ""), text, wc), text,
                                         {"grammar": 1.0, "vocabulary": 0.6, "development_structure_coherence": 0.7, "general_linguistic_range": 0.7})
                sp = max(0, 2 - len(res["spelling"]))
                res.update(llm=g, spelling_score=sp)
                # real PTE essay traits: content 6, form 2, structure 6, grammar 2, range 6, vocabulary 2, spelling 2 = 26
                tot = (g["content"] + form + g["development_structure_coherence"] + g["grammar"] + g["general_linguistic_range"] + g["vocabulary"] + sp) / 26
                res["estimate90"] = scoring.to90(tot if form else 0)
        elif task == "summarize_spoken_text":
            form = 2 if 50 <= wc <= 70 else 1 if 40 <= wc <= 100 else 0
            res.update(form=form, spelling=spelling_errors(text))
            if form < 2:
                res["form_problem"] = f"{wc} words. Write 50-70 words. Under 40 or over 100 scores ZERO."
            if llm.available() and wc:
                g = _grade_with_measures(task, lambda: llm.grade_sst(it.get("script", ""), text, wc), text,
                                         {"grammar": 1.0, "vocabulary": 0.5})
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
def api_objective(b: dict = Body(...)):
    """Reading / listening auto-marked tasks: client computes score, server just logs it."""
    log_attempt(b["task"], b.get("item_id"), b.get("estimate90"), {"score": b.get("score"), "max": b.get("max")})
    return {"ok": True}


# ------------------------------------------------------------------ generate new practice items
@app.post("/api/generate")
def api_generate(b: dict = Body(...)):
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
def api_grammar(b: dict = Body(...)):
    return llm.grammar_coach(b.get("text", ""))


# ------------------------------------------------------------------ static
app.mount("/media", StaticFiles(directory=str(CONTENT)), name="media")
app.mount("/recordings", StaticFiles(directory=str(DATA / "recordings")), name="recordings")
app.mount("/", StaticFiles(directory=str(ROOT / "web"), html=True), name="web")

if __name__ == "__main__":
    port = int(os.environ.get("PTE_PORT", "8765"))
    threading.Thread(target=warm_all, daemon=True).start()  # load every model in the background
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
