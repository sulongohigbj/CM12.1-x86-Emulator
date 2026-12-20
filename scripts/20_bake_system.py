#!/usr/bin/env python3
"""Merge the writable-system overlay into the raw system.img.

Why not `qemu-img commit`? With a raw backing file, qemu-img can fail with:
  Block format 'file' used by node '#block...' does not support reopening files
Using `qemu-img convert -O raw overlay merged.img` performs the same merge
without reopening the backing file.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_qemu_img(explicit: str | None) -> str:
    if explicit:
        return explicit
    if os.environ.get("QEMU_IMG"):
        return os.environ["QEMU_IMG"]
    names = ["qemu-img.exe", "qemu-img"] if os.name == "nt" else ["qemu-img"]
    candidates = []
    for root_var in ("ANDROID_SDK_ROOT", "ANDROID_HOME"):
        root = os.environ.get(root_var)
        if root:
            for name in names:
                candidates.append(Path(root) / "emulator" / name)
    found = shutil.which("qemu-img")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    sys.exit("qemu-img not found. Set ANDROID_SDK_ROOT/ANDROID_HOME or pass --qemu-img.")


def copy_backup(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        print(f"Keeping existing backup: {destination}")
        return
    print(f"Backing up {source.name} -> {destination}")
    shutil.copy2(source, destination)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bake system.img.qcow2 overlay into the raw system.img"
    )
    parser.add_argument(
        "--avd-dir",
        required=True,
        type=Path,
        help="Path to the *.avd directory containing system.img and system.img.qcow2",
    )
    parser.add_argument("--qemu-img", help="Path to qemu-img (default: SDK / PATH)")
    parser.add_argument(
        "--backup-dir",
        type=Path,
        help="Optional directory to back up system.img and system.img.qcow2 before modifying",
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Skip running 50_verify_image.py after replacing system.img",
    )
    args = parser.parse_args()

    avd_dir = args.avd_dir.resolve()
    base = avd_dir / "system.img"
    overlay = avd_dir / "system.img.qcow2"
    if not base.is_file():
        print(f"Base image not found: {base}", file=sys.stderr)
        return 1
    if not overlay.is_file():
        print(
            f"Overlay not found: {overlay}\n"
            "Boot the emulator with -writable-system and apply the fixes first.",
            file=sys.stderr,
        )
        return 1

    if args.backup_dir:
        backup_dir = args.backup_dir.resolve()
        copy_backup(base, backup_dir / "system.img.pre-bake")
        copy_backup(overlay, backup_dir / "system.img.qcow2.pre-bake")

    qemu_img = find_qemu_img(args.qemu_img)
    merged = avd_dir / "system.img.merged"
    if merged.exists():
        merged.unlink()

    command = [qemu_img, "convert", "-O", "raw", str(overlay), str(merged)]
    print("+ " + " ".join(command))
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError:
        if merged.exists():
            merged.unlink()
        print(
            "\nqemu-img convert failed. Make sure the emulator is fully stopped "
            "before baking the overlay.",
            file=sys.stderr,
        )
        return 1

    if not merged.is_file() or merged.stat().st_size == 0:
        print("Converted image is missing or empty.", file=sys.stderr)
        return 1

    print(
        f"Merged image: {merged.stat().st_size} bytes "
        f"(original system.img: {base.stat().st_size} bytes)"
    )

    try:
        os.replace(merged, base)
    except OSError as exc:
        print(f"Could not replace {base}: {exc}", file=sys.stderr)
        print("Stop the emulator completely, then run this script again.", file=sys.stderr)
        return 1

    old_overlay = avd_dir / "system.img.qcow2.bak"
    if old_overlay.exists():
        old_overlay.unlink()
    os.replace(overlay, old_overlay)
    print(f"Replaced system.img; overlay kept as {old_overlay.name} (not loaded on next boot).")

    if not args.no_verify:
        verifier = Path(__file__).with_name("50_verify_image.py")
        print("\nVerifying baked image...")
        result = subprocess.run([sys.executable, str(verifier), str(base)])
        if result.returncode != 0:
            print("Verification failed.", file=sys.stderr)
            return result.returncode

    print("\nDone. Boot the AVD WITHOUT -writable-system to test the stand-alone image.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
