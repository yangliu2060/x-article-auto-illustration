#!/usr/bin/env python3
"""
Crop image from 4:3 to 3:2 ratio for X Articles cover.

Math: 4:3 (1.333) -> 3:2 (1.500), crops ~11% from top/bottom.
Prompt should constrain "subject centered, top-heavy composition"
so center crop preserves the main subject.

Usage:
    python crop_cover.py <input_image> [output_image]

If output_image is omitted, overwrites input file.

Exit codes: 0=success, 1=failure
"""

import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("Error: Pillow required. Install: pip install Pillow", file=sys.stderr)
    sys.exit(1)


def crop_to_3_2(input_path: str, output_path: str = None) -> str:
    """Crop image to 3:2 ratio (center crop)."""
    img = Image.open(input_path)
    w, h = img.size

    target_h = int(w * 2 / 3)

    if target_h >= h:
        # Already wider than 3:2, no crop needed
        if output_path and output_path != input_path:
            img.save(output_path, quality=95)
            return output_path
        return input_path

    # Center crop vertically
    top = (h - target_h) // 2
    cropped = img.crop((0, top, w, top + target_h))

    out = output_path or input_path
    cropped.save(out, quality=95)
    print(f"Cropped: {w}x{h} -> {w}x{target_h} (3:2), saved to {out}")
    return out


def main():
    if len(sys.argv) < 2:
        print("Usage: crop_cover.py <input_image> [output_image]", file=sys.stderr)
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None

    if not Path(input_path).exists():
        print(f"Error: File not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    crop_to_3_2(input_path, output_path)


if __name__ == '__main__':
    main()
