"""Measured writing analysis for Write Essay, Summarize Written Text and Summarize Spoken Text.

A 4B local model is good at *correcting* text but poor at *scoring* it (it gives almost every essay the same marks).
So we let it proofread, count the corrections, and measure structure, linking, sentence variety and vocabulary range
directly. The AI examiner's own trait scores are blended in where it is reliable (content)."""
import difflib, re, statistics

import llm

WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")

LINKERS = ["firstly", "secondly", "thirdly", "finally", "moreover", "furthermore", "in addition", "additionally", "however",
           "nevertheless", "on the other hand", "in contrast", "whereas", "while", "although", "even though", "despite",
           "therefore", "thus", "consequently", "as a result", "hence", "for example", "for instance", "such as",
           "in particular", "similarly", "likewise", "in conclusion", "to conclude", "to sum up", "overall", "in summary",
           "first of all", "on the one hand", "this means", "because of this", "admittedly", "undoubtedly"]
SUBORD = ["although", "though", "while", "whereas", "because", "since", "unless", "if", "when", "which", "who", "whom",
          "whose", "that", "where", "so that", "even if", "provided", "despite", "in order to", "not only"]
CONCLUDE = re.compile(r"\b(in conclusion|to conclude|to sum up|in summary|overall|all in all|to summari[sz]e)\b", re.I)
# academic / less common words that lift vocabulary range (short list of high-value PTE words)
ACADEMIC = set("""significant significantly considerable considerably substantial crucial essential fundamental
consequently furthermore moreover nevertheless whereas therefore thus hence impact influence enhance facilitate contribute
demonstrate indicate illustrate emphasise emphasize highlight approach strategy perspective benefit benefits drawback drawbacks
advantage advantages disadvantage disadvantages efficient efficiency effective effectively individual individuals society
societal economic economy environment environmental sustainable resources access opportunity opportunities transform
transformed technology technological communication community development developing establish maintain require requires
outweigh outweighs considerable inevitable inevitably potential potentially numerous variety various alternative ensure
promote reduce reduction increase decline decrease evidence analysis research previously primarily particularly
predominantly overall concentration convenience convenient pressure productivity global globally urban rural
consequence consequences proportion majority minority aspect aspects factor factors issue issues policy policies""".split())

JUNK = re.compile(r"<[^>]{1,40}>|start_of_image|end_of_image", re.I)
PROOF_SCHEMA = {"type": "object", "properties": {"corrected": {"type": "string"}}, "required": ["corrected"]}


def words(t):
    return WORD.findall(t)


def sentences(t):
    t1 = re.sub(r"\b(e\.g|i\.e|etc|Dr|Mr|Mrs|Ms|Prof|vs|approx)\.", lambda m: m.group(0).replace(".", ""), t.strip(), flags=re.I)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t1) if s.strip()]


def proofread(text):
    """Ask the local AI for a minimal correction; return (corrected_text, [ {error, fix, rule} ])."""
    try:
        corr = llm.ask_text("You are a careful English proofreader. Fix ONLY real grammar, spelling, article, plural, tense, "
                            "word-form and agreement mistakes. Keep every other word exactly the same. Do not improve style. "
                            "Reply with the corrected text only - no comments, no quotation marks.",
                            "Text:\n" + text, num_predict=int(len(text.split()) * 2.2) + 80)
    except Exception as e:
        print("proofread failed:", repr(e)[:300], flush=True)
        return text, None
    corr = JUNK.sub(" ", re.sub(r"^(here is|corrected text)[^:\n]*:\s*", "", corr, flags=re.I)).strip().strip('"')
    a = WORD.findall(text); b = WORD.findall(corr)
    al = [w.lower() for w in a]; bl = [w.lower() for w in b]
    if not b or len(b) < 0.6 * len(a):  # the model rewrote or dropped the text: do not trust it
        print("proofread rejected: output too short", len(a), len(b), flush=True)
        return text, None
    sm = difflib.SequenceMatcher(a=al, b=bl, autojunk=False)
    edits = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        if op == "replace" and i2 - i1 == j2 - j1 and all(_spell_variant(x, y) for x, y in zip(a[i1:i2], b[j1:j2])):
            continue  # British vs American spelling is not a mistake
        # show a little context so the student can find the mistake
        ctx_l = " ".join(a[max(0, i1 - 2):i1])
        err = " ".join(a[i1:i2]); fix = " ".join(b[j1:j2])
        edits.append({"error": (ctx_l + " " + err).strip() if err else ctx_l + " ___",
                      "fix": (ctx_l + " " + fix).strip() if fix else (ctx_l + " (remove '" + err + "')").strip(),
                      "rule": _rule(err, fix)})
    return corr, edits


def _spell_variant(a, b):
    """True when two words are only British/American spellings of each other (both are accepted in PTE)."""
    def n(w):
        w = w.lower()
        for x, y in (("tyre", "tire"), ("grey", "gray"), ("programme", "program"), ("cheque", "check"), ("aluminium", "aluminum")):
            w = w.replace(x, y)
        w = w.replace("our", "or")
        w = re.sub(r"(is|ys)(e|ed|es|ing|ation|er|ers)$", r"iz\2", w)
        w = re.sub(r"tre(s?)$", r"ter\1", w)
        w = re.sub(r"ll(ed|ing|er|ers)$", r"l\1", w)
        w = re.sub(r"ogue(s?)$", r"og\1", w)
        return w.replace("ae", "e").replace("oe", "e")
    return a.lower() != b.lower() and n(a) == n(b)


def _rule(err, fix):
    e, f = err.lower().split(), fix.lower().split()
    if not e and f and f[0] in ("a", "an", "the"):
        return "Missing article (a / an / the)."
    if e and not f and e[0] in ("a", "an", "the"):
        return "Remove the article here."
    if not e:
        return "A word is missing here."
    if not f:
        return "Remove this word."
    if len(e) == 1 and len(f) == 1:
        x, y = e[0], f[0]
        if y in (x + "s", x + "es") or x in (y + "s", y + "es") or (x, y) in (("is", "are"), ("are", "is"), ("was", "were"), ("were", "was"), ("has", "have"), ("have", "has"), ("does", "do"), ("do", "does")):
            return "Singular / plural or subject-verb agreement (he makes, they make; one reason, many reasons)."
        if y.endswith("ed") and not x.endswith("ed") or y.endswith("ing") and not x.endswith("ing"):
            return "Wrong verb form or tense."
        if x in ("in", "on", "at", "to", "for", "of", "with", "by", "from", "about"):
            return "Wrong preposition."
        if difflib.SequenceMatcher(a=x, b=y).ratio() > 0.75:
            return "Spelling or word form."
    return "Grammar correction."


def _band(v, cuts):
    """cuts: ascending thresholds -> returns number of thresholds passed."""
    return sum(1 for c in cuts if v >= c)


def analyse(text, task, llm_traits=None):
    """Return measured trait scores + evidence. task in write_essay / summarize_written_text / summarize_spoken_text."""
    ws = words(text); n = max(1, len(ws)); low = text.lower()
    sents = sentences(text)
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    corr, edits = proofread(text) if ws else (text, [])
    per100 = None if edits is None else 100 * len(edits) / n
    # grammar 0-2 (from corrections per 100 words)
    # PTE grammar 2 = "errors are rare": allow about one small slip per 80 words (the proofreader also makes style edits)
    grammar = None if edits is None else (2 if len(edits) <= max(1, n / 80) else 1 if per100 <= 6 else 0)
    # vocabulary 0-2
    content_words = [w.lower() for w in ws if len(w) > 3]
    ttr = len(set(w.lower() for w in ws[:150])) / max(1, min(150, n))
    longw = sum(1 for w in content_words if len(w) >= 8) / max(1, len(content_words))
    acad = len(set(w.lower() for w in ws) & ACADEMIC)
    vscore = _band(ttr, [0.5, 0.6]) + _band(longw, [0.12, 0.2]) + _band(acad, [4, 9])  # 0-6
    vocabulary = 2 if vscore >= 5 else 1 if vscore >= 2 else 0
    # linking and complexity
    link_found = sorted({l for l in LINKERS if re.search(r"\b" + re.escape(l) + r"\b", low)})
    sub_count = sum(len(re.findall(r"\b" + re.escape(s) + r"\b", low)) for s in SUBORD)
    lens = [len(words(s)) for s in sents] or [n]
    avg_len = sum(lens) / len(lens)
    var = statistics.pstdev(lens) if len(lens) > 1 else 0
    out = {"proofread": corr if edits is not None else None, "grammar_errors": edits or [], "errors_per_100": None if per100 is None else round(per100, 1),
           "linkers": link_found, "sentences": len(sents), "paragraphs": len(paras), "avg_sentence_len": round(avg_len, 1),
           "ttr": round(ttr, 2), "academic_words": sorted(set(w.lower() for w in ws) & ACADEMIC), "grammar": grammar, "vocabulary": vocabulary}
    if task == "write_essay":
        # development, structure & coherence 0-6
        dsc = 0
        dsc += 2 if 4 <= len(paras) <= 6 else 1 if len(paras) == 3 else 0
        dsc += 1 if CONCLUDE.search(paras[-1] if paras else "") else 0
        dsc += _band(len(link_found), [4, 7, 10])  # 0-3
        out["development_structure_coherence"] = min(6, dsc)
        # general linguistic range 0-6
        glr = _band(sub_count / max(1, len(sents)), [0.5, 1.0, 1.5]) + _band(var, [4, 7]) + _band(avg_len, [12]) \
            + (1 if vscore >= 4 else 0)
        if per100 is not None and per100 > 8:
            glr -= 1
        out["general_linguistic_range"] = max(0, min(6, glr))
    return out


def blend(measured, llm_traits, keys, text=""):
    """Mix measured trait scores with the AI examiner's. Grammar trusts the measured value (it is the most reliable)."""
    res = dict(llm_traits or {})
    for k, w in keys.items():
        m = measured.get(k)
        a = (llm_traits or {}).get(k)
        if m is None and a is None:
            continue
        if m is None:
            res[k] = a
        elif a is None:
            res[k] = m
        else:
            res[k] = round(w * m + (1 - w) * float(a))
    if measured.get("grammar_errors") is not None and measured.get("proofread") is not None:
        res["grammar_errors"] = measured["grammar_errors"][:15]
    elif text:
        low = text.lower()  # keep only AI "errors" that really appear in the student's text and really change something
        res["grammar_errors"] = [e for e in res.get("grammar_errors", []) if isinstance(e, dict) and e.get("error")
                                 and e["error"].strip().strip("'").lower() in low and e.get("fix", "").strip().lower() != e["error"].strip().lower()]
    return res
