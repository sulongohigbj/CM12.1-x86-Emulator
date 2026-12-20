#!/usr/bin/env python3
"""Push the extracted stock emulator libraries into a writable CM12.1 emulator.

Run this while the emulator is booted with -writable-system and -no-snapshot.
The changes land in the AVD's system.img.qcow2 overlay; use 20_bake_system.py
after stopping the emulator to merge them into system.img.
"""

import argparse
import os
import shutil
import subprocess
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

SYMLINKS = {
    "audio.primary.ranchu.so": "audio.primary.goldfish.so",
    "lights.ranchu.so": "lights.goldfish.so",
    "vibrator.ranchu.so": "vibrator.goldfish.so",
    "power.ranchu.so": "power.goldfish.so",
}


def find_adb(explicit: str | None) -> str:
    if explicit:
        return explicit
    if os.environ.get("ADB"):
        return os.environ["ADB"]
    candidates = []
    for root_var in ("ANDROID_SDK_ROOT", "ANDROID_HOME"):
        root = os.environ.get(root_var)
        if root:
            candidates.append(Path(root) / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb"))
            candidates.append(Path(root) / "platform-tools" / "adb")
    found = shutil.which("adb")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    sys.exit("adb not found. Set ANDROID_SDK_ROOT/ANDROID_HOME or pass --adb.")


def run(command: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    print("+ " + " ".join(command))
    result = subprocess.run(command, text=True, capture_output=capture)
    if capture:
        if result.stdout.strip():
            print(result.stdout.rstrip())
        if result.stderr.strip():
            print(result.stderr.rstrip(), file=sys.stderr)
    if check and result.returncode != 0:
        sys.exit(f"Command failed ({result.returncode}): {' '.join(command)}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Push CM12.1 emulator compatibility fixes via adb")
    parser.add_argument(
        "--stock-dir",
        required=True,
        type=Path,
        help="Output directory from 00_extract_stock.py (containing system/...)",
    )
    parser.add_argument("--adb", help="Path to adb (default: SDK / PATH)")
    parser.add_argument("--serial", help="adb serial (default: single connected device)")
    parser.add_argument("--no-reboot", action="store_true", help="Do not reboot after pushing files")
    parser.add_argument("--no-stayon", action="store_true", help="Do not change screen timeout settings")
    args = parser.parse_args()

    stock_system = args.stock_dir / "system"
    missing = [relative for relative in FILES if not (stock_system / relative).is_file()]
    if missing:
        print("Missing extracted files under " + str(stock_system) + ":", file=sys.stderr)
        for relative in missing:
            print("  " + relative, file=sys.stderr)
        print("Run 00_extract_stock.py first.", file=sys.stderr)
        return 1

    adb = find_adb(args.adb)
    adb_prefix = [adb] + (["-s", args.serial] if args.serial else [])

    # adb root restarts adbd on userdebug builds, so wait for the device again.
    run(adb_prefix + ["root"], check=False)
    run(adb_prefix + ["wait-for-device"])
    remount = run(adb_prefix + ["remount"], check=False, capture=True)
    if remount.returncode != 0:
        fallback = run(adb_prefix + ["shell", "mount -o rw,remount /system"], check=False, capture=True)
        if fallback.returncode != 0:
            sys.exit(
                "System partition is not writable. Start the emulator with "
                "-writable-system -no-snapshot (see 40_run_emulator.ps1 -WritableSystem)."
            )

    for relative in FILES:
        source = stock_system / relative
        destination = "/system/" + relative.replace("\\", "/")
        run(adb_prefix + ["push", str(source), destination])

    chmod_paths = " ".join("/system/" + relative for relative in FILES)
    run(adb_prefix + ["shell", "chmod 0644 " + chmod_paths])

    for name, target in SYMLINKS.items():
        run(adb_prefix + ["shell", f"ln -sf {target} /system/lib/hw/{name}"])

    # Keep the display awake; otherwise first boot/setup can look like a black screen.
    if not args.no_stayon:
        run(adb_prefix + ["shell", "svc power stayon true"], check=False)
        run(adb_prefix + ["shell", "settings put system screen_off_timeout 2147483647"], check=False)

    run(adb_prefix + ["shell", "sync"])

    if args.no_reboot:
        print("\nFiles pushed. Reboot manually, then stop the emulator and run 20_bake_system.py.")
    else:
        run(adb_prefix + ["reboot"])
        run(adb_prefix + ["wait-for-device"])
        print("\nFiles pushed and emulator rebooted. After it boots, stop the emulator")
        print("and run 20_bake_system.py to merge the overlay into system.img.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
