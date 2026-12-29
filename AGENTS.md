# 本分支的开发约定

接手先读 [DEVELOPMENT.md](DEVELOPMENT.md) 和 [验收计划](docs/IOS_ASIA_PLAN.md)。

- 优先复用现有实现。应用逻辑按模块放在 src/，构建规则放在 cmake/，测试放在 tests/。测试调用生产代码，不复制一套待测逻辑。构建输出放在 out/。
- 每次提交前运行 `cmake -P tests/run.cmake` 和 `git diff --cached --check`。修改平台、打包或输入逻辑时补上对应的回归用例。测试失败先定位原因，不把未验证的结果写成通过。
- 影响苹果平台时另跑 [iOS 链接检查](.github/workflows/ios-platform.yml)，明确区分主机测试、设备目标编译和真机运行。Windows 只在 1280×720 窗口测试。
- 每个可验收改动拆成独立提交，同步维护开发文档和进度。个人开发远端为 origin，分支为 dev/ios-asia。不要提交游戏数据、生成代码、设备原始日志和签名材料。
