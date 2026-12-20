#!/usr/bin/env python3
"""Verify that a baked CM12.1 x86 system.img contains all required fixes."""

import argparse
import hashlib
import sys
from pathlib import Path

EXPECTED_FILES = {
    "/etc/permissions/handheld_core_hardware.xml": 3915,
    "/lib/libOpenglSystemCommon.so": 34024,
    "/lib/libGLESv1_enc.so": 345312,
    "/lib/libGLESv2_enc.so": 558308,
    "/lib/lib_renderControl_enc.so": 50408,
    "/lib/egl/libEGL_emulation.so": 218404,
    "/lib/egl/libGLESv1_CM_emulation.so": 83176,
    "/lib/egl/libGLESv2_emulation.so": 120036,
    "/lib/egl/libGLES_android.so": 169248,
    "/lib/hw/gralloc.ranchu.so": 25980,
    "/lib/hw/gralloc.goldfish.so": 25980,
    "/lib/hw/sensors.ranchu.so": 13708,
    "/lib/hw/camera.ranchu.so": 268204,
    "/lib/hw/camera.ranchu.jpeg.so": 5252,
    "/lib/hw/gps.ranchu.so": 13700,
}

EXPECTED_SYMLINKS = {
    "/lib/hw/audio.primary.ranchu.so": "audio.primary.goldfish.so",
    "/lib/hw/lights.ranchu.so": "lights.goldfish.so",
    "/lib/hw/vibrator.ranchu.so": "vibrator.goldfish.so",
    "/lib/hw/power.ranchu.so": "power.goldfish.so",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a baked CM12.1 x86 system.img")
    parser.add_argument("image", type=Path, help="Path to system.img")
    parser.add_argument("--sha256", action="store_true", help="Also print the SHA-256 of the image")
    args = parser.parse_args()

    try:
        import ext4
    except ImportError:
        print("Missing dependency: run 'pip install -r requirements.txt'", file=sys.stderr)
        return 1

    if not args.image.is_file():
        print(f"Image not found: {args.image}", file=sys.stderr)
        return 1

    failures = []
    try:
        with args.image.open("rb") as image_file:
            volume = ext4.Volume(image_file, 0)

            for path, expected_size in EXPECTED_FILES.items():
                try:
                    inode = volume.root.inode_at(path)
                    actual_size = getattr(inode, "i_size", None)
                    if type(inode).__name__ != "File" or actual_size != expected_size:
                        failures.append(
                            f"BAD {path}: type={type(inode).__name__}, "
                            f"size={actual_size}, expected {expected_size}"
                        )
                    else:
                        print(f"OK   {path} ({actual_size})")
                except Exception as exc:  # noqa: BLE001 - report missing path
                    failures.append(f"MISSING {path}: {exc}")

            for path, expected_target in EXPECTED_SYMLINKS.items():
                try:
                    inode = volume.root.inode_at(path)
                    actual_target = None
                    if type(inode).__name__ == "SymbolicLink":
                        actual_target = inode.readlink().decode("utf-8", "replace")
                    if type(inode).__name__ != "SymbolicLink" or actual_target != expected_target:
                        failures.append(
                            f"BAD LINK {path}: type={type(inode).__name__}, "
                            f"target={actual_target!r}, expected {expected_target!r}"
                        )
                    else:
                        print(f"OK   {path} -> {actual_target}")
                except Exception as exc:  # noqa: BLE001 - report missing link
                    failures.append(f"MISSING LINK {path}: {exc}")
    except Exception as exc:  # noqa: BLE001 - invalid ext4 image
        print(f"Failed to read ext4 image {args.image}: {exc}", file=sys.stderr)
        return 1

    if args.sha256:
        print(f"SHA256 {sha256_file(args.image)}  {args.image}")

    if failures:
        print("\nVerification failed:", file=sys.stderr)
        for failure in failures:
            print("  " + failure, file=sys.stderr)
        return 1

    print(
        f"\nAll checks passed: {len(EXPECTED_FILES)} files, "
        f"{len(EXPECTED_SYMLINKS)} symlinks."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
