"""Build the study book PDF: D:/PTE/PTE Master Study Book.pdf
Uses content/guide.json (techniques) and content/plan.json (30-day plan)."""
import json, re, sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, KeepTogether, Preformatted)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("D:/PTE/PTE Master Study Book.pdf")
F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Body", F + "calibri.ttf"))
pdfmetrics.registerFont(TTFont("Body-B", F + "calibrib.ttf"))
pdfmetrics.registerFont(TTFont("Body-I", F + "calibrii.ttf"))
pdfmetrics.registerFont(TTFont("Mono", F + "consola.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Body", normal="Body", bold="Body-B", italic="Body-I", boldItalic="Body-B")

NAVY = colors.HexColor("#13233d"); BLUE = colors.HexColor("#2f6fdd"); SOFT = colors.HexColor("#eef3fb")
GOLD = colors.HexColor("#fff6dd"); GREY = colors.HexColor("#5b6b82")

S = {
    "body": ParagraphStyle("body", fontName="Body", fontSize=10.5, leading=14.5, spaceAfter=3),
    "bullet": ParagraphStyle("bullet", fontName="Body", fontSize=10.5, leading=14.2, leftIndent=12, bulletIndent=2, spaceAfter=2),
    "h1": ParagraphStyle("h1", fontName="Body-B", fontSize=22, leading=27, textColor=NAVY, spaceAfter=8, spaceBefore=4),
    "h2": ParagraphStyle("h2", fontName="Body-B", fontSize=15, leading=19, textColor=BLUE, spaceBefore=10, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="Body-B", fontSize=12, leading=15, textColor=NAVY, spaceBefore=8, spaceAfter=3),
    "facts": ParagraphStyle("facts", fontName="Body", fontSize=10.5, leading=14.5, backColor=SOFT, borderPadding=7, spaceBefore=10,
                            spaceAfter=10),
    "tpl": ParagraphStyle("tpl", fontName="Body", fontSize=10.5, leading=15, backColor=GOLD, borderPadding=7,
                          spaceBefore=12, spaceAfter=10, borderColor=colors.HexColor("#e6c35c"), borderWidth=0.6),
    "small": ParagraphStyle("small", fontName="Body", fontSize=9, leading=12, textColor=GREY),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=9.2, leading=11.8),
    "cellb": ParagraphStyle("cellb", fontName="Body-B", fontSize=9.2, leading=11.8, textColor=colors.white),
    "title": ParagraphStyle("title", fontName="Body-B", fontSize=34, leading=40, textColor=NAVY, alignment=TA_CENTER),
    "subtitle": ParagraphStyle("subtitle", fontName="Body", fontSize=14, leading=20, textColor=GREY, alignment=TA_CENTER),
}

ABBR = [  # longest first; written out in full so the book is easy to read
    ("R&W FIB", "Reading & Writing Fill in the Blanks"), ("L-FIB", "Listening Fill in the Blanks"),
    ("R-FIB", "Reading Fill in the Blanks"), ("MCMA", "Multiple Choice (Multiple Answers)"),
    ("MCSA", "Multiple Choice (Single Answer)"), ("WFD", "Write From Dictation"), ("SWT", "Summarize Written Text"),
    ("SST", "Summarize Spoken Text"), ("SGD", "Summarize Group Discussion"), ("RTS", "Respond to a Situation"),
    ("ASQ", "Answer Short Question"), ("HIW", "Highlight Incorrect Words"), ("HCS", "Highlight Correct Summary"),
    ("SMW", "Select Missing Word"), ("FIB", "Fill in the Blanks"), ("MCQ", "Multiple Choice question"),
    ("RL", "Retell Lecture"), ("DI", "Describe Image"), ("RS", "Repeat Sentence"), ("RA", "Read Aloud"),
    ("RO", "Re-order Paragraphs"), ("WE", "Write Essay"),
]
_ABBR_RE = re.compile(r"(?<![A-Za-z&-])(" + "|".join(re.escape(a) for a, _ in ABBR) + r")(?![A-Za-z&\-])")
_ABBR = dict(ABBR)


def plain(s):
    s = _ABBR_RE.sub(lambda m: _ABBR[m.group(1)], s)
    s = re.sub(r"(?:\s?×|(?<=\s)x)(\d+)\b", lambda m: f" ({m.group(1)} question{'s' if m.group(1) != '1' else ''})", s)
    return re.sub(r"  +", " ", s)


def clean(s):
    s = plain(str(s)).replace("★", "").replace("✅", "(tick)").replace("❌", "(cross)").replace("✨", "")
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return s.strip()

def P(text, style="body"): return Paragraph(clean(text), S[style])
def bullets(items): return [Paragraph(clean(x), S["bullet"], bulletText="•") for x in items]
def tpl(text):
    t = clean(text).replace("\n", "<br/>")
    t = re.sub(r"\[([^\]]+)\]", r"<font color='#b5470b'><b>[\1]</b></font>", t)
    return Paragraph(t, S["tpl"])

class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                         title="PTE Master Study Book", author="PTE Master")
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="p", frames=[fr], onPage=self.deco)])
    def deco(self, c, d):
        if d.page == 1: return
        c.saveState(); c.setFont("Body", 8.5); c.setFillColor(GREY)
        c.drawString(18 * mm, 10 * mm, "PTE Master Study Book - methods from experienced PTE teachers")
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, str(d.page)); c.restoreState()
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2"):
            lvl = 0 if f.style.name == "h1" else 1
            key = "k%d" % id(f)
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.getPlainText(), key, level=lvl, closed=lvl > 0)
            self.notify("TOCEntry", (lvl, f.getPlainText(), self.page, key))

def table(rows, widths, head=True, zebra=True):
    data = [[Paragraph(clean(c), S["cellb" if head and i == 0 else "cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d3e3")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if head: st.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for i in range(1 if head else 0, len(rows)):
            if i % 2 == 0: st.append(("BACKGROUND", (0, i), (-1, i), SOFT))
    t.setStyle(TableStyle(st)); return t


START_HERE = [
    ("What is PTE Academic?", [
        "PTE Academic is an English test done on a computer. A computer marks almost everything, so it checks very exact things: your words, your sounds, your speed, your spelling and your word count.",
        "It takes about 2 hours and has 3 parts: 1) Speaking and Writing, 2) Reading, 3) Listening. There are 22 types of questions.",
        "Your result is 4 skill scores (Speaking, Writing, Reading, Listening) and one Overall score, each from 10 to 90.",
        "Many questions count for two skills at once. For example, Repeat Sentence counts for Speaking AND Listening. This is why some question types matter more than others.",
    ]),
    ("How the computer marks you", [
        "Content: did you say or write the right things? If content is zero, the whole question is zero.",
        "Form: did you follow the rules (word count, one sentence, one paragraph)? Wrong form can also make the whole question zero.",
        "Pronunciation: can the computer understand every word you say? Clear sounds matter, your accent does not.",
        "Oral fluency: do you speak smoothly, at a normal speed, with no long stops, no 'umm', no repeating and no correcting yourself?",
        "Grammar, vocabulary and spelling: checked in the writing tasks.",
    ]),
    ("How to read this book", [
        "Each question type has its own chapter: what it is, the step-by-step method, a template (a fixed frame of sentences you memorise), a model answer, what loses marks, and how much time to spend.",
        "Words in [square brackets] inside a template are the blanks you fill with real content from the question.",
        "'Prep time' means the seconds you get to look and think before the recording starts.",
        "'Beep' is the short sound that tells you the microphone has started. Speak only after it.",
        "Start with the 30-day plan and the daily time table. Each day tells you which chapter to read.",
    ]),
    ("Your 3 golden rules", [
        "Never stop for 3 seconds while speaking. The microphone closes and the rest of your answer is lost.",
        "Never correct yourself. If you make a mistake, keep going as if nothing happened.",
        "Practise every day with the PTE Master app. It shows exactly which of your words the computer did not understand.",
    ]),
]

GLOSSARY = [
    ("Template", "A fixed frame of sentences you memorise and fill with real content."),
    ("Prep time", "Time to read or look before the recording starts. It is not recorded."),
    ("Beep", "The sound that starts the recording. Speak right after it."),
    ("Content", "Whether your answer has the right information or words."),
    ("Form", "The rules of the answer: word count, number of sentences or paragraphs."),
    ("Oral fluency", "Smooth, natural speech at a steady speed with no long pauses."),
    ("Pronunciation", "How clearly you say each sound so the computer understands the word."),
    ("Chunking", "Speaking in small groups of words with a tiny pause between groups, like at commas."),
    ("Intonation", "The rise and fall of your voice. Start a sentence high and finish it low."),
    ("Paraphrase", "Saying the same idea in your own words."),
    ("Key phrase", "A short group of words carrying an important idea, for example 'emission of greenhouse gases'."),
    ("Collocation", "Words that naturally go together, for example 'make a decision', 'heavy rain'."),
    ("Negative marking", "Wrong answers take away marks (only in Multiple Choice Multiple Answers and Highlight Incorrect Words)."),
    ("Integrated task", "One question that gives marks to two skills, for example Speaking and Listening."),
    ("Booklet", "The erasable notebook and marker you get at the test centre for notes."),
    ("Mock test", "A full practice test under real timing."),
    ("IPA", "The symbols that show how a word sounds, for example /ˈvɛri/ for 'very'. The app shows them for every word."),
]

FORMAT = [
    ["Part", "Task", "Items", "Time", "Scores"],
    ["1 Speaking", "Personal Introduction", "1", "25 s prep, 30 s", "Not scored (warm-up)"],
    ["1 Speaking", "Read Aloud", "6-7", "30-40 s prep, 30-40 s", "Speaking, Reading"],
    ["1 Speaking", "Repeat Sentence", "10-12", "no prep, 15 s", "Speaking, Listening"],
    ["1 Speaking", "Describe Image", "5-6", "25 s prep, 40 s", "Speaking"],
    ["1 Speaking", "Retell Lecture", "2-3", "audio ~90 s, 10 s prep, 40 s", "Speaking, Listening"],
    ["1 Speaking", "Answer Short Question", "5-6", "10 s", "Speaking, Listening"],
    ["1 Speaking", "Summarize Group Discussion", "2-3", "audio up to 3 min, 10 s prep, 2 min", "Speaking, Listening"],
    ["1 Speaking", "Respond to a Situation", "2-3", "10 s prep, 40 s", "Speaking"],
    ["1 Writing", "Summarize Written Text", "1-2", "10 min, 5-75 words, ONE sentence", "Writing, Reading"],
    ["1 Writing", "Write Essay", "1", "20 min, 200-300 words", "Writing"],
    ["2 Reading", "R&W Fill in the Blanks (dropdown)", "5-6", "shared timer", "Reading, Writing"],
    ["2 Reading", "MCQ Multiple Answers", "1-2", "shared timer, minus marks", "Reading"],
    ["2 Reading", "Re-order Paragraphs", "2-3", "shared timer", "Reading"],
    ["2 Reading", "Reading Fill in the Blanks (drag)", "4-5", "shared timer", "Reading"],
    ["2 Reading", "MCQ Single Answer", "1-2", "shared timer", "Reading"],
    ["3 Listening", "Summarize Spoken Text", "1", "10 min, 50-70 words", "Listening, Writing"],
    ["3 Listening", "MCQ Multiple Answers", "1-2", "minus marks", "Listening"],
    ["3 Listening", "Fill in the Blanks", "2-3", "type while listening", "Listening, Writing"],
    ["3 Listening", "Highlight Correct Summary", "1-2", "", "Listening, Reading"],
    ["3 Listening", "MCQ Single Answer", "1-2", "", "Listening"],
    ["3 Listening", "Select Missing Word", "1-2", "", "Listening"],
    ["3 Listening", "Highlight Incorrect Words", "2-3", "minus marks", "Listening, Reading"],
    ["3 Listening", "Write From Dictation", "3-4", "last task, ~1 min each", "Listening, Writing"],
]

def build():
    guide = json.loads((HERE / "guide.json").read_text(encoding="utf-8"))
    plan = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
    st = []
    # cover
    st += [Spacer(1, 70 * mm), Paragraph("PTE Master", S["title"]), Spacer(1, 4 * mm),
           Paragraph("Study Book: proven techniques from experienced PTE teachers,<br/>a 30-day plan and a daily time table", S["subtitle"]),
           Spacer(1, 18 * mm),
           Paragraph("Built from the experience of several PTE teachers and checked against the official Pearson PTE Academic "
                     "format (22 scored tasks, from August 2025).", S["subtitle"]), PageBreak()]
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("t0", fontName="Body-B", fontSize=11, leading=15, leftIndent=0),
                       ParagraphStyle("t1", fontName="Body", fontSize=10, leading=13, leftIndent=14)]
    st += [Paragraph("Contents", ParagraphStyle("toch", parent=S["h1"])), toc, PageBreak()]

    # beginner start page
    st += [Paragraph("Start here: PTE in plain words", S["h1"])]
    for title, pts in START_HERE:
        st += [Paragraph(clean(title), S["h2"])] + bullets(pts)
    st.append(PageBreak())
    st += [Paragraph("Words used in this book", S["h1"]),
           table([["Word", "Meaning"]] + [[a, b] for a, b in GLOSSARY], [40 * mm, 134 * mm]), PageBreak()]
    # how to use
    st += [Paragraph("How to use this book", S["h1"])]
    st += bullets([
        "Every morning: open the PTE Master app (desktop icon), go to Today, and do the blocks in order. The app checks your speaking with a speech recogniser, the same kind of 'computer ears' the exam uses.",
        "Use this book to learn each template and rule. Read the task chapter the day before you practise that task.",
        "Templates are frames, not magic. Always fill them with real content from the audio, image or prompt. Pearson can flag answers that are only memorised text.",
        "Pronunciation goal: CLEAR, not native. Your Nepali accent is fine. What matters is that every word is recognised as the word you meant.",
        "Scores in the app are estimates to guide practice. Trust trends over many attempts, not one number.",
    ])
    if guide.get("intro"): st.append(P(guide["intro"]))
    if guide.get("general"):
        st += [Paragraph("The most important rules", S["h2"])] + bullets(guide["general"])
    if guide.get("priorities"):
        st += [Paragraph("Where the marks are: priorities", S["h2"])] + bullets(guide["priorities"])
    st.append(PageBreak())

    # test format
    st += [Paragraph("The test format (2025-2026)", S["h1"]),
           P("About 2 hours. Three parts. You cannot go back, pause or replay. Speaking uses a beep: recording starts only after it, and 3 seconds of silence closes the microphone."),
           table(FORMAT, [24 * mm, 52 * mm, 14 * mm, 50 * mm, 34 * mm]), PageBreak()]

    # daily timetable + plan
    st += [Paragraph("Your daily time table", S["h1"]), P(plan.get("intro", ""))]
    rows = [["Time", "Block", "What to do"]] + [[b["time"], b["what"].replace("🍽 ", ""), b["detail"]] for b in plan.get("daily_template", [])]
    st += [table(rows, [26 * mm, 40 * mm, 108 * mm]), Spacer(1, 4 * mm),
           P("Blocks marked core in the app are the ones never to skip. If you have less time on a day, keep the speaking blocks and Write From Dictation first.", "small"),
           PageBreak()]
    st += [Paragraph("The 30-day plan", S["h1"])]
    for i, d in enumerate(plan.get("days", []), 1):
        blk = [Paragraph(f"Day {i}: {clean(d.get('title', ''))}", S["h2"])]
        if d.get("focus"): blk.append(Paragraph("<b>Focus:</b> " + clean(d["focus"]), S["body"]))
        bl = list(d.get("blocks", []))
        if all(re.match(r"\d\d:\d\d", b.get("time", "")) for b in bl):
            bl = sorted(bl + plan.get("meals", []), key=lambda b: b["time"])
        rows = [["Time", "Task", "How"]] + [[b.get("time", ""), b.get("what", "").replace("🍽 ", ""), b.get("detail", "")] for b in bl]
        blk.append(table(rows, [24 * mm, 56 * mm, 94 * mm]))
        if d.get("tips"): blk += [Spacer(1, 2 * mm)] + bullets(["Tip: " + t for t in d["tips"]])
        st += [KeepTogether(blk[:2])] + blk[2:]
    st.append(PageBreak())

    # techniques
    st += [Paragraph("Techniques and templates, task by task", S["h1"]),
           P("The best methods from several experienced PTE teachers, merged into one version per task. Where teachers give different advice, both are shown with a recommendation.")]
    for t in guide.get("tasks", []):
        st += [Paragraph(clean(t["name"]), S["h2"])]
        if t.get("facts"): st.append(Paragraph(clean(t["facts"]), S["facts"]))
        for sec in t.get("sections", []):
            part = [Paragraph(clean(sec.get("title", "")), S["h3"])]
            if sec.get("template"): part.append(tpl(sec["template"]))
            pts = bullets(sec.get("points", []))
            st += [KeepTogether(part + pts[:1])] + pts[1:]
        st.append(PageBreak())

    for key, title in [("grammar", "Grammar, spelling and punctuation rules"),
                       ("pronunciation", "Pronunciation and fluency for Nepali speakers")]:
        if guide.get(key):
            st += [Paragraph(title, S["h1"])]
            for g in guide[key]:
                st += [Paragraph(clean(g["title"]), S["h3"])] + bullets(g.get("points", []))
            st.append(PageBreak())
    if guide.get("timecards"):
        st += [Paragraph("Time cards", S["h1"])]
        for g in guide["timecards"]:
            st += [Paragraph(clean(g["title"]), S["h3"])] + bullets(g.get("points", []))
    if guide.get("examday"):
        st += [Paragraph("Exam-day checklist", S["h2"])] + bullets(guide["examday"])
    doc = Doc(str(OUT))
    doc.multiBuild(st)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
