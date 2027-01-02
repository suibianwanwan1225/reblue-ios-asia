# 《蓝龙》亚洲版 iPhone 开发计划

**首个里程碑：** iPhone 15 Pro Max（iOS 27.3）冷启动进入繁体中文主菜单，用实体手柄移动焦点、打开设置并返回，退出后再次冷启动仍显示繁中。保留两次启动日志和验收记录。只显示首帧、只到标题画面或只能看不能操作均不算通过。

本轮先在电脑完成开发和构建，最后才接手机。不做触屏操控和虚拟摇杆。云存档、多盘游玩、画质优化、战斗与剧情修复、Switch 移植后置。初次启动可先验证画面；交互验收使用实体手柄。

**开发顺序**

1. **跑通繁中主菜单。** 亚洲版自带繁中资源。沿用 TW 词库和游戏字体，新增选项及缺数据提示也使用繁中，按上面的手柄和冷启动要求验收。
2. **优化。** 以真机记录为基线，检查启动耗时、内存峰值和帧耗时，回归主菜单及输入。
3. **简体中文适配。** 亚洲版没有原生简中包。保留原始数据，分别处理新增界面、游戏文本、字形和图片文字，不能只切换语言代码。检查缺字、排版和存档兼容性。
4. **Switch。** 完成前面三项后再评估移植，不在 iOS 跑通阶段分叉维护。

## 已有依据

- [x] Windows 工具链、单独 Asia 代码生成和编译通过。后续 Windows 测试一律使用 1280×720 窗口，关闭全屏和独占全屏。
- [x] 三盘 GOD/SVOD 共 118 块均可读，盘号正确，程序版本均匹配主线 Asia。配置声明 TW，默认 US。未验证实际字形和菜单。
- [x] 旧 iOS 版 209 个函数内挂接点有 178 个唯一候选。其余 31 个来自渲染改动，不能据此推算完成度。独立内存探针通过，不代表正式应用已具备所需签名权限或内存预算。

## 1. 验证构建前提

- [x] 主线 v1.6.0（7b17f92）和 ReXGlue 0.15.0：默认清单因缺少 assets/default.xex 失败。单独 Asia 清单生成 227 个文件，生成头中仅有 Asia，reblue_asia_recompiled 编译通过。无需 Global 输入。
- [x] 仅用程序入口时工具返回成功但着色器缓存为零。第一盘 pack/!necessity.ipk 中 152 个 .vso/.pso 文件对应 142 个不同编号，生成缓存与项目清单的编号集合相等。Asia 构建现在会拒绝缺项缓存。
- [x] Windows x64 Release 已启动，安装器报告 6049 个文件、缺失 0 个。D3D12 窗口内按回车进入主菜单，看到「新遊戲」和英文 config、exit，已看到语言设置页。返回及完整重启流程待复测。下一步优先验证 iOS 构建链和平台依赖。
- [ ] 在独立工作树复核 [旧 iOS 版](https://github.com/n-elnouby/re-bluedragon/blob/d75617ad7ccb855906d6859adcc6a58946fc2105/docs/IOS.md) 的 SDK（e331c22）、plume、MoltenVK 与 SDL 版本。验证旧工具能读单入口清单；不要直接套用主线双入口配置。
- [x] GitHub Actions 的 macos-15、Apple Silicon 和 Xcode 26.3 已通过主机测试和 iPhoneOS arm64 链接检查。
- [x] 本次开发签名描述文件未列出扩展虚拟地址和提高内存上限两项权限。安装已通过，能否满足游戏运行时的内存需求须依据真机启动日志判断。

**交付：** 两套工具的版本、最小输入、生成结果和第一条失败原因。主线若要求 Global，先记为主线限制，不据此要求补盘。

### Windows 复现

使用已加载 MSVC、Clang、CMake、Ninja、vcpkg 和 ReXGlue 0.15.0 的终端。将本地亚洲版入口放在 assets/asia/default.xex，着色器放在 assets/asia/shaders/。这些是构建输入，运行时的三盘数据需另行安装。不要提交 assets 或生成文件。

```sh
cmake --preset win-amd64-release -B out/build/win-asia -DREBLUE_ASIA_ONLY=ON -DREBLUE_PCH=OFF
cmake --build out/build/win-asia --target reblue -j 6
```

已预装依赖的本机在配置时另传 VCPKG_INSTALLED_DIR 并关闭 VCPKG_MANIFEST_INSTALL。默认 OFF 保留原双版本清单。SDK 按项目名读取清单，故单独用 reblue_asia_manifest.toml 和 out/asia/generated；升级 SDK 或变更 Asia 配置时同步核对两份清单。

## 2. 当前路线：主线 Asia + iOS 平台代码（A）

主线单 Asia 已实际进入菜单，可以沿用现成的渲染逻辑，先在主线接入 iOS，参考 d75617a 的平台设计。旧版未判定不可用。以下 B 路线调研仅在主线 SDK 适配受阻时恢复，不并行维护两个端口。

- [ ] 对照 c892ec0、49b0429、cf80af4，逐组填写 26 个分辨率、2 个缓冲区、3 个渲染调整点的用途、首次调用阶段、替代实现及证据。不能确认的标为未知，不按可删除处理。
- [ ] 优先核对盘读取、加载器、语言、标题菜单的 17 个候选点，检查调用参数与行为。另查 5 个未命名函数及 4 个同名异址项，避免仅凭名称迁移。
- [ ] **继续 B 的条件：** 旧工具链可复现，Asia 单入口能生成，首帧所需渲染逻辑有明确实现且无须整体更换 SDK。记录依据后再开始完整构建。
- [ ] **转 A 的条件：** 旧端必须整体升级 SDK 或重做渲染主路径。改以 7b17f92 为底，按内存与协程、UIKit 窗口、图形呈现、动态库打包的顺序接入 iOS。若两条路线都缺共同输入或构建环境，先解决共同阻塞，不反复切换。

## 3. 电脑端跑通菜单

- [ ] 在选定版本做一次干净构建，记录依赖版本、构建命令和产物。使用独立数据目录，保留三盘原件。验证资源加载和语言选择，显式选 TW。
- [ ] 记录启动节点：数据挂载 → Asia 入口 → 图形初始化 → 首帧 → 字体加载 → 菜单响应。失败时保留最后成功节点、首条错误和复现步骤。
- [ ] 在桌面端完整走一遍菜单验收动作，检查缺字、乱码和错误语言回退。重启复测。桌面通过只证明通用逻辑，不代替 Metal 和手机内存验证。

## 4. 构建 iOS 候选包（仍不接手机）

**体验要求：** 私人完整版安装后点图标直接启动，不弹桌面安装器，不选择三张盘，不手工搬文件，不在首次启动复制整套数据。仅开发小包允许手工导入。

- [x] Windows 主机构建目标 `cmake --build out/build/win-asia --target reblue_ios_inputs` 通过。保留 out/asia/generated 目录，REBLUE_IOS_INPUTS 指向主机构建目录下的 generated（缓存及 21 个 SPIR-V 头）。只在本地使用，不提交生成文件。
- [x] [Windows 生成与预检命令](../DEVELOPMENT.md#在-windows-准备-ios-输入) 在真实亚洲版目录通过。246 个编译输入在本地完成打包、加密、解密和解包验证；本地游戏数据共 6049 个待装入文件。
- [x] 已写入默认内置模式：REBLUE_IOS_GAME_DIR 指向已安装的 game 目录。Windows CMake 配置测试核对了 6049 个资源的目标相对路径，不含安装标记、存档或配置。仅调试时设置 REBLUE_IOS_EXTERNAL_GAME=ON，从 Documents/game 读取。切换模式使用独立的全新构建目录。
- [x] 已实现繁中默认值、缺文件提示、独立可写目录和跳过桌面向导。Windows 检查通过：真实数据、空文件、缺目录、繁中包检测，以及两处启动代码的 iOS 条件分支语法检查。
- [x] Windows 和 macOS 已通过 [9 项独立测试](../tests/CMakeLists.txt)，覆盖存储、繁中资源和打包目录。提交前运行 `cmake -P tests/run.cmake`。
- [x] [iPhoneOS 链接检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52421129961) 已用 Xcode 编译 UIKit、Metal、文件系统桥接，确认主程序与内嵌 SDL 的 arm64 设备架构、动态库名称和路径。检查程序只依赖 SDK 头文件，未运行游戏。
- [x] [Plume 和 MoltenVK 设备链接检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52422298869) 已通过，包含真实 Vulkan 后端和 MoltenVK 1.4.2 动态框架。尚未运行图形初始化。
- [x] [ReXGlue 0.15 基础库](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52424487984) 已从源码构建，并嵌入 iPhoneOS arm64 测试包。Apple Silicon 上实际验证了协程往返与恢复、时钟和手柄绑定解析。绑定解析不验证蓝牙手柄实操。
- [x] Linux x86_64 已从补丁源码构建 rexbase、rexppc 和 rexkernel，运行 [内核测试](../tests/rex-platform/memory.cpp)。4 KiB 主机页下的共享视图双向写读、MMIO 保护、相邻页释放、析构重建均通过。
- [x] [Apple Silicon 16 KiB 页与内核链接](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52437318064) 已通过。主机实际运行 iOS 的匿名映射和 vm_remap，设备目标验证了 arm64、内核链接、动态库嵌入及依赖路径。
- [x] Linux 已在测试程序中动态加载 SDL UI 和输入驱动，验证虚拟手柄菜单按键、断连与重连。
- [x] [苹果主机 SDL 驱动与设备包检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52438524798) 已通过。主机使用 dummy 视频后端和虚拟手柄。设备包已核对 UIKit 启动入口、UI 和 HID 模块及两个 SDL 驱动的接口导出。真机窗口、Metal 画面和实体手柄留到第 5 节验收。
- [x] Linux 通过 [TitleApp 初始化和退出测试](../tests/rex-platform/runtime.cpp)，已接入文件系统、XAM、XBDM、音频及 SDL 音频驱动、图形系统和应用库。离屏测试验证临时数据目录只读、音频回调和帧计数，未执行游戏代码。
- [x] [第 12 次检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52441452309) 已通过。Apple Silicon 的 17 项测试包含 TitleApp 初始化和退出，iPhoneOS arm64 已验证 14 个 SDK 动态库、11 个模块入口和依赖。主机只测离屏窗口和静音帧。
- [x] 在根 CMake 工程接入已测试的运行库，补齐应用使用的 rex::sdk、静态 rexxenos 和 SDK 构建函数。Linux 主机通过应用源码与临时链接桩的链接检查。
- [x] [第 14 次检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52460242938) 使用 [无本体测试输入](../tests/ios-link/create_link_test_inputs.py) 完成根工程的 iPhoneOS arm64 链接，应用资源布局和内嵌依赖检查通过。占位包不能运行游戏。
- [x] 系统设置有关闭、一般、详细三档日志。每次冷启动及游戏内重启自动清空上次的诊断日志。Linux 主机验证分片、关闭时清理、连续重启不回放和异常链接保护。使用说明见 [手机日志](../DEVELOPMENT.md#在手机上排查启动问题)。
- [x] [第 17 次检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52525384010) 在共用构建脚本下通过 14 项基础测试、15 项 SDK 测试和占位包链接。合包功能仅用合成文件验证。
- [x] [草稿附件预检](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52531261207) 已用公开样本验证下载和清理。手动启动[真实构建](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52533219525)已通过附件授权，但 GitHub 报告 ARM 机位不足，编译未开始。见[排查顺序](../DEVELOPMENT.md#无-mac-时的手动构建)。
- [x] [标准 Intel Mac](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52536494078) 已用 Xcode 26.3 交叉编译占位 iPhoneOS arm64 程序，验证动态库和加载路径。此机型不能代替 Apple Silicon 的内核和内存运行测试。
- [x] 使用真实的主机生成源码、着色器缓存和 SPIR-V 头在 [Intel Mac 构建 iPhoneOS arm64 程序](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52541057098)。程序、SDL、MoltenVK 和 14 个 SDK 动态库已检查架构、平台和加载路径。
- [x] Windows 合入 6049 个文件，完整未签名 IPA 为 11.48 GiB。逐项比对文件路径和大小，全部 CRC、ZIP64 目录与繁中区域设置通过。未包含安装标记。
- [x] Windows 端 iLoader 2.4.8 能读取完整 ZIP64 包。签名资源清单覆盖 6049 个游戏文件。当前描述文件未列出扩展虚拟地址和提高内存上限，实机已启动，内存峰值待测。
- [x] 合成数据触发 ZIP64 目录偏移，读回资源并核对 CRC 和主程序执行位；拒绝丢失执行位的程序包。此测试不验证签名工具对大包的支持。
- [x] 已核对内置 game 布局与签名资源摘要。首次传输后 iOS 复制暂存包时空间不足（Code=28）；清理空间后完整包安装成功，暂存副本已释放，可用空间净减少约 11.6 GiB。详见[安装前检查](../DEVELOPMENT.md#windows-安装前检查)。
- [x] 实机日志确认虚拟内存映射、内置数据检查和存档挂载。已从应用共享目录导出日志。
- [ ] 实测存档读写，检查首次启动前后空间变化，确认不再复制内置数据。
- [x] 在 iOS 包声明 iPhone 和 iPad 两类设备，按设备分别配置[主屏、搜索和设置图标](../DEVELOPMENT.md#iphone-与-ipad-图标)。
- [x] 本机给此前的画面对照包加入私人图标。读回 10 张 PNG 逐像素核对，通过整包 CRC 检查；尚未签名或安装到 iPad。

## 中文界面检查（适配后、真机验收前）

- [x] 补齐 [界面词表](../res/embed/localization.toml) 的繁中条目，接入目录警告、安装错误和绘图错误。Linux 主机用实际加载器检查 597 个基准键、格式参数、词库引用、用户覆盖及语言切换。标题新增行沿用游戏文字绘制，实际显示待验。
- [ ] 在未创建用户配置时验证首次启动即能看懂中文提示。检查缺字、截断、占位符及英文回退；产品名和按键名可保留。游戏内启用 TW 不等于启动器已汉化。

## 5. 最后一次集中真机验收

- [ ] 在 iPhone、iPad 检查主屏、搜索、设置中的图标，并确认 iPad 双向横屏启动、菜单及加载圈布局正常，无 iPhone 兼容模式缩放。

- [x] 完整候选包 1.6.0 已安装，重启后确认应用仍已注册、开发者模式开启。首次点图标提示需要信任开发者，不能据此判定游戏已运行。
- [x] 信任后应用成功启动，无需导入数据。首条日志到提交首帧约 2.02 秒，约 7.02 秒进入 TW 主菜单状态。重开后的录屏确认进入 3D 场景。
- [x] [着色器离线对照](../DEVELOPMENT.md#ios-场景颜色与透明度异常)复现 14 个普通贴图数组被误译为深度图；两组候选方案均消除误译。
- [x] 为 iOS 单独生成 `shader_cache_ios.cpp`。主机检查拦截旧缓存，实际新缓存的 142 个模块通过；86 个片元程序用原版翻译器验证，误译从 14 个降为 0 个。桌面缓存未改。
- [x] 修正提交的[苹果占位链接检查](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52950090352)通过。另在本机用旧未签名程序和新缓存合成对照包，读回确认缓存、程序指令及游戏文件。详见[交接记录](../DEVELOPMENT.md#进度记录)。
- [x] 2026-12-31 开场画面复测：手机暂存的主程序和签名清单与本机修正包一致，用户在 iPhone 上确认画面恢复正常。见[验证范围](../DEVELOPMENT.md#进度记录)。
- [x] 记录首组可操作场景反馈：1080p、上限 60 FPS 后明显更流畅，未跑满 60 FPS。
- [x] 修正加载圈在切回 16:9 时保留宽屏偏移的问题。主机测试覆盖横纵坐标归位和重复显示。
- [ ] 真机同次启动从自动宽屏切到 1080p，再加载场景，检查左下角圆环完整、其他界面位置不变。
- [ ] [同场景对照 1080p 和 720p](../DEVELOPMENT.md#iphone-帧率复测)，记录实际帧率和 CPU、GPU 耗时，再决定手机默认画质。
- [ ] 用正式重建包回归人物颜色、栅栏遮挡、地面纹理和阴影，记录可见首帧时间和峰值内存。
- [x] iOS 启动时将配置锁指向沙盒临时目录，保留原用户配置路径。新增[保存后重读检查](../DEVELOPMENT.md#ios-画面设置保存)。
- [x] [Apple Silicon 回归](https://github.com/suibianwanwan1225/reblue-ios-asia/actions/runs/52961589883)通过加载圈归位、配置落盘与重读测试，iPhoneOS arm64 占位程序链接成功。
- [ ] 真机选择 1920×1080 和 60 帧上限，点「儲存設定」并确认保留。直接从多任务界面划掉应用，冷启动后不再点「套用」，检查两个选项和配置写入日志。
- [ ] 独立复查一次黑屏退回桌面。保留同轮应用日志和对应系统诊断，区分主动退出、异常终止和系统回收。
- [ ] 连接实体手柄，执行开头的两次冷启动验收，记录菜单操作和输入结果。
- [ ] 在 iPhone 和 iPad 上确认系统设置、日志轮换、文件导出和重启自动清理。每次重新启动前先导出本轮日志，重启后核对旧记录已清除、存档未受影响。切换前后台应保留当前日志。
- [ ] 有手柄后补测连接、断连、重连、方向、确认、返回、肩键和摇杆。优先用 SDL 标准映射，仅修正实测差异。
- [ ] 若失败，按启动节点定位到签名、内存、文件、渲染或输入，回电脑修复后再上机。通过后再规划进入新游戏和存档测试。

## 仓库约定

在个人公开仓库 origin 的 dev/ios-asia 维护计划和改动。每阶段同步更新 [开发文档](../DEVELOPMENT.md)，提交可复现的脚本、源码或结论，并以实测结果勾选清单。游戏文件、生成的游戏内容、构建产物、原始设备日志及签名材料留在版本控制外。不向上游推送。
