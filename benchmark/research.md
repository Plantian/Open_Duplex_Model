# 2026 基准选择：持续视听、双工与任务协作

核对日期：2026-12-21。目标是 Skydive / GPT-Live-1.2 的实时协作：持续输入、执行中纠正、异步结果与最终任务状态。以下只列今年的工作或明确的新版本，源码入口见 [README](README.md)。

## 主基准：DuplexWorld-Omni

[论文 2026-12-09](https://arxiv.org/abs/2612.14354)与 [omni 源码](https://github.com/duplexworld/duplexworld-benchmark/blob/0dc1afe2e8bad42cc7f0bf012bbd3469b69bdf0e/omni/README.md)提供 360 个三阶段任务，覆盖 computer use、智能家居、Minecraft、步行与车内助手。模型持续接收模拟用户音频和环境视频，以工具改变世界，再读取新观测；每项包含三个关联请求与三个音视频事件。任务阶段、事件和最终状态分别评分。

桌面子集为 134 项，是 Skydive 类系统最直接的起点。原协议主要使用应用工具；通用鼠标键盘接口的动作粒度不同，复用任务和最终状态检查时需标明。GPT Live 1 + Astra 的 30.1% 是旧系统结果，GPT-Live-1.2 的持续视频要接入新的 WebRTC 媒体路径。详细版本与接口证据见 [live.md](live.md)。

优先完成小规模复现与模型适配，固定后端、工具、种子、模拟用户和评分。主要对照是完整视听、无视频与委托时截图，再增加冻结 / 时间错位视觉，检查模型是否使用最新证据。

## 视听能力诊断

| 基准 | 今年的材料 | 实际检验什么 | 协议边界 |
| --- | --- | --- | --- |
| OmniInteract | [2026-05 论文](https://arxiv.org/abs/2605.26485)、[源码](https://github.com/Lucky-Lance/OmniInteract/blob/de304cef35fd9a50a5caadb5090c34cfbf0dd868/README.md) | 原生实时视听、trigger / response window、嵌套请求、打断与恢复 | 固定录像；回复不改变后续画面 |
| Omni-StreamingEval | [2026-12-07 v3](https://arxiv.org/abs/2605.17360v3)、[源码](https://github.com/OpenBMB/Omni-DuplexEval/blob/962cec448ac37a377ffb963b476778777d11d346/README.md) | 660 段视频、九类任务；连续描述、主动提醒、局部时间依据与整段任务遵循 | 同一工作早期名 Omni-DuplexEval；单条持续指令不同于自由多轮任务协商 |
| VideoFDB | [2026-05 论文](https://arxiv.org/abs/2605.30256)、[官方页](https://research.nvidia.com/labs/amri/projects/video-fdb/) | 237 真人片段、11 类非语言动态；目光、举手、点头是否改变接话、等待和回应 | 真人来源但以片段回放评测；无长程工具闭环，avatar 输出不是本项目必需项 |

Omni-StreamingEval 特别适合检查“输出句句有局部依据，但整段遗漏用户要求”与“持续描述却没有在事件出现时提醒”。VideoFDB 则检查音频相同、视觉不同的时机决策。它们用于解释主任务失败，不与闭环成功率混成总分。

## 语音任务、时序与长会话

**FDB v3。** [论文](https://arxiv.org/abs/2604.04847)为 2026-04，官方在 05-20 发布 [v3 源码与数据](https://github.com/DanielLin94144/Full-Duplex-Bench/blob/35c6a95dfb0070341b148498d590b589e0f0ce55/v3/README.md)。真人不流利语音与多步工具调用，检查工具选择、参数、执行、交流和时序。今年 02-23 的 [v2](https://github.com/DanielLin94144/Full-Duplex-Bench/blob/35c6a95dfb0070341b148498d590b589e0f0ce55/v2/README.md)还提供实时 WebRTC orchestrator 与自动 examiner。v1/v1.5 属于旧协议，已有模型论文引用其分数时保留版本来源。

**τ-Voice / τ³。** [论文](https://arxiv.org/abs/2603.13686)为 2026-03，本地 [voice 模块](https://github.com/sierra-research/tau2-bench/blob/17e07b1da2bbc0cadfddeea36412686e0604127b/src/tau2/voice/README.md)来自 `dev/tau3`。动态语音用户、任务工具、领域规则和数据库状态组成语音任务对照；文本基线和语音基线使用同一任务结构。其主体无持续视觉，不能单独解释原生视频收益。

**InteractionBench（AveraLabs）。** [论文 2026-11-02](https://arxiv.org/abs/2611.02430)和 [上游](https://github.com/avera-labs/InteractionBench)提供每系统 221 项、13 场景，分开评分 conversational timing、spoken-task accuracy、whisper / volume 和 22–24 轮 groundedness。适合验证长会话更新、缺失信息、错误前提和客户端实际听到的时序。`headless_run.py` 驱动输入并记录双方音轨，`arrival_align.py` 与 `live_align.py` 区分到达时钟和服务会话时钟。

该基准明确披露不同模型的文本指令与后续轮释放策略有差异；重跑时固定这些配置。客户端时序包含网络与缓冲，与模型内部生成时序分别报告。其名称与一些视频论文的 InteractionBench 相同，引用时写 AveraLabs 和 `2611.02430`。

## 新近邻与尚待发布材料

| 工作 | 年份 / 来源 | 可以借鉴什么 | 获取状态 |
| --- | --- | --- | --- |
| Joi-Bench-Task | [2026-11 论文](https://arxiv.org/abs/2611.12118) | 执行 / 结果播报时的改口；已完成与已告知的区别 | 本轮未确认完整代码 / 数据入口 |
| DuplexLedger | [2026-10 论文](https://arxiv.org/abs/2610.27581) | 事件级记忆、修订与小控制器 | 保留论文参考，未在本轮新增源码 |
| EgoVoice | [2026-10 论文](https://arxiv.org/abs/2610.12248)、[项目](https://egocentricvoice.github.io/) | 从第一视角记录训练主动介入、SFT / DPO | 官网仍标 Code / Dataset Soon |

OmniPersona 阅读笔记见 [persona.md](../code/persona.md)，其重点是生成数字人的非语言历史与人物一致性，流式打断和外部任务执行尚未验证，放在辅助阅读。

## 报告与实验顺序

先用 DuplexWorld 建立端到端参考，再用视听诊断定位感知 / 时机问题，用 FDB v3 / τ-Voice 定位工具问题，用 InteractionBench 定位长会话状态与实际播放。之后在相同运行时条件下比较原生策略、规则、大模型控制与独立 Decision Model。

完整结果需包含任务成功、阶段与事件、原任务恢复、误介入、旧动作与旧结果误用；延迟包含停止播放、停止生成、取消任务和动作停止，分别打时间戳；成本包含失败运行。详细字段见 [dataset](../dataset/README.md)。

此顺序先利用今年已经发布的任务环境与诊断协议，新增实验围绕持续视频、任务修订和异步结果的具体差异展开。当前尚未执行评测。
