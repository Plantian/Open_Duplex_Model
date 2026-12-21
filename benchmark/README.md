# Benchmark：2026 流式双工与任务协作

主评测关注持续视听输入、同一会话多轮、打断与修订、动作改变后续观测以及可核验的任务结果。只选 **2026 的新基准 / 新版本**；每项明确是完整任务闭环还是能力诊断。

## 基准清单

| 基准与源码 | 2026 时间证据 | 主要覆盖 | 用途与接口 |
| --- | --- | --- | --- |
| **[DuplexWorld-Omni](https://github.com/duplexworld/duplexworld-benchmark/blob/0dc1afe2e8bad42cc7f0bf012bbd3469b69bdf0e/omni/README.md)** | [论文 12-09](https://arxiv.org/abs/2612.14354) | 360 个三阶段任务，实时视听、动态用户 / 环境、工具与事件 | **主任务基准**；桌面子集 134 项；接入 GPT-Live-1.2 与开源视听前端 |
| [OmniInteract](https://github.com/Lucky-Lance/OmniInteract/blob/de304cef35fd9a50a5caadb5090c34cfbf0dd868/README.md) | [论文 2026-05](https://arxiv.org/abs/2605.26485) | 在线视听、反馈时机、嵌套请求、打断和恢复 | 固定录像诊断；动作不改变后续视频 |
| [Omni-StreamingEval](https://github.com/OpenBMB/Omni-DuplexEval/blob/962cec448ac37a377ffb963b476778777d11d346/README.md) | [论文 2026-05，v3 12-07](https://arxiv.org/abs/2605.17360v3) | 660 段视频、九类任务；连续描述与主动提醒，局部依据与整段遵循 | 固定录像诊断；代码快照 05-19 仍名 `OpenBMB/Omni-DuplexEval`，运行前对照 v3 评分协议 |
| [VideoFDB](https://research.nvidia.com/labs/amri/projects/video-fdb/) | [论文 2026-05](https://arxiv.org/abs/2605.30256) | 237 个真人通话片段、11 类非语言动态 | 检查视觉线索如何改变接话 / 等待 / 打断；[数据入口](https://huggingface.co/datasets/nvidia/video-full-duplex-benchmark) |
| **[FDB v3](https://github.com/DanielLin94144/Full-Duplex-Bench/blob/35c6a95dfb0070341b148498d590b589e0f0ce55/v3/README.md)** | [论文 2026-04](https://arxiv.org/abs/2604.04847)，代码 / 数据 05-20 | 真人不流利语音、多步工具、任务与交流质量 | 语音工具诊断；今年的新实现是 `v3/`，另有 02-23 发布的 `v2/` WebRTC examiner |
| [τ-Voice / τ³](https://github.com/sierra-research/tau2-bench/blob/17e07b1da2bbc0cadfddeea36412686e0604127b/src/tau2/voice/README.md) | [τ-Voice 论文 2026-03](https://arxiv.org/abs/2603.13686) | 全双工语音用户、工具、领域规则、数据库状态 | 语音任务对照；本地选 `dev/tau3` 分支的 voice 模块 |
| **[InteractionBench](https://github.com/avera-labs/InteractionBench/blob/65398945b6e153f6ac67173636cd76157f3c7b3d/README.md)** | [论文 11-02](https://arxiv.org/abs/2611.02430) | 每系统 221 项、13 场景；时序、口头任务、音量 / 耳语、22–24 轮状态 | 长会话与客户端可听时序诊断；来源 `avera-labs/InteractionBench` |

新补充的两份源码是 [Omni-StreamingEval 上游](https://github.com/OpenBMB/Omni-DuplexEval) 与 [InteractionBench 上游](https://github.com/avera-labs/InteractionBench)。后者通过官方 codeload 归档获取，完整源码可读，无 `.git` 历史。VideoFDB 官方页给出数据入口，本轮未确认独立评测代码仓库，因此不创建空源码目录。

## 第一组实验

1. 用 DuplexWorld 少量桌面 / 家居任务复现原接入路径和评分，检查媒体、委托与工具结果日志。
2. 接入 **GPT-Live-1.2 原生 WebRTC 视频**，固定后端、工具、任务种子、模拟用户和评分。
3. 比较完整视听、无视频、委托时截图；增加冻结 / 错位画面，判断模型是否使用最新证据。
4. 接 Gander / Realtime-Venus / Sage-Interaction；在相同后端与运行时条件下比较原生控制、规则和独立 Decision Model。
5. 对 Open Skydive / AmphionLive VoiceControl，复用桌面任务与状态检查，标明鼠标键盘、应用工具及独立视觉后端差异。

原论文的 GPT Live 1 + Astra 为 30.1% 全任务成功率，旧前端不接原生视频；1.2 与 Skydive 需要新适配。基准主要使用应用工具，Skydive 类桌面执行动作粒度不同。详见 [版本、媒体与动作协议](live.md)。

## 指标与报告必须补什么

| 维度 | 报告内容 |
| --- | --- |
| 完整任务 | 最终成功、逐阶段完成、原任务恢复；失败计入任务分母 |
| 视听与时机 | 正确事件处理、误介入、视觉指向 / 非语言线索；静默漏报也计入 |
| 修订与执行 | 修订生效延迟、旧动作执行、旧结果误用、误取消、结果已完成 / 已告知 |
| 真实延迟 | 停止播放 / 停止生成 / 取消后端 / 动作停止分别测；报告 P50 / P95 与播放缓冲 |
| 成本 | 总前端、后端、工具成本 / 成功任务数，失败运行也计入成本 |
| 复现配置 | checkpoint / API ID、后端强度、动作接口、FPS / 分辨率 / 帧龄、音频块、并发、种子、时钟口径 |

InteractionBench 的主计时是客户端听到的时间，包含网络；不同系统的文本指令与后续轮释放策略有差异。复用时固定这些配置，按各维度报告。它的口头任务和状态探针不替代 GUI / 工具最终状态检查。名称也与其他视频论文的 InteractionBench 重复，始终标明 AveraLabs 来源与论文 ID。

## 近期方法参考

[Joi-Bench-Task](https://arxiv.org/abs/2611.12118)（11 月）涉及任务运行 / 播报中的改口、完成与告知状态；[DuplexLedger](https://arxiv.org/abs/2610.27581)（10 月）涉及多轮事件记忆与小控制器。现阶段保留论文参考，本轮未确认其完整代码 / 数据入口。更详细的选择理由见 [research.md](research.md)，轨迹与训练用途见 [dataset](../dataset/README.md)。

当前只完成源码与资料整理，尚未运行评测；媒体和新结果分别放 `dataset/data/` 与基准目录下的运行输出。

更新：2026-12-21。
