"""Exercise the Windows preflight with synthetic metadata only."""

import csv
import importlib.util
import io
import plistlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/ios/check_build_inputs.py"
sys.path.insert(0, str(SCRIPT.parent))
import check_build_inputs as preflight
import prepare_windows_inputs as windows
import build_inputs
import cloud_build
import package_ipa


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())


def archive(path, names):
    # IPK1 directory followed by a one-byte stand-in for each record.
    end = 16 + len(names) * 96
    blob = struct.pack("<4sIII", b"IPK1", 1, len(names), end + len(names))
    for i, name in enumerate(names):
        blob += struct.pack("<64sIIII16x", name.encode(), 0, 1, end + i, 1)
    write(path, blob + bytes(len(names)))


class PreflightTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "临时 测试"
        self.game, self.code, self.shaders = (self.root / name for name in ("game", "code", "shaders"))
        self.necessity = self.game / "pack/!necessity.ipk"
        self.records = [r"tables\COMMON_TW.U16", "namelist_chr_tw.u16", "namelist_map_tw.u16",
                        "sdw_fix_new_tw.u16", "font_01_01_tw.dds", "font_01_01_tw.gly"]
        marker = bytes.fromhex("7a1744cf88e2d858a1c83f4e28f610e8e0fe8f74")
        head = bytearray(513)
        struct.pack_into(">4s4xI4xI", head, 0, b"XEX2", 512, 32)
        head[32 + 0x114:32 + 0x128] = marker
        write(self.game / "default.xex", bytes(head))
        write(self.game / "bd_boot.ini", b"[Language]\tKR JP Tw\r\n[DefaultLanguage]\tUS\r\n")
        archive(self.game / "pack/packmem_tw.ipk", ["example"])
        archive(self.necessity, self.records)

        sources = ["reblue_variants.cpp", "reblue_slots.cpp", "asia/reblue_init.cpp",
                   "asia/reblue_register.cpp", "asia/reblue_recomp.0.cpp",
                   "asia/reblue_recomp.1.cpp", "asia/reblue_slots.cpp"]
        headers = ["reblue_init.h", "reblue_pch.h", "reblue_funcs.h", "reblue_addresses.h",
                   "asia/reblue_slots.h", "asia/reblue_image.h", "asia/reblue_funcs.h",
                   "asia/reblue_funcs.0.h", "asia/reblue_funcs.1.h"]
        for name in sources + headers:
            write(self.code / name, "// synthetic\n")
        write(self.code / "asia/reblue_init.cpp",
              ".section_digest = {" + ", ".join(f"0x{b:02X}" for b in marker) + "},\n")
        self.manifest = self.code / "sources.cmake"
        write(self.manifest, "# Generated\r\nset(GENERATED_SOURCES\r\n" +
              "".join("    ${CMAKE_CURRENT_LIST_DIR}/" + path + "\r\n" for path in sources) +
              ')\r\nset(GENERATED_PREFIX "reblue")\r\n')
        write(self.code / "rex_variants.h", "#define REX_VARIANT_COUNT 1\n#define REX_VARIANTS(X) X(asia)\n")
        self.cache = self.shaders / "shader_cache_ios.cpp"
        with (ROOT / "tools/shader_cache/shader_hashes.csv").open(encoding="utf-8") as src:
            self.ids = sorted({int(row["hash"], 16) for row in csv.DictReader(src)})
        self.make_cache(self.ids)
        for src in (ROOT / "src/gpu/shaders/hlsl").glob("*.hlsl"):
            header = self.shaders / "src/gpu/shaders/hlsl" / (src.name + ".spirv.h")
            write(header, "const unsigned char g_" + src.stem + "_spirv[] = {3,2,35,7};\r\n")
            self.header = header

    def make_cache(self, ids):
        write(self.cache, "ShaderCacheEntry g_shaderCacheEntries[] = {\n" +
              "".join(f"\t{{ 0x{key:X}, 0, 0, {i}, 1, 0 }},\n" for i, key in enumerate(ids)) +
              "};\nconst size_t g_spirvCacheCompressedSize = 1;\n" +
              f"const size_t g_spirvCacheDecompressedSize = {len(ids)};\n" +
              f"const size_t g_shaderCacheEntryCount = {len(ids)};\n")

    def cli(self):
        return subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(self.game),
                               "--code", str(self.code), "--inputs", str(self.shaders)],
                              cwd=self.root, capture_output=True, encoding="utf-8")

    def test_complete_and_read_only(self):
        def snapshot():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("只读预检通过", result.stdout)
        self.assertEqual(before, snapshot())

    def test_windows_target_and_checks(self):
        assets = self.root / "assets/asia"
        write(assets / "default.xex", (self.game / "default.xex").read_bytes())
        write(assets / "shaders/one.vso", "test")
        with patch.object(windows, "ROOT", self.root), patch.object(subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "pso"):
                windows.prepare(self.game, 2)
            run.assert_not_called()
            write(assets / "shaders/two.pso", "test")
            with self.assertRaisesRegex(ValueError, "sources.cmake"):
                windows.prepare(self.game, 2)
            self.assertEqual(run.call_count, 2)
            configure, build = run.call_args_list
            self.assertIn("-DREBLUE_ASIA_ONLY=ON", configure.args[0])
            self.assertEqual(build.args[0][-4:], ["--target", "reblue_ios_inputs", "--parallel", "2"])
            self.assertTrue(configure.kwargs["check"] and build.kwargs["check"])
            for src, dest in [(self.code, "out/asia/generated"),
                              (self.shaders, "out/build/win-asia/generated")]:
                target = self.root / dest
                target.parent.mkdir(parents=True)
                src.rename(target)
            windows.prepare(None, 2)

    def test_compiler_transfer_is_allowlisted(self):
        write(self.code / "asia/codegen.stamp", "local")
        write(self.shaders / "private.p12", "local")
        write(self.shaders / "shader_cache.cpp", "desktop only")
        source, dest = self.root / "inputs.zip", self.root / "staged"
        build_inputs.pack(source, self.code, self.shaders)
        build_inputs.unpack(source, dest)
        self.assertEqual(self.manifest.read_bytes(), (dest / "code/sources.cmake").read_bytes())
        self.assertEqual(self.cache.read_bytes(), (dest / "shaders/shader_cache_ios.cpp").read_bytes())
        self.assertFalse((dest / "shaders/shader_cache.cpp").exists())
        self.assertFalse((dest / "code/asia/codegen.stamp").exists())
        self.assertFalse((dest / "shaders/private.p12").exists())
        with self.assertRaisesRegex(ValueError, "已存在"):
            build_inputs.unpack(source, dest)

    def test_desktop_shader_cache_is_not_an_ios_fallback(self):
        self.cache.rename(self.shaders / "shader_cache.cpp")
        output = self.root / "inputs.zip"
        with self.assertRaisesRegex(ValueError, "reblue_ios_inputs"):
            build_inputs.pack(output, self.code, self.shaders)
        self.assertFalse(output.exists())

    def test_transfer_rejects_unexpected_entries(self):
        for i, extra in enumerate(("code/../../outside", "shaders/private.p12", "game/default.xex")):
            source, dest = self.root / f"inputs{i}.zip", self.root / "staged"
            build_inputs.pack(source, self.code, self.shaders)
            with zipfile.ZipFile(source, "a") as archive:
                archive.writestr(extra, "unexpected")
            with self.assertRaises(ValueError):
                build_inputs.unpack(source, dest)
            self.assertFalse(dest.exists())
            self.assertFalse((self.root / "outside").exists())

    def make_program(self, source, bundle):
        prefix = package_ipa.APP
        exe = zipfile.ZipInfo(prefix + "reblue")
        exe.create_system = 3
        exe.external_attr = 0o100755 << 16
        with zipfile.ZipFile(source, "w") as app:
            app.writestr(prefix + "Info.plist", plistlib.dumps({
                "CFBundleIdentifier": bundle, "CFBundleExecutable": "reblue",
                "CFBundleSupportedPlatforms": ["iPhoneOS"]}))
            app.writestr(exe, b"synthetic")
            for item in ("Settings.bundle/Root.plist", "gamecontrollerdb.txt",
                         "Frameworks/librexkernel.dylib", "Frameworks/MoltenVK.framework/MoltenVK"):
                app.writestr(prefix + item, b"stub")
        return exe

    def test_assemble_local_ipa(self):
        source, output = self.root / "program.zip", self.root / "installed.ipa"
        prefix = package_ipa.APP
        for bundle in ("local.reblue.check", "local.reblue.asia"):
            exe = self.make_program(source, bundle)
            if bundle == "local.reblue.check":
                with self.assertRaisesRegex(ValueError, "占位"):
                    package_ipa.package(source, self.game, output)
                self.assertFalse(output.exists())
        write(self.game / ".hidden/file", "skip")
        write(self.game / "reblue_install.marker", "skip")
        # Force the directory beyond the ZIP32 offset limit without writing 4 GiB.
        with patch.object(zipfile, "ZIP64_LIMIT", source.stat().st_size + 64):
            package_ipa.package(source, self.game, output)
        self.assertIn(b"PK\x06\x06", output.read_bytes()[-128:])
        with zipfile.ZipFile(output) as ipa:
            self.assertIsNone(ipa.testzip())
            self.assertEqual(ipa.getinfo(exe.filename).external_attr, exe.external_attr)
            self.assertEqual(ipa.read(prefix + "game/pack/!necessity.ipk"), self.necessity.read_bytes())
            self.assertEqual(len([n for n in ipa.namelist() if n.startswith(prefix + "game/")]), 4)
        with self.assertRaisesRegex(ValueError, "覆盖"):
            package_ipa.package(source, self.game, output)
        with self.assertRaisesRegex(ValueError, "游戏数据"):
            package_ipa.package(output, self.game, self.root / "duplicate.ipa")
        with zipfile.ZipFile(source) as app:
            app.getinfo(exe.filename).external_attr = 0o100644 << 16
            with self.assertRaisesRegex(ValueError, "可执行权限"):
                package_ipa.check_program(app)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "optional --icon requires Pillow")
    def test_custom_ipa_icon(self):
        from PIL import Image
        source, output = self.root / "program.zip", self.root / "installed.ipa"
        prefix = package_ipa.APP
        exe = self.make_program(source, "local.reblue.asia")
        with zipfile.ZipFile(source, "a") as app:
            app.writestr(prefix + "AppIcon60x60@3x.png", b"old")
        icon = self.root / "测试图标.png"
        for size, color in [((180, 200), "navy"), ((180, 180), (0, 0, 0, 0))]:
            Image.new("RGBA", size, color).save(icon)
            with self.assertRaisesRegex(ValueError, "正方形|不透明"):
                package_ipa.package(source, self.game, output, icon)
            self.assertFalse(output.exists())
        Image.new("RGB", (256, 256), "#2065cf").save(icon)
        package_ipa.package(source, self.game, output, icon)
        with zipfile.ZipFile(output) as app:
            self.assertEqual(len(set(app.namelist())), len(app.namelist()))
            info = plistlib.loads(app.read(prefix + "Info.plist"))
            self.assertEqual(info["UIDeviceFamily"], [1, 2])
            self.assertEqual(info["CFBundleIdentifier"], "local.reblue.asia")
            self.assertEqual(app.getinfo(exe.filename).external_attr, exe.external_attr)
            self.assertEqual(app.read(exe.filename), b"synthetic")
            for name, pixels in [("60x60@3x", 180), ("76x76@2x", 152), ("83.5x83.5@2x", 167)]:
                with Image.open(io.BytesIO(app.read(prefix + f"AppIcon{name}.png"))) as png:
                    self.assertEqual(png.size, (pixels, pixels))
                    self.assertEqual(png.getpixel((0, 0)), (32, 101, 207))

    def test_failed_dispatch_removes_only_owned_secret_and_draft(self):
        work = self.root / "probe"
        repo = "test/project"
        tag = "ios-transfer-" + "1" * 20
        draft = '{"id":17,"draft":true,"tag_name":"' + tag + '"}'
        with patch.object(cloud_build, "gh") as api, \
             patch.object(subprocess, "check_output", side_effect=["revision", b"public fixture"]), \
             patch.object(cloud_build.secrets, "token_hex", side_effect=["1" * 64, "1" * 20]):
            api.side_effect = ["revision", "test", "UNRELATED", draft, "",
                               '[{"name":"build.sh","id":23}]', "", "REBLUE_BUILD_KEY",
                               subprocess.CalledProcessError(1, "dispatch"), "", draft, ""]
            with self.assertRaises(subprocess.CalledProcessError):
                cloud_build.start(work, repo, probe=True)
            self.assertEqual((work / "build.sh").read_bytes(), b"public fixture")
            self.assertEqual(api.call_args_list[-3].args,
                             ("secret", "delete", "REBLUE_BUILD_KEY", "-R", repo))
            self.assertEqual(api.call_args.args, ("api", "-X", "DELETE", "repos/test/project/releases/17"))

    def test_handoff_waits_for_secret_consumer(self):
        with patch.object(cloud_build, "gh") as api, patch.object(cloud_build.time, "sleep"):
            api.side_effect = ['{"jobs":[]}', '{"jobs":[{"name":"draft","status":"queued"}]}',
                               '{"jobs":[{"name":"draft","status":"completed","conclusion":"success"}]}',
                               '{"jobs":[{"name":"draft","status":"completed","conclusion":"failure"}]}']
            job = {"repo": "test/project", "run": 42}
            cloud_build.wait_for_handoff(job)
            with self.assertRaisesRegex(ValueError, "授权失败"):
                cloud_build.wait_for_handoff(job)

    def test_unassigned_mac_cleans_up_without_downloading_a_missing_result(self):
        work = self.root / "unassigned"
        write(work / "job.json", '{"repo":"test/project","run":42,"sha":"abc"}')
        state = ('{"headSha":"abc","status":"completed","conclusion":"failure","jobs":'
                 '[{"name":"draft","conclusion":"success"},'
                 '{"name":"iphoneos","conclusion":"cancelled","steps":[]}]}')
        with patch.object(cloud_build, "gh", return_value=state) as api, \
             patch.object(cloud_build, "remove_draft") as cleanup:
            with self.assertRaisesRegex(ValueError, "未执行任何步骤"):
                cloud_build.finish(work)
            cleanup.assert_called_once()
            self.assertEqual(api.call_count, 1)

    def test_windows_configuration_failure_stops_build(self):
        assets = self.root / "assets/asia"
        write(assets / "default.xex", (self.game / "default.xex").read_bytes())
        for ext in ("vso", "pso"):
            write(assets / "shaders" / ("file." + ext), "test")
        with patch.object(windows, "ROOT", self.root), patch.object(subprocess, "run") as run:
            run.side_effect = subprocess.CalledProcessError(1, "cmake")
            with self.assertRaises(subprocess.CalledProcessError):
                windows.prepare(None, 2)
            self.assertEqual(run.call_count, 1)

    def test_cli_reports_independent_errors(self):
        write(self.game / "default.xex", "link test only")
        (self.code / "asia/reblue_funcs.1.h").unlink()
        self.header.unlink()
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        for message in ("XEX2", "reblue_funcs.1.h", self.header.name):
            self.assertIn(message, result.stderr)

    def test_language_and_supplementary_pack(self):
        archive(self.necessity, self.records[:-1])
        with self.assertRaisesRegex(ValueError, "font_01_01_tw.gly"):
            preflight.check_game(self.game)
        archive(self.game / "pack/languages/tw_text.IPK", self.records[-1:])
        preflight.check_game(self.game)
        write(self.game / "bd_boot.ini", "[Language] KR JP\n[DefaultLanguage] TW\n")
        with self.assertRaisesRegex(ValueError, "Language"):
            preflight.check_game(self.game)

    def test_truncated_index_and_payload(self):
        data = self.necessity.read_bytes()
        for length in (8, 20, len(data) - 1):
            write(self.necessity, data[:length])
            with self.assertRaisesRegex(ValueError, "necessity.ipk"):
                preflight.check_game(self.game)

    def test_wrong_release(self):
        entry = self.game / "default.xex"
        write(entry, entry.read_bytes()[:32] + bytes(481))
        with self.assertRaisesRegex(ValueError, "版本标识"):
            preflight.check_game(self.game)
        write(self.code / "asia/reblue_init.cpp", ".section_digest = {0x01},\n")
        with self.assertRaisesRegex(ValueError, "版本标识"):
            preflight.check_code(self.code)

    def test_only_single_asia_tree(self):
        text = self.manifest.read_text()
        for other in ("global/reblue_slots.cpp", "../other.cpp", "asia/reblue_recomp.2.cpp",
                      "asia/reblue_recomp.0.cpp"):
            write(self.manifest, text.replace("asia/reblue_recomp.1.cpp", other))
            with self.assertRaisesRegex(ValueError, "sources.cmake"):
                preflight.check_code(self.code)
        write(self.manifest, text + "\nmessage(FATAL_ERROR)\n")
        with self.assertRaisesRegex(ValueError, "sources.cmake"):
            preflight.check_code(self.code)
        write(self.manifest, text)
        write(self.code / "rex_variants.h", "#define REX_VARIANT_COUNT 2\n"
              "#define REX_VARIANTS(X) X(asia) X(global)\n")
        with self.assertRaisesRegex(ValueError, "Asia"):
            preflight.check_code(self.code)

    def test_partial_or_placeholder_shaders(self):
        self.make_cache(self.ids[:-1])
        with self.assertRaisesRegex(ValueError, "缺少 1 个"):
            preflight.check_shaders(self.shaders)
        self.make_cache(self.ids)
        data = self.cache.read_text()
        write(self.cache, data.replace("CompressedSize = 1", "CompressedSize = 0"))
        with self.assertRaisesRegex(ValueError, "SPIR-V"):
            preflight.check_shaders(self.shaders)
        write(self.cache, data.replace(", 1, 0 },", ", 0, 0 },", 1))
        with self.assertRaisesRegex(ValueError, "越界"):
            preflight.check_shaders(self.shaders)
        write(self.cache, data)
        write(self.header, "#ifndef REBLUE_LINK_TEST\n" + self.header.read_text())
        with self.assertRaisesRegex(ValueError, "占位"):
            preflight.check_shaders(self.shaders)


if __name__ == "__main__":
    unittest.main()
