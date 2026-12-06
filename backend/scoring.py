"""Speech scoring for PTE practice.

Uses faster-whisper as an "unbiased machine listener": if Whisper does not hear the
word you meant, the PTE computer very likely will not either. From the word timings and
confidences we estimate Content, Pronunciation and Oral Fluency the way PTE describes them.
All scores are ESTIMATES for practice, not official Pearson scores.
"""
import os, glob, site, re, subprocess, difflib, threading, wave
import numpy as np

_sp = [site.getusersitepackages()] + (site.getsitepackages() if hasattr(site, "getsitepackages") else [])
for d in [x for p in _sp for x in glob.glob(p + "/nvidia/*/bin")]:  # CUDA libraries from the nvidia-* pip packages
    try:
        os.add_dll_directory(d); os.environ["PATH"] = d + ";" + os.environ["PATH"]
    except Exception:
        pass

_model = None
_lock = threading.RLock()  # re-entrant: transcribe() holds it while calling model()


def model():
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel
            def load(name, **kw):
                local = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "whisper-" + name)
                if os.path.exists(os.path.join(local, "model.bin")):  # the installer's private copy (plain files)
                    return WhisperModel(local, **kw)
                try:  # use the downloaded copy first, so the app starts fast and works offline
                    return WhisperModel(name, local_files_only=True, **kw)
                except Exception:
                    return WhisperModel(name, **kw)
            import config
            c = config.get()
            try:
                _model = load(c["whisper_model"], device=c["device"], compute_type=c["whisper_compute"])
            except Exception:
                _model = load("small.en", device="cpu", compute_type="int8")
        return _model


FILLERS = {"um", "uh", "er", "ah", "hmm", "erm", "eh", "mm", "uhm", "umm", "uhh"}


def _decode_av(src):
    """Decode with PyAV directly (16 kHz mono int16). faster-whisper's decode_audio passes an argument
    (metadata_errors) that newer PyAV versions removed, so it fails on a fresh install."""
    import av
    from av.audio.resampler import AudioResampler
    rs = AudioResampler(format="s16", layout="mono", rate=16000)
    out = []
    with av.open(src, mode="r") as c:
        for frame in c.decode(c.streams.audio[0]):
            frame.pts = None
            out += [f.to_ndarray().reshape(-1) for f in rs.resample(frame)]
        out += [f.to_ndarray().reshape(-1) for f in rs.resample(None)]
    return np.concatenate(out).astype("<i2") if out else np.zeros(0, "<i2")


def to_wav(src, dst):
    """Any recording (webm/ogg/wav) -> 16 kHz mono 16-bit wav. Uses PyAV (bundled with faster-whisper), so no ffmpeg install is needed."""
    errors = []
    try:
        pcm = _decode_av(src)
        with wave.open(dst, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
            w.writeframes(pcm.tobytes())
        return
    except Exception as e:
        errors.append(f"PyAV: {e}")
    try:
        from faster_whisper.audio import decode_audio
        a = decode_audio(src, sampling_rate=16000)
        with wave.open(dst, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
            w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
        return
    except Exception as e:
        errors.append(f"faster-whisper: {e}")
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", dst], check=True,
                       capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return
    except Exception as e:
        errors.append(f"ffmpeg: {e}")
    raise RuntimeError("Could not read the recording. " + " | ".join(errors))


def load_wav(p):
    w = wave.open(p)
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    w.close()
    return a


def norm(w):
    w = w.lower().replace("’", "'")
    w = re.sub(r"[^a-z0-9']", "", w)
    return w.strip("'")


NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six",
       "7": "seven", "8": "eight", "9": "nine", "10": "ten", "11": "eleven", "12": "twelve",
       "20": "twenty", "30": "thirty", "40": "forty", "50": "fifty", "100": "hundred"}


def transcribe(wav_path):
    a = load_wav(wav_path)
    dur = len(a) / 16000
    # silence guard: Whisper invents words ("much", "thank you") on silent audio
    win = 800  # 50 ms
    if len(a) >= win:
        rms = np.sqrt(np.mean(a[: len(a) // win * win].reshape(-1, win) ** 2, axis=1))
        if (rms > 0.006).sum() < 4 or rms.max() < 0.02:  # no real voice (clicks, room noise)
            return [], dur
    with _lock:
        segs, _ = model().transcribe(
            a, language="en", beam_size=5, word_timestamps=True, vad_filter=False,
            condition_on_previous_text=False,
            initial_prompt="Um, uh, so, well. Okay.")  # lets Whisper write fillers it hears
        words = []
        for s in segs:
            for w in (s.words or []):
                t = w.word.strip()
                for piece in t.split():
                    n = norm(piece)
                    if n.isdigit() and n in NUM:
                        n = NUM[n]
                    if not n:
                        continue
                    words.append({"w": piece, "n": n, "start": round(float(w.start), 2), "end": round(float(w.end), 2),
                                  "p": round(float(w.probability), 3)})
    return words, dur


# ---------------------------------------------------------------- fluency
# Pearson's Oral Fluency scale (0-5), from the PTE Academic score guide:
#   5 Native-like   smooth rhythm and phrasing; no hesitations, repetitions or false starts
#   4 Advanced      smooth rhythm and phrasing; no more than one hesitation, one repetition or false start
#   3 Good          acceptable speed, may be uneven; more than one hesitation but most words in continuous
#                   phrases; few repetitions or false starts; no long pauses; not staccato
#   2 Intermediate  uneven or staccato; multiple hesitations, repetitions and/or false starts
#   1 Limited       irregular phrasing, staccato or syllable-by-syllable timing, many hesitations
#   0 Disfluent     slow and laboured, little phrase grouping, long pauses, most words isolated
# A pause at a comma or full stop is natural phrasing, not a hesitation.
BANDS = {5: "Native-like", 4: "Advanced", 3: "Good", 2: "Intermediate", 1: "Limited", 0: "Disfluent"}
HESITATION, LONG_PAUSE, LONG_PAUSE_AT_PUNCT, PHRASE_BREAK = 0.5, 1.2, 2.0, 0.35


def silences(audio, min_len=PHRASE_BREAK):
    """Silent stretches measured from the sound itself (Whisper's word times stretch over pauses, so they hide them).
    Returns [(start, end)] in seconds."""
    if audio is None or len(audio) < 1600:
        return []
    hop = 320  # 20 ms
    fr = audio[: len(audio) // hop * hop].reshape(-1, hop)
    rms = np.sqrt(np.mean(fr ** 2, axis=1))
    floor, speech = np.percentile(rms, 10), np.percentile(rms, 90)
    thr = max(floor * 3, speech * 0.1, 0.003)
    quiet = rms < thr
    out, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * 0.02 >= min_len:
                out.append((i * 0.02, j * 0.02))
            i = j
        else:
            i += 1
    return out


def _gaps(spoken, audio):
    """(word before the gap, gap length) for every pause between two spoken words.
    Uses measured silences when the audio is given, else Whisper's word times."""
    if audio is None:
        return [(a, b["start"] - a["end"]) for a, b in zip(spoken, spoken[1:])]
    first, last = spoken[0]["start"], spoken[-1]["end"]
    out = []
    for s, e in silences(audio):
        if s <= first or e >= last:  # before the first word or after the last one: not a pause in speech
            continue
        mid = (s + e) / 2
        before = [w for w in spoken if w["start"] < mid]
        if before:
            out.append((before[-1], e - s))
    return out


def false_start(a, b, cut=False):
    """True when word a looks like a wrong start of the next word b, which the speaker then said again:
    a cut-off word ('conver-' -> 'conversion') or a wrong word corrected straight away ('conversation' -> 'conversion').
    cut: the recogniser wrote word a as cut off ('conver-'). Short real words ('the theory') are not false starts."""
    if a == b or len(a) < 2 or len(b) < 4:
        return False
    if b.startswith(a) and (cut or len(a) >= 4):  # cut-off word
        return True
    if len(a) < 4:
        return False
    return a[:4] == b[:4] and difflib.SequenceMatcher(None, a, b).ratio() >= 0.6


def fluency(words, dur, expected_rate=(2.2, 3.4), pause_ok=None, audio=None, ref_pairs=None):
    """pause_ok: normalised words that end a phrase in the reference text (before , . ; : ? !).
    audio: the 16 kHz recording, so pauses are measured from the sound itself.
    ref_pairs: neighbouring word pairs in the reference text (never counted as a restart)."""
    pause_ok = pause_ok or set()
    spoken = [w for w in words if w["n"] not in FILLERS]
    fill = [w for w in words if w["n"] in FILLERS]
    out = {"word_count": len(spoken), "fillers": [f["w"] for f in fill]}
    if not spoken:
        out.update(score=0, band=BANDS[0], rate=0, pauses=[], long_pauses=[], restarts=[], start_delay=None,
                   notes=["No speech was detected. Speak within 3 seconds of the beep, or the microphone closes."])
        return out
    start, end = words[0]["start"], words[-1]["end"]
    talk = max(end - start, 0.5)
    n = len(spoken)
    rate = n / talk
    pauses, longp, breaks = [], [], 0
    for a, gap in _gaps(spoken, audio):
        at_punct = a["n"] in pause_ok or a["w"].rstrip()[-1:] in ",.;:?!"  # end of a sentence/clause (reference text or Whisper's punctuation)
        if gap >= PHRASE_BREAK and not at_punct:
            breaks += 1
        if gap >= (LONG_PAUSE_AT_PUNCT if at_punct else LONG_PAUSE):
            longp.append({"after": a["w"], "gap": round(gap, 2), "at": a["end"]})
        elif gap >= HESITATION and not at_punct:
            pauses.append({"after": a["w"], "gap": round(gap, 2), "at": a["end"]})
    restarts = []
    ns = [w["n"] for w in spoken]
    ref_pairs = ref_pairs or set()
    for i in range(1, len(ns)):
        if (ns[i - 1], ns[i]) in ref_pairs:  # the text itself has these two words together
            continue
        if ns[i] == ns[i - 1] and ns[i] not in {"that", "had", "very", "so"}:
            restarts.append(" ".join(ns[max(0, i - 2):i + 1]))
        elif false_start(ns[i - 1], ns[i], cut=spoken[i - 1]["w"].rstrip().endswith(("-", "—", "…", "..."))):  # self-correction: "conversation conversion", "conver- conversion"
            restarts.append(f"{spoken[i - 1]['w'].strip('.,;:?!-')} → {spoken[i]['w'].strip('.,;:?!')}")
        elif i >= 3 and ns[i - 1] == ns[i - 3] and ns[i] == ns[i - 2] and ns[i] not in {"the", "a"}:
            restarts.append(" ".join(ns[i - 3:i + 1]))
    hes = len(pauses) + len(fill)          # hesitations: mid-phrase pauses and filler sounds
    dis = hes + len(restarts)              # all disfluencies
    run = n / (breaks + 1)                 # average words per continuous phrase (staccato if small)
    lo, hi = expected_rate
    long_ = n >= 6
    # longer answers (Describe Image, Retell Lecture: 60-100 words) are allowed proportionally more slips
    if dis == 0 and not longp and (run >= 5 or not long_) and lo <= rate <= hi * 1.1:
        s = 5
    elif dis <= max(1, n // 40) and not longp and (run >= 4 or not long_) and lo * 0.85 <= rate <= hi * 1.2:
        s = 4
    elif dis <= max(3, n // 12) and not longp and (run >= 3 or not long_) and rate >= lo * 0.7:
        s = 3
    elif dis <= max(6, n // 6) and len(longp) <= max(2, n // 25) and (run >= 2 or not long_) and rate >= lo * 0.5:
        s = 2
    elif (run >= 1.4 or not long_) and rate >= lo * 0.35:
        s = 1
    else:
        s = 0
    notes = [f"Oral fluency {s}/5 ({BANDS[s]}): " + {
        5: "smooth rhythm and phrasing with no hesitations, repetitions or false starts.",
        4: "smooth overall, with only one small hesitation, repetition or false start.",
        3: "mostly continuous phrases, but with a few hesitations or an uneven rhythm.",
        2: "uneven or choppy, with several hesitations, repetitions or false starts.",
        1: "irregular phrasing, many hesitations - words come out in small pieces.",
        0: "slow and laboured, with long pauses - most words are isolated."}[s]]
    if start > 3.0:
        notes.append(f"You started {start:.1f}s after the beep. In the real exam the mic closes if you are silent for 3 seconds, and the answer scores zero. Start within 1 second.")
    elif start > 1.5:
        notes.append(f"You started {start:.1f}s after the beep. Start faster (under 1 second) - have your first words ready.")
    if rate < lo:
        notes.append(f"Too slow: {rate*60:.0f} words/min. Aim for about {int(lo*60)}-{int(hi*60)} words/min - smooth and steady, like a news reader.")
    elif rate > hi * 1.1:
        notes.append(f"Too fast: {rate*60:.0f} words/min. Fast speech makes the computer mishear words. Slow down a little and pronounce word endings.")
    else:
        notes.append(f"Good speed: {rate*60:.0f} words/min.")
    for p in longp:
        notes.append(f"Long pause ({p['gap']}s) after \"{p['after']}\". Long pauses cut your fluency score. If you forget a word, keep going - never stop.")
    if pauses:
        notes.append(f"{len(pauses)} hesitation(s) in the middle of a phrase (after: {', '.join(p['after'] for p in pauses[:6])}). Pause only at commas and full stops.")
    if long_ and run < 3 and s < 5:
        notes.append(f"Choppy rhythm: on average only {run:.1f} words between breaks. Say whole phrases in one breath (e.g. 'in the last ten years' as one unit).")
    if fill:
        notes.append(f"Filler sounds detected ({', '.join(f['w'] for f in fill[:6])}). Replace 'umm/uhh' with silence of under half a second, or just continue.")
    if restarts:
        notes.append(f"Repeated words, restarts or self-corrections (false starts): {'; '.join(restarts[:4])}. "
                     "Do NOT go back to correct a mistake: the wrong word already cost one content point, and going back "
                     "adds an extra word (another content error) and a false start (lower fluency). Just keep going.")
    out.update(score=s, band=BANDS[s], rate=round(rate * 60), pauses=pauses, long_pauses=longp, restarts=restarts,
               phrase_len=round(run, 1), start_delay=round(start, 2), duration=round(dur, 1), notes=notes)
    return out


# ---------------------------------------------------------------- pronunciation hints
def sound_hint(ref, heard):
    """Explain a likely accent problem when the computer heard `heard` instead of `ref`."""
    r, h = ref.lower(), (heard or "").lower()
    tips = []
    if "v" in r and ("w" in h or "b" in h) and "v" not in h:
        tips.append("V sound: touch your top teeth to your lower lip and buzz - 'very', 'vine'. Do not round the lips like W.")
    if "w" in r and "v" in h:
        tips.append("W sound: round your lips like 'oo' and do not touch your teeth - 'wine', 'west'.")
    if "th" in r and "th" not in h:
        tips.append("TH sound: put the tip of your tongue between your teeth and blow - 'think', 'the', 'this'. Not 't' or 'd'.")
    if "z" in r and ("j" in h or ("s" in h and "z" not in h)):
        tips.append("Z sound: a buzzing 's' (zzz) - 'zero', 'zone'. Not 'j' as in 'jero'.")
    if "sh" in r and "sh" not in h and "s" in h:
        tips.append("SH sound: push your lips forward - 'shh'. 'she', 'shop' - not 'see', 'sop'.")
    if "f" in r and "p" in h and "f" not in h:
        tips.append("F sound: top teeth on lower lip and blow air - 'fine', not 'pine'.")
    if (r.endswith("s") and not h.endswith("s")) or (r.endswith("ed") and not h.endswith("ed") and not h.endswith("d")):
        tips.append("Word ending dropped: say the final 's' / 'ed' clearly - the computer counts endings ('increases', 'developed').")
    if r.endswith(("t", "d", "k", "p")) and h and not h.endswith(r[-1]):
        tips.append(f"Final '{r[-1]}' sound is weak. Finish the word: release the last consonant.")
    if len(r) >= 8 and not tips:
        tips.append("Long word: break it into syllables, find the stressed syllable and say that one louder and longer (e.g. de-VEL-op-ment, ENG-in-EER).")
    if not tips:
        tips.append("Say this word more slowly and clearly. Open your mouth fully for the vowel and finish the last sound.")
    return tips


def pron_from_probs(words):
    sp = [w for w in words if w["n"] not in FILLERS]
    if not sp:
        return 0.0, []
    clarity = float(np.mean([min(1.0, w["p"] / 0.85) for w in sp]))
    unclear = [w for w in sp if w["p"] < 0.5]
    return clarity, unclear


def clarity_to5(c):
    for thr, s in ((0.95, 5), (0.9, 4.5), (0.85, 4), (0.78, 3.5), (0.7, 3), (0.62, 2.5), (0.55, 2), (0.45, 1.5), (0.35, 1)):
        if c >= thr:
            return s
    return 0.5 if c > 0 else 0


# ---------------------------------------------------------------- reference-text tasks
def align(ref_text, words):
    ref_tokens = [t for t in re.findall(r"[A-Za-z0-9'’\-]+", ref_text)]
    ref = []
    for t in ref_tokens:
        for piece in t.split("-"):
            n = norm(piece)
            if n:
                ref.append({"w": piece, "n": n})
    hyp = [w for w in words if w["n"] not in FILLERS]
    sm = difflib.SequenceMatcher(None, [r["n"] for r in ref], [h["n"] for h in hyp], autojunk=False)
    rows, inserted = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                h = hyp[j1 + k]
                st = "ok" if h["p"] >= 0.6 else "unclear"
                rows.append({"word": ref[i1 + k]["w"], "status": st, "p": h["p"], "heard": h["w"], "t": h["start"],
                             "start": h["start"], "end": h["end"]})
        elif op == "replace":
            heard = hyp[j1:j2]
            for k in range(i2 - i1):
                hw = heard[k]["w"] if k < len(heard) else (heard[-1]["w"] if heard else "")
                hk = heard[min(k, len(heard) - 1)] if heard else None
                rows.append({"word": ref[i1 + k]["w"], "status": "misheard", "heard": hw, "p": 0,
                             "t": hk["start"] if hk else None, "start": hk["start"] if hk else None,
                             "end": hk["end"] if hk else None,
                             "tips": sound_hint(ref[i1 + k]["n"], norm(hw))})
            if j2 - j1 > i2 - i1:
                inserted += [h["w"] for h in heard[i2 - i1:]]
        elif op == "delete":
            for k in range(i1, i2):
                rows.append({"word": ref[k]["w"], "status": "missed", "heard": "", "p": 0})
        elif op == "insert":
            inserted += [h["w"] for h in hyp[j1:j2]]
    return rows, inserted, len(ref)


def phoneme_pass(wav, items):
    """Sound-by-sound score for every word (adds score/ipa/phones to items). None if the model is unavailable."""
    try:
        import phonemes
        if not phonemes.available():
            return None
        items_ = [dict(it, word=it["word"]) for it in items]
        for it in items_:
            if it.get("status") == "missed":
                it["start"] = None
        overall = phonemes.score_words(load_wav(wav), items_)
        for it, r in zip(items, items_):
            for k in ("score", "ipa", "phones", "ptips"):
                if k in r:
                    it[k] = r[k]
        return overall
    except Exception as e:
        import traceback; traceback.print_exc()
        return None


def blend_pron(pron5, phon):
    p2 = max(0.0, min(5.0, (phon - 35) / 60 * 5))
    return round((0.45 * pron5 + 0.55 * p2) * 2) / 2


def to90(frac):
    return int(round(10 + 80 * max(0.0, min(1.0, frac))))


def phrase_ends(ref_text):
    """Words in the reference text that come right before punctuation: a pause after them is natural."""
    return {norm(m.group(1).split("-")[-1]) for m in re.finditer(r"([A-Za-z0-9'’\-]+)\s*[,.;:?!—–]", ref_text)}


def ref_pairs(ref_text):
    """Neighbouring word pairs in the reference text."""
    ns = [norm(p) for t in re.findall(r"[A-Za-z0-9'’\-]+", ref_text) for p in t.split("-") if norm(p)]
    return set(zip(ns, ns[1:]))


PRON_BANDS = {5: "Native-like", 4: "Advanced", 3: "Good", 2: "Intermediate", 1: "Intrusive", 0: "Non-English"}


def pron_band(pron5, intelligible, sounds=None):
    """Pearson's Pronunciation scale is about how much of the speech a listener understands:
    5 all sounds easily understood; 4 a few words unclear; 3 some words distorted; 2 at least 2/3 intelligible;
    1 at least half intelligible; 0 less than half. The measured score is capped by the band that the
    share of intelligible words allows."""
    cap = 5.0
    if intelligible < 0.5:
        cap = 0.0
    elif intelligible < 2 / 3:
        cap = 1.0
    elif intelligible < 0.8:
        cap = 2.0
    elif intelligible < 0.9:
        cap = 3.0
    elif intelligible < 0.97 or (sounds is not None and sounds < 80):
        cap = 4.0
    s = min(pron5, cap)
    return s, PRON_BANDS[int(s)]


def zero_rule(res, why):
    """PTE: if Content scores 0, the response is not scored further (pronunciation and fluency are 0 too)."""
    res["pronunciation"]["score"] = 0
    res["pronunciation"]["band"] = PRON_BANDS[0]
    res["fluency"]["score"] = 0
    res["fluency"]["band"] = BANDS[0]
    res["zero_rule"] = True
    res["tips"] = [f"Content scored 0 ({why}). In the real PTE a response with zero content is not scored further, "
                   "so pronunciation and fluency also count as 0."] + res.get("tips", [])
    return res


def score_reference(task, ref_text, wav):
    words, dur = transcribe(wav)
    rows, inserted, n = align(ref_text, words)
    ok = sum(1 for r in rows if r["status"] in ("ok", "unclear"))
    mis = [r for r in rows if r["status"] == "misheard"]
    missed = [r for r in rows if r["status"] == "missed"]
    flu = fluency(words, dur, (2.0, 3.3) if task == "read_aloud" else (2.0, 3.5), pause_ok=phrase_ends(ref_text), audio=load_wav(wav),
                  ref_pairs=ref_pairs(ref_text))
    # pronunciation: how many intended words the machine heard clearly
    said = [r for r in rows if r["status"] != "missed"]
    if said:
        vals = [1.0 if r["status"] == "ok" and r["p"] >= 0.8 else 0.75 if r["status"] == "ok" else 0.4 if r["status"] == "unclear" else 0.0
                for r in said]
        clarity = float(np.mean(vals))
    else:
        clarity = 0.0
    pron5 = clarity_to5(clarity) if words else 0
    phon = phoneme_pass(wav, rows) if words else None
    if phon is not None:
        pron5 = blend_pron(pron5, phon)
    intelligible = (sum(1 for r in said if r["status"] in ("ok", "unclear")) / len(said)) if said else 0.0
    pron5, pband = pron_band(pron5, intelligible, phon)
    if task == "repeat_sentence":
        frac = ok / max(1, n)
        content = 3 if frac >= 0.999 else 2 if frac >= 0.5 else 1 if frac > 0.15 else 0
        cmax = 3
    else:
        errors = len(mis) + len(missed) + len(inserted)
        content = max(0, n - errors)
        cmax = n
    cfrac = content / cmax if cmax else 0
    overall = to90(0.34 * cfrac + 0.33 * pron5 / 5 + 0.33 * flu["score"] / 5)
    tips = []
    if mis:
        tips.append("The computer heard a DIFFERENT word for: " + ", ".join(f"'{r['word']}' (heard '{r['heard']}')" for r in mis[:8]) + ". Click a red word to hear the correct pronunciation.")
    if missed:
        tips.append("Words skipped or not heard at all: " + ", ".join(r["word"] for r in missed[:10]) + ".")
    unclear = [r for r in rows if r["status"] == "unclear"]
    if unclear:
        tips.append("Heard but not clear (low confidence): " + ", ".join(r["word"] for r in unclear[:10]) + ". Open your mouth more and finish each word.")
    if inserted:
        tips.append("Extra words you added: " + ", ".join(w.strip(".,;:?!\"'") for w in inserted[:8]) + ". Extra words lower your content score.")
    tips.insert(0, f"Pronunciation {pron5:g}/5 ({pband}): {round(100 * intelligible)}% of the words you said were "
                   f"understood as the right word" + (f", sound accuracy {phon}/100." if phon is not None else "."))
    res = {
        "task": task, "transcript": " ".join(w["w"] for w in words), "words": words, "rows": rows,
        "content": {"score": content, "max": cmax},
        "pronunciation": {"score": pron5, "max": 5, "band": pband, "clarity": round(clarity, 3), "sounds": phon,
                          "intelligible": round(intelligible, 3)},
        "fluency": {**flu, "max": 5},
        "estimate90": overall, "tips": tips + flu.get("notes", []),
    }
    if words and content == 0:
        zero_rule(res, "almost none of the words matched the text")
        res["estimate90"] = 10
    return res


def score_open(task, wav, expected_rate=(1.9, 3.4)):
    """Speaking tasks without a fixed text (Describe Image, Retell Lecture, SGD, RTS, ASQ)."""
    words, dur = transcribe(wav)
    flu = fluency(words, dur, expected_rate, audio=load_wav(wav))
    clarity, unclear = pron_from_probs(words)
    pron5 = clarity_to5(clarity) if words else 0
    items = [{"word": w["w"], "start": w["start"], "end": w["end"], "p": w["p"]} for w in words if w["n"] not in FILLERS]
    phon = phoneme_pass(wav, items) if items else None
    if phon is not None:
        pron5 = blend_pron(pron5, phon)
        sc = {(it["word"], it["start"]): it for it in items}
        for w in words:
            it = sc.get((w["w"], w["start"]))
            if it:
                w.update(score=it.get("score"), ipa=it.get("ipa"), phones=it.get("phones"), ptips=it.get("ptips", []))
    sp = [w for w in words if w["n"] not in FILLERS]
    intelligible = (sum(1 for w in sp if w["p"] >= 0.5) / len(sp)) if sp else 0.0
    pron5, pband = pron_band(pron5, intelligible, phon)
    tips = []
    if sp:
        tips.append(f"Pronunciation {pron5:g}/5 ({pband}): the computer was sure about {round(100 * intelligible)}% of your words"
                    + (f", sound accuracy {phon}/100." if phon is not None else "."))
    if unclear:
        tips.append("Words the computer was NOT sure about: " + ", ".join(f"'{w['w']}'" for w in unclear[:12]) + ". These are the words to practise - say them slowly, then at normal speed.")
    return {"task": task, "transcript": " ".join(w["w"] for w in words), "words": words,
            "pronunciation": {"score": pron5, "max": 5, "band": pband, "clarity": round(clarity, 3), "sounds": phon,
                              "intelligible": round(intelligible, 3)},
            "fluency": {**flu, "max": 5}, "tips": tips + flu.get("notes", []), "duration": dur}
