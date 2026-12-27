"""Offline VoiceDesign on the D: drive. Run with IndexTTS2's Python 3.11."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path("D:/tools/Qwen3TTS")
INDEX = ROOT.parent / "IndexTTS2"
MODEL = ROOT / "Qwen3-TTS-12Hz-1.7B-VoiceDesign"
OUT = Path(__file__).resolve().parents[1] / "exports/qwen-local"


def configure():
    # Keep the CUDA runtime shared but isolate the conflicting Python packages.
    for folder, variables in {
        "temp": "TEMP TMP TMPDIR GRADIO_TEMP_DIR",
        "home": "HOME USERPROFILE",
        "home/Local": "LOCALAPPDATA",
        "home/Roaming": "APPDATA",
        "cache": "XDG_CACHE_HOME",
        "cache/uv": "UV_CACHE_DIR",
        "cache/torch": "TORCH_HOME",
        "cache/hf": "HF_HOME",
        "cache/cuda": "CUDA_CACHE_PATH",
        "cache/numba": "NUMBA_CACHE_DIR",
        "cache/mpl": "MPLCONFIGDIR",
        "cache/triton": "TRITON_CACHE_DIR",
        "cache/inductor": "TORCHINDUCTOR_CACHE_DIR",
    }.items():
        path = ROOT / folder
        path.mkdir(parents=True, exist_ok=True)
        for var in variables.split():
            os.environ[var] = str(path)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1", GRADIO_ANALYTICS_ENABLED="False",
                      PYTHONDONTWRITEBYTECODE="1")
    os.environ["PATH"] = str(INDEX / "bin") + os.pathsep + os.environ["PATH"]
    sys.path.insert(0, str(ROOT / "packages"))


def install():
    subprocess.run([INDEX/"bin/bin/uv.exe", "pip", "install", "--python", sys.executable,
                    "--target", ROOT/"packages", "--no-deps", "--index-url", "https://pypi.org/simple",
                    "qwen-tts==0.1.1", "transformers==4.57.3", "accelerate==1.12.0",
                    "tokenizers==0.22.1", "sox==1.5.0", "onnxruntime==1.23.2",
                    "flatbuffers", "coloredlogs", "humanfriendly", "safetensors==0.6.2",
                    "huggingface-hub==0.36.0"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--jobs", type=Path, default=Path(__file__).with_name("qwen_voice.csv"))
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()
    configure()
    if args.install:
        return install()
    with args.jobs.open(encoding="utf-8-sig", newline="") as f:
        jobs = list(csv.DictReader(f))
    if set(args.ids) - {j["编号"] for j in jobs}:
        parser.error("Unknown voice id")
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [j for j in jobs if not args.ids or j["编号"] in args.ids]
    jobs = [j for j in jobs if not (OUT / (j["编号"] + ".wav")).exists()]
    if not jobs:
        return print("No pending jobs.")
    import torch
    import soundfile as sf
    from qwen_tts import Qwen3TTSModel
    from transformers import set_seed

    print(torch.cuda.get_device_name(0), torch.__version__)
    model = Qwen3TTSModel.from_pretrained(str(MODEL), device_map="cuda:0",
                                         dtype=torch.bfloat16, attn_implementation="sdpa")
    for j in jobs:
        name = j["编号"]
        if not name or any(not (c.isalnum() or c in "-_") for c in name):
            raise ValueError(name)
        prompt = j["描述"]
        if j["角色"]:
            prompt = f'三国人物{j["角色"]}。' + prompt
        set_seed(int(j["种子"]))
        start = time.perf_counter()
        print("Generating", name)
        audio, rate = model.generate_voice_design(text=j["台词"], language="Chinese",
                                                  instruct=prompt, max_new_tokens=240)
        duration = len(audio[0])/rate
        elapsed = time.perf_counter() - start
        peak = torch.cuda.max_memory_allocated()/1024**3
        print(f"{name} {duration:.2f}s / {elapsed:.1f}s peak {peak:.2f} GiB")
        dst = OUT / (name + ".wav")
        tmp = dst.with_suffix(".part.wav")
        sf.write(tmp, audio[0], rate, subtype="PCM_16")
        tmp.rename(dst)
        meta = dict(j, prompt=prompt, seconds=duration, elapsed=elapsed, peak_GiB=peak, model=MODEL.name)
        dst.with_suffix(".json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")


if __name__ == "__main__":
    main()
