#!/usr/bin/env python3
"""Slice one or more news screenshots into overlapping, zoomed PNG strips with readability checks.

Usage:
    # Single screenshot (legacy positional style):
    python slice_screenshot.py <input_image> <output_dir> [--step 380] [--overlap 55] [--scale 5]

    # Multiple screenshots (preferred for long articles):
    python slice_screenshot.py img1.jpg img2.jpg img3.jpg --out-dir <output_dir>
"""

from __future__ import annotations

import argparse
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

UNREADABLE_MIN_WIDTH = 110
LOW_RES_WARN_WIDTH = 180
EXTREME_ASPECT_RATIO = 18.0


def inspect_readability(src: Path, w: int, h: int, force: bool) -> bool:
    """Return True if readable (or forced), False if too crushed to transcribe reliably."""
    aspect = h / max(w, 1)
    if w < UNREADABLE_MIN_WIDTH or (w < 140 and aspect > EXTREME_ASPECT_RATIO):
        print(
            f"UNREADABLE: {src.name} is {w} x {h} px (aspect 1:{aspect:.1f}).\n"
            "  Chat uploads often clamp the longest edge to ~2000 px, crushing very tall\n"
            "  screenshots into illegible pixel blocks. Do NOT guess or hallucinate text!\n"
            "  Ask the user for: (1) local disk file path(s) to the original uncompressed\n"
            "  image(s), (2) shorter segmented screenshots (~2-3 screens each), or (3) pasted text.",
            file=sys.stderr,
        )
        return force
    if w < LOW_RES_WARN_WIDTH:
        print(
            f"WARNING: {src.name} is narrow ({w} x {h} px, aspect 1:{aspect:.1f}).\n"
            "  Text may be partially blurry. Cross-check digits, dates, and proper nouns\n"
            "  carefully (and flag any uncertain words for the user).",
            file=sys.stderr,
        )
    return True


def slice_image(
    src: Path,
    out_dir: Path,
    prefix: str,
    step: int,
    overlap: int,
    scale: int,
    force: bool,
) -> bool:
    if not src.exists():
        print(f"ERROR: Input image not found: {src}", file=sys.stderr)
        return False

    out_dir.mkdir(parents=True, exist_ok=True)
    img = Image.open(src).convert("RGB")
    w, h = img.size
    print(f"Input image: {src.name} ({w} x {h} px)")

    if not inspect_readability(src, w, h, force):
        return False

    # Avoid excessive upscaling on already high-resolution screenshots.
    effective_scale = scale if w < 450 else max(1, min(scale, round(1200 / max(w, 1))))
    if effective_scale != scale:
        print(
            f"  Adjusted upscale factor from {scale}x to {effective_scale}x "
            f"(source is already {w}px wide)."
        )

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
        out_file = out_dir / f"{prefix}strip_{idx:02d}_{y}_{y1}.png"
        crop.save(out_file)
        print(f"  Saved {out_file} ({crop.width} x {crop.height} px)")
        if y1 >= h:
            break
        y += stride
        idx += 1

    print(f"  Done: {idx + 1} strip(s) saved for {src.name}")
    return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Slice one or more long screenshots into zoomed overlapping strips."
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="Input image path(s). For legacy single-image mode, pass <input_image> <output_dir>.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Output directory for PNG strips (required for multi-image mode).",
    )
    parser.add_argument("--step", type=int, default=380, help="Vertical slice height in source pixels.")
    parser.add_argument("--overlap", type=int, default=55, help="Vertical overlap between adjacent strips.")
    parser.add_argument("--scale", type=int, default=5, help="Target upscale factor for low-res screenshots.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Proceed even if an image fails the readability width/aspect gate.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    inputs = args.inputs

    # Support legacy invocation: slice_screenshot.py <input_image> <output_dir>
    if args.out_dir is None:
        if len(inputs) == 2 and not Path(inputs[1]).suffix.lower() in {
            ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"
        }:
            image_paths = [Path(inputs[0])]
            out_dir = Path(inputs[1])
        else:
            print("ERROR: Specify --out-dir <output_dir> when passing image paths.", file=sys.stderr)
            sys.exit(2)
    else:
        image_paths = [Path(p) for p in inputs]
        out_dir = args.out_dir

    multi = len(image_paths) > 1
    had_unreadable = False
    for i, img_path in enumerate(image_paths, start=1):
        prefix = f"p{i:02d}_" if multi else ""
        # Scale slice height gently for very wide original screenshots to stay readable.
        with Image.open(img_path) as probe:
            step = args.step if probe.width < 500 else max(args.step, round(probe.width * 1.45))
            overlap = args.overlap if probe.width < 500 else max(args.overlap, round(step * 0.12))
        ok = slice_image(img_path, out_dir, prefix, step, overlap, args.scale, args.force)
        if not ok:
            had_unreadable = True

    if had_unreadable:
        sys.exit(3)


if __name__ == "__main__":
    main()
