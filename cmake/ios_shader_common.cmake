cmake_minimum_required(VERSION 3.25)

# MoltenVK 1.4.2 treats the whole bindless color heap as depth if even
# one Dref instruction survives (zolaware/reblue#175). A runtime switch
# is too late. Keep XenosRecomp's four-tap PCF and its original DXIL path.
file(READ "${INPUT}" source)
set(compare [=[    [branch] if (hardware)
        return texture.SampleCmpLevelZero(g_ShadowSampler, texCoord, ref);]=])
string(REPLACE "${compare}" "#ifndef __spirv__\n${compare}\n#endif" patched "${source}")
if(patched STREQUAL source)
    message(FATAL_ERROR "XenosRecomp shadow comparison changed; review the iOS manual PCF path")
endif()
file(WRITE "${OUTPUT}" "${patched}")
