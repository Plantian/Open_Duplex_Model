# Skydive / GPT-Live：流式双工视听 Agent

目标：持续接收语音、视频和文字，在说话与执行任务时继续感知；用户可以打断、补充、改口，Agent 能更新任务、处理后台结果并完成操作。参考 **GPT-Live-1.2 与 Skydive**，主任务基准采用 **DuplexWorld-Omni**。

**资料范围：2026-01-01 至 2026-12-21 发布的新模型、系统实现、数据和基准版本。** 按具体版本及功能的发布时间筛选；旧仓库今年新增的实现可以保留，例如 MiniCPM-o 4.5、Pipecat 的 `LLMWithBackend`、FDB v3 和 τ³ 的语音模块。一次今年的维护提交不能把旧模型算成新工作。

## 目录与阅读重点

| 目录 | 优先材料 | 要回答的问题 |
| --- | --- | --- |
| [code](code/README.md) | Gander、Realtime-Venus、Sage-Interaction；AmphionLive、Open Skydive | 流式输入、双工控制、异步委托和桌面执行怎样连接？有哪些训练代码？ |
| [dataset](dataset/README.md) | EmiliaDuplex、DuplexWorld-Omni 记录、VideoFDB、FDB v3 | 哪些能训练双工与委托，哪些只用于评测？媒体、动作和修订怎样对齐？ |
| [benchmark](benchmark/README.md) | DuplexWorld-Omni；OmniInteract、Omni-StreamingEval、VideoFDB；FDB v3、InteractionBench、τ-Voice | 能否在持续视听、多轮干预和动态环境中完成任务？失败在哪一环？ |

## 2026 年应补齐的主线

**原生视听前端与任务后端。** [Gander](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/README.md)（9 月）、[Realtime-Venus](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/README.md)（9 月）和 [Sage-Interaction](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/README.md)（11 月发布，12 月补 SFT 代码）都将流式交互与后台任务连在一起，比单独研究停声更贴近目标。MiniCPM-o 4.5 是它们的重要基础；应一起阅读持续输入序列、听 / 说控制、任务委托与结果回传。

**语音双工、训练数据与桌面控制。** [AmphionLive](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/README.md)（12 月）公开模型、55.8k 小时合成双声道 EmiliaDuplex 数据与 Agent harness，值得优先研究其 80 ms 决策和委托数据。12 月 16 日新增 VoiceControl 桌面路径：语音前端生成工具调用与屏幕文字，截图由独立视觉后端处理。它与原生持续视频前端分别比较。Open Skydive 提供持续读屏、增量语音、规划取消与输入驱动的系统基线。

**任务闭环与能力诊断。** DuplexWorld-Omni 已提供 360 个三阶段任务，其中桌面子集 134 项；先用其环境与状态检查做完整任务评测。OmniInteract / Omni-StreamingEval 检查流式视觉与主动反馈，VideoFDB 检查非语言线索，FDB v3 / τ-Voice 检查语音工具任务，InteractionBench 补长会话状态与客户端实际听到的时序。详见 [基准选择](benchmark/README.md)。

## 实验需要固定的协议

```text
持续音频 / 视频 / 文字 → 双工交互前端 → 实际播放 / 屏幕反馈
                              ⇅ 委托、修订、进度与结果
                         后端 Agent → 工具 / 桌面
                              ↑          ↓
                              └── 新观测与任务状态
```

| 固定项 | 记录与对照 |
| --- | --- |
| 输入与时钟 | 音频块、视频 FPS、帧龄、采集 / 送达时间；真实时钟与模拟时钟 |
| 模型与后端 | 精确 checkpoint / API model ID、后端版本、推理强度、工具接口 |
| 双工与任务控制 | 停止播放、停止生成、修订任务、取消执行分别记录；明确已执行动作和旧结果的归属 |
| 视觉作用 | 完整视听、无视频、委托时截图、冻结 / 错位画面对照 |
| 结果 | 最终任务成功、事件处理、修订生效、原任务恢复、误介入；延迟 P50 / P95、每成功任务成本 |

GPT-Live-1.2 原生持续视频与后端委托截图是两条不同路径。DuplexWorld 旧结果使用 GPT Live 1 + Astra，需要新媒体适配才能测 1.2。Skydive 的鼠标键盘动作与基准的应用工具也要分别标明。具体见 [协议对齐](benchmark/live.md)。

## 资料入口与当前状态

已新增 [打字双工原型：Qwen3.5-4B + CUA](code/typing_cua/README.md)：输入时预填远端浏览器，按一次 Enter 执行；包含真实 910B 推理、CUA 键盘输入、中断、高清屏幕与延迟测试。快控制、推理委托和多软件扩展见 [架构方案](code/typing_cua/ARCHITECTURE.md)。

- [2026 模型、训练与控制策略](code/research.md)
- [Open Skydive 调用链与 GPT-Live 接口](code/guide.md)
- [2026 Omni 与任务基准调研](benchmark/research.md)
- [数据来源、时间线与训练转换](dataset/README.md)

当前已整理资料与克隆源码，尚未启动模型或运行评测；权重和完整数据媒体尚未下载。独立旧 Moshi 实现已移除，2026 PersonaPlex 保留其上游必需的内部 `moshi` 包。旧 HoloAssist / Seamless 实现不进入今年的阅读清单。

更新：2026-12-21。

## 获取资料与固定版本源码

本仓库保存调研文档，19 个上游项目以 Git submodule 固定到已核对的 commit；文档中的上游源码链接也指向同一版本。媒体、权重与运行产物按各项目说明另行获取。完整来源清单见 [sources.json](code/sources.json)。

```bash
git clone --recurse-submodules --shallow-submodules https://github.com/Plantian/Open_Duplex_Model.git
```

只读文档时可以普通克隆；随后按需执行 `git submodule update --init --depth 1 code/gander`，或执行 `git submodule update --init --recursive --depth 1` 获取全部固定版本源码。
