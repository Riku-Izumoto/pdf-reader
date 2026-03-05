#!/usr/bin/env python3
"""Trim screenshots to content area and create PDF."""
import os
import glob
import img2pdf
import numpy as np
from PIL import Image

INPUT_DIR = "screenshots"
OUTPUT_DIR = "trimmed"
OUTPUT_PDF = "output.pdf"

os.makedirs(OUTPUT_DIR, exist_ok=True)

images = sorted(glob.glob(os.path.join(INPUT_DIR, "page_*.png")))
print(f"{len(images)}枚の画像をトリミング中...")

for i, path in enumerate(images):
    img = Image.open(path)
    arr = np.array(img)
    gray = arr.mean(axis=2)
    mask = gray > 200

    rows = mask.any(axis=1)
    cols = mask.any(axis=0)
    rmin, rmax = np.where(rows)[0][[0, -1]]
    cmin, cmax = np.where(cols)[0][[0, -1]]

    cropped = img.crop((cmin, rmin, cmax + 1, rmax + 1))
    out_path = os.path.join(OUTPUT_DIR, os.path.basename(path))
    cropped.save(out_path)

    if (i + 1) % 50 == 0 or i == 0 or i == len(images) - 1:
        print(f"  [{i+1}/{len(images)}] {out_path}")

trimmed = sorted(glob.glob(os.path.join(OUTPUT_DIR, "page_*.png")))
print(f"\n{len(trimmed)}枚をPDFに結合中...")
with open(OUTPUT_PDF, "wb") as f:
    f.write(img2pdf.convert(trimmed))
print(f"完了: {OUTPUT_PDF} ({os.path.getsize(OUTPUT_PDF) / 1024 / 1024:.1f} MB)")
