#!/usr/bin/env python3
"""Extract the emulator-only libraries and permission XML from an AOSP stock x86 system image.

The extracted files are kept under <out>/system/... and are later pushed to the
running CM12.1 emulator by 10_apply_fixes.py.
"""

import argparse
import hashlib
import sys
from pathlib import Path

FILES = [
    "lib/egl/libEGL_emulation.so",
    "lib/egl/libGLESv1_CM_emulation.so",
    "lib/egl/libGLESv2_emulation.so",
    "lib/egl/libGLES_android.so",
    "lib/libOpenglSystemCommon.so",
    "lib/libGLESv1_enc.so",
    "lib/libGLESv2_enc.so",
    "lib/lib_renderControl_enc.so",
    "lib/hw/gralloc.ranchu.so",
    "lib/hw/gralloc.goldfish.so",
    "lib/hw/sensors.ranchu.so",
    "lib/hw/camera.ranchu.so",
    "lib/hw/camera.ranchu.jpeg.so",
    "lib/hw/gps.ranchu.so",
    "etc/permissions/handheld_core_hardware.xml",
]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract stock emulator libraries from an AOSP x86 system.img"
    )
    parser.add_argument(
        "--stock-image",
        required=True,
        type=Path,
        help="Path to the stock API 22 default x86 system.img (keep a backup!)",
    )
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="Output directory; files are written to <out>/system/...",
    )
    args = parser.parse_args()

    try:
        import ext4
    except ImportError:
        print("Missing dependency: run 'pip install -r requirements.txt'", file=sys.stderr)
        return 1

    if not args.stock_image.is_file():
        print(f"Stock image not found: {args.stock_image}", file=sys.stderr)
        return 1

    out_root = args.out / "system"
    missing = []
    try:
        with args.stock_image.open("rb") as image_file:
            volume = ext4.Volume(image_file, 0)
            for relative in FILES:
                try:
                    data = volume.root.inode_at("/" + relative).open().read()
                except Exception as exc:  # noqa: BLE001 - report exact missing path
                    missing.append((relative, str(exc)))
                    continue
                destination = out_root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                print(f"{len(data):>8}  {hashlib.md5(data).hexdigest()}  {relative}")
    except Exception as exc:  # noqa: BLE001 - invalid or unreadable ext4 image
        print(f"Failed to read ext4 image {args.stock_image}: {exc}", file=sys.stderr)
        return 1

    if missing:
        for relative, error in missing:
            print(f"MISSING {relative}: {error}", file=sys.stderr)
        print(
            "The stock image is incomplete for this project. Use the API 22 "
            "'default;x86' system image, not a Google APIs image.",
            file=sys.stderr,
        )
        return 1

    print(f"\nExtracted {len(FILES)} files to {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
