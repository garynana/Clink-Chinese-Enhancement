# Clink 中文增强（实验版）

> V0.7 is a count-only diagnostic on the V0.6 compatibility baseline. Input hooks count entry before field/language filtering, plus block reasons. No raw word, key, language identifier, or sensitive field contents are saved; matching, language allowlist, and safety rules are unchanged. A new Apple Notes body is the supported test. Actual callback delivery needs a phone test.

> V0.6 compatibility rollback (retained in V0.7): the V0.5 real-device test produced no grouped-key events or nonempty suggestion callbacks. Root cause is unconfirmed; V0.7 restores the V0.3 dictionary and hot-path code, 649 words, and clears incompatible learned IDs when opening a field. V0.5 expanded AOSP data remain in its historical release; not used by this build. Native ordering is unchanged; real-device verification is still needed.

包含两项彼此独立、默认关闭的插件。不是 Clink 官方插件，不重写原生输入法引擎，也不包含微信输入法词库。

| 插件 | 作用 |
| --- | --- |
| 中文候选增强（实验） | V0.7.0 原生候选增强：独立完整整组实码查表、同码反查及派发诊断，旧版本 Release 保留 |
| 三列九键 · 独立候选（实验） | 独立三列九键布局＋标记折叠＋完整读音候选，不调用原生 T9；需单独开启及布局校准 |

新三列九键安装及真机测试说明见 [README.zh9.md](README.zh9.md)。旧候选插件说明见 [README.zh-CN.md](README.zh-CN.md)。

## 通过仓库安装（iOS）

1. Clink → General（通用）→ Repositories（仓库），添加本 GitHub 仓库的 **owner/repository**（使用当前仓库主页地址中 github.com/ 后的两段）。
2. Plugins（插件）→ Library / Community → 根据用途选择「中文候选增强（实验）」或「三列九键 · 独立候选（实验）」并下载。
3. 确认 Clink Pro、键盘插件总开关及 Typing data 访问。默认关闭候选增强、九键数字、联想、学习、诊断。建议先启用“仅计数诊断”，分别测试简体 QWERTY 和 12-Key，查看全拼/数字/其他回调有无增长，再决定是否启用增强。
4. 如果仓库导入未生效，在 Releases 最新发布下载目标 .clinkplugin 文件，使用 Clink → Plugins → Import file 手动安装。

详细操作、诊断步骤、限制及隐私说明请读 [README.zh-CN.md](README.zh-CN.md)。

## 开发与发布

仅需 Python 3，无外部依赖：

```bash
python tools/build-manifest.py --repository owner/repository
```

该命令构建两个独立插件、生成 SHA-256/字节数校验的 `manifest.json`、运行模拟测试。CI 在 main 分支发布同一份已测试的文件与 manifest 至内容寻址的不可变 release，GitHub latest 指向最新版。PR 只校验，不发布。原插件请编辑 lexicon.tsv、plugin_core.py、build.py；独立九键请编辑 t9_lexicon.tsv、t9_core.py、build_t9.py。更新时保持各自插件 ID 不变。

构建不会创建 GitHub 仓库、访问第三方词库或收集使用者的输入。发布仅发生在 GitHub Actions 的 main 分支工作流。构建产物和 manifest 为自动生成，不手工维护。

官方接口：[Plugins](https://www.anti.ltd/docs/clink/reference/plugins) · [PyMini](https://www.anti.ltd/docs/clink/reference/pymini) · [Repositories](https://www.anti.ltd/docs/clink/reference/repositories) · [官方插件仓库格式](https://github.com/anti-ltd/clink-plugins)

## 许可与隐私

[MIT License](LICENSE) 仅适用本仓库的原创代码、人工整理词表和文档。无第三方键盘资源、私密输入或其他用户数据。插件无网络权限；参考来源与未复用声明见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)。学习和诊断默认关闭，开启后也只保存有限的固定词条 ID 命中次数与分类计数。
