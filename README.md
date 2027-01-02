# Clink 中文增强（实验版）

**V0.10.0 大词库版**：2,255 个常用补充词，完整保留 V0.8 的 1,647 个词及原候选顺序，新增 608 个万象高频常用词。原生九键和全拼均支持精确读音。没有模糊纠错、自动替换、原生首选接管或一次校准界面。37 项主机模拟测试通过；真实 iOS/PyMini 与宿主候选展示仍待验证。

包含两项彼此独立、默认关闭的插件。不是 Clink 官方插件，不重写原生输入法引擎，也不包含微信输入法词库。

| 插件 | 作用 |
| --- | --- |
| 中文候选增强（实验） | V0.10.0 原生候选增强：独立完整整组实码查表、同码反查及派发诊断，旧版本 Release 保留 |
| 三列九键 · 独立候选（实验） | 独立三列九键布局＋标记折叠＋完整读音候选，不调用原生 T9；需单独开启及布局校准 |

新三列九键安装及真机测试说明见 [README.zh9.md](README.zh9.md)。旧候选插件说明见 [README.zh-CN.md](README.zh-CN.md)。

## 通过仓库安装（iOS）

1. Clink → General（通用）→ Repositories（仓库），添加本 GitHub 仓库的 **owner/repository**（使用当前仓库主页地址中 github.com/ 后的两段）。
2. Plugins（插件）→ Library / Community → 根据用途选择「中文候选增强（实验）」或「三列九键 · 独立候选（实验）」并下载。
3. 确认 Clink Pro、键盘插件总开关及 Typing data 访问。默认关闭候选增强、九键数字、联想、学习、诊断。开启候选增强；原生 12-Key 使用时再开启原生九键适配。上下文、学习与仅计数诊断按需自愿开启。
4. 如果仓库导入未生效，在 Releases 最新发布下载目标 .clinkplugin 文件，使用 Clink → Plugins → Import file 手动安装。

详细操作、诊断步骤、限制及隐私说明请读 [README.zh-CN.md](README.zh-CN.md)。

## 开发与发布

仅需 Python 3，无外部依赖：

```bash
python tools/build-manifest.py --repository owner/repository
```

该命令构建两个独立插件、生成 SHA-256/字节数校验的 `manifest.json`、运行模拟测试。CI 在 main 分支发布同一份已测试的文件与 manifest 至内容寻址的不可变 release，GitHub latest 指向最新版。PR 只校验，不发布。原插件请编辑 lexicon.tsv、plugin_core.py、build.py；独立九键请编辑 t9_lexicon.tsv、t9_core.py、build_t9.py。更新时保持各自插件 ID 不变。

构建不会创建 GitHub 仓库、联网下载词库或收集使用者的输入。发布仅发生在 GitHub Actions 的 main 分支工作流。构建产物和 manifest 为自动生成，不手工维护。

官方接口：[Plugins](https://www.anti.ltd/docs/clink/reference/plugins) · [PyMini](https://www.anti.ltd/docs/clink/reference/pymini) · [Repositories](https://www.anti.ltd/docs/clink/reference/repositories) · [官方插件仓库格式](https://github.com/anti-ltd/clink-plugins)

## 许可与隐私

[MIT License](LICENSE) 仅适用本仓库的原创代码、人工整理词表和文档。AOSP 派生词表遵循 Apache-2.0（见 [来源及署名](AOSP-SOURCE.md)），万象新增词表遵循 CC BY 4.0（见 [万象来源及署名](WANXIANG-SOURCE.md)）；不含专有输入法、私密输入或其他用户数据。插件无网络权限；参考来源与未复用声明见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)。学习和诊断默认关闭，开启后也只保存有限的固定词条 ID 命中次数与分类计数。
