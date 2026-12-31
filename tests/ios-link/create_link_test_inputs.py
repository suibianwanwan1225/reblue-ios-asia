"""Emit link-only interfaces for the private inputs. Never generate game code or data."""

import re
import sys
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1])
marker = out / ".reblue-link-test"
if out.name != "fixtures" or (out.exists() and not marker.is_file()):
    sys.exit("Refusing to overwrite a non-test directory")
out.mkdir(parents=True, exist_ok=True)
marker.touch()
guard = '#ifndef REBLUE_LINK_TEST\n#error "Link fixtures cannot be used in a game build"\n#endif\n'


def write(name, text):
    path = out / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


# Only the original guest entry points get stubs. Host hooks, SDK symbols and
# all other dependencies must be resolved by the actual application.
symbols = set()
for path in (repo / "src").rglob("*"):
    if path.suffix not in (".h", ".cpp"):
        continue
    src = path.read_text()
    symbols.update(re.findall(r"^REX_(?:IMPORT|EXTERN)\((__imp__\w+)", src, re.M))
    symbols.update("__imp__" + n for n in re.findall(r"^REX_DETOUR\((\w+),", src, re.M))

write("code/sources.cmake", 'set(GENERATED_PREFIX "reblue")\n'
      'set(GENERATED_SOURCES "${CMAKE_CURRENT_LIST_DIR}/link_only.cpp")\n')
write("code/reblue_pch.h", '#pragma once\n#include <rex/ppc/hook.h>\n')
write("code/reblue_init.h", '''#pragma once
#include "reblue_pch.h"
#include <rex/kernel/recompiled_module.h>
std::span<rex::kernel::RecompiledModule* const> GetRecompiledModules();
''')
write("code/link_only.cpp", guard + '''#include "reblue_init.h"
#include <cstdlib>
#if REX_PLATFORM_IOS
#include <rex/kernel/heap.h>
static_assert(rex::memory::detail::kPhysicalOffsetInCode);
#endif
std::span<rex::kernel::RecompiledModule* const> GetRecompiledModules() { std::abort(); }
''' + "".join(f"REX_EXTERN({name}) {{ std::abort(); }}\n" for name in sorted(symbols)))

addresses = (repo / "config/asia/addresses.toml").read_text()
write("code/reblue_addresses.h", "#pragma once\n#include <rex/ppc/image.h>\n" +
      "".join(f'inline rex::ppc::NamedAddress {key}{{0, "{key}"}};\n'
              for key in re.findall(r"^(\w+)\s*=", addresses, re.M)))

# Check the production shader list, includes and symbols with empty payloads.
hashes = (repo / "tools/shader_cache/shader_hashes.csv").read_text()
ids = sorted(set(re.findall(r",([A-Fa-f0-9]+)$", hashes, re.M)))
write("shaders/shader_cache_ios.cpp", guard + '''#include "gpu/shaders/shader_cache.h"
ShaderCacheEntry g_shaderCacheEntries[] = {
''' + "".join(f"    {{ 0x{key}, 0, 0, 0, 0, 0, nullptr }},\n" for key in ids) + '''};
const size_t g_shaderCacheEntryCount = 0;
const uint8_t g_compressedSpirvCache[] = {0};
const size_t g_spirvCacheCompressedSize = 0;
const size_t g_spirvCacheDecompressedSize = 0;
''')
for shader in (repo / "src/gpu/shaders/hlsl").glob("*.hlsl"):
    write(f"shaders/src/gpu/shaders/hlsl/{shader.name}.spirv.h",
          guard + f"const unsigned char g_{shader.stem}_spirv[] = {{0}};\n")

for item in ("default.xex", "bd_boot.ini", "pack/!necessity.ipk", "pack/packmem_tw.ipk"):
    write("game/" + item, "link test only\n")
