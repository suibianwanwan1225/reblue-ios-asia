#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work="$PWD/out/ios-check"
mkdir -p "$work"

fetch() {
  local file="$work/$1"
  if [[ ! -f "$file" ]]; then
    curl --fail --location --silent --show-error --retry 3 "$2" -o "$file.part"
    mv "$file.part" "$file"
  fi
  echo "$3  $file" | shasum -a 256 -c -
}

# Extract only the portable ReXGlue interface, never link macOS libraries.
fetch rex.zip https://github.com/rexglue/rexglue-sdk/releases/download/v0.15.0/rexglue-sdk-0.15.0-mac-arm64.zip \
  19bb730bb1c5a29f0b58be37d08a9d53b071932e781481bef80ce54f11a05365
fetch sdl.tar.gz https://github.com/libsdl-org/SDL/releases/download/release-3.4.14/SDL3-3.4.14.tar.gz \
  30d4aa2b3037718142b32dffd4e72f917ebb6cc5227150e7bb9c45efb2153aeb
fetch mvk-1.4.2.tar https://github.com/KhronosGroup/MoltenVK/releases/download/v1.4.2/MoltenVK-ios.tar \
  b5d947b1660e6e9fed40b9cd2387e160aaab9e80b775c0cef7e14059405178c1
mvk=MoltenVK/MoltenVK/dynamic/MoltenVK.xcframework
tar xf "$work/mvk-1.4.2.tar" -C "$work" "$mvk" MoltenVK/LICENSE
unzip -oq "$work/rex.zip" '*include/rex/*' -d "$work/rex"
header=$(find "$work/rex" -name native_window.h -path '*/rex/platform/*' -print -quit)
test -n "$header"
tar xzf "$work/sdl.tar.gz" -C "$work"

xcodebuild -version
cmake -S tests/ios-link -B "$work/build" -G Ninja \
  -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=iphoneos \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=18.0 \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY \
  -DREX_HEADERS="${header%/rex/platform/native_window.h}" \
  -DREBLUE_MOLTENVK_XCFRAMEWORK="$work/$mvk" \
  -DSDL_SOURCE="$work/SDL3-3.4.14" -DSDL_SHARED=ON -DSDL_STATIC=OFF \
  -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF
cmake --build "$work/build" --target ios-check --parallel 4
app="$work/build/ios-check.app"
plutil -lint "$app/Info.plist"
check_device_binary() {
  xcrun lipo "$1" -verify_arch arm64
  xcrun vtool -show-build "$1" | tee "$work/build-info.txt"
  grep -Eq 'platform +IOS$' "$work/build-info.txt"
}
exe="$app/ios-check"
check_device_binary "$exe"
xcrun otool -L "$exe" | tee "$work/libraries.txt"
xcrun otool -l "$exe" > "$work/load-commands.txt"
grep -F 'path @executable_path/Frameworks ' "$work/load-commands.txt"
sdl=$(awk '$1 ~ /^@rpath\/libSDL3.*\.dylib$/ {print $1}' "$work/libraries.txt")
test -n "$sdl"
embedded="$app/Frameworks/${sdl#@rpath/}"
check_device_binary "$embedded"
xcrun otool -D "$embedded" | grep -Fx "$sdl"
framework="$app/Frameworks/MoltenVK.framework"
plutil -lint "$framework/Info.plist"
check_device_binary "$framework/MoltenVK"
grep -F '@rpath/MoltenVK.framework/MoltenVK ' "$work/libraries.txt"
xcrun otool -D "$framework/MoltenVK" | grep -Fx '@rpath/MoltenVK.framework/MoltenVK'
