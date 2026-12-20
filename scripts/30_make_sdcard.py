#!/usr/bin/env python3
"""Create the FAT SD card image required by CM12.1 (FileManager/camera need it).

The emulator does not auto-create sdcard.img for this AVD. Without it,
/storage/sdcard stays unmounted and apps crash in getExternalFilesDir().
This script calls the SDK's mksdcard tool and updates config.ini for the AVD.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def normalize_size(value: str) -> str:
    value = value.strip().upper().replace(" ", "")
    if value.endswith("MB"):
        return value[:-2] + "M"
    if value.endswith("GB"):
        return value[:-2] + "G"
    if value.endswith("KB"):
        return value[:-2] + "K"
    if re.fullmatch(r"\d+", value):
        return value + "M"
    if not re.fullmatch(r"\d+[KMG]", value):
        raise ValueError("size must look like 64M, 512M, 1G, ...")
    return value


def find_mksdcard(explicit: str | None) -> str:
    if explicit:
        return explicit
    names = ["mksdcard.exe", "mksdcard"] if os.name == "nt" else ["mksdcard"]
    candidates = []
    for root_var in ("ANDROID_SDK_ROOT", "ANDROID_HOME"):
        root = os.environ.get(root_var)
        if root:
            for name in names:
                candidates.append(Path(root) / "emulator" / name)
                candidates.append(Path(root) / "tools" / name)
    found = shutil.which("mksdcard")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    sys.exit("mksdcard not found. Set ANDROID_SDK_ROOT/ANDROID_HOME or pass --mksdcard.")


def update_config(config_path: Path, size: str) -> None:
    lines = config_path.read_text(encoding="utf-8").splitlines()
    result = []
    seen_sdcard = False
    seen_size = False
    for line in lines:
        if line.startswith("hw.sdCard="):
            result.append("hw.sdCard=yes")
            seen_sdcard = True
        elif line.startswith("sdcard.size="):
            result.append(f"sdcard.size={size}")
            seen_size = True
        else:
            result.append(line)
    if not seen_sdcard:
        result.append("hw.sdCard=yes")
    if not seen_size:
        result.append(f"sdcard.size={size}")
    config_path.write_text("\n".join(result) + "\n", encoding="utf-8")
    print(f"Updated {config_path}: hw.sdCard=yes, sdcard.size={size}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a FAT SD card image for the AVD")
    parser.add_argument("--avd-dir", type=Path, help="Path to *.avd (default output: sdcard.img)")
    parser.add_argument("--output", type=Path, help="Explicit output path (default: <avd-dir>/sdcard.img)")
    parser.add_argument("--size", default="512M", help="SD card size (default: 512M)")
    parser.add_argument("--label", default="CM12SD", help="Volume label (default: CM12SD)")
    parser.add_argument("--mksdcard", help="Path to mksdcard (default: SDK / PATH)")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing sdcard.img")
    parser.add_argument("--no-config", action="store_true", help="Do not update <avd-dir>/config.ini")
    args = parser.parse_args()

    if args.output:
        output = args.output.resolve()
        avd_dir = args.avd_dir.resolve() if args.avd_dir else None
    elif args.avd_dir:
        avd_dir = args.avd_dir.resolve()
        output = avd_dir / "sdcard.img"
    else:
        parser.error("provide --avd-dir or --output")

    try:
        size = normalize_size(args.size)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1

    if output.exists() and not args.force:
        print(f"{output} already exists; use --force to recreate it.", file=sys.stderr)
        return 1
    output.parent.mkdir(parents=True, exist_ok=True)
    if args.force and output.exists():
        output.unlink()

    mksdcard = find_mksdcard(args.mksdcard)
    command = [mksdcard, "-l", args.label, size, str(output)]
    print("+ " + " ".join(command))
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        print(f"mksdcard failed ({exc.returncode})", file=sys.stderr)
        return exc.returncode

    if not output.is_file() or output.stat().st_size == 0:
        print("mksdcard did not create the image.", file=sys.stderr)
        return 1
    print(f"Created {output} ({output.stat().st_size} bytes)")

    config_path = (avd_dir / "config.ini") if avd_dir else None
    if config_path and config_path.is_file() and not args.no_config:
        update_config(config_path, size)
        print("Restart the emulator for the SD card / config changes to take effect.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
