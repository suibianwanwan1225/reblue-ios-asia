"""Standalone Retina PNGs for the Ninja iOS build and local IPA packaging."""

from pathlib import Path
import plistlib
import subprocess
import sys


TEMPLATE = Path(__file__).resolve().parents[2] / "res/ios/Info.plist.in"


def icon_sizes(info):
    # iOS 18+ supports Retina devices only. Share the 2x small icons on both.
    sizes = {}
    for key, scales in (("CFBundleIcons", (2, 3)), ("CFBundleIcons~ipad", (2,))):
        for name in info[key]["CFBundlePrimaryIcon"]["CFBundleIconFiles"]:
            points = float(name.removeprefix("AppIcon").split("x")[0])
            for scale in scales:
                sizes[f"{name}@{scale}x.png"] = int(points * scale)
    return sizes


if __name__ == "__main__":
    source, output = map(Path, sys.argv[1:])
    info = plistlib.loads(TEMPLATE.read_bytes())
    output.mkdir(parents=True, exist_ok=True)
    for name, size in icon_sizes(info).items():
        subprocess.run(["sips", "-s", "format", "png", "-z", str(size), str(size),
                        source, "--out", output / name], check=True)
