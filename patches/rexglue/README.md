# ReXGlue 0.15.0 / iPhoneOS arm64

基于官方 v0.15.0（0a5135fadf3befbf7782a7417cef68c730c5b443）。在独立、干净的 SDK
源码目录依次用 `git apply --check`、`git apply` 应用 [ios-runtime.patch](ios-runtime.patch)。
[设备检查脚本](../../tests/ios-link/build.sh) 自动准备 out/ 下的副本。旧版 ios-base.patch
已包含在新补丁中，升级时另备干净副本，不要叠加应用。

- `REXGLUE_KERNEL_ONLY` 沿用 SDK 的 rexbase、rexppc、rexkernel 目标及其依赖，
  跳过桌面工具和其他运行库。测试关闭 Tracy，保留初始化和退出所需的 perf/counter.cpp。
  iOS 静态编译探测不检查链接，需明确使用系统 libiconv。
- ARM64 协程沿用 [旧版实现](https://github.com/n-elnouby/rexglue-sdk/blob/e331c22f4815d12ebfad4aaac6e0f95e2ac3e6ee/src/core/fiber_posix.cpp)，
  接入新版 rex::platform::Fiber。iOS 用 vm_region_64 查询保护属性，不申请 JIT，不启动子进程。
- 内核参考 [旧版内存映射](https://github.com/n-elnouby/rexglue-sdk/blob/e331c22f4815d12ebfad4aaac6e0f95e2ac3e6ee/src/system/xmemory.cpp)，
  按 0.15 的 kViewRanges 预留连续 4.5 GiB 虚拟地址。先建匿名共享主视图，再由 vm_remap
  建别名。E 区对齐到物理起点，0x1000 偏移由 SDK 的 GuestPtr 加入一次。中途失败释放整段，
  正常析构按视图解除映射，独立于共享文件句柄。
- Apple Silicon 主机测试显式选择 `REX_TEST_IOS_FIBER` 和 `REX_TEST_IOS_MEMORY`，
  并要求实际页大小为 16 KiB。Linux 复用相同测试用例，运行原生后端。设备签名权限、
  实际内存预算和其余模块加载需单独验证。

SDK 与旧版代码的许可见 [LICENSE](LICENSE)。
