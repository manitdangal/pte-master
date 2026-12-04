# PTE Master — offline PTE Academic practice app

A free desktop app for preparing for **PTE Academic**: all **22 question types** with real exam timing, **word-by-word pronunciation scoring**, a local AI examiner, more than **1,100 practice questions**, a 30-day plan, and a full study book (PDF).

Everything runs **on your own computer**. No account, no internet needed after setup, and your voice never leaves your PC.

## What it does

| | |
|---|---|
| **Real exam flow** | Same order, prep times, beeps, timers and the **3-second silence rule** (the microphone closes when you stop for 3 seconds, like the real test). |
| **Pronunciation per word** | Every word you say gets a **0–100 sound score**. Tap a word to see its **IPA**, hear the **correct pronunciation** (normal and slow), play **your own voice** for that word, and see **sound by sound** which sounds were right, close, wrong or missing. |
| **"The computer heard another word"** | Shows exactly when the speech recogniser heard a different word from the one you meant (for example *vital → whittle*), with mouth-position tips for common problems (v/w/b, th, z/j, sh/s, f/p, word endings). |
| **Word Coach** | Hear a sentence, tap any word to learn it, say the sentence, and get every word scored. |
| **AI examiner** | A local LLM (Ollama + gemma3:4b) marks content for Describe Image, Retell Lecture, Summarize Group Discussion, Respond to a Situation, essays and summaries. It gives grammar corrections and model answers, and can generate unlimited new questions. |
| **Exam-style score report** | Mock tests give an Overall score and Listening, Reading, Speaking and Writing scores on the 10–90 scale. Integrated tasks count toward more than one skill, as in the real test. |
| **30-day plan** | A daily time table, a checklist for each day, a Pronunciation Lab, Shadowing, Grammar Coach and progress charts. |
| **Study book** | `docs/PTE Master Study Book.pdf`. It covers every task: method, templates, model answers, traps, timing, grammar and pronunciation, written in plain English for beginners. |

## How scoring works

- **Speech to text:** faster-whisper `medium.en` (GPU). This is the "unbiased machine listener" that decides whether each word was understood.
- **Sounds:** `facebook/wav2vec2-lv-60-espeak-cv-ft` phoneme recogniser, compared against espeak IPA for each word, so you get a sound-by-sound accuracy score for every word.
- **Fluency:** speaking rate, pauses, long pauses, fillers, restarts and how quickly you start after the beep.
- **Content:** exact word matching for Read Aloud, Repeat Sentence and Write From Dictation; the local AI examiner for open answers.
- **Voices:** Kokoro TTS (82M), with US and UK voices.

> Scores are **practice estimates** designed to behave like the PTE computer. They are not official Pearson scores.

## Install (Windows 10/11)

Requirements: Python 3.12+, Node.js 18+, about 6 GB of disk space. An NVIDIA GPU is recommended.

```powershell
git clone https://github.com/manitdangal/pte-master.git
cd pte-master
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Then open **PTE Master** from your desktop.

## Project layout

```
app/       Electron desktop shell (starts the local server + Ollama)
backend/   FastAPI server: scoring.py (speech), phonemes.py (sound-by-sound), llm.py (AI examiner)
web/       The app UI (plain HTML/CSS/JS)
content/   Question bank sources, chart images, 30-day plan, study guide, PDF builder
docs/      Study book PDF
```

## Licence

MIT for the code. All practice questions are original and written for this project.
