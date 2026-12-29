"""Run the existing Windows Asia target, then check the files iOS needs."""

import argparse
from pathlib import Path
import subprocess
import sys

from check_build_inputs import ROOT, check_code, check_entry, check_game, check_shaders


def prepare(game, jobs):
    assets = ROOT / "assets/asia"
    build = ROOT / "out/build/win-asia"
    check_entry(assets / "default.xex")
    for ext in ("vso", "pso"):
        files = (assets / "shaders").rglob("*." + ext)
        if not any(p.is_file() and p.stat().st_size for p in files):
            raise ValueError(f"assets/asia/shaders 缺少非空的 .{ext} 文件")
    if game:
        check_game(game)
    subprocess.run(["cmake", "--preset", "win-amd64-release", "-B", str(build),
                    "-DREBLUE_ASIA_ONLY=ON", "-DREBLUE_PCH=OFF", "-DREBLUE_VULKAN_EXE=ON"],
                   cwd=ROOT, check=True)
    subprocess.run(["cmake", "--build", str(build), "--target", "reblue_ios_inputs",
                    "--parallel", str(jobs)], cwd=ROOT, check=True)
    check_code(ROOT / "out/asia/generated")
    check_shaders(build / "generated")


def main():
    cli = argparse.ArgumentParser(description="在 Windows 生成并检查 iOS 所需的源码与着色器。")
    cli.add_argument("game", nargs="?", type=Path, help="已安装的 game 目录，可省略")
    cli.add_argument("-j", type=int, default=5, help="并行任务数，默认 5")
    args = cli.parse_args()
    if sys.platform != "win32":
        cli.error("请在 Windows 的 x64 开发终端运行。单独检查可用 check_build_inputs.py。")
    if args.j < 1:
        cli.error("并行任务数必须大于 0")
    try:
        prepare(args.game, args.j)
    except subprocess.CalledProcessError as exc:
        print(f"CMake 执行失败，退出码 {exc.returncode}。请查看上方第一处报错。", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"准备失败，{exc}", file=sys.stderr)
        return 1
    print("已生成并预检 out/asia/generated 和 out/build/win-asia/generated。")
    if not args.game:
        print("未检查运行时 game 目录，请另行保留并检查。")
    print("未上传生成物，尚未编译或签名 iOS 应用。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
