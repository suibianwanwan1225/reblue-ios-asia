"""Check the configured resources locally, and actual PNGs after device linking."""

from pathlib import Path
import plistlib
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/ios"))
from app_icons import TEMPLATE, icon_sizes


def check(bundle=None):
    info = plistlib.loads((bundle / "Info.plist" if bundle else TEMPLATE).read_bytes())
    if info.get("UIDeviceFamily") != [1, 2]:
        raise ValueError("Expected native iPhone and iPad device families")
    sizes = icon_sizes(info)
    for suffix, expected in (("", {"AppIcon60x60"}), ("~ipad", {"AppIcon76x76", "AppIcon83.5x83.5"})):
        files = info["CFBundleIcons" + suffix]["CFBundlePrimaryIcon"]["CFBundleIconFiles"]
        if not expected.issubset(files):
            raise ValueError(f"Missing primary icons for {suffix or 'iPhone'}")
    home = {"AppIcon60x60@2x.png": 120, "AppIcon60x60@3x.png": 180,
            "AppIcon76x76@2x.png": 152, "AppIcon83.5x83.5@2x.png": 167}
    if not home.items() <= sizes.items():
        raise ValueError("Missing Retina home screen sizes")
    if bundle:
        for name, size in sizes.items():
            data = (bundle / name).read_bytes()
            if (not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
                    or struct.unpack_from(">II", data, 16) != (size, size)):
                raise ValueError(f"{name}: expected a {size}x{size} PNG")
        print(f"Verified {len(sizes)} iPhone and iPad icon PNGs")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
