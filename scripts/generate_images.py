#!/usr/bin/env python3
"""Batch-generate N3 vocab card images via OpenAI gpt-image-1.

Usage:
  pip install openai pillow
  export OPENAI_API_KEY=sk-...
  python scripts/generate_images.py                 # default: id 1..100
  python scripts/generate_images.py --start 1 --end 100
  python scripts/generate_images.py --size 1024x1024 --quality high
  python scripts/generate_images.py --overwrite     # regenerate existing files

Reads image-prompts.json at repo root. Writes images/{id:04d}.jpg.
Skips files that already exist unless --overwrite.
Resumable — rerun to continue from where it stopped.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import pathlib
import sys
import time
from typing import Any

try:
    from openai import OpenAI
    from openai import APIError, APIConnectionError, RateLimitError
except ImportError:
    print("Missing dependency. Run: pip install openai", file=sys.stderr)
    sys.exit(1)

try:
    from PIL import Image
except ImportError:
    print("Missing dependency. Run: pip install pillow", file=sys.stderr)
    sys.exit(1)


REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PROMPTS_FILE = REPO_ROOT / "image-prompts.json"
IMAGES_DIR = REPO_ROOT / "images"


def build_prompt(style_prefix: str, item: dict[str, Any]) -> str:
    return (
        f'{style_prefix}. Subject: {item["subject"]}. '
        f'Depicting the Japanese word "{item["word"]}" '
        f'({item["reading"]}) meaning "{item["meaning"]}".'
    )


def save_as_jpg(png_bytes: bytes, out_path: pathlib.Path) -> None:
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    img.save(out_path, "JPEG", quality=88, optimize=True)


def generate_one(
    client: OpenAI,
    item: dict[str, Any],
    style_prefix: str,
    out_path: pathlib.Path,
    size: str,
    quality: str,
    max_retries: int = 3,
) -> bool:
    prompt = build_prompt(style_prefix, item)
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.images.generate(
                model="gpt-image-1",
                prompt=prompt,
                size=size,
                quality=quality,
                n=1,
            )
            b64 = resp.data[0].b64_json
            if not b64:
                raise RuntimeError("API returned no b64_json payload")
            save_as_jpg(base64.b64decode(b64), out_path)
            return True
        except (RateLimitError, APIConnectionError) as e:
            wait = 2 ** attempt
            print(f"    transient error ({type(e).__name__}); retry in {wait}s", flush=True)
            time.sleep(wait)
        except APIError as e:
            print(f"    APIError: {e}", flush=True)
            if attempt == max_retries:
                return False
            time.sleep(2 ** attempt)
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", type=int, default=1, help="first id (inclusive)")
    ap.add_argument("--end", type=int, default=100, help="last id (inclusive)")
    ap.add_argument("--size", default="1024x1024",
                    help="1024x1024 | 1024x1536 | 1536x1024 | auto")
    ap.add_argument("--quality", default="medium",
                    choices=["low", "medium", "high", "auto"],
                    help="gpt-image-1 quality: low ~$0.01 | medium ~$0.04 | high ~$0.17 per image")
    ap.add_argument("--delay", type=float, default=0.3, help="seconds between calls")
    ap.add_argument("--overwrite", action="store_true", help="regenerate files that already exist")
    args = ap.parse_args()

    if not PROMPTS_FILE.exists():
        print(f"Not found: {PROMPTS_FILE}", file=sys.stderr)
        return 2

    data = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    style_prefix = data["style_prefix"]
    items = [it for it in data["items"] if args.start <= it["id"] <= args.end]
    if not items:
        print(f"No items in range {args.start}..{args.end}", file=sys.stderr)
        return 2

    IMAGES_DIR.mkdir(exist_ok=True)
    client = OpenAI()

    print(f"Model gpt-image-1  size={args.size}  quality={args.quality}  range={args.start}..{args.end}  total={len(items)}")
    ok = skipped = failed = 0
    t0 = time.time()
    for it in items:
        out = IMAGES_DIR / f"{it['id']:04d}.jpg"
        tag = f"[{it['id']:04d}] {it['word']} ({it['reading']})"
        if out.exists() and not args.overwrite:
            print(f"{tag} skip (exists)")
            skipped += 1
            continue
        print(f"{tag} ... ", end="", flush=True)
        t = time.time()
        if generate_one(client, it, style_prefix, out, args.size, args.quality):
            print(f"ok ({time.time()-t:.1f}s)")
            ok += 1
        else:
            print("FAILED")
            failed += 1
        time.sleep(args.delay)

    dt = time.time() - t0
    print(f"\nDone in {dt:.1f}s   ok={ok}  skipped={skipped}  failed={failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
