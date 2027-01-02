"""Add local game files to an unsigned program ZIP, preserving Mach-O permissions."""

import argparse
from copy import copy
import os
from pathlib import Path
import plistlib
import shutil
import stat
import sys
import tempfile
import zipfile

from app_icons import local_icons
from check_build_inputs import check_game

APP = "Payload/reblue.app/"


def game_files(game):
    def fail(exc):
        raise exc

    def check_link(path):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"不支持链接或重解析点：{path}")
        return info

    check_link(game)
    for root, folders, files in os.walk(game, onerror=fail):
        folders[:] = sorted(d for d in folders if not d.startswith("."))
        for folder in folders:
            check_link(Path(root) / folder)
        for name in sorted(files):
            if name.startswith(".") or name == "reblue_install.marker":
                continue
            path = Path(root) / name
            info = check_link(path)
            if not stat.S_ISREG(info.st_mode) or not info.st_size:
                raise ValueError(f"游戏数据文件异常：{path}")
            yield path, APP + "game/" + path.relative_to(game).as_posix()


def check_program(archive):
    names = set()
    for entry in archive.infolist():
        name = entry.filename
        if name == "Payload/":
            continue
        if (not name.startswith(APP) or name.startswith(APP + "game/") or
                name == APP + "embedded.mobileprovision" or name == APP + "game" or
                ".." in name.split("/") or "\\" in name or name in names or
                stat.S_ISLNK(entry.external_attr >> 16)):
            raise ValueError("程序包路径异常，或已带有游戏数据或签名描述文件")
        names.add(name)
    required = ("Info.plist", "reblue", "Settings.bundle/Root.plist", "gamecontrollerdb.txt",
                "Frameworks/librexkernel.dylib", "Frameworks/MoltenVK.framework/MoltenVK")
    for name in required:
        if APP + name not in names or not archive.getinfo(APP + name).file_size:
            raise ValueError(f"程序包缺少 {name}")
    exe = archive.getinfo(APP + "reblue")
    mode = exe.external_attr >> 16
    if exe.create_system != 3 or not stat.S_ISREG(mode) or not mode & stat.S_IXUSR:
        raise ValueError("主程序缺少 Unix 可执行权限，请使用 Mac 原始程序包")
    info = plistlib.loads(archive.read(APP + "Info.plist"))
    if (info.get("CFBundleIdentifier") != "local.reblue.asia" or
            info.get("CFBundleExecutable") != "reblue" or
            "iPhoneOS" not in info.get("CFBundleSupportedPlatforms", [])):
        raise ValueError("需要正式亚洲版 iPhoneOS 程序，不接受占位包")
    if archive.testzip():
        raise ValueError("程序包校验失败")


def stage_program(program, target, icon):
    # Only rewrite the small unsigned program ZIP, never the multi-GB game data.
    with zipfile.ZipFile(program) as archive:
        check_program(archive)
        if icon is None:
            shutil.copyfile(program, target)
            return
        plist = APP + "Info.plist"
        info = plistlib.loads(archive.read(plist))
        icons = local_icons(icon, info)
        with zipfile.ZipFile(target, "x") as result:
            for entry in archive.infolist():
                if entry.filename == plist:
                    result.writestr(copy(entry), plistlib.dumps(info, sort_keys=False))
                elif entry.filename.removeprefix(APP) not in icons:
                    with archive.open(entry) as src, result.open(copy(entry), "w") as dst:
                        shutil.copyfileobj(src, dst)
            for name, png in icons.items():
                entry = zipfile.ZipInfo(APP + name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                result.writestr(entry, png)


def package(program, game, output, icon=None):
    if output.exists() or output.resolve().is_relative_to(game.resolve()):
        raise ValueError("选择 game 目录外的新文件，禁止覆盖已有文件")
    files = list(game_files(game))
    check_game(game)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Append directly to a temporary copy of the small app. No staging copy of game.
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        target = Path(scratch) / "reblue.ipa"
        stage_program(program, target, icon)
        with zipfile.ZipFile(target, "a", allowZip64=True) as ipa:
            for path, member in files:
                ipa.write(path, member)
        with zipfile.ZipFile(target) as ipa:
            if any(ipa.getinfo(member).file_size != path.stat().st_size for path, member in files):
                raise ValueError("游戏文件在打包过程中发生变化")
        target.rename(output)
    print(f"已加入 {len(files)} 个本地文件，生成未签名的 {output}。安装前需另行签名。")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="在本机合并程序和游戏，生成未签名的 IPA。")
    cli.add_argument("program", type=Path)
    cli.add_argument("game", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--icon", type=Path, help="本机正方形 PNG，替换 iPhone 和 iPad 图标（需 Pillow）")
    args = cli.parse_args()
    try:
        package(args.program, args.game, args.output, args.icon)
    except (OSError, ValueError, zipfile.BadZipFile, plistlib.InvalidFileException) as exc:
        sys.exit(f"打包失败：{exc}")
