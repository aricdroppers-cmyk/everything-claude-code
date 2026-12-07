"""Generate narration line by line with Chatterbox, N takes per line, auto-pick best.

Run with the TTS venv python:  /opt/tts311/bin/python src/narrate.py stories/<name> [--takes 3] [--only id1,id2]
Outputs stories/<name>/voice/<id>_t<k>.wav, then picks with pick_takes (system python w/ faster-whisper).
"""
import argparse
import importlib.util
import json
import os
import sys

import torch
torch.set_num_threads(int(os.environ.get("TTS_THREADS", "4")))
import torchaudio as ta
from chatterbox.tts import ChatterboxTTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_script(story_dir):
    spec = importlib.util.spec_from_file_location("script", os.path.join(story_dir, "script.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--takes", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--seed0", type=int, default=11)
    ap.add_argument("--k0", type=int, default=0)
    a = ap.parse_args()
    sd = os.path.join(ROOT, a.story) if not os.path.isabs(a.story) else a.story
    S = load_script(sd)
    out = os.path.join(sd, "voice")
    os.makedirs(out, exist_ok=True)
    only = set(x for x in a.only.split(",") if x)
    m = ChatterboxTTS.from_pretrained(device="cpu")
    for lid, spk, text, pause, ex in S.LINES:
        if only and lid not in only:
            continue
        v = S.VOICES[spk]
        prompt = os.path.join(ROOT, "assets", "voices", v["prompt"] + ".wav")
        m.prepare_conditionals(prompt, exaggeration=ex)
        for k in range(a.k0, a.k0 + a.takes):
            fn = os.path.join(out, f"{lid}_t{k}.wav")
            if os.path.exists(fn) and (not only or a.k0):
                continue
            torch.manual_seed(a.seed0 + k * 101)
            wav = m.generate(text, exaggeration=ex, cfg_weight=v["cfg"], temperature=0.8)
            ta.save(fn, wav, m.sr)
            print("done", lid, k, flush=True)


if __name__ == "__main__":
    main()
