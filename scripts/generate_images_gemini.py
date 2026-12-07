#!/usr/bin/env python3
"""Batch-generate N3 vocab card images via Google Gemini Imagen.

Usage:
  pip install google-genai pillow
  export GEMINI_API_KEY=AIza...
  python scripts/generate_images_gemini.py                 # default: id 1..5
  python scripts/generate_images_gemini.py --start 1 --end 100
  python scripts/generate_images_gemini.py --model imagen-3.0-generate-002

Reads image-prompts.json at repo root. Writes images/{id:04d}.jpg.
Skips files that already exist unless --overwrite.
Resumable.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import pathlib
import sys
import time

try:
    from google import genai
    from google.genai import types
except ImportError:
    print("Missing dependency. Run: pip install google-genai", file=sys.stderr)
    sys.exit(1)

try:
    from PIL import Image
except ImportError:
    print("Missing dependency. Run: pip install pillow", file=sys.stderr)
    sys.exit(1)


REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PROMPTS_FILE = REPO_ROOT / "image-prompts.json"
IMAGES_DIR = REPO_ROOT / "images"


def build_prompt(style_prefix: str, item: dict) -> str:
    return (
        f'{style_prefix}. Subject: {item["subject"]}. '
        f'Depicting the Japanese word "{item["word"]}" '
        f'({item["reading"]}) meaning "{item["meaning"]}".'
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=5)
    ap.add_argument("--model", default="imagen-3.0-generate-002",
                    help="imagen-3.0-generate-002 | imagen-4.0-generate-001 (if available)")
    ap.add_argument("--aspect", default="1:1", choices=["1:1", "3:4", "4:3", "16:9", "9:16"])
    ap.add_argument("--delay", type=float, default=0.8, help="seconds between calls (Gemini has per-min quota)")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        print("GEMINI_API_KEY (or GOOGLE_API_KEY) not set", file=sys.stderr)
        return 2

    if not PROMPTS_FILE.exists():
        print(f"Not found: {PROMPTS_FILE}", file=sys.stderr)
        return 2

    client = genai.Client(api_key=key)

    data = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    style_prefix = data["style_prefix"]
    items = [it for it in data["items"] if args.start <= it["id"] <= args.end]
    if not items:
        print(f"No items in range {args.start}..{args.end}", file=sys.stderr)
        return 2

    IMAGES_DIR.mkdir(exist_ok=True)

    print(f"Model {args.model}  aspect={args.aspect}  range={args.start}..{args.end}  total={len(items)}")
    ok = skipped = failed = 0
    t0 = time.time()
    for it in items:
        out = IMAGES_DIR / f"{it['id']:04d}.jpg"
        tag = f"[{it['id']:04d}] {it['word']} ({it['reading']})"
        if out.exists() and not args.overwrite:
            print(f"{tag} skip (exists)")
            skipped += 1
            continue
        prompt = build_prompt(style_prefix, it)
        print(f"{tag} ... ", end="", flush=True)
        t = time.time()
        try:
            resp = client.models.generate_images(
                model=args.model,
                prompt=prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio=args.aspect,
                ),
            )
            if not resp.generated_images:
                print("NO IMAGES (likely safety filter)")
                failed += 1
                continue
            img_bytes = resp.generated_images[0].image.image_bytes
            img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
            img.save(out, "JPEG", quality=88, optimize=True)
            print(f"ok ({time.time()-t:.1f}s, {out.stat().st_size//1024}KB)")
            ok += 1
        except Exception as e:
            msg = str(e)[:300]
            print(f"FAIL {type(e).__name__}: {msg}")
            failed += 1
            m = msg.lower()
            if any(k in m for k in ("quota", "billing", "permission", "429", "exhaust")):
                print("  -> stopping on quota/billing error")
                break
        time.sleep(args.delay)

    dt = time.time() - t0
    print(f"\nDone in {dt:.1f}s   ok={ok}  skipped={skipped}  failed={failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
