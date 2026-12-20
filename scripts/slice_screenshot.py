#!/usr/bin/env python3
"""Slice a tall news screenshot into overlapping, zoomed PNG strips for accurate reading.

Usage:
    python slice_screenshot.py <input_image> <output_dir> [--step 380] [--overlap 55] [--scale 5]
"""

import argparse
import os
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print(
        "ERROR: Pillow is required for slice_screenshot.py.\n"
        "Install it with: pip install pillow\n"
        "Or run this script with a Python interpreter that already has Pillow.",
        file=sys.stderr,
    )
    sys.exit(2)


def slice_image(src: Path, out_dir: Path, step: int, overlap: int, scale: int) -> None:
    if not src.exists():
        raise FileNotFoundError(f"Input image not found: {src}")
    out_dir.mkdir(parents=True, exist_ok=True)

    img = Image.open(src).convert("RGB")
    w, h = img.size
    print(f"Input image: {src.name} ({w} x {h} px)")

    # Avoid excessive upscaling on already high-resolution screenshots.
    effective_scale = scale if w < 450 else max(1, min(scale, round(1200 / max(w, 1))))
    if effective_scale != scale:
        print(f"Adjusted upscale factor from {scale}x to {effective_scale}x (source is already {w}px wide).")

    y = 0
    idx = 0
    stride = max(1, step - overlap)
    while y < h:
        y1 = min(y + step, h)
        crop = img.crop((0, y, w, y1))
        if effective_scale > 1:
            crop = crop.resize(
                (crop.width * effective_scale, crop.height * effective_scale),
                Image.Resampling.LANCZOS,
            )
        out_file = out_dir / f"strip_{idx:02d}_{y}_{y1}.png"
        crop.save(out_file)
        print(f"Saved {out_file} ({crop.width} x {crop.height} px)")
        if y1 >= h:
            break
        y += stride
        idx += 1

    print(f"Done: {idx + 1} strip(s) saved to {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Slice a long screenshot into zoomed overlapping strips.")
    parser.add_argument("input_image", type=Path, help="Path to the source screenshot image.")
    parser.add_argument("output_dir", type=Path, help="Directory to write PNG strips into.")
    parser.add_argument("--step", type=int, default=380, help="Vertical slice height in source pixels.")
    parser.add_argument("--overlap", type=int, default=55, help="Vertical overlap between adjacent strips.")
    parser.add_argument("--scale", type=int, default=5, help="Target upscale factor for low-res screenshots.")
    args = parser.parse_args()

    slice_image(args.input_image, args.output_dir, args.step, args.overlap, args.scale)


if __name__ == "__main__":
    main()
