# 2026 流式双工模型、任务委托与控制策略

核对日期：2026-12-21。面向 Skydive / GPT-Live-1.2，筛选今年新增模型、系统、训练实现与基准版本；源码与论文分别核对，尚未运行模型。当前最值得补充的是 **Gander、Realtime-Venus、Sage-Interaction、AmphionLive 和 EmiliaDuplex**。

## 今年的模型怎样连接持续交互与任务

| 工作 / 时间 | 输入输出与控制 | 后台任务 | 训练与数据获取 |
| --- | --- | --- | --- |
| [Gander](https://arxiv.org/abs/2609.08977) / 论文 09-08、发布 09-09 | MiniCPM-o 4.5；一秒视听因果时间片；`listen / speak / interrupt / tool`；独立 Talker 输出语音 | Cerebellum + Brain，任务 start / send / resolve，执行代次与结果交付 | [训练入口](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/scripts/train.sh)、[序列化](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/minicpm_ft/mcpmft/data/serialize_duplex.py)与小样本可读；完整数据 Coming soon |
| [Realtime-Venus](https://arxiv.org/abs/2609.13814) / 09-12，v3 09-23 | Omni / Audio 两个 9B 模型，共享输入、输出和委托的因果时间轴 | 双循环 Harness；前端继续交流，后端执行并返回结果 | [Omni 示例](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/frontend/Realtime-Venus-Omni/README.md)、[Harness](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/harness/README.md)可读；本轮未确认完整训练数据入口 |
| [Sage-Interaction](https://arxiv.org/abs/2612.02084) / 模型 11-23，论文 12-01，SFT 12-02 | MiniCPM-o 4.5 基础上的 9B 前端；持续视听与交互控制 | 实时前端提交耗时任务，收到结果后融入当前对话 | [SFT](https://github.com/InternLM/Sage-Interaction/tree/faa38320305479696155fbbc883012567d638c68/sft)与 [demo](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/demo/README.md)；场景角色扮演数据、非对称视听监督 |
| [AmphionLive](https://arxiv.org/abs/2612.13684) / 12-08，桌面路径 12-16 | 语音 / 文字；80 ms 决策；直接输入音频的 yield head；独立流式 Talker | 工具与异步 coding-agent 委托；支持执行中补充、修订与取消 | 论文三阶段：projector 对齐、ASR、LoRA 双工；[EmiliaDuplex 官方入口](https://huggingface.co/datasets/AmphionLive/EmiliaDuplex)；[服务与 harness](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/README.md) |
| [MiniCPM-o 4.5](https://arxiv.org/abs/2604.27393) / 2026-04 论文 | Omni-Flow：视觉、环境音频与文本 / 语音输出按共享时间轴序列化；主动交互 | 外部 Agent 需另接，以上三项提供后续任务适配 | [4.5 指南](https://github.com/OpenBMB/MiniCPM-o/blob/c338612890a93889f08be0155c62706c6e4d00ef/docs/minicpm_o4dot5_en.md)；选原生双工入口与正确 checkpoint |
| [NemotronLabs VoiceChat](https://arxiv.org/abs/2609.21967) / 09-18，v2 10-01 | 流式音频编码器 + LLM，文本 / 工具并行输出；RNN-T 增量转写与流式 TTS | 原生工具调用；当前 README 明列工具执行期间用户不能打断 | [专用源码分支](https://github.com/NVIDIA-NeMo/Speech/tree/nemotron-labs-voicechat)、[本地入口](https://github.com/NVIDIA-NeMo/Speech/blob/097dfe9e2f55baf653b83035868bdc89849f1b47/README.md)；语音工具对照 |
| [PersonaPlex](https://arxiv.org/abs/2602.06053) / 2026-02 | 7B 双工语音、文本角色与参考声音；基于既有多流架构 | 工具与视觉后端需另接 | [官方源码](https://github.com/NVIDIA/personaplex/blob/5eaf65760b25b076478166b62a7b84c44bb81124/README.md)；今年的新模型保留，内部 `moshi` 包是必要依赖 |
| [BayLing-Duplex](https://arxiv.org/abs/2606.14528) / 2026-06 | 多通道交错序列与自回归状态 token 控制听 / 说 / 停 | 原生控制 token 参考，外部任务协调需另测 | [源码](https://github.com/BayLing-Models/BayLing-Duplex/blob/41669ac04bbcbfaf5b1be3a2cc563e4b3752d041/README.md)；启动前核对权重访问权限 |

Gander、Realtime-Venus 与 Sage 不只是语音问答模型；其目标包括前端保持交流、后台持续执行、结果重新进入同一会话。任务修订与旧结果处理必须沿源码追到 runtime，不能仅从模型的打断成功率推断。

AmphionLive-1.0 的 80 ms 是语音决策步长，不是任务完成延迟。其独立 **VoiceControl-9B** 省去 Talker，生成屏幕文字与工具调用；截图由独立视觉模型处理，语音前端不直接收到截图。该路径适合与 Open Skydive 比较语音桌面控制，与原生持续视频前端分别标明。[桌面架构](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/docs/architecture/desktop.md)

## 数据补充比继续罗列旧模型更有价值

**EmiliaDuplex** 提供 55.8k 小时生成的双声道对话，十种语言，包含委托、工具、后台进度、用户跟进、文字插入、停顿与打断。它直接连接双工控制和异步 Agent 训练，是当前首选新增数据来源。官方论文与仓库给出公开入口；本轮 HF 网络不可达，尚未核验文件树。[论文](https://arxiv.org/abs/2612.13684) · [数据说明](../dataset/README.md)

**Gander 的数据代码**可用于理解视听因果序列与训练 / 服务一致性。其完整混合仍待发布，小样本已在源码中提供。**Sage 的 SFT**可用于对比场景化委托数据与监督目标。**ConversationalVoice** 的 2026-09 论文则从真人录音的时序出发，生成分离、重建与扩展数据；目前主要可见方法和演示。[论文](https://arxiv.org/abs/2609.08147)

数据仍需补齐视频送达时间、实际播放区间、任务版本、动作已执行区间和后台结果有效性。只保留对话文本，不能监督用户改口时应该保留什么、停止什么、重新做什么。公开 benchmark 轨迹保持独立任务划分。

## 系统基线应复用今年的新实现

Pipecat 的 [1.13.0 / 2026-10-18](https://github.com/pipecat-ai/pipecat/blob/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/CHANGELOG.md)新增 `LLMWithBackend`，1.15.0 / 10-28 增加 predictive delegation。其 JevClassifier 与前端并行，提前判断是否委托；后台可以持续发送进度、工具与结果。这是独立 Decision Model 的现成系统对照。[示例](https://github.com/pipecat-ai/pipecat/blob/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/examples/multi-worker/llm-with-backend/openai-responses-frontend-predictive-delegation.py)

Open Skydive 的当前 2026-12 实现将流式 ASR、增量指令、最新屏幕、规划取消、独立决策和输入驱动结合。Gander runtime 已维护任务与执行代次；Realtime-Venus Harness 区分任务完成与结果播报。因此实验要在同等运行时条件下比较模型决策。[Open Skydive 调用链](guide.md) · [Gander gateway](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/gander_runtime/gander_runtime/gateway.py) · [Venus 任务模型](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/harness/jobs/models.py)

GPT-Live-1.2 作为商业前端，通过 WebRTC 接收音频和视频，经委托使用后端模型 / Agent；复杂任务在前端继续交流期间执行。公开 API 可以指导系统接入，内部神经结构与训练配方仍未公开。Skydive 是持续读屏和桌面执行的产品目标，动作与交流输出按其官方介绍核对。[1.2 发布](https://openai.com/index/introducing-gpt-live-1-2/) · [委托](https://developers.openai.com/api/docs/guides/live-delegation) · [Skydive](https://openai.com/index/meet-skydive/)

## 需要回答的研究问题

**持续视听中的修订和异步结果，哪些决策应由原生模型完成，哪些适合交给独立控制器？** 固定后端、工具、时钟与运行时机制，检查相同成功率下的修订生效延迟、恢复率与每成功任务成本。

| 对照 | 控制方式 | 验证目的 |
| --- | --- | --- |
| 原生策略 | 模型原有听 / 说 / 工具 / 委托控制 | 原模型可达到的参考 |
| 规则 | 关键词、VAD、任务版本与确定性机制 | 系统机制可解释的收益 |
| 大模型控制 | 相同输入判断修订、委托、结果有效性 | 判断质量与成本参考 |
| 独立 Decision Model | 以近期视听、任务与后台事件作输入 | 高频小决策能否改善速度 / 成本 |
| 原生控制微调 | 直接训练控制 token 或 head | 与外置控制器比较质量与延迟 |

已有近邻包括 [EchoChain / 2026-04](https://arxiv.org/abs/2604.16456)的生成中修订、[DuplexLedger / 2026-10](https://arxiv.org/abs/2610.27581)的事件记忆与小控制器、[Joi-Bench-Task / 2026-11](https://arxiv.org/abs/2611.12118)的执行中改口与结果交付、[Qwen-Audio-Agent / 2026-09](https://arxiv.org/abs/2609.25195)的前后台分工。这些已覆盖多个问题定义，新增工作需要来自具体的视听证据与任务协调收益。

## 评测与指标

主任务采用 **DuplexWorld-Omni**，视听诊断采用 **OmniInteract / Omni-StreamingEval / VideoFDB**，语音工具对照采用 **FDB v3 / τ-Voice**，长会话和客户端时序补 **InteractionBench（AveraLabs）**。[基准清单与来源](../benchmark/README.md)

| 指标 | 口径 |
| --- | --- |
| 最终任务成功 / 原任务恢复 | 按环境状态与任务约束检查；失败计入分母 |
| 旧动作执行 / 旧结果误用 | 修订已可判定后执行失效动作，或将失效结果用于新任务 |
| 误取消 / 误介入 | 不要求取消 / 回复的事件触发错误行为 |
| 修订生效延迟 | 从修订语义首次足以判定到执行策略更新；补语音起点口径，P50 / P95 |
| 停止播放 / 生成 / 执行 | 分别打时间戳，区分播放缓冲、模型生成与后端取消 |
| 完成 / 已告知 | 后台结果是否完成、是否正确融入当前对话 |
| 每成功任务成本 | 前端 + 后端 + 工具总成本 / 成功数，失败运行计成本 |

同时记录模拟时间与真实时钟。任务模板、实体与说话人按完整会话隔离；改变工具延迟与返回顺序检验泛化；比较完整视听、无视频和冻结 / 错位视觉。先复现已有任务与原始系统失败，再训练控制策略。

## 当前源码快照

| 本地名 | 上游分支 / commit | 备注 |
| --- | --- | --- |
| Gander | `main` / `847ad12` | 2026-09-17 |
| Realtime-Venus | `main` / `e53ae8d` | 2026-09-23 |
| Sage-Interaction | `main` / `faa3832` | 2026-12-02 |
| AmphionLive | `main` / `0df7720` | 2026-12-20 |
| OpenAI Live Console | `main` / `5f64ecb` | 2026-09-11，示例面向 GPT Live 1 |
| VoiceChat | `nemotron-labs-voicechat` / `097dfe9` | 2026-08-10；9 月模型论文与专用分支分开记录 |
| Omni-StreamingEval | `main` / `962cec4` | 2026-05-19；代码保留早期标题，12 月 v3 协议需对照 |
| InteractionBench | `main` / `65398945b6e153f6ac67173636cd76157f3c7b3d` | Git 克隆超时后通过官方 codeload 源码归档获取，无 `.git` 历史 |

日期按具体发布 / 论文核验；长期仓库的末次提交仅用于锁定快照。原独立 Moshi 旧实现已删除，今年 PersonaPlex 内部依赖保持上游结构。完整权重、媒体下载与模型运行留在各自后续实验中。
