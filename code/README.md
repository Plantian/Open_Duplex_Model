# Code：2026 流式双工实现

围绕 Skydive / GPT-Live-1.2，优先看持续视听、说话期间感知、异步任务与执行中修订。下表日期指新版本发布或论文首次提交；源码快照与能力细节见 [调研](research.md)。

## 原生模型与任务系统

| 本地目录 / 上游 | 2026 时间证据 | 关键能力 | 阅读重点 |
| --- | --- | --- | --- |
| [gander](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/README.md) · [上游](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent) | [论文 09-08](https://arxiv.org/abs/2609.08977)，仓库公告 09-09 发布 | MiniCPM-o 4.5 视听前端 + 异步 Brain；听 / 说 / 打断 / 工具控制 | 因果时间片、Thinker / Talker 训练、任务修订与过期结果 |
| [realtime-venus](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/README.md) · [上游](https://github.com/inclusionAI/Realtime-Venus) | [论文 09-12，v3 09-23](https://arxiv.org/abs/2609.13814) | Omni / Audio 两个 9B 模型；共享 Harness 与后台执行 | 连续视听、委托、任务完成与结果播报状态 |
| [sage-interaction](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/README.md) · [上游](https://github.com/InternLM/Sage-Interaction) | 公告 11-23；[论文 12-01](https://arxiv.org/abs/2612.02084)；SFT 代码 12-02 | 9B 视听前端与异步委托；场景化交互数据与非对称视听监督 | `sft/` 数据、collator、loss；实时 demo 的结果回传 |
| [amphionlive](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/README.md) · [上游](https://github.com/AmphionTeam/AmphionLive) | [论文 12-08](https://arxiv.org/abs/2612.13684)；VoiceControl 12-16 | 0.6B / 1.7B / 4B / 9B 语音双工，80 ms 决策，工具与委托；独立桌面控制路径 | yield head、Thinker / Talker、EmiliaDuplex、Agent harness |
| [minicpm](https://github.com/OpenBMB/MiniCPM-o/blob/c338612890a93889f08be0155c62706c6e4d00ef/docs/minicpm_o4dot5_en.md) · [上游](https://github.com/OpenBMB/MiniCPM-o) | [4.5 论文 2026-04](https://arxiv.org/abs/2604.27393) | Omni-Flow 共享时间轴，持续看 / 听 / 说、主动交互 | 上述三个视听系统的基础；只选 o 4.5 的双工入口 |
| [voicechat](https://github.com/NVIDIA-NeMo/Speech/blob/097dfe9e2f55baf653b83035868bdc89849f1b47/README.md) · [专用上游分支](https://github.com/NVIDIA-NeMo/Speech/tree/nemotron-labs-voicechat) | [论文 09-18，v2 10-01](https://arxiv.org/abs/2609.21967) | 11B 原生语音与工具调用，并行文本 / 工具输出 | 语音工具基线；官方 README 明列工具执行期间不能打断 |
| [personaplex](https://github.com/NVIDIA/personaplex/blob/5eaf65760b25b076478166b62a7b84c44bb81124/README.md) · [上游](https://github.com/NVIDIA/personaplex) | [论文 2026-02](https://arxiv.org/abs/2602.06053) | 7B 语音双工、角色与参考声音控制 | 自然对话对照；视觉与任务后端需另接 |
| [bayling](https://github.com/BayLing-Models/BayLing-Duplex/blob/41669ac04bbcbfaf5b1be3a2cc563e4b3752d041/README.md) · [上游](https://github.com/BayLing-Models/BayLing-Duplex) | [论文 2026-06](https://arxiv.org/abs/2606.14528) | 自回归状态 token 控制听 / 说 / 停 | 原生控制策略对照；获取权重时核对上游权限说明 |

AmphionLive-1.0 是语音前端；VoiceControl-9B 输出文字与工具调用并省去 Talker。桌面路径将截图交给独立视觉模型，语音模型不直接收到截图。不能把两者合写成原生视听双工模型。

## 2026 系统与接入实现

| 本地目录 | 今年的实现依据 | 用途 |
| --- | --- | --- |
| [open-skydive](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/README.md) · [上游](https://github.com/Valen-Team/open-skydive) | 当前源码快照 2026-12-20；Skydive 类桌面系统 | 持续读屏、流式 ASR、增量规划、用户修订、规划取消和鼠标键盘 |
| [live-console](https://github.com/openai/openai-live-console/blob/5f64ecb3009d8274da9953c825d469ea6b6b67c3/README.md) · [上游](https://github.com/openai/openai-live-console) | GPT-Live API 的 2026 官方示例；当前面向 `gpt-live-1` | WebRTC + sideband + 两种委托；升级 1.2 时补原生视频轨道 |
| [pipecat](https://github.com/pipecat-ai/pipecat/blob/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/CHANGELOG.md) · [上游](https://github.com/pipecat-ai/pipecat) | 1.13.0 / 10-18 新增 `LLMWithBackend`，1.15.0 / 10-28 新增 predictive delegation | 实时前端、后台工具与 Jev 分类器的系统对照 |
| [cua](https://github.com/trycua/cua/blob/86595176d1cc3d06a3eac2436e673a7c595d2aea/libs/cua-driver/README.md) · [上游](https://github.com/trycua/cua) | 当前 Driver Rust 0.80.0 发布提交 2026-12-20 | 观察与动作契约、原生桌面执行后端 |

Pipecat、Cua 和 MiniCPM 是长期仓库，这里只将今年的新功能 / 版本作为阅读入口。独立 `moshi/` 旧模型克隆已删除；PersonaPlex 的内部包名是其依赖，不另计旧模型基线。

## 已确认的源码入口

| 项目 | 入口与目的 |
| --- | --- |
| Gander | [训练](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/scripts/train.sh)、[数据准备](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/scripts/prepare_data.sh)、[因果序列](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/minicpm_ft/mcpmft/data/serialize_duplex.py)、[在线推理](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/minicpm_ft/mcpmft/infer/online.py)、[任务 gateway](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/gander_runtime/gander_runtime/gateway.py) |
| Realtime-Venus | [视听双工](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/frontend/Realtime-Venus-Omni/duplex_chat.py)、[Harness](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/harness/README.md)、[任务管理](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/harness/jobs/manager.py)、[执行桥](https://github.com/inclusionAI/Realtime-Venus/blob/e53ae8d5bde92b30364b26f2e4c13c9db7a8ffea/harness/bridge/runtime.py) |
| Sage-Interaction | [SFT](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/sft/train.py)、[数据](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/sft/data.py)、[监督目标](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/sft/objectives.py)、[demo](https://github.com/InternLM/Sage-Interaction/blob/faa38320305479696155fbbc883012567d638c68/demo/README.md) |
| AmphionLive | [模型服务](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/model_serving/README.md)、[桌面路径](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/docs/architecture/desktop.md)、[录制与导出](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/docs/recording/datasets.md) |
| VoiceChat | [专用分支说明](https://github.com/NVIDIA-NeMo/Speech/blob/097dfe9e2f55baf653b83035868bdc89849f1b47/README.md)、[离线推理](https://github.com/NVIDIA-NeMo/Speech/blob/097dfe9e2f55baf653b83035868bdc89849f1b47/examples/speechlm2/offline_voicechat_infer.py) |
| Open Skydive | [装配](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/main.mjs)、[语音轮次](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/duplex.mjs)、[任务修订](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/voice-flow.mjs)、[屏幕流](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/visual-stream.mjs)、[双脑](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/dual-brain.mjs) |
| Pipecat | [前后端示例](https://github.com/pipecat-ai/pipecat/tree/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/examples/multi-worker/llm-with-backend)、[实现](https://github.com/pipecat-ai/pipecat/blob/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/src/pipecat/pipeline/llm_with_backend/llm_with_backend.py) |

建议先读 **Gander → Realtime-Venus → Sage SFT**，建立可训练视听系统的理解；再读 **AmphionLive / EmiliaDuplex → Open Skydive**，比较更细的语音决策与桌面调度。模型启动、训练和评测另按各项目环境执行，当前只完成源码整理。

## 商业目标与接口

GPT-Live-1.2 输入持续音频 / 文字 / 视频，输出音频 / 文字，通过 Responses 或 client delegation 接后端。来源：[发布](https://openai.com/index/introducing-gpt-live-1-2/)、[API](https://developers.openai.com/api/docs/guides/live)、[委托](https://developers.openai.com/api/docs/guides/live-delegation)。Skydive 持续输入桌面视频与语音，执行鼠标键盘并显示文字 / 标注：[官方介绍](https://openai.com/index/meet-skydive/)。实现阅读见 [guide.md](guide.md)，评测接口见 [benchmark/live.md](../benchmark/live.md)。

更新：2026-12-21。
