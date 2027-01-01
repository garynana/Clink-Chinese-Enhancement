# Clink 中文候选增强 0.7.0（实验版）

> V0.7 is a count-only diagnostic on the V0.6 compatibility baseline. Input hooks count entry before field/language filtering, plus block reasons. No raw word, key, language identifier, or sensitive field contents are saved; matching, language allowlist, and safety rules are unchanged. A new Apple Notes body is the supported test. Actual callback delivery needs a phone test.

> V0.6 compatibility rollback (retained in V0.7): the V0.5 real-device test produced no grouped-key events or nonempty suggestion callbacks. Root cause is unconfirmed; V0.7 restores the V0.3 dictionary and hot-path code, 649 words, and clears incompatible learned IDs when opening a field. V0.5 expanded AOSP data remain in its historical release; not used by this build. Native ordering is unchanged; real-device verification is still needed.
 
**目的**：尽量改善日常中文全拼、预测九键候选和简单联想。它是 Clink 插件，不是微信输入法词库，不替换 Clink 闭源解码器，不提供完整智能组句。

## V0.7 原生九键实码适配修正（实验）

V0.2 真机确认原生九键会发整组按键事件，但候选钩子得到的 Latin 字串常只是猜测片段。本版将实码回查独立于猜读音长度：在一个由原生字段/完词/选词边界启动的组字事务中，只累计明确整组或数字键事件；当非空候选回调出现时，完整真实实码精确查表，绝不按猜读音截断尾部。空回调不回查挂起实码。若没有可靠实码，仍使用同数字码反查猜测拼音；不同码不硬猜。

请更新至 0.7.0，保持原生简体拼音12-Key，开启增强+原生九键适配+纯计数诊断（上下文/学习暂关，其他候选插件关），重新打开空白便笺，分别按完整九键码 934946（微信）、7487832（输入法）、64426（你好），每词点候选或清空后再测下一词。

新增诊断：
- 实码入队、当前长度、最长、实码检索和命中：确认整组事件是否真正累计和被查表。
- 未就绪/键位拦截：识别事务或布局/字母平面限制；源切换：不混用不同事件来源。
- 挂起期间的空回调、字母回调、短读音：观察运行时派发顺序及片段占比。
- 字段、完词、选词、退格、关闭、语言、清空：确定物理码何时被真机生命周期事件重置。

连续相同分组是合法九键输入，不按键值去重；重复的候选回调不会追加码。退格只删一个已累计的实码；提交、切换、关闭清空；无任何键序日志或联网。17 项候选插件模拟测试通过，包括 75 次回调（36 空、39 Latin）/23 次整组事件、错误的猜读音片段和尾部不完整保护；Z9LAB 11 项原测试通过且独立包字节不变。尚未验证 iOS 真实回调顺序及 UI 候选展示。


## 安装 / 开关
1. 在 iPhone 的“文件”里保存并打开 `chinese-candidate-enhance-v0.7.0.clinkplugin`。也可进入 Clink > Plugins > Import file 选择该文件。
2. 此插件需要 Clink Pro；查看权限后，启用插件与 Keyboard 插件总开关。建议手动允许 Typing data（输入数据），并在希望保存开关或计数时允许 Remember state（保存状态）。本插件没有声明网络域名，不需要网络、剪贴板或内容发送权限。
3. 先开启“仅计数诊断”，主开关保持关闭；切到简体中文，用普通聊天文本框分别输入全拼与 12-Key 九键后，切换回 Clink 插件设置查看计数。
4. 确定“全拼”或“数字”计数增加后，开启“启用候选增强”。如果九键显示为数字，才打开“九键数字模式”；如显示全拼，保持数字模式关闭即可尝试。只在已确认的原生九键布局与字母键盘平面下处理 4–30 位 2–9 数字，不处理普通数字/符号页。
5. 可选：“上下文联想”只在建议回调为空读音时查看光标前的最后 10 字符并提供预设短语；“学习”只记录已内置的短语的数字 ID 和点击次数。它们默认关闭，不记录用户自定义词、文本、键序或历史；关闭学习或诊断会清除对应记录。
6. 停用插件或主开关可恢复原生候选。若不需要，请从已安装插件中移除；原有语言包、键位及皮肤不会被修改。

## 真机验收（请先用空白测试输入框）
建议先关闭其他自定义候选插件，只测试下列示例，不要用聊天里的私人内容：
- 全拼 `weixinshurufa`：微信输入法
- 全拼 `jiejuewenti`：解决问题
- 全拼 `yetaiboli`：液态玻璃
- 全拼 `woxiangyao`：我想要
- 全拼 `zhenjiceshi`：真机测试
- 九键 `64426`（nihao）：你好
- 九键 `54358393684`（jiejuewenti）：以实际手机按键组合为准（下面附准确编码）
- 候选测试：观察插件开关前后附加候选，手动点击候选并确认能上屏、原生候选仍然在其后。此插件每次最多增加一个精确匹配的候选，不屏蔽原生词。
- 关闭增强主开关后，候选应完全恢复原生行为。
- 切换到英文、网址、搜索、邮箱、数字、电话、密码输入框，应没有任何增强或计数。
- 诊断不留读音内容，仅统计 hook 调用中空、全拼字母、数字、其他和命中次数；若九键输入后只增长“其他”或没有增长，不能据此伪装算法为九键支持。若收到的是逐键首字母，插件也不会擅自猜测成 T9。
- “上下文联想”试验：输入并提交“我觉得”，若 app 调用空读音建议，可能补充“可以”。没有出现则说明当前运行路径未给插件空建议的机会，不会破坏原生联想。

## 原理
全拼读音使用去空格、撇号和大小写后的严格匹配，不做任意前缀扩张。T9 候选表由同一份全拼表按标准数字编码构建，只加入一个候选以减少挤占。默认不延伸个人信息、不自动改字、不调用输入、纠错或原生设置修改。原生候选机制负责未命中及连续整句的转换。保留原生候选是官方插件接口的语义，实际顺序和上屏仍需 Clink 真机确认。

内置词表为人工原创整理的 649 条常见短语/词，涵盖生活沟通、工作、输入法与项目术语；不是完整语言模型，也不冒充微信、搜狗或第三方词库。统计学习只基于目录中的静态词条索引，最高 200 个词条，每个最多计 30 次。

## 官方依据
- [Clink Plugins](https://www.anti.ltd/docs/clink/reference/plugins)：suggestions() 向候选栏前部增加候选；on_suggestion() 仅在用户点选后触发；on_field() 报告字段类型；setting("language") 与 context() 可用于检查语言和键盘状态，Typing data 授权决定输入内容是否可用。
- [PyMini](https://www.anti.ltd/docs/clink/reference/pymini)：限制在 Python 子集内，脚本单次调用有步骤额度，禁止任意文件、进程或网络访问。
- [官方插件仓库](https://github.com/anti-ltd/clink-plugins)：使用官方约定 JSON 元数据与 source 字段，未请求网络能力。
- [Clink 中文语言及 T9](https://www.anti.ltd/docs/clink/languages)：Clink 原生中文候选、九键组字与左列读音筛选；本插件不能替换这一过程。
- [Clink 文件类型](https://www.anti.ltd/docs/clink/reference/formats)：较新的导出采用保护打包，官方仍支持旧版普通 JSON 文件导入，本文件为按公开规范生成的普通 JSON。

## 社区项目对照
[brandyblacktea/clink-chinese-ime](https://github.com/brandyblacktea/clink-chinese-ime) 采用社区 CIME 语言包，宣称 117k 读音与约 80k 词。它面向全拼，不能据此推断九键有效。
[der035/clink-xiaohe-lexicon](https://github.com/der035/clink-xiaohe-lexicon) 2026-12-24 真机验证原生全拼 CIME 路径可读、当时小鹤双拼未读。这次不复制两套词表或代码，也不整库替换。
 
## 源码及复建（Windows / macOS / Linux）
- `lexicon.tsv`：自制词表，音节用空格分隔，词条用 | 分隔。
- `plugin_core.py`：运行时钩子脚本（PyMini 兼容子集）。
- `build.py`：用本地 Python 3 生成索引、源码与 .clinkplugin，完全离线，无 pip 依赖。
- `plugin_generated.py`：生成后的完整源码，可在 Clink 插件编辑器查看。
- `test_plugin.py`：本地模拟 host，与 Clink 真机不同。运行 `python build.py` 再 `python test_plugin.py`。
 
本地测试验证了精确匹配、索引一致性、默认关闭、严格场景隔离、诊断无输入日志、学习只存数字 ID、上下文及 T9 opt-in、文件大小和免网络约束。尚未实测 iOS Clink 导入、PyMini 实际解释执行和候选栏表现。
