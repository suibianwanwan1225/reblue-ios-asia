#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mode=${1:?Choose check or program}
case "$mode" in
  check)
    work="$PWD/out/ios-check"
    source_dir=tests/ios-link
    build="$work/link"
    app="$build/app/reblue.app"
    bundle=local.reblue.check
    extra=(-DREBLUE_IOS_DEFER_GAME=OFF)
    ;;
  program)
    work="$PWD/out/ios-private"
    source_dir=.
    build="$work/device"
    app="$build/reblue.app"
    bundle=local.reblue.asia
    test ! -e "$build" || { echo "Use a fresh device build directory" >&2; exit 1; }
    python3 tools/ios/build_inputs.py unpack "$work/asia-inputs.zip" "$work/inputs"
    extra=(-DREBLUE_IOS_DEFER_GAME=ON -DREBLUE_IOS_EXTERNAL_GAME=OFF
           -DREBLUE_IOS_CODEGEN_DIR="$work/inputs/code"
           -DREBLUE_IOS_INPUTS="$work/inputs/shaders")
    ;;
  *) exit 2 ;;
esac
mkdir -p "$work"

fetch() {
  local file="$work/$1"
  if [[ ! -f "$file" ]]; then
    curl --fail --location --silent --show-error --retry 3 "$2" -o "$file.part"
    mv "$file.part" "$file"
  fi
  echo "$3  $file" | shasum -a 256 -c -
}

xcodebuild -version
rex="$work/rex-source"
patch="$PWD/patches/rexglue/ios-runtime.patch"
if [[ ! -d "$rex/.git" ]]; then
  git clone --depth=1 --branch v0.15.0 https://github.com/rexglue/rexglue-sdk.git "$rex"
fi
test "$(git -C "$rex" rev-parse HEAD)" = 0a5135fadf3befbf7782a7417cef68c730c5b443
if git -C "$rex" apply --check --quiet "$patch"; then
  git -C "$rex" apply --whitespace=error "$patch"
else
  git -C "$rex" apply --reverse --check "$patch"
fi
git -C "$rex" submodule update --init --depth=1 --jobs=4 -- \
  thirdparty/{tomlplusplus,simde,xxHash,spdlog,imgui,excrypt,tlsf,FFmpeg,libmspack}

fetch sdl.tar.gz https://github.com/libsdl-org/SDL/releases/download/release-3.4.14/SDL3-3.4.14.tar.gz \
  30d4aa2b3037718142b32dffd4e72f917ebb6cc5227150e7bb9c45efb2153aeb
tar xzf "$work/sdl.tar.gz" -C "$work"
sdl_args=(-DSDL_SOURCE="$work/SDL3-3.4.14" -DSDL_SHARED=ON -DSDL_STATIC=OFF
          -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF)

if [[ "$mode" == check && "$(uname -m)" == arm64 ]]; then
  cmake -S tests/rex-platform -B "$work/host" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DREXSDK_DIR="$rex" -DREBLUE_TEST_REX_KERNEL=ON "${sdl_args[@]}"
  cmake --build "$work/host" --parallel 4
  ctest --test-dir "$work/host" --output-on-failure --no-tests=error
elif [[ "$mode" == check ]]; then
  echo "Cross-compiling only: the native iOS kernel tests require Apple Silicon."
fi

fetch mvk-1.4.2.tar https://github.com/KhronosGroup/MoltenVK/releases/download/v1.4.2/MoltenVK-ios.tar \
  b5d947b1660e6e9fed40b9cd2387e160aaab9e80b775c0cef7e14059405178c1
mvk=MoltenVK/MoltenVK/dynamic/MoltenVK.xcframework
tar xf "$work/mvk-1.4.2.tar" -C "$work" "$mvk" MoltenVK/LICENSE

cmake -S "$source_dir" -B "$build" -G Ninja \
  -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_SYSTEM_PROCESSOR=arm64 -DCMAKE_OSX_SYSROOT=iphoneos \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=18.0 \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY \
  -DREXSDK_DIR="$rex" \
  -DREBLUE_MOLTENVK_XCFRAMEWORK="$work/$mvk" \
  "${sdl_args[@]}" "${extra[@]}"
cmake --build "$build" --target reblue --parallel 4 -- -k 8
plutil -lint "$app/Info.plist"
test "$(plutil -extract CFBundleIdentifier raw "$app/Info.plist")" = "$bundle"
test "$(plutil -extract CFBundleExecutable raw "$app/Info.plist")" = reblue
test "$(plutil -extract CFBundleDevelopmentRegion raw "$app/Info.plist")" = zh-Hant
python3 -B tests/packaging/check_app_icons.py "$app"
prefs="$app/Settings.bundle/Root.plist"
plutil -lint "$prefs"
cmp res/ios/Settings.bundle/Root.plist "$prefs"
test "$(plutil -extract PreferenceSpecifiers.1.Key raw "$prefs")" = ReblueLogMode
test "$(plutil -extract PreferenceSpecifiers.1.DefaultValue raw "$prefs")" = info
if grep -q 'ReblueClearLogs' "$prefs"; then
  echo "The obsolete one-shot log cleanup setting is still present" >&2
  exit 1
fi
cmp thirdparty/gamecontrollerdb/gamecontrollerdb.txt "$app/gamecontrollerdb.txt"
if [[ "$mode" == check ]]; then
  for item in default.xex bd_boot.ini 'pack/!necessity.ipk' pack/packmem_tw.ipk; do
    cmp "$work/link/fixtures/game/$item" "$app/game/$item"
  done
else
  test ! -e "$app/game"
  test ! -e "$app/embedded.mobileprovision"
fi
check_device_binary() {
  xcrun lipo "$1" -verify_arch arm64
  xcrun vtool -show-build "$1" | tee "$work/build-info.txt"
  grep -Eq 'platform +IOS$' "$work/build-info.txt"
}
exe="$app/reblue"
check_device_binary "$exe"
xcrun otool -L "$exe" | tee "$work/libraries.txt"
xcrun otool -l "$exe" > "$work/load-commands.txt"
grep -F 'path @executable_path/Frameworks ' "$work/load-commands.txt"
sdl=$(awk '$1 ~ /^@rpath\/libSDL3.*\.dylib$/ {print $1}' "$work/libraries.txt")
test -n "$sdl"
embedded="$app/Frameworks/${sdl#@rpath/}"
check_device_binary "$embedded"
xcrun otool -D "$embedded" | grep -Fx "$sdl"
modules=(rexfilesystem rexxam rexxbdm rexkernel rexhid rexapu rexui rexgpu
         rexapu-sdl3 rexhid-sdl3 rexui-sdl3)
for lib in rexbase rexppc rexapp "${modules[@]}"; do
  dylib="$app/Frameworks/lib$lib.dylib"
  check_device_binary "$dylib"
  xcrun otool -D "$dylib" | grep -Fx "@rpath/lib$lib.dylib"
  if [[ "$lib" == *-sdl3 ]]; then
    xcrun otool -L "$dylib" | grep -F "$sdl "
  fi
done
for lib in "${modules[@]}"; do
  xcrun nm -gU "$app/Frameworks/lib$lib.dylib" | grep -E '(^|[[:space:]])_ReXCreateInterface$'
done
xcrun nm -u "$exe" > "$work/imports.txt"
grep -E '(^|[[:space:]])_SDL_RunApp$' "$work/imports.txt"
if grep -E '(^|[[:space:]])_(system|popen|pclose)$' "$work/imports.txt"; then
  echo "Unexpected shell API in the iPhoneOS executable" >&2
  exit 1
fi
grep -F '@rpath/librexbase.dylib ' "$work/libraries.txt"
grep -F '@rpath/librexapp.dylib ' "$work/libraries.txt"
grep -F '@rpath/librexkernel.dylib ' "$work/libraries.txt"
xcrun otool -L "$app/Frameworks/librexkernel.dylib" | grep -F '@rpath/librexppc.dylib '
framework="$app/Frameworks/MoltenVK.framework"
plutil -lint "$framework/Info.plist"
check_device_binary "$framework/MoltenVK"
grep -F '@rpath/MoltenVK.framework/MoltenVK ' "$work/libraries.txt"
xcrun otool -D "$framework/MoltenVK" | grep -Fx '@rpath/MoltenVK.framework/MoltenVK'
