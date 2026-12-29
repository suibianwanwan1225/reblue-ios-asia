# ReXGlue 0.15.0 / iPhoneOS arm64

基于官方 v0.15.0（0a5135fadf3befbf7782a7417cef68c730c5b443）。在独立、干净的 SDK
源码目录依次用 `git apply --check`、`git apply` 应用 [ios-runtime.patch](ios-runtime.patch)。
[设备检查脚本](../../tests/ios-link/build.sh) 自动准备 out/ 下的副本。旧版 ios-base.patch
已包含在新补丁中，升级时另备干净副本，不要叠加应用。

- `REXGLUE_PLATFORM_ONLY` 沿用 SDK 的 rexbase、rexppc、rexkernel 目标及其依赖，
  已提供 SDL3::SDL3 时也构建 [TitleApp 运行库](../../cmake/rex_runtime.cmake) 和静态 rexxenos，需初始化 libmspack 子模块。
  [共用配置](../../cmake/build_rexglue_runtime.cmake) 启用 rex::sdk 和 SDK 的工程函数。正式设备目标使用 NO_COPY，
  仅从主机导入生成文件，不运行桌面工具，也不复制 macOS Vulkan 加载器。
  跳过桌面工具和 Xenos 驱动，保留应用初始化所需的 rexgpu。测试关闭 Tracy，保留初始化和退出所需的 perf/counter.cpp。
  iOS 静态编译探测不检查链接，需明确使用系统 libiconv。
- ARM64 协程沿用 [旧版实现](https://github.com/n-elnouby/rexglue-sdk/blob/e331c22f4815d12ebfad4aaac6e0f95e2ac3e6ee/src/core/fiber_posix.cpp)，
  接入新版 rex::platform::Fiber。iOS 用 vm_region_64 查询保护属性，不申请 JIT，不启动子进程。
- 内核参考 [旧版内存映射](https://github.com/n-elnouby/rexglue-sdk/blob/e331c22f4815d12ebfad4aaac6e0f95e2ac3e6ee/src/system/xmemory.cpp)，
  按 0.15 的 kViewRanges 预留连续 4.5 GiB 虚拟地址。先建匿名共享主视图，再由 vm_remap
  建别名。E 区对齐到物理起点，0x1000 偏移由 SDK 的 GuestPtr 加入一次。中途失败释放整段，
  正常析构按视图解除映射，独立于共享文件句柄。
- Apple Silicon 主机测试显式选择 `REX_TEST_IOS_FIBER` 和 `REX_TEST_IOS_MEMORY`，
  并要求实际页大小为 16 KiB。Linux 复用相同测试用例，运行原生后端。设备签名权限、
  实际内存预算和真机模块加载需单独验证。
- iOS 使用 SDL_main 入口和 uikit 视频后端。SDL 窗口拥有 Metal 视图，首次获取原生窗口时创建，
  关闭前销毁。主机用 dummy 视频后端和 SDL 虚拟手柄验证动态模块加载及按键事件。
  TitleApp 测试改用 offscreen 视频和 dummy 音频，SDK 会把 dummy 视频判定为没有显示器。
  设备检查另验 SDL_RunApp 和 rexapp 导入、模块入口、架构和依赖名，不在 CI 运行 UIKit。
- 日志器增加 `log.file_parts`，默认 0，保留原有行为。设置绝对路径、至少两片且每片预算
  至少 1 KiB 时，spdlog 在启动和写满时轮换，崩溃输出跟随当前文件。常规单条最多为
  64 KiB 与单片预算两者中的较小值。iOS 通过 [应用配置](../../src/platform/ios_diagnostics.cpp)
  锁定 8 片共 32 MiB。冷启动时应用先清理上次的分片，游戏内重启则用 `Logger::RestartFile`
  关闭旧文件和崩溃描述符，清空回放缓存，再由应用检查并清理分片。清理失败时不重新打开文件。
  切换 SDK 补丁版本时需在干净的 v0.15.0 上重新应用。

SDK 与旧版代码的许可见 [LICENSE](LICENSE)。
