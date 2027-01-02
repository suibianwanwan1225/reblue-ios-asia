# re:Blue 亚洲版 iOS 开发交接

**接手先看这里。** 完整版 re:Blue 1.6.0 已在 iPhone 上运行。日志确认繁中主菜单状态，录屏确认进入了 3D 场景。针对[人物灰白、场景半透明](#ios-场景颜色与透明度异常)的修正已进入 iOS 构建流程，用户在真机复测开场后确认画面恢复正常。加载圈和[画面设置保存](#ios-画面设置保存)已通过主机回归，下一步用新包在 iPhone 上复测，再按[开发计划](docs/IOS_ASIA_PLAN.md)排查退回桌面、验收冷启动和实体手柄。不做触屏方案。默认的苹果检查用占位入口，不能启动游戏。

## 开发顺序和文件入口

先用亚洲版自带的繁中词库和字形跑通 iPhone 主菜单。实体手柄能进入设置、返回，第二次冷启动仍正常，才算跑通。随后根据实测优化启动、内存和帧耗时，再做简体中文适配，最后评估 Switch。亚洲版本体没有原生简中资源，不能直接把 `tw` 改成 `cn`。

| 要查什么 | 从这里开始 |
| --- | --- |
| 怎么启动和选择语言 | [应用入口](src/reblue_app.cpp) 设置 iOS 默认语言和可写目录，[启动检查](src/platform/ios_documents.h) 只读取必需文件的状态 |
| 游戏原有词库和新增界面 | [游戏词库](src/engine/text/game_text.cpp) 读取本体词条，[界面翻译](res/embed/localization.toml) 提供新增文案和备用词，[标题菜单](src/engine/menus/title_menu.cpp) 绘制新增选项 |
| 实体手柄怎样影响游戏 | [按键写入](src/engine/input/pad_writer.cpp) 和 [虚拟手柄测试](tests/rex-platform/sdl.cpp) |
| 手机日志如何开关和清理 | [系统设置](res/ios/Settings.bundle/Root.plist)、[读取偏好](src/platform/ios_documents.mm)、[限制和清理](src/platform/ios_diagnostics.cpp) |
| 怎么编译和打包 | [构建 ReXGlue 运行库](cmake/build_rexglue_runtime.cmake)、[主机生成物](cmake/ios_inputs.cmake)、[iPhone 依赖](cmake/ios_platform.cmake)、[游戏数据打包](cmake/ios_game.cmake) |
| 家里 Windows 用哪个脚本 | [生成和预检](tools/ios/prepare_windows_inputs.py) 调用 CMake，[只读检查](tools/ios/check_build_inputs.py) 可单独使用 |
| 没有本体能测什么 | [基础检查](tests/run.cmake)、[生成链接测试输入](tests/ios-link/create_link_test_inputs.py)、[苹果构建与检查](tests/ios-link/build.sh)。测试包不能运行游戏 |

**云端 Mac 选择。** 两个标准机型都交叉编译 iPhoneOS arm64，用 lipo 和 vtool 检查程序及动态库。默认 macos-15-intel，避免 Apple Silicon 机位不足时一直排队。要验证配置保存，公开检查须选择 macos-15（Apple Silicon），它会额外运行包含 `ios.settings.persist` 的 SDK 测试。Intel 上只运行基础测试和设备目标链接检查。

## 换电脑

仓库已公开，克隆无需登录。推送仍需写入权限。使用 Git 和公开子模块的 HTTPS 地址：

```sh
git clone --recurse-submodules --branch dev/ios-asia https://github.com/suibianwanwan1225/reblue-ios-asia.git
cd reblue-ios-asia
git status -sb
git submodule status --recursive
```

已有副本时先保存本机改动，然后执行：

```sh
git switch dev/ios-asia
git pull --ff-only origin dev/ios-asia
git submodule update --init --recursive
```

子模块状态行首的减号表示未初始化，加号表示版本不符。只向个人仓库 origin 推送：`git push origin dev/ios-asia`。main 保留上游 v1.6.0 基线 7b17f92，reference/ios-port 保留旧端 d75617a，仅作对照。新电脑不需要配置原作者的远端。

**只带源码就能做**：阅读和修改平台代码、整理 SDK 差异、补翻译、核对手柄输入链路。克隆不会得到本机编译器、游戏数据或可运行程序。构建前另备本地输入，不要把整套工作目录上传。

**开发顺序**：优先跑通启动、画面和手柄操作。沿用已有缓存和事件处理，避免引入每帧分配、读盘或阻塞主线程的操作。先保留正确性和可测试性，拿到真机首帧时间、内存和帧耗时后再决定专项优化。

## 提交前验证

从仓库根目录运行 `cmake -P tests/run.cmake`。需要 CMake 3.25+、Ninja 和 C++20 编译器；Windows 使用已加载 MSVC/Windows SDK 的 x64 开发终端。测试独立构建到 out/tests，无需游戏、ReXGlue 或手机。新增逻辑时把测试和实现放在同一次提交，失败先修再推。

- [tests/unit](tests/unit)：用临时目录测启动检查、存档保留、缺失或空文件，复用应用的实际检查函数。
- [tests/packaging](tests/packaging)：用合成目录调用真实 CMake 打包函数，核对资源位置、调试模式和错误原因。
- 检测到 Python 3.9+ 时另跑 [Windows 输入预检测试](tests/packaging/test_build_inputs.py)，用合成文件和模拟的 CMake 调用验证错误提示及输入约定。不需要原件。
- [翻译增量构建](tests/embedding/check_text_size.cmake) 在不手动重新配置的情况下，检查文本改长、改短后嵌入数据和长度是否同步更新。
- [tests/ios-link](tests/ios-link)：Apple Silicon Mac、Xcode 26、Python 3、CMake 和 Ninja，运行 `bash tests/ios-link/build.sh`，或手动运行 [iOS platform link](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/workflows/ios-platform.yml)。现在由测试工程直接引入根工程并构建 reblue。只在 out/ios-check/link/fixtures 生成无游戏逻辑的链接桩、空着色器和四个占位资源。测试标识为 local.reblue.check，调用入口即中止，不能用作安装包。检查 Info.plist、包内 game 目录、手柄映射表、SDL_RunApp、[运行库清单](cmake/rex_runtime.cmake)、11 个模块入口和 MoltenVK。
- [tests/rex-platform](tests/rex-platform)：检查协程切换和恢复、时钟、手柄绑定解析。启用 REBLUE_TEST_REX_KERNEL 后直接链接 SDK，增加 GuestAddressSpace 共享读写、页面保护和释放重建检查。Apple Silicon 上显式使用 iOS 协程和内存映射后端。可选 Windows 回归使用系统原生协程：`cmake -S tests/rex-platform -B out/tests-rex -G Ninja -DCMAKE_BUILD_TYPE=Release -DREXSDK_DIR=<SDK源码绝对路径>`，构建后运行 `ctest --test-dir out/tests-rex --output-on-failure`。
- [SDK 补丁](patches/rexglue/README.md) 固定官方 v0.15.0 源码。首次运行自动下载到 out/ios-check/rex-source；切换补丁版本时使用新的干净源码目录。设备检查嵌入 SDK 动态库，文件系统、XAM、XBDM、内核、UI、输入、音频、图形和三个 SDL3 驱动由 SDK 从 rexbase 所在的 Frameworks 目录按名称加载。
- 渲染检查复用 [Plume 配置](cmake/ios_plume.cmake) 并引用游戏同一入口 CreateVulkanInterface。需要递归检出 thirdparty/plume。测试脚本校验并解包官方 MoltenVK 1.4.2；正式构建的 REBLUE_MOLTENVK_XCFRAMEWORK 应指向动态 MoltenVK.xcframework 目录。目标为 iPhoneOS arm64，不使用 macOS 或模拟器库。

Linux 可单独复测内核。使用 Clang 20+、C++23 标准库、lld 和 Ninja，先对干净的 v0.15.0 应用上述补丁。以下命令在项目根目录执行。Linux 使用原生内存映射，不能证明 iOS 的 vm_remap 可用。

```sh
rex="$PWD/out/ios-check/rex-source"
git -C "$rex" submodule update --init --depth=1 --jobs=4 -- thirdparty/{tomlplusplus,simde,xxHash,spdlog,imgui,excrypt,tlsf,FFmpeg,libmspack}
cmake -S tests/rex-platform -B out/ios-check/linux -G Ninja -DCMAKE_BUILD_TYPE=Release -DREXSDK_DIR="$rex" -DREBLUE_TEST_REX_KERNEL=ON
cmake --build out/ios-check/linux --parallel 4
ctest --test-dir out/ios-check/linux --output-on-failure --no-tests=error
```

传入 `-DSDL_SOURCE="$PWD/out/ios-check/SDL3-3.4.14" -DSDL_SHARED=ON -DSDL_STATIC=OFF` 增加 SDL 动态模块和[繁中词表测试](tests/rex-platform/traditional_chinese.cpp)。源码包的下载位置和校验值见 [build.sh](tests/ios-link/build.sh)。Linux 无桌面依赖的环境可加 `-DSDL_UNIX_CONSOLE_BUILD=ON -DSDL_X11=OFF -DSDL_WAYLAND=OFF`。虚拟手柄测试使用 dummy 视频后端，检查 START、四方向、A/B、按下只报告一次、按住时断连及重连复位。

[应用初始化测试](tests/rex-platform/runtime.cpp) 使用与游戏相同的[系统需求](src/app_requirements.h)，从 TitleApp::Init 走到运行阶段，处理一帧事件再退出。SDK 把 dummy 视频视为没有显示器，故此项用 SDL offscreen 窗口和 dummy 音频。主机测试关闭 SDL_OPENGLES，防止 macOS 自动选择依赖 EGL 的离屏上下文。主机传入 `--gpu.driver=none` 避免创建 Vulkan 窗口，验证无 Xenos 驱动时的帧计数、只读 game: 挂载及音频回调。使用临时文件和空代码模块，不调用 LaunchTitle。

## 在手机上排查启动问题

**每次冷启动或游戏内重启都会自动清除上一次的诊断日志，选「關閉」也会清除。** 切到后台再回来、打开设置页和返回标题都不会触发清理。崩溃后先导出日志再开游戏。要对比两次冷启动，也要在第二次启动前先保存第一份。

在 iPhone 或 iPad 系统的「设置 → App → re:Blue → 診斷日誌」选择「關閉」「一般」（默认）或「詳細」，彻底退出游戏后重新打开。无需进入游戏菜单。开关控制应用文件日志，系统崩溃报告由 iOS 独立管理。

- 「一般」记录启动检查、渲染器就绪、首次提交画面、手柄连接变化、标题状态和设置页打开。「詳細」另记菜单焦点。提交首帧后仍需肉眼确认实际显示。
- 在「文件 → 我的 iPhone / 我的 iPad → re:Blue → logs」中把需要保留的文件复制到别处。`reblue.log` 为当前文件，`reblue.1.log` 为上一片，最旧为 `reblue.7.log`。常规日志每片最多 4 MiB、共 8 片，写满自动轮换，单条超过 64 KiB 会截断。崩溃信号的紧急写入可能略超限。日志只保存在本地，分享前检查个人路径等信息。
- 自动清理只处理上述八个文件名。目录不可用或发现异常链接时跳过清理并停用本次文件日志，避免误删存档和其他文件。游戏内重启时先关闭旧文件并清空回放缓存，完整退出后重开才会重新读取系统日志级别。手机设置界面和文件导出待实测。

## iOS 场景颜色与透明度异常

实机 1.6.0 / MoltenVK 1.4.2：开场区域人物灰白，建筑和栅栏能透出背景，地面出现大片斑纹。与[同版本的 macOS 复现](https://github.com/zolaware/reblue/issues/175#issuecomment-7771119323)相符。XenosRecomp 的普通颜色采样和阴影比较共用同一组 2D 贴图。旧 SPIRV-Cross 看到比较指令就把整组译成 `depth2d`，普通采样只返回一个值，转成四通道时连透明度也被覆盖。运行日志虽显示手动 PCF，但运行时选择分支不会移除已经编入 SPIR-V 的比较指令。

离线复现：核对签名程序内的压缩缓存与真实构建输入一致，按 [guest_shaders.cpp](src/gpu/shaders/guest_shaders.cpp) 的 Zstd 和 SMOL-V 路径解码全部 142 个模块。用 SPIRV-Cross 的 iOS MSL 3.1、二级参数缓冲区和 65536 个 2D 槽位翻译 86 个片元着色器，检查同时做普通采样的数组类型。

| 对照 | 含深度比较指令的模块 | 普通采样误用深度数组 |
| --- | ---: | ---: |
| 原缓存 + [MoltenVK 1.4.2 固定版本](https://github.com/KhronosGroup/MoltenVK/blob/v1.4.2/ExternalRevisions/SPIRV-Cross_repo_revision) 6c09849 | 14 | 14 |
| 原缓存 + [SPIRV-Cross 修复](https://github.com/KhronosGroup/SPIRV-Cross/commit/d6b093e02cdc5eeaafff6592a6365b317a9dd74b) | 14 | 0 |
| 临时生成仅保留四点手动阴影的 SPIR-V + 6c09849 | 0 | 0 |

采用最后一组方案。[生成脚本](cmake/ios_shader_common.cmake)在构建目录生成独立头文件，仅对 iOS 缓存的 SPIR-V 排除 `shadowCmp2D` 中的硬件比较，复用原四点阴影滤波。原子模块、桌面缓存和 DXIL 路径不变。若上游改动该分支，生成会停止，需重核是否还要此兼容处理。

`reblue_ios_inputs` 先核对编号，再运行[主机检查](tests/shaders/ios_cache.cpp)，解码实际缓存并按指令边界拒绝深度比较。检查程序不进入应用。正式生成结果与离线实验一致，14 个受影响的片元程序包括 toon、normal、fur 和 glass，保留了手动读取；其余 72 个片元程序的 MSL 输出逐字一致。复测时对比同一开场区域的人物、栅栏和地表，并检查阴影是否保留。

**真机对照方法。** 新旧包均显示 1.6.0，日志也都显示 eaa6b4b。安装前先在签名后的主程序里核对新缓存只出现一次、旧缓存不存在，再比对两份签名清单中的游戏文件。覆盖安装后，检查应用标识是否相同、程序目录是否变化、数据目录是否保留。日志里的 `using manual PCF` 只说明当前运行分支，不能单独证明着色器换过。最后回到同一开场地点评估颜色、遮挡、地面和阴影。

**初次退回桌面。** 旧版第一次进入 TW 主菜单约 0.65 秒后，运行库开始执行退出通知；又过约 2.14 秒才出现配置锁写入失败。SDK 在没有 `XDG_RUNTIME_DIR` 时使用系统 `/tmp`，需另查应用沙盒可写目录。这条警告发生在退出过程中，不能据此认定退出原因。第二次启动日志显示首帧提交用时 1.77 秒，进入 TW 主菜单用时 4.01 秒；两项均从首条日志计时。

## iPhone 帧率复测

2026-12-31，用户反馈剧情播放流畅，能控制角色后卡顿。将「設定 → 影像」的「解析度」设为 1920×1080、「幀率上限」设为 60 后，操作明显更流畅，但未跑满 60 FPS。其余画质选项和实际帧耗时未记录。此前日志的渲染区域为 2792×1288，1080p 比它少约 42% 像素；尚不能单独归因于分辨率或判定 GPU 是瓶颈。

复测使用同一可操作场景、相同路线和视角。固定帧率上限和画质，仅切换 1920×1080 与 1280×720。预录动画有[独立的 30 帧限制](src/gpu/present.cpp)，不用于对照。游戏内「設定 → 操作 → 按鍵配置」的「系統 → 效能資訊」默认是 F3，可尝试在控制器栏绑定空闲按键。记录[性能面板](src/ui/perf_overlay.cpp)的 FPS、最慢帧、CPU main、CPU render 和 GPU 耗时；GPU n/a 表示计时不可用。手柄调出面板的流程待真机确认。

**加载圈裁切。** 从手机宽屏切到 1920×1080 后，左下角加载圈只剩右半边。动画会保留上次写入的坐标；原逻辑在 16:9 时跳过写入，遗留宽屏的横向偏移。[定位逻辑](src/engine/hud/loading_wheel.h)现在每次显示都从原始位置 (80, 580) 计算，偏移归零时也重写两个轴。用例 `hud.loading_wheel_resize` 在原逻辑下复现失败，修正后通过。真机复测时在同一次启动里先看自动宽屏加载，再切 1080p 触发下一次加载。

## iPhone 与 iPad 图标

Ninja 构建不经过 Xcode 的资源目录处理。[Info.plist](res/ios/Info.plist.in) 显式声明 iPhone 和 iPad（`UIDeviceFamily` 为 1、2），两个方向均支持横屏。[图标生成脚本](tools/ios/app_icons.py) 按两套图标清单调用 macOS 的 sips，把独立 PNG 放在 .app 根目录。默认使用仓库的 re:Blue 图标，本机 Mac 可传 `-DREBLUE_IOS_APP_ICON=/path/to/square.png`。自定义图标使用不透明正方形，圆角交给系统。

主机用 `package.app_icons` 检查设备类型和主屏尺寸，苹果链接后对成品运行 `python3 tests/packaging/check_app_icons.py path/to/reblue.app`。真机需检查桌面、搜索、系统设置里的图标，以及 iPad 是否原生横屏启动。签名需要覆盖目标设备，不能直接复用仅登记了 iPhone 的描述文件。

**Windows 本机换图标。** 在安装了 Pillow 9.1+ 的 Python 环境下，给[合包命令](tools/ios/package_ipa.py)加 `--icon`。给出正方形、不透明的静态 PNG，建议 1024×1024。只重写未签名程序 ZIP 的副本，先替换图标和设备声明，再加入一次本机 game 目录。图源不进云端编译输入。不传参数则保持原始程序包内容，无需 Pillow。

```powershell
python tools/ios/package_ipa.py out/ios-private/first-asia/program.zip D:/reblue/game out/ios-private/reblue-ipad.ipa --icon D:/reblue/private/AppIcon.png
```

图标替换不更新游戏程序。复用旧 ZIP 时，确认它是否包含本轮需要回归的代码。可用 `python -B tests/packaging/test_build_inputs.py PreflightTest.test_custom_ipa_icon -v` 验证本机替换和权限保留（未装 Pillow 时跳过）。

## iOS 画面设置保存

「儲存設定」会立即调用 `SettingsRegistry::Save`，但旧版真机日志报告无法在系统 `/tmp` 建立配置锁。SDK 获取锁最多尝试 100 次、每次间隔 20 ms，失败后还未写入文件。[启动时](src/reblue_app.cpp)用 Foundation 解析本次沙盒的临时目录，通过[进程内的 XDG_RUNTIME_DIR](src/platform/ios_settings.h)供 SDK 放置锁文件。配置仍写入 `Documents/profiles/default/reblue.toml`，不依赖临时文件在下次启动时存在。

[SDK 保存测试](tests/rex-platform/ios_settings.cpp)在独立目录写入 1920×1080 与 60 帧上限，核对锁文件，重置两个选项并更换临时目录，退出前从配置文件读回。真机测试需选择「儲存設定」并确认保留画面后直接结束应用，再冷启动检查。只按「套用」是预览，不能代替显式保存。

## 下一步，按顺序

1. 在含加载圈和配置锁修正的新包中验证切换比例及跨冷启动保存。此前的 `out/ios-private/reblue-ios-pcf-1f2500c-unsigned.ipa` 仅用于画面对照，不含这两项修正。若再次退回桌面，先[保留同次启动日志](#在手机上排查启动问题)和系统诊断，再重开。
2. 若需重建，可按下方[无 Mac 构建步骤](#无-mac-时的手动构建)操作。有 Mac 时在 Windows 运行 `python tools/ios/build_inputs.py pack out/ios-private/asia-inputs.zip`，将输入包移至干净 Mac 工作区相同路径，再执行 `bash tools/ios/build.sh program`。程序编译和游戏数据合包分开，正式包在签名前就要包含 game。
3. 用真实数据在桌面检查「新遊戲」「設定」「離開」、设置页和返回流程，注意缺字、截断、英文回退和光标对齐。新增标题行已改用游戏的 bdPushTextPrim。英文基准的 597 个键都有繁中条目，加载顺序为内置词表、已挂载内容包、用户 lang 目录。带 @game 的键先读游戏词库，取不到时显示备用文案。未引入外部字体，桌面安装向导和叠加界面仍需实测字形。
4. 最后集中真机验收。先看画面，再用实体手柄测试 START、方向、确认、返回、断连和重连，避免卡键和重复触发。参考 [输入写入](src/engine/input/pad_writer.cpp)。蓝牙配对由 iOS 负责，项目已配置 SDL 映射库。

## 在 Windows 准备 iOS 输入

Windows 已验证环境有 VS 2022 Build Tools、Windows SDK 10.0.26100、Clang 22.1.8、CMake 4.2.3、Ninja 1.13.2、ReXGlue 0.15.0 和仓库固定的 vcpkg 基线。使用配置好编译器、VCPKG_ROOT、CMAKE_PREFIX_PATH 的 x64 开发终端。在仓库根目录准备以下文件，不要提交到 Git。

| 本地文件 | 用途 |
| --- | --- |
| `assets/asia/default.xex` | 单 Asia 代码生成器使用的入口 |
| `assets/asia/shaders/` 内的 `.vso` 和 `.pso` | 生成着色器缓存。只有入口时会缺着色器 |
| 之前安装好的完整 `game` 目录 | 运行时读取，保留在 Windows。根目录有 `default.xex`、`bd_boot.ini` 和 `pack` 子目录 |

三盘 GOD 容器不能直接传给生成器。更新分支和子模块后，用 Python 3.9+ 执行下方命令，把示例目录替换为自己的安装目录。在没有安装目录时可省略该参数，先完成生成。

```powershell
python tools/ios/prepare_windows_inputs.py "D:\reblue\game"
```

命令会检查输入，调用现有的 `reblue_ios_inputs` 目标，然后核对版本标识、单 Asia 源码和配套头文件、142 个着色器编号和 21 个 SPIR-V 头文件。传入 `game` 时还检查 TW 声明、IPK 目录边界、繁中启动文本和字体目录项。预检只读文件头和目录等信息，不能证明所有数据可用。遇到 `default.xexp` 时由 SDK 另验补丁后的版本。脚本不上传文件，不生成 IPA。

已生成时只想检查，运行以下命令。仅检查游戏数据可省略 `--inputs` 及后面的路径。

```powershell
python tools/ios/check_build_inputs.py "D:\reblue\game" --inputs out/build/win-asia/generated
```

手动构建时可用下方命令。只需 iOS 输入时可从目标列表移除 `reblue`。

```sh
cmake --preset win-amd64-release -B out/build/win-asia -DREBLUE_ASIA_ONLY=ON -DREBLUE_PCH=OFF
cmake --build out/build/win-asia --target reblue_ios_inputs reblue -j 5
```

Windows 仅用 1280×720 窗口测试。在测试配置的 [ui] 节设置 fullscreen=false、fullscreen_exclusive=false、window_width=1280、window_height=720；[bd] 节设置 language="tw"。运行时另需已安装的数据目录。不要把别的电脑的绝对路径写进源码。

iOS 构建需要同一源码版本下的 out/asia/generated、主机生成的 `shader_cache_ios.cpp` 和 21 个 SPIR-V 头。若只有桌面版 `shader_cache.cpp`，重新运行 `reblue_ios_inputs` 并重新打包输入，不要改名或复用旧 ZIP。REBLUE_IOS_INPUTS 指向主机构建的 generated 目录。REBLUE_IOS_CODEGEN_DIR 可改为本机的 ReXGlue 生成源码目录，默认 out/asia/generated。默认 REBLUE_IOS_GAME_DIR 指向已安装的 game 目录；仅开发小包用 REBLUE_IOS_EXTERNAL_GAME=ON。换模式用新构建目录。

## 无 Mac 时的手动构建

默认的 Actions 不带输入，只跑公开检查。需要真实程序时，由个人仓库所有者在本地执行，要求 GitHub CLI、Python 3.9+、GnuPG 和已完成的 Windows 生成目录。每次使用新的目录名。下例用 first-asia。

1. `python tools/ios/cloud_build.py prepare first-asia`：只在本地生成一次性口令和加密输入。整个 out/ios-private 目录均需保密。
2. `python tools/ios/cloud_build.py start first-asia --repo OWNER/REPO`：确认分支与本机一致后，将密文放在未发布的 GitHub 草稿。只传附件编号和密文摘要。口令经临时仓库密钥 REBLUE_BUILD_KEY 交接，核对密钥就绪后调度。等待独立授权任务完成再移除，轮询上限 90 秒，失败也执行清理。GitHub 托管的 Mac 会解密、编译；程序或编译失败日志在上传前加密，公开的密文工件保留一天。游戏目录、Apple 账号和签名文件不参与此步骤。
3. 任务结束后运行 `python tools/ios/cloud_build.py finish first-asia`，核对版本、清理对应草稿，并下载解密到 out/ios-private/first-asia。若任务中断，核对该目录的 job.json，及时清理残留草稿和临时密钥。
4. 成功时运行 `python tools/ios/package_ipa.py out/ios-private/first-asia/program.zip D:/reblue/game out/ios-private/reblue-unsigned.ipa`，替换游戏目录为自己的实际路径。直接使用 Mac 生成的 ZIP，避免 Windows 解压重包丢失执行权限。合包时检查权限，追加数据超过普通 ZIP 偏移上限时使用 ZIP64。结果仍待签名，不要发布。

权限预检：`python tools/ios/cloud_build.py probe read-test --repo OWNER/REPO` 使用独立随机口令和已提交的公开脚本 tests/ios-link/build.sh。在 Linux 上用与 Mac 相同的下载步骤取回并逐字节比较。任务结束后用 `python tools/ios/cloud_build.py finish read-test` 删除对应草稿。每次使用新目录名。

[只读令牌直接下载草稿返回 403](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52529619227)。只有独立的 draft 任务具有 contents:write；限所有者在开发分支首次调度，不检出代码、不加载外部 Action，只向本仓库请求指定编号的附件地址。临时地址加密后交给只读任务，默认占位检查完全跳过此步骤。地址过期或下载失败时不发布附件。

[GitHub 文档](https://docs.github.com/en/rest/releases/releases#list-releases)说明只有具备推送权限的调用方才能列出草稿。[仓库密钥](https://docs.github.com/en/actions/reference/security/secrets#when-github-actions-reads-secrets)在工作流入队时读取。实际预检中，调度命令一返回就删除密钥曾导致首个任务拿不到口令。以本轮授权任务的结果为准。

排查顺序：先看本地会话有无 job.json 和匹配的 Actions 运行号。若进程在启动前被拒且远端没有对应任务，先处理本机执行限制，不要扩大仓库权限或发布草稿。若已有任务，区分 draft 授权、附件下载和 Xcode 编译三个阶段。仅在进入编译步骤后才会生成加密的程序或失败日志。若 iPhone 任务未执行任何步骤，finish 仍清理对应草稿并提示查看机器分配或授权信息，不尝试下载不存在的工件。

本地手动调度后，看到运行链接仍要等命令返回，确保完成本轮临时密钥清理。若网络中断，先核对 job.json、对应草稿和 Actions 记录。不要重复生成相同会话，也不要在网页上无参数重跑：无参数会触发占位检查。

## Windows 安装前检查

若提示「不受信任的开发者」，由机主在「设置 → 通用 → VPN 与设备管理」核对签名账号和应用后确认信任，无需为此重复安装。完整 IPA 只在本机使用。

手机需要比包体更多的可用空间。首次安装已将签名应用传到 PublicStaging，iOS 在复制到 PromiseStaging 时返回 `NSPOSIXErrorDomain Code=28`。iLoader 最外层的 `IXUserPresentableErrorDomain Code=11` 本身不能确定原因，先看 More Details 的底层错误。对本次约 11.52 GiB 的签名应用，建议按两份应用加系统余量准备空间，具体峰值以设备为准。重试前检查设备可用空间、是否有残留的本应用暂存副本和已安装版本。

如果本机保留了 iLoader 签好的应用，先核对描述文件有效期、绑定设备、应用标识和 CodeResources 的文件摘要。都匹配时可复用该签名。上传结束不代表安装完成，还要等设备安装服务返回成功并查到正式应用。开发者模式影响开发签名应用的启动，按 [Apple 说明](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device) 在手机上开启，避免在传输期间重启。

全量 IPA 超过 4 GiB，签名工具需要能读 ZIP64。根据 [iLoader 2.4.8 的依赖版本](https://github.com/nab138/iloader/blob/v2.4.8/src-tauri/Cargo.lock)，[isideload 1.0.2](https://docs.rs/crate/isideload/1.0.2/source/src/sideload/application.rs) 会将应用解压到系统临时目录，再从本机目录签名和传输。除了 IPA 本身，还应至少留出一份解压空间及签名余量。系统盘紧张时，先退出已有 iLoader，在同一个 PowerShell 窗口把该进程的 TMP 和 TEMP 指向空间充足的本机目录，再启动 iLoader。不需要修改全局环境变量。

按[签名逻辑](https://docs.rs/crate/isideload/1.0.2/source/src/sideload/entitlements.rs)，最终权限取决于 Apple 签发的描述文件。检查 `com.apple.developer.kernel.extended-virtual-addressing` 和 `com.apple.developer.kernel.increased-memory-limit` 时，以本次正式应用的签名结果为准。独立探针只写了 64 KiB 的共享页，不能证明实际游戏的内存预算。切勿把签名材料或设备信息传到公开仓库。

## 进度记录

| 版本 | 实测 | 未验证 |
| --- | --- | --- |
| d0da8dd / c596011 | 单 Asia 构建、142 个着色器编号一致，Windows 进入「新遊戲」和设置页 | 完整中文、重启返回流程 |
| b772b89 | 主机生成目标、Windows 回归编译、6049 个资源路径、缺文件检查 | Objective-C++ 编译、手机渲染、安装和输入 |
| [07c6193](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52420872139) | Windows 和 macOS 上 9 项测试通过。Xcode 16.4 按 C++23 编译三个 Objective-C++ 文件；iPhoneOS arm64 链接及 Info.plist 校验通过 | 未在设备上执行，未链接完整 ReXGlue |
| [d73d441](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52421129961) | 由应用和测试共用的 CMake 规则将 SDL 3.4.14 放进 Frameworks；主程序与库的 iOS 平台标识、arm64、@rpath 依赖名和加载目录均通过检查 | 尚未验证运行时加载和签名 |
| [c92b3f6](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52422298869) | Xcode 链接 Plume Vulkan 后端，设备测试包内 MoltenVK 1.4.2 的架构、依赖名及 Info.plist 检查通过 | 没有在设备上初始化 Vulkan 或呈现画面 |
| [329dbdb](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52424020054) | Windows 和 Apple Silicon 各通过 9+3 项测试，Xcode 26.3 在 macOS 实际运行 iOS 协程后端 | iPhoneOS 首次链接 rexbase 缺 GetPerfSettings、CloseCSV 和 iconv；需保留 counter.cpp 并显式查找系统库 |
| [226f9ca](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52424487984) | 上述缺失已修复。Xcode 26.3、macOS 12 项测试通过；iPhoneOS arm64 测试包成功链接并嵌入 @rpath/librexbase.dylib 0.15.0，SDL、MoltenVK 和加载路径验证通过 | 未链接游戏内核，未在 iPhone 上加载、出画面或接收手柄输入 |
| [194430c](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52436491171) | Linux x86_64、Clang 20.1.8、libc++ 20，9 项基础测试和 6 项 SDK 测试通过，使用 4 KiB 主机页 | Xcode 26.3 在主机端编译 xboxkrnl_crypt.cpp 时拒绝将引用参数上的 std::size 用作数组长度。已改用成员类型的 std::extent_v |
| [d8f0fdd](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52436882332) | Xcode 26.3 已在 Apple Silicon 编译和链接内核，协程和时钟通过 | 3 项内存和手柄解析测试均报 host allocator 外部分配错误。检查程序需像正式应用一样调用 rexglue_link_host_allocator，设备目标尚未开始 |
| [1c79e5d](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52437318064) | 统一分配器后，Xcode 26.3 主机通过 9+6 项测试，16 KiB 页共享写读、MMIO 保护、释放重建均通过。iPhoneOS arm64 链接及 rexbase、rexppc、rexkernel 嵌入检查通过 | 未在 iPhone 实际预留地址空间或加载动态库 |
| [7e43326](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52438524798) | Linux x86_64 的 7 项 SDK 测试各重复 10 次通过。Xcode 26.3、Apple Silicon 通过 9+7 项测试，含 SDL 动态加载和虚拟手柄。iPhoneOS arm64 测试包的 SDL_RunApp 导入、7 个 SDK 动态库、两个驱动的接口导出、SDL、MoltenVK、加载路径和 Info.plist 均通过检查 | 主机用 dummy 视频后端。未在真机创建 UIKit 窗口、显示画面或使用实体手柄，完整应用和签名待验证 |
| [6a8e2ff](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52440638855) | Linux x86_64 通过 9 项基础测试，8 项 SDK 测试各重复 10 次通过。分别移走 rexgpu、rexapu-sdl3 和 rexfilesystem 均按预期失败，恢复后通过 | macOS 加载模块后，SDL 离屏窗口自动尝试创建 OpenGL 上下文，因缺少 EGL 库失败。设备构建尚未开始 |
| [ef96302](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52441452309) | 仅主机测试关闭 SDL_OPENGLES。Linux 和 Xcode 26.3 各通过 9+8 项测试，Apple Silicon 的 rex.app.runtime 耗时 0.15 秒。iPhoneOS arm64 测试包链接成功，14 个 SDK 动态库、11 个模块导出、SDL_RunApp、MoltenVK 及 Info.plist 均通过检查 | 测试使用临时文件、离屏窗口和静音帧。未启动游戏，未在真机加载动态库、呈现画面、播放声音或操作手柄 |
| [5337a9d](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52456722887) | Xcode 26.3 已编译 reblue_app、title_menu 等正式应用源码，主机测试通过 | iOS 不提供 Lua 的 loslib.c 默认使用的 system。只在此文件启用 LUA_USE_IOS，避免让 liolib.c 选择 popen。设备链接与包内检查待重跑 |
| [634ff4f](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52460242938) | 第 14 次检查通过。修正 Lua 后 Xcode 26.3 完成 10 项基础测试、9 项 SDK 主机测试及根工程 iPhoneOS arm64 链接。核对了 14 个 SDK 动态库、11 个模块入口、SDL_RunApp、手柄映射表、Info.plist、MoltenVK 和占位资源，无 shell API 导入 | 使用链接桩，未执行游戏、签名或在设备上启动 |
| [56281e8](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52465088174) | 第 15 次检查通过。11 项基础测试、15 项 SDK 测试，iPhoneOS arm64 链接、系统日志设置文件和包内依赖检查通过 | 此版本使用旧的单次清理选项。启动自动清理另验，未上机 |
| [6b8192f](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52467897614) | 第 16 次检查通过，12 项基础、15 项 SDK 测试及占位包链接。Windows 真实预检通过：110 个源文件、113 个头文件、142 个着色器编号、21 个 SPIR-V 头及 TW 启动资源 | 还未用真实输入构建 iPhone 程序 |
| [819e5a7](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52525384010) | 第 17 次检查通过。Xcode 26.3 完成 14 项基础测试、15 项 SDK 测试和占位包链接。Windows 已对真实生成物做打包、解包及加密往返校验 | 仍需验证云端交接和实际程序编译 |
| [e29d54f](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52531261207) | Linux 公开样本预检通过：隔离授权、加密地址、取回 97 字节脚本并逐字节比对，临时草稿与密钥均已清理。Windows 14 项测试通过 | 预检跳过 iPhoneOS。真实任务在本机创建进程前被拒，未上传真实输入，未生成程序包 |
| [6a6f900](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52533219525/job/162531894450) | 手动发起真实构建成功。隔离授权通过，临时密钥已删除。GitHub 报告 macOS arm64 容量不足，排队 15 分钟后分配失败 | 设备任务执行 0 步，无程序或编译日志。改用标准 Intel Mac 验证交叉编译 |
| [0a0b1a0](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52536494078) | macos-15-intel 排队约 5 分钟，执行 15 分 28 秒。Xcode 26.3 完成 14 项基础测试、占位程序 iPhoneOS arm64 链接、运行库检查和 MoltenVK 验证 | 未运行 Apple Silicon 专用的 15 项 SDK 主机测试。占位入口不能用于真机验收 |
| [eaa6b4b](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52541057098) | 真实输入 246 项，Intel Mac 正式构建步骤耗时 27 分 07 秒。加密回传后，Windows 合入 6049 个文件，共 12,306,366,005 字节。最终 IPA 12,327,820,060 字节，核对完整清单、文件大小、逐项 CRC、ZIP64、zh-Hant、主程序及 16 个库的 iPhoneOS arm64 标识。临时草稿和密钥已清理 | 本机 iLoader 2.4.8 解压并生成了签名，CodeResources 包含 6049 个游戏文件。7 天描述文件未列出两项内存权限。安装启动、内存预算、Metal 画面、菜单文字和实体手柄待验 |
| 2026-12-31 真机安装（程序 eaa6b4b） | 清理空间后复用有效签名，核对 CodeResources 中 6070 项摘要。经 USB 传输 6073 个文件，InstallationProxy 返回 100% 和 Complete。查询确认 re:Blue 1.6.0 已注册为用户应用，PublicStaging 中的临时副本已释放，安装前后可用空间相差约 11.6 GiB | 开发者模式已开启。系统首次拦截启动并要求信任签名账号。需单独确认进程启动、内存、画面和手柄 |
| 2026-12-31 真机启动（程序 eaa6b4b） | 信任后确认内置 Asia、TW、虚拟内存映射、存档挂载及 Vulkan 初始化。首条日志后 2.02 秒提交首帧、7.02 秒进入 TW 主菜单状态。重开后录屏显示 3D 场景，离线复现 14 个着色器的贴图类型错误 | 日志时间不等于点图标到实际显示的时间。退回桌面的原因、修正后的真机画面、内存峰值、设置保存和手柄验收待查 |
| [1f2500c](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52950090352) iOS 手动阴影 | Windows 的 `reblue_ios_inputs` 生成独立缓存，实测旧缓存触发 Dref 拦截，新缓存 142 个模块通过。原版翻译器检查 86 个片元程序，误译从 14 个降为 0 个。Intel Mac 的 iPhoneOS arm64 占位链接检查通过 | 云端检查不含真实着色器。正式包重新编译和画面复测待验 |
| 2026-12-31 本机画面对照包 | 新旧 246 个输入仅缓存不同。对 eaa6b4b 的未签名程序副本只更新 SPIR-V 数据、索引与两项长度。读回 8 个缓存符号并核对，指令段和其余 25 个程序包条目相同。合入 6049 个游戏文件，12,327,743,240 字节，ZIP64、权限和全包 CRC 通过 | 仅供同场景对照。正式重建须使用新输入走上方完整构建流程 |
| 2026-12-31 对照包签名和传输 | 签名后的主程序含一份新缓存、不含原缓存。CodeResources 中 6070 个 SHA-256 摘要全部核对通过；与原签名清单相比，只有 16 个库和描述文件的摘要变化。USB 读回手机暂存的主程序和签名清单，均与签名副本逐字节一致 | 使用相同应用标识和签名团队覆盖安装。最后阶段 USB 服务未能列出设备，未取得安装完成回执 |
| 2026-12-31 开场画面复测 | 用户反馈 iPhone 上的开场画面已恢复正常。保留 1f2500c 的 iOS 专用着色器生成规则 | 本次为用户目视反馈。未独立核对安装后的程序目录，未逐项验收阴影、内存峰值或长时间运行稳定性 |
| fd1324e、982ed34 [Apple Silicon](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52961589883) / [Intel Mac](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52962899050) | Windows 和两台 Mac 各通过 15 项基础测试，含 `hud.loading_wheel_resize`。Apple Silicon 另通过 16 项 SDK 测试，含 `ios.settings.persist`。两台 Mac 均用 Xcode 26.3 通过 iPhoneOS arm64 占位链接检查 | SDK 测试在同一进程内清除运行值、更换临时目录后从磁盘读回设置。仍需在新包上检查加载圈和冷启动后的设置 |
| 2027-01-02 iPad 图标对照包 | 在本机用 1f2500c 画面对照程序和私人图源合包。校验两类设备、10 张图标的尺寸与像素、6049 个游戏文件、程序及运行库内容和权限，12,327,967,816 字节的 ZIP64 整包 CRC 通过 | 未签名，未在 iPad 安装。此包没有 fd1324e 和 982ed34 的代码；验证加载圈和设置保存仍需重建程序 |
| [35543f3 苹果链接检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/53236168865) / 472934f 本机合包 | Windows 和 Intel Mac 各通过 16 项检查。Xcode 26.3 完成 iPhoneOS arm64 占位链接，并在 .app 中验证 10 张 PNG。另用 Pillow 在 Windows 验证替换旧图、拒绝无效图源、保留程序和权限 | 云端只使用仓库图标。本机私人图标由合包时的 `--icon` 指定。两者都还需实机检查显示效果 |

每次交接更新本页的下一步和进度表，记录提交、平台、命令、失败位置和已验证范围。只提交源码及脱敏说明；本机数据、生成文件、构建目录、签名文件、凭据和原始日志不进 Git。上游发布工作流依赖其私有资源，不用它验证个人仓库。
