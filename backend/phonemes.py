"""Sound-by-sound (phoneme) pronunciation scoring.

Expected sounds: espeak (the same phoneme set the recogniser was trained on).
Heard sounds: wav2vec2 phoneme recogniser (facebook/wav2vec2-lv-60-espeak-cv-ft), run on the GPU when possible.
Each word gets a 0-100 score from how many of its expected sounds were actually produced."""
import json, re, threading
import numpy as np

MODEL_ID = "facebook/wav2vec2-lv-60-espeak-cv-ft"
_lock = threading.RLock()
_m = {}

# ------------------------------------------------------------------ expected sounds
_backend = None


def _espeak():
    global _backend
    if _backend is None:
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        from phonemizer.backend import EspeakBackend
        _backend = EspeakBackend("en-us", preserve_punctuation=False, with_stress=False)
    return _backend


_ipa_cache = {}


def expected(word):
    """List of phones for one word, e.g. 'think' -> ['θ','ɪ','ŋ','k']."""
    w = re.sub(r"[^a-z']", "", word.lower())
    if not w:
        return []
    if w not in _ipa_cache:
        from phonemizer.separator import Separator
        with _lock:
            out = _espeak().phonemize([w], separator=Separator(phone=" ", word=" | ", syllable=""), strip=True)[0]
        _ipa_cache[w] = [p for p in out.replace("|", " ").split() if p]
    return _ipa_cache[w]


def ipa_with_stress(word):
    """Dictionary-style IPA with stress marks, for display: /ˈvaɪtəl/."""
    from phonemizer.backend import EspeakBackend
    w = re.sub(r"[^a-z']", "", word.lower())
    if not w:
        return ""
    key = "S:" + w
    if key not in _ipa_cache:
        _espeak()
        with _lock:
            if "stress" not in _m:
                _m["stress"] = EspeakBackend("en-us", preserve_punctuation=False, with_stress=True)
            _ipa_cache[key] = _m["stress"].phonemize([w], strip=True)[0]
    return _ipa_cache[key]


# ------------------------------------------------------------------ heard sounds
def _load():
    if "model" in _m:
        return _m["model"]
    with _lock:
        if "model" in _m:
            return _m["model"]
        import torch
        from huggingface_hub import hf_hub_download
        from transformers import Wav2Vec2ForCTC
        import config
        dev = "cuda" if torch.cuda.is_available() and config.get()["device"] == "cuda" else "cpu"
        if dev == "cpu":
            torch.set_num_threads(max(2, (__import__("os").cpu_count() or 4) - 1))
        import os
        local = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "wav2vec2-espeak")
        # the installer's private copy (plain files), else the shared download cache, else download
        if os.path.exists(os.path.join(local, "vocab.json")):
            model = Wav2Vec2ForCTC.from_pretrained(local, local_files_only=True)
            vocab_path = os.path.join(local, "vocab.json")
        else:
            try:
                model = Wav2Vec2ForCTC.from_pretrained(MODEL_ID, local_files_only=True)
                vocab_path = hf_hub_download(MODEL_ID, "vocab.json", local_files_only=True)
            except Exception:
                model = Wav2Vec2ForCTC.from_pretrained(MODEL_ID)
                vocab_path = hf_hub_download(MODEL_ID, "vocab.json")
        model = model.to(dev).eval()
        if dev == "cuda":
            model = model.half()
        vocab = json.load(open(vocab_path, encoding="utf-8"))
        inv = {v: k for k, v in vocab.items()}
        _m["model"] = (model, inv, dev, torch)
        return _m["model"]


def available():
    try:
        import torch, transformers  # noqa
        return True
    except Exception:
        return False


def recognise(audio16k):
    """Return heard phones: [{'ph': 'v', 't': seconds, 'p': prob}]"""
    model, inv, dev, torch = _load()
    a = audio16k.astype(np.float32)
    a = (a - a.mean()) / (a.std() + 1e-7)  # feature extractor normalisation
    with _lock, torch.inference_mode():
        x = torch.from_numpy(a)[None].to(dev)
        if dev == "cuda":
            x = x.half()
        logits = model(x).logits[0].float()
        probs = torch.softmax(logits, -1)
        best = probs.argmax(-1).cpu().numpy()
        bestp = probs.max(-1).values.cpu().numpy()
    frame = len(a) / 16000 / max(1, len(best))
    out, prev = [], None
    for i, idx in enumerate(best):
        tok = inv.get(int(idx), "")
        if idx != prev and tok not in ("<pad>", "<s>", "</s>", "<unk>", "|", ""):
            out.append({"ph": tok, "t": round(i * frame, 3), "p": float(bestp[i])})
        prev = idx
    return out


# ------------------------------------------------------------------ comparison
_GROUPS = [
    {"i", "iː", "ɪ", "ᵻ"}, {"u", "uː", "ʊ"}, {"ə", "ɐ", "ʌ", "ɚ", "ɜ", "ɜː", "ᵻ", "ɪ"}, {"ɛ", "e", "æ"},
    {"ɑ", "ɑː", "ɔ", "ɔː", "ɒ", "a"}, {"oʊ", "o", "əʊ", "ɔ"}, {"eɪ", "e", "ɛ"}, {"aɪ", "a"}, {"aʊ", "a"},
    {"ɹ", "r", "ɾ", "ɚ"}, {"t", "ɾ", "d", "ʔ"}, {"l", "ɫ"}, {"tʃ", "ʃ"}, {"dʒ", "ʒ"}, {"n", "ŋ"}, {"ɚ", "ɹ", "ər"},
]
# substitutions that change the word for an English listener (Nepali-speaker classics) -> named feedback
_TIPS = {
    frozenset({"v", "w"}): "V vs W: for V, touch your top teeth to your lower lip and buzz. For W, round your lips (no teeth).",
    frozenset({"v", "b"}): "V vs B: V uses teeth on the lower lip with air flowing; B closes both lips and pops.",
    frozenset({"w", "b"}): "W vs B: W rounds the lips without closing them; B closes the lips fully.",
    frozenset({"θ", "t"}): "TH (think): put your tongue tip between your teeth and blow air. Do not say T.",
    frozenset({"θ", "s"}): "TH (think): tongue between the teeth, not S.",
    frozenset({"ð", "d"}): "TH (this): tongue between the teeth with voice. Do not say D.",
    frozenset({"ð", "z"}): "TH (this): tongue between the teeth with voice, not Z.",
    frozenset({"z", "dʒ"}): "Z vs J: Z is a long buzzing S sound (zoo). Do not say 'joo'.",
    frozenset({"z", "s"}): "Z: add voice to S - you should feel your throat buzz.",
    frozenset({"ʃ", "s"}): "SH vs S: for SH round your lips and pull the tongue back a little.",
    frozenset({"f", "p"}): "F vs P: F is teeth on the lower lip with air (no pop); P is a lip pop.",
    frozenset({"f", "pʰ"}): "F vs P: F is teeth on the lower lip with air (no pop); P is a lip pop.",
    frozenset({"iː", "ɪ"}): "Long EE vs short I: 'sheep' is long and smiling; 'ship' is short and relaxed.",
    frozenset({"æ", "ɛ"}): "A in 'cat' opens the mouth wider than E in 'bet'.",
}


def _close(a, b):
    if a == b:
        return True
    a2, b2 = a.replace("ː", ""), b.replace("ː", "")
    if a2 == b2:
        return True
    return any(a in g and b in g for g in _GROUPS)


def compare(exp, got):
    """Weighted edit-distance alignment. Returns per-expected-phone rows."""
    n, m = len(exp), len(got)
    INF = 1e9
    D = np.full((n + 1, m + 1), INF)
    B = np.zeros((n + 1, m + 1), dtype=int)  # 0 diag, 1 up (deletion), 2 left (insertion)
    D[0, :] = np.arange(m + 1) * 0.7
    D[:, 0] = np.arange(n + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            e, g = exp[i - 1], got[j - 1]
            sub = 0 if e == g else 0.35 if _close(e, g) else 1
            opts = (D[i - 1, j - 1] + sub, D[i - 1, j] + 1, D[i, j - 1] + 0.7)
            k = int(np.argmin(opts)); D[i, j] = opts[k]; B[i, j] = k
    rows, i, j = [], n, m
    while i > 0 or j > 0:
        k = B[i, j] if i > 0 and j > 0 else (1 if i > 0 else 2)
        if k == 0:
            e, g = exp[i - 1], got[j - 1]
            st = "ok" if e == g or e.replace("ː", "") == g.replace("ː", "") else "close" if _close(e, g) else "wrong"
            rows.append({"exp": e, "got": g, "st": st}); i -= 1; j -= 1
        elif k == 1:
            rows.append({"exp": exp[i - 1], "got": "", "st": "missing"}); i -= 1
        else:
            j -= 1  # extra heard sound: small penalty already in cost
    rows.reverse()
    return rows


# Natural weak forms of small words in connected speech (a -> /ə/, of -> /əv/ ...). Both forms are correct.
WEAK = {"a": ["ə"], "an": ["ə n"], "the": ["ð ə", "ð i"], "of": ["ə v", "ə"], "for": ["f ɚ", "f ə"], "to": ["t ə", "t ʊ"],
        "and": ["ə n d", "ə n", "æ n"], "or": ["ɚ"], "can": ["k ə n"], "that": ["ð ə t"], "was": ["w ə z"], "were": ["w ɚ"],
        "are": ["ɚ"], "at": ["ə t"], "from": ["f ɹ ə m"], "have": ["h ə v", "ə v"], "has": ["h ə z"], "them": ["ð ə m"],
        "some": ["s ə m"], "as": ["ə z"], "but": ["b ə t"], "than": ["ð ə n"], "you": ["j ə"], "your": ["j ɚ"],
        "do": ["d ə"], "does": ["d ə z"], "is": ["ɪ z", "z"], "will": ["w ə l"], "would": ["w ə d"], "should": ["ʃ ə d"],
        "could": ["k ə d"], "been": ["b ɪ n"], "there": ["ð ɚ"], "their": ["ð ɚ"], "her": ["h ɚ", "ɚ"], "him": ["ɪ m"],
        "he": ["h i"], "we": ["w i"], "she": ["ʃ i"], "be": ["b i"], "me": ["m i"], "into": ["ɪ n t ə"], "by": ["b ə"]}


def word_score(rows):
    if not rows:
        return 0
    v = {"ok": 1.0, "close": 0.7, "wrong": 0.0, "missing": 0.0}
    return int(round(100 * sum(v[r["st"]] for r in rows) / len(rows)))


def tips_for(rows):
    out = []
    for r in rows:
        if r["st"] in ("wrong",) and r["got"]:
            t = _TIPS.get(frozenset({r["exp"].replace("ʰ", ""), r["got"].replace("ʰ", "")}))
            if t and t not in out:
                out.append(t)
        if r["st"] == "missing" and r is rows[-1] and r["exp"] in ("s", "z", "t", "d", "k", "p"):
            m = "Finish the word: the last sound /" + r["exp"] + "/ was not heard (plural -s, past -ed and final consonants count)."
            if m not in out:
                out.append(m)
    return out


def score_words(audio16k, items):
    """items: [{'word', 'start', 'end'}] (times in seconds; missing words have start None).
    Adds 'score' (0-100), 'phones' (rows), 'ipa', 'ptips' to each item. Returns overall 0-100 or None."""
    heard = recognise(audio16k)
    scores = []
    for it in items:
        exp = expected(it["word"])
        it["ipa"] = ipa_with_stress(it["word"])
        if it.get("start") is None or not exp:
            it["score"] = 0 if exp else None
            it["phones"] = [{"exp": e, "got": "", "st": "missing"} for e in exp]
            if exp:
                scores.append(0)
            continue
        s, e = it["start"] - 0.08, it["end"] + 0.12
        got = [h["ph"] for h in heard if s <= h["t"] <= e]
        w = re.sub(r"[^a-z']", "", it["word"].lower())
        cands = [exp] + [f.split() for f in WEAK.get(w, [])]
        rows = max((compare(c, got) for c in cands), key=word_score)
        it["phones"] = rows
        it["score"] = word_score(rows)
        # very short words: timestamps are too rough for sound-level checks, so trust the recogniser's confidence
        if len(exp) <= 2 and it.get("p") is not None and it.get("status") != "misheard":
            it["score"] = max(it["score"], int(round(100 * min(1.0, it["p"] / 0.85))))
        it["ptips"] = tips_for(rows)
        scores.append(it["score"])
    return int(round(float(np.mean(scores)))) if scores else None
