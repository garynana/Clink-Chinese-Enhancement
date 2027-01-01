# Clink 中文候选增强（实验版）

为 Clink 简体中文全拼及原生 12-Key 九键提供补充候选。在手机真机验证前仍属实验版，不保证九键或上下文联想一定生效。不是 Clink 官方插件，不重写原生输入法引擎，也不包含微信输入法词库。

## 通过仓库安装（iOS）

1. Clink → General（通用）→ Repositories（仓库），添加本 GitHub 仓库的 **owner/repository**（使用当前仓库主页地址中 github.com/ 后的两段）。
2. Plugins（插件）→ Library / Community → 找到「中文候选增强（实验）」，下载。
3. 确认 Clink Pro、键盘插件总开关及 Typing data 访问。默认关闭候选增强、九键数字、联想、学习、诊断。建议先启用“仅计数诊断”，分别测试简体 QWERTY 和 12-Key，查看全拼/数字/其他回调有无增长，再决定是否启用增强。
4. 如果仓库导入未生效，在 Releases 最新发布下载唯一的 .clinkplugin 文件，使用 Clink → Plugins → Import file 手动安装。

详细操作、诊断步骤、限制及隐私说明请读 [README.zh-CN.md](README.zh-CN.md)。

## 开发与发布

仅需 Python 3，无外部依赖：

```bash
python tools/build-manifest.py --repository owner/repository
```

该命令构建 `build/local-chinese-candidate-enhance.clinkplugin`、生成 SHA-256/字节数校验的 `manifest.json`、运行模拟测试。CI 在 main 分支发布同一份已测试的文件与 manifest 至内容寻址的不可变 release，GitHub latest 指向最新版。PR 只校验，不发布。更新词表请编辑 lexicon.tsv，更新核心请编辑 plugin_core.py，修改版本请更新 build.py 中的 version；保持插件 ID 不变。

构建不会创建 GitHub 仓库、访问第三方词库或收集使用者的输入。发布仅发生在 GitHub Actions 的 main 分支工作流。构建产物和 manifest 为自动生成，不手工维护。

官方接口：[Plugins](https://www.anti.ltd/docs/clink/reference/plugins) · [PyMini](https://www.anti.ltd/docs/clink/reference/pymini) · [Repositories](https://www.anti.ltd/docs/clink/reference/repositories) · [官方插件仓库格式](https://github.com/anti-ltd/clink-plugins)

## 许可与隐私

[MIT License](LICENSE) 仅适用本仓库的原创代码、人工整理词表和文档。无第三方键盘资源、私密输入或其他用户数据。插件无网络权限；学习和诊断默认关闭，开启后也只保存有限的固定词条 ID 命中次数与分类计数。
