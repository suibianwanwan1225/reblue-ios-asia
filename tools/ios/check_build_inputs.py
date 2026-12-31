"""Read-only checks for an installed Asia game and optional host build outputs."""

import argparse
import csv
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CODE = ROOT / "out/asia/generated"
HLSL = Path("src/gpu/shaders/hlsl")
IOS_CACHE = "shader_cache_ios.cpp"


def require_file(path):
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        raise ValueError(f"缺少文件、文件为空或是符号链接：{path}")
    return path


def archive_index(path):
    # Same IPK1 directory layout as src/vfs/mounts.cpp. Never unpack a record.
    header = struct.Struct("<4sIII")
    entry = struct.Struct("<64sIIII16x")
    length = require_file(path).stat().st_size
    with path.open("rb") as stream:
        start = stream.read(header.size)
        if len(start) != header.size or not start.startswith(b"IPK1"):
            raise ValueError(f"{path.name} 缺少完整的 IPK1 文件头")
        count = header.unpack(start)[2]
        end = header.size + count * entry.size
        if not count or end > length:
            raise ValueError(f"{path.name} 目录为空或不完整")
        names = set()
        for _ in range(count):
            data = stream.read(entry.size)
            if len(data) != entry.size:
                raise ValueError(f"{path.name} 目录读取失败")
            name, compressed, stored, offset, size = entry.unpack(data)
            name = name.partition(b"\0")[0]
            if not name or not size:
                continue
            if (not stored or offset < end or offset + stored > length or
                    (not compressed and stored < size)):
                raise ValueError(f"{path.name} 中有数据超出文件范围，请检查复制是否完整")
            names.add(name.lower().replace(b"\\", b"/").split(b"/")[-1])
        if not names:
            raise ValueError(f"{path.name} 没有有效条目")
        return names


def asia_release():
    # Use the same release identifier as the desktop disc installer.
    header = (ROOT / "src/installer/disc_install.h").read_text(encoding="utf-8")
    value = re.search(r"kAsianReleaseSectionDigest\s*=\s*\{([^}]+)\}", header)
    digest = re.findall(r"0x([0-9a-fA-F]{2})\b", value[1]) if value else []
    if len(digest) != 20:
        raise ValueError("无法读取项目的亚洲版版本标识")
    return bytes.fromhex("".join(digest))


def check_entry(path):
    # Compare the public release metadata without loading or executing the image.
    with require_file(path).open("rb") as stream:
        head = stream.read(24)
        if len(head) != 24 or not head.startswith(b"XEX2"):
            raise ValueError(f"{path} 缺少完整的 XEX2 文件头")
        length, security = struct.unpack_from(">I4xI", head, 8)
        if security < 24 or security + 0x128 > length or length >= path.stat().st_size:
            raise ValueError(f"{path} 文件头或程序数据不完整")
        stream.seek(security + 0x114)
        if stream.read(20) != asia_release():
            raise ValueError(f"{path} 与项目支持的亚洲版版本标识不符")
    if path.with_suffix(".xexp").exists():
        print("检测到 default.xexp，预检只核对原始入口，补丁后的版本需由 SDK 确认。")


def check_game(game):
    check_entry(game / "default.xex")
    config = require_file(game / "bd_boot.ini").read_bytes()
    if not any(b"tw" in line[len(b"[Language]"):].lower().split()
               for line in config.splitlines() if line.startswith(b"[Language]")):
        raise ValueError("bd_boot.ini 的 [Language] 行未声明 TW")
    pack = game / "pack"
    archive_index(pack / "packmem_tw.ipk")
    names = archive_index(pack / "!necessity.ipk")
    # BootLanguages::HasCompleteText also accepts packs added by the installer.
    languages = pack / "languages"
    if languages.is_dir():
        for extra in languages.iterdir():
            if extra.suffix.lower() == ".ipk":
                names.update(archive_index(extra))
    required = {"common_tw.u16", "namelist_chr_tw.u16", "namelist_map_tw.u16",
                "sdw_fix_new_tw.u16", "font_01_01_tw.dds", "font_01_01_tw.gly"}
    missing = sorted(name for name in required if name.encode() not in names)
    if missing:
        raise ValueError("缺少繁中启动资源：" + ", ".join(missing))
    print("已检查游戏入口、TW 语言声明、词库包目录、繁中启动表和字体目录项。")


def asia_code_files(parts):
    # ReXGlue 0.15 variant_writer.cpp and codegen_writer.cpp number pairs from 0.
    sources = ["reblue_variants.cpp", "reblue_slots.cpp", "asia/reblue_slots.cpp",
               "asia/reblue_init.cpp", "asia/reblue_register.cpp"]
    headers = ["rex_variants.h", "reblue_pch.h", "reblue_init.h", "reblue_addresses.h",
               "reblue_funcs.h", "asia/reblue_slots.h", "asia/reblue_image.h",
               "asia/reblue_funcs.h"]
    for index in range(parts):
        sources.append(f"asia/reblue_recomp.{index}.cpp")
        headers.append(f"asia/reblue_funcs.{index}.h")
    return sources, headers


def check_code(code):
    # Treat the generated CMake file as data. Only accept the pinned SDK layout.
    manifest = require_file(code / "sources.cmake").read_text(encoding="utf-8-sig")
    variants = require_file(code / "rex_variants.h").read_text(encoding="utf-8-sig")
    if (not re.search(r"^#define REX_VARIANTS\(X\)[ \t]+X\(asia\)[ \t]*$", variants, re.M)
            or not re.search(r"^#define REX_VARIANT_COUNT[ \t]+1[ \t]*$", variants, re.M)):
        raise ValueError("需要单独的 Asia 生成源码，请指定 REBLUE_ASIA_ONLY=ON")
    body = "\n".join(line for line in manifest.splitlines() if not line.lstrip().startswith("#"))
    match = re.fullmatch(r'\s*set\(GENERATED_SOURCES\s+([^()]*)\)\s*'
                         r'set\(GENERATED_PREFIX\s+"reblue"\)\s*', body)
    if not match:
        raise ValueError("sources.cmake 与 ReXGlue 0.15.0 生成清单格式不符")
    entries = match[1].split()
    parts = sum("/asia/reblue_recomp." in entry for entry in entries)
    sources, headers = asia_code_files(parts)
    expected = {"${CMAKE_CURRENT_LIST_DIR}/" + name for name in sources}
    if not parts or len(entries) != len(expected) or set(entries) != expected:
        raise ValueError("sources.cmake 有缺项、重复项或非 Asia 源码，请重新构建 reblue_ios_inputs")
    for name in sources + headers:
        require_file(code / name)
    with (code / "asia/reblue_init.cpp").open("rb") as stream:
        init = stream.read(16384)
    marker = re.search(rb"\.section_digest\s*=\s*\{([^}]+)\}", init)
    values = re.findall(rb"0x([a-fA-F0-9]{2})\b", marker[1]) if marker else []
    if bytes(int(x, 16) for x in values) != asia_release():
        raise ValueError("asia/reblue_init.cpp 版本标识不符，请检查生成时使用的亚洲版入口")
    print(f"已检查单 Asia 清单中的 {len(sources)} 个源文件和 {len(headers)} 个头文件。")
    return ["sources.cmake", *sources, *headers]


def check_shaders(inputs):
    # Desktop SPIR-V has the same shader IDs, but aliases the color heap
    # with a depth comparison on MoltenVK. Never fall back to the old name.
    if not (inputs / IOS_CACHE).is_file() and (inputs / "shader_cache.cpp").is_file():
        raise ValueError("不能使用桌面着色器缓存，请重新构建 reblue_ios_inputs")
    cache = require_file(inputs / IOS_CACHE)
    with cache.open("rb") as stream:
        table = stream.read(65536)
        stream.seek(max(0, cache.stat().st_size - 1024))
        tail = stream.read()
    size = re.search(rb"g_spirvCacheDecompressedSize\s*=\s*([1-9]\d*);", tail)
    count = re.search(rb"g_shaderCacheEntryCount\s*=\s*([1-9]\d*);", tail)
    if (not size or not count or b"REBLUE_LINK_TEST" in table or
            not re.search(rb"g_spirvCacheCompressedSize\s*=\s*[1-9]\d*;", tail)):
        raise ValueError("缺少有效的 SPIR-V 缓存，请重新构建 reblue_ios_inputs")
    entries = re.findall(rb"^\s*\{ 0x([0-9a-fA-F]+), \d+, \d+, (\d+), (\d+),", table, re.M)
    ids = {int(entry[0], 16) for entry in entries}
    if len(ids) != int(count[1]) or len(ids) != len(entries):
        raise ValueError(f"{IOS_CACHE} 的编号数量与缓存声明不一致")
    if any(not int(n) or int(start) + int(n) > int(size[1]) for _, start, n in entries):
        raise ValueError(f"{IOS_CACHE} 包含空的或越界的 SPIR-V 条目")
    with (ROOT / "tools/shader_cache/shader_hashes.csv").open(encoding="utf-8") as data:
        required = {int(row["hash"], 16) for row in csv.DictReader(data)}
    if not required or not required.issubset(ids):
        raise ValueError(f"{IOS_CACHE} 缺少 {len(required - ids)} 个亚洲版着色器编号")
    shaders = sorted((ROOT / HLSL).glob("*.hlsl"))
    if not shaders:
        raise ValueError("找不到项目的 HLSL 源码，请检查仓库是否完整")
    for source in shaders:
        header = require_file(inputs / HLSL / (source.name + ".spirv.h"))
        content = header.read_bytes()
        symbol = f"g_{source.stem}_spirv".encode("ascii")
        if b"REBLUE_LINK_TEST" in content or symbol not in content or b"};" not in content:
            raise ValueError(f"{header.name} 是链接测试占位文件或缺少完整的 SPIR-V 数组")
    print(f"已检查 {len(required)} 个着色器编号和 {len(shaders)} 个 SPIR-V 头文件。")
    return [IOS_CACHE, *((HLSL / (s.name + ".spirv.h")).as_posix() for s in shaders)]


def main():
    cli = argparse.ArgumentParser(description="只读检查亚洲版启动资源，可选检查主机生成物。")
    cli.add_argument("game", type=Path, help="已安装的 game 目录，内含 default.xex")
    cli.add_argument("--inputs", type=Path, help="主机构建目录下的 generated")
    cli.add_argument("--code", type=Path, help="ReXGlue 输出，默认 out/asia/generated")
    args = cli.parse_args()
    checks = [(check_game, args.game)]
    if args.inputs or args.code:
        checks.append((check_code, args.code or DEFAULT_CODE))
    if args.inputs:
        checks.append((check_shaders, args.inputs))
    failed = False
    for check, path in checks:
        try:
            check(path)
        except (OSError, ValueError) as exc:
            print(f"检查失败，{exc}", file=sys.stderr)
            failed = True
    if not failed:
        print("只读预检通过。未执行游戏、校验整套数据或验证签名。")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
