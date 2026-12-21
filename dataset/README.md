# Dataset：2026 双工、委托与视听轨迹

目标数据应保留同一会话的双方音频、当时画面、工具动作、后台进度、用户修订与最终状态。优先采用 **2026 新发布的数据或数据构建方法**，分别记录发布声明、可见源码、下载入口和本地实际下载状态。

## 今年优先补充的来源

| 来源 / 日期 | 数据与可用入口 | 适合用途 | 当前获取状态 |
| --- | --- | --- | --- |
| **EmiliaDuplex / 2026-12** | 55.8k 小时合成双声道对话，十种语言；含工具、异步委托、进度、打断、backchannel 与语音 / 文字交错。[论文](https://arxiv.org/abs/2612.13684) · [官方数据入口](https://huggingface.co/datasets/AmphionLive/EmiliaDuplex) | 首选双工控制与委托训练来源；从小模型 LoRA 配方切入 | 官方仓库与论文声明已公开；HF 本轮网络不可达，尚未核验文件树或下载。模型 / harness 源码已在 [amphionlive](https://github.com/AmphionTeam/AmphionLive/tree/0df7720b843219d718bc89a2a0102d3906560473) |
| **DuplexWorld-Omni / 2026-12-09** | 360 项三阶段任务，以及官方 9,666 次交互记录入口；音视频、工具与评分。[数据入口](https://huggingface.co/datasets/CentificAIResearch/duplex-world-omni) · [说明](https://github.com/duplexworld/duplexworld-benchmark/blob/0dc1afe2e8bad42cc7f0bf012bbd3469b69bdf0e/omni/README.md) | 任务失败分析、完整轨迹结构、修订与恢复；主评测素材 | harness 与任务下载脚本已克隆；完整公开轨迹尚未下载 |
| **VideoFDB / 2026-05** | 237 个真人双人视频通话片段，11 类非语言动态。[官方页](https://research.nvidia.com/labs/amri/projects/video-fdb/) · [数据入口](https://huggingface.co/datasets/nvidia/video-full-duplex-benchmark) · [论文](https://arxiv.org/abs/2605.30256) | 检查目光、举手、点头等视觉线索是否改变时机与内容；保留评测用途 | 官方页确认公开数据入口；HF 本轮不可达，文件与媒体尚未核验 |
| **OmniInteract / 2026-05** | 固定视频原音轨中的查询、环境声音、视觉事件、反馈窗口与恢复标注。[代码 / 数据说明](https://github.com/Lucky-Lance/OmniInteract/blob/de304cef35fd9a50a5caadb5090c34cfbf0dd868/README.md) · [论文](https://arxiv.org/abs/2605.26485) | 视听事件与反馈时机评测，作为轨迹标注参考 | 推理 / 评分源码已克隆；媒体尚未下载 |
| **Omni-StreamingEval / 2026-05，v3 12-07** | 660 段视频、九类任务、时间标注与持续指令。[代码 / 数据说明](https://github.com/OpenBMB/Omni-DuplexEval/blob/962cec448ac37a377ffb963b476778777d11d346/README.md) · [数据入口](https://huggingface.co/datasets/Hothan/Omni-DuplexEval) | 连续描述与主动提醒的局部依据 / 整段遵循评测 | 代码快照为 05-19，保留早期标题；12 月新评分协议需与论文核对 |
| **FDB v3 / 2026-05-20 代码与数据发布** | 真人不流利语音、多步工具任务。[本地说明](https://github.com/DanielLin94144/Full-Duplex-Bench/blob/35c6a95dfb0070341b148498d590b589e0f0ce55/v3/README.md) · [论文](https://arxiv.org/abs/2604.04847) | 语音工具准确率、参数、执行与交流质量诊断 | 今年的 `v3/` 源码已克隆；媒体需按上游下载 |
| **Gander / 2026-09** | README 描述 2.7M 样本混合；含语音、视听、Agent 与负例。[数据代码](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/tree/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/minicpm_ft/mcpmft/data) · [上游](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/README.md) | 参考视听因果序列、控制标签、任务事件与训练 / 服务一致性 | 训练代码与 12 个 Thinker / 6 个 Talker 示例已随源码提供；完整数据仍写 Coming soon |
| **Sage-Interaction / 2026-11，SFT 12-02** | 角色扮演生成任务交互，持续视听与异步委托；非对称视听目标。[SFT 数据实现](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/sft/data.py) · [论文](https://arxiv.org/abs/2612.02084) | 参考场景化数据、collator、控制与委托监督 | SFT 代码可读；本轮未确认独立完整训练数据发布入口 |
| **ConversationalVoice / 2026-09-08 论文** | 从真人双人录音生成分离、忠实重建与上下文扩展三类数据，保留词级时序、重叠和声音身份。[论文](https://arxiv.org/abs/2609.08147) · [项目](https://avera-labs.github.io/ConversationalVoice/) | 真人时序驱动的数据构建参考，改善合成对话节奏 | 项目可见流程与演示；本轮未找到完整流水线代码 / 批量语料下载入口 |
| **EgoVoice / 2026-10** | 从既有真人第一视角任务记录构建主动语音指导，做 SFT / DPO。[论文](https://arxiv.org/abs/2610.12248) · [项目](https://egocentricvoice.github.io/) | 主动介入与物理任务指导的数据方法 | 官网仍明确 Code / Dataset Soon；作为方法参考 |

EmiliaDuplex 的 55.8k 小时是**生成的训练音频**。DuplexWorld 的记录来自**模拟用户与 Agent 闭环**。VideoFDB 来自**真人通话片段**。保留来源区别，按完整会话 / 任务分组，不将公开评测轨迹直接混入训练。

12 月的桌面 VoiceControl 还使用 [EmiliaDuplex-Compact](https://huggingface.co/datasets/AmphionLive/EmiliaDuplex-Compact) 与额外成对对话，来源为 [官方桌面架构说明](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/docs/architecture/desktop.md)。可列作小规模训练数据候选，完整规模与文件仍待 HF 可达后核验。

## 已有采集工具与今年可读实现

| 入口 | 记录什么 | 接入前要核对什么 |
| --- | --- | --- |
| [AmphionLive recording](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/docs/recording/datasets.md) / [dataset builder](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/harness/recording/src/dataset.ts) | 双方音轨、实际播放区间、转写、委托、工具事件与训练导出 | 当前文档明确真实设备录音仅支持 WebRTC 前端；AmphionLive-1.0 的 raw PCM / WebSocket 路径不能据此宣称可录完整音频 |
| [Gander 数据序列化](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/minicpm_ft/mcpmft/data/serialize_duplex.py) | 同一时间片的视听、控制、文本与工具监督 | 视觉证据按源时间选择；训练与服务使用相同因果时间片 |
| [DuplexWorld 任务下载](https://github.com/duplexworld/duplexworld-benchmark/blob/0dc1afe2e8bad42cc7f0bf012bbd3469b69bdf0e/omni/scripts/fetch_tasks.py) | 任务素材与可执行环境入口 | 任务素材、公开评测记录和新运行输出分别存放 |
| [openadapt](https://github.com/OpenAdaptAI/OpenAdapt/tree/56a102a244c70e77ade676d1acdebe0d7e4a4a9f) · [上游](https://github.com/OpenAdaptAI/OpenAdapt) | 桌面 / 浏览器操作采集与回放 | 保留当前 2026-12-19 工具快照作辅助；双方语音与修订事件需额外同步接入 |

旧 `holoassist/`（本地末次提交 2024-07-31）与 `seamless/`（2025-12-13）实现已移除。EgoVoice 借用旧 HoloAssist 真人素材属于其数据来源，当前关注的是今年新增的清理、主动指导与训练方法。

## 一条完整轨迹的最少字段

统一 `session_id` 与单调时钟，原始媒体保存为文件，事件保存 JSONL。

| 数据 | 最少字段 |
| --- | --- |
| 会话 | task ID、初始状态、前端 / 后端精确版本、工具与媒体配置 |
| 双方音频 | 说话方、媒体路径、起止时间；保留重叠、停顿与原始口语 |
| 视频帧 | frame ID、源采集时间、送入模型时间、视图 / 焦点与帧龄 |
| 助手输出 | 生成时间、实际播放时间、已播放区间、被打断位置 |
| 用户修订 | 原始音频 / 转写、语义首次可判定时间、更新前后目标与 task version |
| 委托 / 动作 | action / delegation ID、task version、请求 / 开始 / 完成时间、参数 |
| 后台结果 | 结果及对应任务 / 动作、是否有效、是否已告知、前后环境状态 |
| 控制与验收 | 听 / 说 / 停 / 委托 / 修订 / 恢复标签；最终状态、阶段与事件评分 |

转写保留为派生字段，原始音频必须可回放；助手生成文字和实际播放内容分别记录。停止播放、停止生成、取消后端和动作停止分别打时间戳。

## 训练与采集顺序

1. 先检查 EmiliaDuplex 的小样本和 Gander 的 bundled examples，核对双音轨、控制、委托和结果是否能还原。
2. 用 DuplexWorld 的完整成功 / 失败会话验证时间线，保留基准独立划分。
3. 再在受控网页 / 画布采集真人示范和人机闭环，加入指向、补充、执行中改口与恢复。
4. SFT 使用当时已到达的视听证据；决策监督标注听 / 说与目标修订；偏好对保持相同初始状态与用户事件。
5. 按完整任务、会话、参与者与环境划分训练 / 测试，记录失误和人工接管。扩大规模前先确认几十条轨迹能完整回放并检查最终状态。

完整媒体、标注和轨迹后续放 `dataset/data/`；源码复用 `code/` 与 `benchmark/` 中的对应仓库，不重复克隆。

更新：2026-12-21。
