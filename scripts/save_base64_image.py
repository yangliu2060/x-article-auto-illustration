#!/usr/bin/env python3
"""
Save base64 image data to file.

Extracts base64 image from Gemini API response format and saves to disk.

Usage:
    python save_base64_image.py <base64_string_or_file> <output_path>
    echo "data:image/jpeg;base64,..." | python save_base64_image.py - output.jpg

Exit codes: 0=success, 1=failure
"""

import base64
import re
import sys
from pathlib import Path


def extract_base64(raw: str) -> bytes:
    """Extract and decode base64 image data from various formats."""
    # Strip markdown image wrapper: ![image](data:image/jpeg;base64,...)
    md_match = re.search(r'data:image/[^;]+;base64,([A-Za-z0-9+/=\s]+)', raw)
    if md_match:
        b64 = md_match.group(1).replace('\n', '').replace(' ', '')
        return base64.b64decode(b64)

    # Raw base64 string
    cleaned = raw.strip().replace('\n', '').replace(' ', '')
    return base64.b64decode(cleaned)


def main():
    if len(sys.argv) < 3:
        print("Usage: save_base64_image.py <base64_or_file> <output_path>", file=sys.stderr)
        sys.exit(1)

    source = sys.argv[1]
    output_path = Path(sys.argv[2])
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Read from stdin or file or direct string
    if source == '-':
        raw = sys.stdin.read()
    elif Path(source).exists():
        raw = Path(source).read_text(encoding='utf-8')
    else:
        raw = source

    try:
        image_data = extract_base64(raw)
        output_path.write_bytes(image_data)
        print(f"Saved: {output_path} ({len(image_data)} bytes)")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
