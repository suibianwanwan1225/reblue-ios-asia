# ReXGlue 0.15.0 / iPhoneOS arm64

基于官方 v0.15.0（0a5135fadf3befbf7782a7417cef68c730c5b443）。在独立源码目录用
`git apply --check`、`git apply` 应用 ios-base.patch。测试脚本只处理 out/ 下的副本。

- 保留 SDK 自己的 src/base/CMakeLists.txt。REXGLUE_BASE_ONLY 只缩小依赖和目标范围，
  不替代内核或完整运行库。测试关闭 Tracy，保留初始化和退出所需的 perf/counter.cpp。
  iOS 静态编译探测不检查链接，需明确使用系统 libiconv。
- ARM64 协程切换沿用 [旧版实现](https://github.com/n-elnouby/rexglue-sdk/blob/e331c22f4815d12ebfad4aaac6e0f95e2ac3e6ee/src/core/fiber_posix.cpp)，
  接入新版 rex::platform::Fiber。仅在 Apple Silicon 主机测试中显式选择同一后端。
- iOS 内存区域查询使用 vm_region_64。应用采用预编译代码，不申请 JIT，
  不支持启动另一个进程。完整客机地址映射另由内核负责，尚未验证。

SDK 与旧版代码的许可见 [LICENSE](LICENSE)。
