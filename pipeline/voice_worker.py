#!/usr/bin/env python3
"""Speaks lines for the video pipeline from inside its own Python environment.

Some free voices need newer libraries than Chatterbox allows, so they live in a separate environment
(/tmp/svara-venv, set up by the posting workflow) and the pipeline talks to this script through
pipeline/venv_voice.py. The model loads once and stays loaded for the whole video.

Protocol: one JSON object per line on stdin
    {"engine": "svara", "speaker": "Hindi (Female)", "text": "...", "out": "/tmp/x.wav"}
and one JSON answer per line on stdout: {"ok": true, "seconds": 4.2} or {"ok": false, "error": "..."}.

Svara-TTS v1 by Kenpath (Apache-2.0, built with Llama 3.2): the 4-bit OpenVINO build, which runs on
ordinary processors at about 8x slower than real time on GitHub's free computers.
"""
import json
import sys
import time
import traceback

ANSWER = sys.stdout
sys.stdout = sys.stderr          # library messages must not mix with the answers

SVARA = "kenpath/svara-tts-v1-openvino-int4"
BOS, SOH, AUDIO, EOH, EOT, SOAI, SOS = 128000, 128259, 156939, 128260, 128009, 128261, 128257
EOS_SPEECH, EOAI, CODE0 = 128258, 128262, 128266
_m = {}


def svara(text, speaker):
    import numpy as np
    import torch
    if "svara" not in _m:
        from optimum.intel import OVModelForCausalLM
        from snac import SNAC
        from transformers import AutoTokenizer
        _m["svara"] = (OVModelForCausalLM.from_pretrained(SVARA, device="CPU"),
                       AutoTokenizer.from_pretrained(SVARA),
                       SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval())
    model, tok, snac = _m["svara"]
    ids = tok(f"{speaker}: {text}", add_special_tokens=False).input_ids
    prompt = [BOS, SOH, AUDIO] + ids + [EOH, EOT, SOAI, SOS]
    x = torch.tensor([prompt])
    # about 82 sound tokens per second of speech; leave room for a slow 30-second line
    out = model.generate(input_ids=x, attention_mask=torch.ones_like(x), max_new_tokens=2800, do_sample=True,
                         temperature=0.75, top_p=0.9, repetition_penalty=1.1, eos_token_id=[EOS_SPEECH, EOAI])
    codes = []
    for t in out[0, len(prompt):].tolist():
        if t in (EOS_SPEECH, EOAI):
            break
        c = t - CODE0 - (len(codes) % 7) * 4096
        if 0 <= c < 4096:
            codes.append(c)
    codes = codes[: len(codes) // 7 * 7]
    if len(codes) < 7 * 6:
        raise RuntimeError("svara made (almost) no sound")
    f = np.array(codes).reshape(-1, 7)
    layers = [torch.tensor(f[:, [0]].reshape(1, -1)), torch.tensor(f[:, [1, 4]].reshape(1, -1)),
              torch.tensor(f[:, [2, 3, 5, 6]].reshape(1, -1))]
    with torch.inference_mode():
        audio = snac.decode(layers)
    return audio.squeeze().numpy(), 24000


ENGINES = {"svara": svara}


def main():
    import soundfile as sf
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
            t0 = time.time()
            audio, sr = ENGINES[req["engine"]](req["text"], req["speaker"])
            sf.write(req["out"], audio, sr)
            ans = {"ok": True, "seconds": round(time.time() - t0, 1), "sr": sr}
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            ans = {"ok": False, "error": f"{type(e).__name__}: {str(e)[:500]}"}
        ANSWER.write(json.dumps(ans) + "\n")
        ANSWER.flush()


if __name__ == "__main__":
    main()
