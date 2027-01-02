"""Standalone Retina PNGs for the Ninja iOS build and local IPA packaging."""

from io import BytesIO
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


def local_icons(source, info):
    """Resize a private PNG on the packaging host, including for pre-icon builds."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError("自定义图标需要 Pillow：python -m pip install Pillow") from exc
    template = plistlib.loads(TEMPLATE.read_bytes())
    for key in ("UIDeviceFamily", "CFBundleIcons", "CFBundleIcons~ipad"):
        info[key] = template[key]
    with Image.open(source, formats=["PNG"]) as image:
        if image.width != image.height or image.width < 180 or image.is_animated:
            raise ValueError("图标必须是不小于 180×180 的正方形静态 PNG")
        rgba = image.convert("RGBA")
        if rgba.getchannel("A").getextrema() != (255, 255):
            raise ValueError("图标必须为不透明 PNG，圆角由系统绘制")
        rgb = rgba.convert("RGB")
    icons = {}
    for name, size in icon_sizes(info).items():
        png = BytesIO()
        rgb.resize((size, size), Image.Resampling.LANCZOS).save(png, format="PNG")
        icons[name] = png.getvalue()
    return icons


if __name__ == "__main__":
    source, output = map(Path, sys.argv[1:])
    info = plistlib.loads(TEMPLATE.read_bytes())
    output.mkdir(parents=True, exist_ok=True)
    for name, size in icon_sizes(info).items():
        subprocess.run(["sips", "-s", "format", "png", "-z", str(size), str(size),
                        source, "--out", output / name], check=True)
