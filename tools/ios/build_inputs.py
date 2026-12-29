"""Move only the files needed by the iPhone compiler, never the installed game."""

import argparse
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

from check_build_inputs import DEFAULT_CODE, ROOT, check_code, check_shaders


def inputs(code, shaders):
    for folder, base, check in (("code", code, check_code), ("shaders", shaders, check_shaders)):
        for name in check(base):
            yield f"{folder}/{name}", base / name


def pack(output, code=DEFAULT_CODE, shaders=ROOT / "out/build/win-asia/generated"):
    files = list(inputs(code, shaders))
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, path in files:
            archive.write(path, name)
    print(f"仅打包了 {len(files)} 个编译输入，未上传。")


def unpack(source, dest):
    # Stage into a fresh directory and validate paths and the generated manifest
    # before CMake can include it as executable code.
    if dest.exists():
        raise ValueError("目标已存在，请使用新目录")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch, zipfile.ZipFile(source) as archive:
        root = Path(scratch) / "inputs"
        entries = archive.infolist()
        if len(entries) > 512 or sum(e.file_size for e in entries) > 512 * 1024 * 1024:
            raise ValueError("编译输入超过限制")
        names = set()
        for entry in entries:
            name = entry.filename
            parts = name.split("/")
            if name in names or not re.fullmatch(r"(code|shaders)(/[\w-][\w.-]*)+", name, re.ASCII):
                raise ValueError("编译输入存在重复或异常路径")
            names.add(name)
            path = root.joinpath(*parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as reader, path.open("xb") as writer:
                shutil.copyfileobj(reader, writer)
        if names != {name for name, _ in inputs(root / "code", root / "shaders")}:
            raise ValueError("编译输入包含清单外文件")
        root.rename(dest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="打包或检查并解包私人 iOS 编译输入。")
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("pack").add_argument("archive", type=Path)
    extract = sub.add_parser("unpack")
    extract.add_argument("archive", type=Path)
    extract.add_argument("dest", type=Path)
    args = cli.parse_args()
    try:
        if args.command == "pack":
            pack(args.archive)
        else:
            unpack(args.archive, args.dest)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit(f"编译输入处理失败：{exc}")
