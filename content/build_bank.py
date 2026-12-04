"""Build bank.json, Describe Image charts and listening audio from bank_src.py.
Run:  python content/build_bank.py   (re-run any time; existing audio is reused)"""
import json, re, sys, itertools
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import bank_src as S

AUD = HERE / "audio"; IMG = HERE / "images"
AUD.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
VOICES = itertools.cycle(["af_heart", "am_michael", "bf_emma", "am_adam", "af_bella", "bm_george", "af_sarah", "bm_lewis", "af_nicole"])

_k = None
def kokoro():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        _k = Kokoro(str(ROOT / "models/kokoro-v1.0.onnx"), str(ROOT / "models/voices-v1.0.bin"))
    return _k

def tts(path, text, voice, speed=1.0):
    import soundfile as sf
    p = AUD / path
    if p.exists():
        return "audio/" + path
    s, sr = kokoro().create(text, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
    sf.write(p, s, sr)
    print("tts", path, round(len(s) / sr, 1), "s", flush=True)
    return "audio/" + path

def tts_dialogue(path, turns):
    import soundfile as sf
    p = AUD / path
    if p.exists():
        return "audio/" + path
    parts = []
    for t in turns:
        s, sr = kokoro().create(t["text"], voice=t["voice"], speed=1.0, lang="en-gb" if t["voice"].startswith("b") else "en-us")
        parts += [s, np.zeros(int(sr * 0.6), dtype=s.dtype)]
    sf.write(p, np.concatenate(parts), sr)
    print("tts dialogue", path, flush=True)
    return "audio/" + path

# ---------------------------------------------------------------- Describe Image charts
def draw_charts():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = ["#1f5fa8", "#e07b39", "#3a9d5d", "#c0392b", "#8e5ea2", "#f1c40f", "#16a085"]
    out = []
    for d in S.DI:
        fig, ax = plt.subplots(figsize=(8, 4.8), dpi=110)
        k = d["kind"]
        if k == "bar":
            ax.bar(d["labels"], d["values"], color=colors[0])
            for i, v in enumerate(d["values"]): ax.text(i, v + 0.5, f"{v}%", ha="center")
            ax.set_ylabel(d["ylabel"])
            desc = f"Bar chart: {d['title']}. " + ", ".join(f"{l} {v}%" for l, v in zip(d["labels"], d["values"])) + \
                   f". Highest: {d['labels'][int(np.argmax(d['values']))]}; lowest: {d['labels'][int(np.argmin(d['values']))]}."
        elif k == "hbar":
            ax.barh(d["labels"], d["values"], color=colors[2])
            for i, v in enumerate(d["values"]): ax.text(v + 0.5, i, f"{v}%", va="center")
            ax.set_xlabel(d["ylabel"]); ax.invert_yaxis()
            desc = f"Horizontal bar chart: {d['title']}. " + ", ".join(f"{l} {v}%" for l, v in zip(d["labels"], d["values"])) + \
                   f". Most common: {d['labels'][int(np.argmax(d['values']))]}; least: {d['labels'][int(np.argmin(d['values']))]}."
        elif k == "line":
            for (name, ys), c in zip(d["series"].items(), colors):
                ax.plot(d["x"], ys, marker="o", color=c, label=name, linewidth=2)
            ax.legend(); ax.set_ylabel(d["ylabel"]); ax.grid(alpha=.3)
            desc = f"Line graph: {d['title']}. " + " ".join(f"{n}: from {ys[0]} ({d['x'][0]}) to {ys[-1]} ({d['x'][-1]}), peak {max(ys)}." for n, ys in d["series"].items())
        elif k == "groupbar":
            n = len(d["series"]); w = 0.8 / n; x = np.arange(len(d["labels"]))
            for i, ((name, ys), c) in enumerate(zip(d["series"].items(), colors)):
                ax.bar(x + i * w - 0.4 + w / 2, ys, w, label=name, color=c)
            ax.set_xticks(x); ax.set_xticklabels(d["labels"]); ax.legend(); ax.set_ylabel(d["ylabel"])
            desc = f"Grouped bar chart: {d['title']}. " + "; ".join(f"{l}: " + ", ".join(f"{n} {d['series'][n][i]}" for n in d["series"]) for i, l in enumerate(d["labels"])) + "."
        elif k == "pie":
            ax.pie(d["values"], labels=d["labels"], autopct="%d%%", colors=colors, startangle=90); ax.axis("equal")
            desc = f"Pie chart: {d['title']}. " + ", ".join(f"{l} {v}%" for l, v in zip(d["labels"], d["values"])) + \
                   f". Largest: {d['labels'][int(np.argmax(d['values']))]}; smallest: {d['labels'][int(np.argmin(d['values']))]}."
        elif k == "table":
            ax.axis("off")
            t = ax.table(cellText=d["rows"], colLabels=d["cols"], loc="center", cellLoc="center")
            t.scale(1, 2.2); t.set_fontsize(12)
            desc = f"Table: {d['title']}. " + "; ".join(f"{r[0]}: " + ", ".join(f"{c} {v}" for c, v in zip(d["cols"][1:], r[1:])) for r in d["rows"]) + \
                   ". All countries fell sharply in 2021 (pandemic) and recovered by 2023; France highest."
        elif k == "process":
            ax.axis("off"); n = len(d["steps"])
            for i, s in enumerate(d["steps"]):
                x = (i % 3) * 3.3; y = 1 - (i // 3) * 1.4
                ax.add_patch(plt.Rectangle((x, y), 2.6, 0.8, color=colors[i % len(colors)], alpha=.85))
                ax.text(x + 1.3, y + 0.4, f"{i+1}. {s}", ha="center", va="center", color="white", fontsize=11, weight="bold")
                if i < n - 1 and i % 3 != 2: ax.annotate("", (x + 3.2, y + 0.4), (x + 2.65, y + 0.4), arrowprops=dict(arrowstyle="->", lw=2))
            ax.set_xlim(-0.2, 9.6); ax.set_ylim(-0.8, 2.0)
            desc = f"Process diagram: {d['title']}. Steps: " + " -> ".join(d["steps"]) + ". The process has six stages from collection to new products."
        ax.set_title(d["title"], fontsize=13, weight="bold")
        fig.tight_layout(); fn = f"{d['id']}.png"; fig.savefig(IMG / fn); plt.close(fig)
        kp = [f"Introduce: {d['title']}"]
        if k in ("bar", "hbar", "pie"):
            i_max, i_min = int(np.argmax(d["values"])), int(np.argmin(d["values"]))
            kp += [f"Highest: {d['labels'][i_max]} ({d['values'][i_max]}%)", f"Lowest: {d['labels'][i_min]} ({d['values'][i_min]}%)", "Mention 1-2 other values / comparison", "Conclusion"]
        elif k == "line":
            kp += [f"{n}: trend from {ys[0]} to {ys[-1]}" for n, ys in d["series"].items()] + ["Compare the lines", "Conclusion"]
        elif k == "groupbar":
            kp += ["Medicine highest for both", "Arts / Business lowest", "Females slightly higher in most faculties (except IT)", "Conclusion"]
        elif k == "table":
            kp += ["France highest", "Sharp fall in 2021 for all", "Recovery by 2023 (France/Spain above 2019)", "Thailand/Japan lowest in 2021", "Conclusion"]
        elif k == "process":
            kp += ["Number of stages (six)", "First stage: collection", "Middle stages: sorting, washing, shredding, melting", "Final stage: new products", "Conclusion"]
        out.append({"id": d["id"], "image": "images/" + fn, "kind": k, "description": desc, "keypoints": kp})
    return out

# ---------------------------------------------------------------- build
def main():
    B = {}
    B["read_aloud"] = [{"id": f"ra-{i+1}", "text": t} for i, t in enumerate(S.READ_ALOUD)]
    B["repeat_sentence"] = []
    for i, t in enumerate(S.REPEAT_SENTENCE):
        v = next(VOICES); B["repeat_sentence"].append({"id": f"rs-{i+1}", "text": t, "voice": v, "audio": tts(f"rs-{i+1}.wav", t, v)})
    B["write_from_dictation"] = []
    for i, t in enumerate(S.WFD):
        v = next(VOICES); B["write_from_dictation"].append({"id": f"wfd-{i+1}", "text": t, "voice": v, "audio": tts(f"wfd-{i+1}.wav", t, v)})
    B["answer_short_question"] = []
    for i, (q, a) in enumerate(S.ASQ):
        v = next(VOICES); B["answer_short_question"].append({"id": f"asq-{i+1}", "question": q, "answers": a, "voice": v, "audio": tts(f"asq-{i+1}.wav", q, v)})
    B["respond_to_situation"] = []
    for i, r in enumerate(S.RTS):
        v = next(VOICES); B["respond_to_situation"].append({**r, "id": f"rts-{i+1}", "voice": v, "audio": tts(f"rts-{i+1}.wav", r["situation"], v)})
    B["retell_lecture"] = [{**r, "id": f"rl-{i+1}", "audio": tts(f"rl-{i+1}.wav", r["script"], r["voice"])} for i, r in enumerate(S.RL)]
    B["summarize_spoken_text"] = [{**r, "id": f"sst-{i+1}", "audio": tts(f"sst-{i+1}.wav", r["script"], r["voice"])} for i, r in enumerate(S.SST)]
    B["summarize_group_discussion"] = [{**r, "id": f"sgd-{i+1}", "audio": tts_dialogue(f"sgd-{i+1}.wav", r["turns"])} for i, r in enumerate(S.SGD)]
    B["describe_image"] = draw_charts()
    B["write_essay"] = [{"id": f"we-{i+1}", "prompt": p} for i, p in enumerate(S.ESSAY)]
    B["summarize_written_text"] = [{**r, "id": f"swt-{i+1}"} for i, r in enumerate(S.SWT)]
    B["r_fib_dropdown"] = [{**r, "id": f"rfib-{i+1}"} for i, r in enumerate(S.R_FIB_DROPDOWN)]
    B["r_fib_drag"] = [{**r, "id": f"rdrag-{i+1}"} for i, r in enumerate(S.R_FIB_DRAG)]
    B["reorder"] = [{**r, "id": f"ro-{i+1}"} for i, r in enumerate(S.REORDER)]
    B["r_mcma"] = [{**r, "id": f"rmcma-{i+1}"} for i, r in enumerate(S.R_MCMA)]
    B["r_mcsa"] = [{**r, "id": f"rmcsa-{i+1}"} for i, r in enumerate(S.R_MCSA)]
    for key, src, pre in (("l_mcma", S.L_MCMA, "lmcma"), ("l_mcsa", S.L_MCSA, "lmcsa"), ("hcs", S.HCS, "hcs"), ("smw", S.SMW, "smw")):
        B[key] = [{**r, "id": f"{pre}-{i+1}", "audio": tts(f"{pre}-{i+1}.wav", r["script"], r["voice"])} for i, r in enumerate(src)]
    B["l_fib"] = []
    for i, r in enumerate(S.L_FIB):
        words = r["script"].split()
        want = list(r["blank_words"]); blanks = []
        for j, w in enumerate(words):
            if want and re.sub(r"[^A-Za-z']", "", w) == want[0]:
                blanks.append(j); want.pop(0)
        B["l_fib"].append({"id": f"lfib-{i+1}", "script": r["script"], "voice": r["voice"], "blanks": blanks, "audio": tts(f"lfib-{i+1}.wav", r["script"], r["voice"])})
    B["hiw"] = []
    for i, r in enumerate(S.HIW):
        words = r["script"].split(); ch = []
        for orig, shown in r["changes"]:
            j = next(j for j, w in enumerate(words) if re.sub(r"[^A-Za-z']", "", w) == orig and j not in [c["i"] for c in ch])
            punct = re.sub(r"[A-Za-z']", "", words[j])
            ch.append({"i": j, "shown": shown + punct})
        B["hiw"].append({"id": f"hiw-{i+1}", "script": r["script"], "voice": r["voice"], "changes": ch, "audio": tts(f"hiw-{i+1}.wav", r["script"], r["voice"])})
    (HERE / "bank.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), encoding="utf-8")
    print("bank.json written:", {k: len(v) for k, v in B.items()})

if __name__ == "__main__":
    main()
