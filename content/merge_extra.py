"""Merge content/extra/*.json (new questions) into content/bank.json.

python merge_extra.py          -> merge now; items whose audio is not built yet play through live TTS
python merge_extra.py --audio  -> also build the missing audio files (slow, run in background), then merge again
"""
import json, re, sys, itertools
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_bank as BB

EXTRA = HERE / "extra"
BUILD_AUDIO = "--audio" in sys.argv
VOICES = itertools.cycle(["af_heart", "am_michael", "bf_emma", "am_adam", "af_bella", "bm_george", "af_sarah", "bm_lewis", "af_nicole"])


def load(key):
    p = EXTRA / f"{key}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def audio(name, text, voice):
    if BUILD_AUDIO:
        return BB.tts(name, text, voice)
    return "audio/" + name if (BB.AUD / name).exists() else None


def with_audio(d, name, text, voice):
    a = audio(name, text, voice)
    if a:
        d["audio"] = a
    return d


def main():
    bank = json.loads((HERE / "bank.json").read_text(encoding="utf-8"))
    base = {k: [x for x in v if not str(x.get("id", "")).startswith("x")] for k, v in bank.items()}  # drop older merges
    B = {k: list(v) for k, v in base.items()}

    def add(key, items):
        B.setdefault(key, []).extend(items)

    add("read_aloud", [{"id": f"xra-{i+1}", "text": t} for i, t in enumerate(load("read_aloud"))])
    for key, pre in (("repeat_sentence", "xrs"), ("write_from_dictation", "xwfd")):
        add(key, [with_audio({"id": f"{pre}-{i+1}", "text": t, "voice": (v := next(VOICES))}, f"{pre}-{i+1}.wav", t, v)
                  for i, t in enumerate(load(key))])
    add("answer_short_question", [with_audio({"id": f"xasq-{i+1}", "question": q["question"], "answers": q["answers"], "voice": (v := next(VOICES))},
                                             f"xasq-{i+1}.wav", q["question"], v) for i, q in enumerate(load("answer_short_question"))])
    add("respond_to_situation", [with_audio({**r, "id": f"xrts-{i+1}", "voice": r.get("voice") or (v := next(VOICES))},
                                            f"xrts-{i+1}.wav", r["situation"], r.get("voice") or v) for i, r in enumerate(load("respond_to_situation"))])
    for key, pre in (("retell_lecture", "xrl"), ("summarize_spoken_text", "xsst"), ("l_mcma", "xlmcma"), ("l_mcsa", "xlmcsa"),
                     ("hcs", "xhcs"), ("smw", "xsmw")):
        add(key, [with_audio({**r, "id": f"{pre}-{i+1}"}, f"{pre}-{i+1}.wav", r["script"], r["voice"]) for i, r in enumerate(load(key))])
    sgd = []
    for i, r in enumerate(load("summarize_group_discussion")):
        name = f"xsgd-{i+1}.wav"
        a = BB.tts_dialogue(name, r["turns"]) if BUILD_AUDIO else ("audio/" + name if (BB.AUD / name).exists() else None)
        if a:  # SGD needs real multi-voice audio; only list it once built
            sgd.append({**r, "id": f"xsgd-{i+1}", "audio": a})
    add("summarize_group_discussion", sgd)
    # describe image: draw the new charts
    di = load("describe_image")
    if di:
        BB.S.DI = di
        add("describe_image", [dict(x, id=x["id"] if x["id"].startswith("x") else "x" + x["id"]) for x in BB.draw_charts()])
    add("write_essay", [{"id": f"xwe-{i+1}", "prompt": p} for i, p in enumerate(load("write_essay"))])
    for key, pre in (("summarize_written_text", "xswt"), ("r_fib_dropdown", "xrfib"), ("r_fib_drag", "xrdrag"), ("reorder", "xro"),
                     ("r_mcma", "xrmcma"), ("r_mcsa", "xrmcsa")):
        add(key, [{**r, "id": f"{pre}-{i+1}"} for i, r in enumerate(load(key))])
    for i, r in enumerate(load("l_fib")):
        words = r["script"].split(); want = list(r["blank_words"]); blanks = []
        for j, w in enumerate(words):
            if want and re.sub(r"[^A-Za-z']", "", w) == want[0]:
                blanks.append(j); want.pop(0)
        if want:
            print("skip l_fib", i, "missing", want); continue
        add("l_fib", [with_audio({"id": f"xlfib-{i+1}", "script": r["script"], "voice": r["voice"], "blanks": blanks},
                                 f"xlfib-{i+1}.wav", r["script"], r["voice"])])
    for i, r in enumerate(load("hiw")):
        words = r["script"].split(); ch = []; ok = True
        for orig, shown in r["changes"]:
            js = [j for j, w in enumerate(words) if re.sub(r"[^A-Za-z']", "", w) == orig and j not in [c["i"] for c in ch]]
            if not js:
                ok = False; break
            punct = re.sub(r"[A-Za-z']", "", words[js[0]])
            ch.append({"i": js[0], "shown": shown + punct})
        if not ok:
            print("skip hiw", i); continue
        add("hiw", [with_audio({"id": f"xhiw-{i+1}", "script": r["script"], "voice": r["voice"], "changes": ch},
                               f"xhiw-{i+1}.wav", r["script"], r["voice"])])
    # exam-style questions on the most common real-test topics (original wording), shown first and tagged in the app
    hf = json.loads((EXTRA / "high_frequency.json").read_text(encoding="utf-8")) if (EXTRA / "high_frequency.json").exists() else {}
    HF = []
    for key, pre in (("repeat_sentence", "xhfrs"), ("write_from_dictation", "xhfwfd")):
        HF.append((key, [with_audio({"id": f"{pre}-{i+1}", "text": t, "voice": (v := next(VOICES)), "hf": True}, f"{pre}-{i+1}.wav", t, v)
                         for i, t in enumerate(hf.get(key, []))]))
    HF.append(("answer_short_question", [with_audio({"id": f"xhfasq-{i+1}", "question": q["question"], "answers": q["answers"], "voice": (v := next(VOICES)), "hf": True},
                                                    f"xhfasq-{i+1}.wav", q["question"], v) for i, q in enumerate(hf.get("answer_short_question", []))]))
    HF.append(("write_essay", [{"id": f"xhfwe-{i+1}", "prompt": p, "hf": True} for i, p in enumerate(hf.get("write_essay", []))]))
    HF.append(("read_aloud", [{"id": f"xhfra-{i+1}", "text": t, "hf": True} for i, t in enumerate(hf.get("read_aloud", []))]))
    for key, items in HF:
        B[key] = items + B.get(key, [])  # exam-style items first
    (HERE / "bank.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), encoding="utf-8")
    print("bank.json:", {k: len(v) for k, v in B.items()}, "total", sum(len(v) for v in B.values()))


if __name__ == "__main__":
    main()
