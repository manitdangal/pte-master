"""Which models to use on this PC. The installer writes config.json after checking the hardware:

  strong NVIDIA GPU (6 GB+ video memory) -> Whisper medium.en on the GPU, AI examiner gemma3:4b
  smaller NVIDIA GPU                       -> Whisper small.en on the GPU, gemma3:4b or gemma3:1b
  no NVIDIA GPU                            -> Whisper small.en / base.en on the CPU, gemma3:1b (gemma3:4b with 16 GB+ RAM)

Without config.json everything is chosen automatically at start-up."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_cfg = None


def _cuda():
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False


def get():
    global _cfg
    if _cfg is None:
        c = {}
        p = ROOT / "config.json"
        if p.exists():
            try:
                c = json.loads(p.read_text(encoding="utf-8-sig"))  # PowerShell adds a BOM
            except Exception:
                c = {}
        gpu = c.get("device", "cuda" if _cuda() else "cpu") == "cuda"
        c.setdefault("device", "cuda" if gpu else "cpu")
        c.setdefault("whisper_model", "medium.en" if gpu else "small.en")
        c.setdefault("whisper_compute", "float16" if gpu else "int8")
        c.setdefault("llm_model", "gemma3:4b")
        c.setdefault("tier", "high" if gpu else "cpu")
        _cfg = c
    return _cfg
