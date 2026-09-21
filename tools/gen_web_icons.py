"""Generate web icon assets for the PocketBill landing page from the app icon.

Source of truth: PocketBill/src/assets/images/icon.png (1024x1024).
The source file is never modified — this script only writes downscaled copies
into the landing repo root.

Usage:
    python tools/gen_web_icons.py
"""
import os

from PIL import Image

SRC = r"D:/PocketBill/PocketBill/src/assets/images/icon.png"
OUT = r"D:/PocketBill/pocketbill-landing"

# name -> size (px)
PNG_TARGETS = {
    "favicon-32.png": 32,
    "app-icon-96.png": 96,
    "app-icon-180.png": 180,   # apple-touch-icon
    "app-icon-192.png": 192,   # PWA / manifest
    "app-icon-512.png": 512,   # PWA / manifest
}


def main():
    src = Image.open(SRC).convert("RGBA")
    print(f"source: {SRC}  {src.size[0]}x{src.size[1]}")

    # favicon.ico (multi-resolution, in a single file)
    ico = src.resize((48, 48), Image.LANCZOS)
    ico_path = os.path.join(OUT, "favicon.ico")
    ico.save(ico_path, sizes=[(16, 16), (32, 32), (48, 48)])
    print(f"  wrote favicon.ico  (16/32/48), {os.path.getsize(ico_path) / 1024:.1f}KB")

    for name, size in PNG_TARGETS.items():
        img = src.resize((size, size), Image.LANCZOS)
        path = os.path.join(OUT, name)
        img.save(path, optimize=True)
        print(f"  wrote {name:20} {size}x{size}  {os.path.getsize(path) / 1024:.1f}KB")


if __name__ == "__main__":
    main()
