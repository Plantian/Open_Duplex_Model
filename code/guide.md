# 实时桌面 Agent：Skydive 与全双工实现

这个目录用于学习实时 Computer-Use Agent（CUA）：模型持续观察桌面，执行鼠标键盘动作，同时接收用户的语音或文字纠正。典型任务包括操作浏览器、编辑海报、填写表单，以及根据“往右一点……停”连续调整界面。

## 先看哪些开源项目

| 本地项目 | 负责什么 | 重点学习 |
| --- | --- | --- |
| [Open Skydive](https://github.com/Valen-Team/open-skydive/tree/41034095218f3599daeea2bab91df4a11d4a60c2) · [GitHub](https://github.com/Valen-Team/open-skydive) | 实时桌面助手，Electron + JavaScript | 完整交互闭环、增量语音、双脑决策、原生输入 |
| [Cua](https://github.com/trycua/cua/tree/86595176d1cc3d06a3eac2436e673a7c595d2aea) · [GitHub](https://github.com/trycua/cua) | 桌面自动化工具、Agent 与运行环境 | GUI 驱动、MCP 工具接口、Agent 与执行器分层 |
| [Pipecat](https://github.com/pipecat-ai/pipecat/tree/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832) · [GitHub](https://github.com/pipecat-ai/pipecat) | Python 实时语音与多模态流水线 | 音视频传输、异步处理、打断与服务编排 |
| [Gander](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/tree/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24) · [GitHub](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent) | 2026 原生视听双工前端与异步 Brain | 时间片、听 / 说 / 打断 / 工具控制、任务修订 |
| [AmphionLive](https://github.com/AmphionTeam/AmphionLive/tree/0df7720b843219d718bc89a2a0102d3906560473) · [GitHub](https://github.com/AmphionTeam/AmphionLive) | 2026 双工语音模型与 Agent harness | 80 ms 决策、工具 / 委托、EmiliaDuplex 和桌面 VoiceControl |

本篇沿桌面系统调用链阅读 **Open Skydive → Cua → Pipecat**；原生模型与训练路线先看 **Gander → Realtime-Venus → Sage-Interaction → AmphionLive**，见 [2026 源码清单](README.md)。

Cua 从 [Driver](https://github.com/trycua/cua/blob/86595176d1cc3d06a3eac2436e673a7c595d2aea/libs/cua-driver/README.md)、[工具契约](https://github.com/trycua/cua/blob/86595176d1cc3d06a3eac2436e673a7c595d2aea/libs/cua-driver/contract/manifest.json) 和 [桌面回合示例](https://github.com/trycua/cua/blob/86595176d1cc3d06a3eac2436e673a7c595d2aea/libs/cua-driver/examples/turn-based/demo.py) 入手：观察结果绑定具体视图，再提交动作；示例同时订阅画面更新，并处理推理期间的像素变化。

Pipecat 的 [LLMWithBackend 示例](https://github.com/pipecat-ai/pipecat/tree/main/examples/multi-worker/llm-with-backend) 很贴近“实时前端 + 耗时后端”：前端维持语音交互，通过异步消息委托后端调用工具，后端工作时前端继续对话。其 predictive delegation 示例还用 Typesafe 的快速分类提前触发后端。

具体读 [predictive delegation 示例](https://github.com/pipecat-ai/pipecat/blob/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/examples/multi-worker/llm-with-backend/openai-responses-frontend-predictive-delegation.py)：`Pipeline` 串联输入、STT、前端/后端、TTS 和输出；[PipelineWorker](https://github.com/pipecat-ai/pipecat/blob/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/src/pipecat/pipeline/worker.py) 管理运行；[LLMWithBackend](https://github.com/pipecat-ai/pipecat/blob/a5dc0dd4782b5df7a6750de03d47fa6d44b2a832/src/pipecat/pipeline/llm_with_backend/llm_with_backend.py) 中的 `PredictiveDelegation(JevClassifier(...))` 与前端推理并行，决定是否提前委托。

## Skydive 的核心思路

[OpenAI Skydive](https://openai.com/index/meet-skydive/) 将桌面视频和语音持续送入模型，动作执行期间继续观察、接受纠正。它优化的是感知、推理、执行之间的等待。

**Open Skydive 的实现路线是：本地流式 ASR + 视觉规划模型 + 异步调度 + 系统输入驱动。**语音先形成增量文本，可执行的指令片段触发规划；屏幕采样独立运行；新指令和界面变化使旧规划失效。它的“全双工”首先体现在系统能边听、边看、边行动。

Gander 的原生前端基于 MiniCPM-o 4.5，将持续视听与控制输出组织成一秒因果时间片，先预测听 / 说 / 打断 / 工具，再生成内容；独立 Talker 渲染语音，Brain 异步执行任务。入口为 [序列化](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/minicpm_ft/mcpmft/data/serialize_duplex.py)、[在线推理](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/minicpm_ft/mcpmft/infer/online.py) 和 [任务 gateway](https://github.com/Omni-Interaction-Gander/Omni-Interaction-Agent/blob/847ad12f7c6d4d0f1768fcd5b89a9628576d5f24/gander_runtime/gander_runtime/gateway.py)。

AmphionLive 的语音前端采用 80 ms 决策，提供原生工具与委托；其 [桌面 VoiceControl](https://github.com/AmphionTeam/AmphionLive/blob/0df7720b843219d718bc89a2a0102d3906560473/docs/architecture/desktop.md) 省去 Talker、输出文字与工具，截图交给独立视觉后端。阅读时把原生持续视听、语音双工与桌面系统并发分别标明。

## GPT-Live-1.2：OpenAI 公开了什么

OpenAI 于 2026 年 12 月 18 日发布 GPT-Live-1.2，定位是**同时听、说、看的实时视听前端**。它持续处理用户音频与视频帧，并将复杂推理和工具任务异步委托给后端。

三个核心机制：

- **持续交互。**生成语音时继续听取输入、观察画面，根据变化主动反馈；模型决定何时开口、等待或暂停。
- **前后端分工。**GPT-Live 负责实时交流，后端模型 / Agent 负责推理和工具执行；后端工作时前端继续对话。
- **独立管理打断与任务。**用户打断语音后，后台任务可以继续；应用根据新指令决定修订、完成或取消任务。

```text
用户音频 / 视频 ⇄ GPT-Live-1.2 实时前端
                         ⇅ 异步委托与结果
                    后端模型 / Agent → 工具 / 桌面
```

| API 机制 | 用法 |
| --- | --- |
| `gpt-live-1.2` | 会话模型 ID；输入音频、文字、视频，输出音频和文字 |
| WebRTC | 同一连接传输麦克风音频、视频和语音回复；数据通道传输 JSON 事件 |
| `speech_eagerness` | 调整用户停顿时的接话积极程度 |
| Responses delegation | OpenAI 管理后端模型请求、上下文传递和结果回传 |
| Client delegation | 应用连接自己的模型、Agent 或服务，管理上下文与任务执行 |

官方模型页标价：活跃音频会话 **$0.05/分钟**，共享视频时 **$0.07/分钟**；后端模型和工具另计。

公开资料详细说明了交互架构与 API；参数量、音视频 tokenizer、注意力结构和训练损失尚未披露。

**本项目的接入方向：GPT-Live 负责实时视听与用户纠正，桌面 Agent 后端负责操作、状态和反馈。**可参考本地 Pipecat 的 `LLMWithBackend`；[OpenAI Live Console](https://github.com/openai/openai-live-console) 提供前后端委托示例，其当前 README 面向 `gpt-live-1`。

官方资料：[1.2 发布文章](https://openai.com/index/introducing-gpt-live-1-2/) · [GPT-Live 架构介绍](https://openai.com/index/introducing-gpt-live/) · [API 入门](https://developers.openai.com/api/docs/guides/live) · [委托与工具](https://developers.openai.com/api/docs/guides/live-delegation) · [模型与价格](https://developers.openai.com/api/docs/models/gpt-live-1.2)。

## Open Skydive：按调用链读代码

```text
麦克风 → 流式 ASR → 指令片段 / 修订 ───────────┐
                                             ↓
桌面 → 最新屏幕帧 → 视觉规划 + 独立决策 → 鼠标键盘
  ↑                      ↑                    │
  └────────────── 执行结果反馈 ────────────────┘
```

| 源码入口 | 作用 |
| --- | --- |
| [desktop/main.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/main.mjs) | 总装配：连接语音、屏幕、Session、模型和执行器 |
| [desktop/speech.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/speech.mjs) | Sherpa-ONNX Zipformer 流式识别，输出 partial / final 文本；另有 Whisper 路径 |
| [desktop/duplex.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/duplex.mjs) | `SpeechTurns` 管理语音轮次、暂停、停止、修订与打断 |
| [desktop/voice-flow.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/voice-flow.mjs) | `VoiceFlow` 将持续增长的指令拆成步骤，保留已执行部分，更新待执行部分 |
| [desktop/incremental.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/incremental.mjs) | `IncrementalPlan` 提前准备第一步动作，减少等整句说完的时间 |
| [desktop/visual-stream.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/visual-stream.mjs) | `VisualStream` 保留单个最新帧，检查帧龄、焦点和采样代次 |
| [desktop/native-route.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/native-route.mjs)、[desktop/vision.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/vision.mjs) | 选择视觉模型；发送截图、请求和动作历史，生成结构化动作 |
| [desktop/action-stream.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/action-stream.mjs)、[src/planning-turn.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/src/planning-turn.mjs) | 解析流式动作，让完整的首个动作提早进入检查与执行链路 |
| [desktop/planning-watch.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/planning-watch.mjs) | 模型规划期间检查屏幕变化，取消过时规划 |
| [desktop/dual-brain.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/dual-brain.mjs) | 判断语音意图、独立定位、步骤效果、重规划和动作风险 |
| [src/session.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/src/session.mjs)、[desktop/control.mjs](https://github.com/Valen-Team/open-skydive/blob/41034095218f3599daeea2bab91df4a11d4a60c2/desktop/control.mjs) | 管理任务状态并分发输入；对接 macOS、Windows、X11 驱动 |

三个值得抓住的机制：

- **最新状态优先。**屏幕发生变化时约每 100 ms 调度采样，稳定后逐步退到 800 ms；只保留最新帧。采样间隔与模型请求频率分别管理。
- **每次规划有独立生命周期。**`PlanningTurn` 使用 `AbortController`；屏幕、焦点或指令变化时取消旧规划，任务继续重新观察。
- **动作可以提前检查。**首个完整动作解析出来后即可开始定位、观察与只读检查，模型继续生成；`Session.runTask()` 在鼠标键盘输入前等待 `PlanningTurn.finish()`，核对最终响应和已解析动作的一致性。标注可以提前展示；这份快照的真实输入仍有最终计划校验边界。

语音还有两层不同的边界。`SpeechTurns` 保证一个 utterance 的普通 draft 只准备、不提交，ASR 回改会取消旧判定；`VoiceFlow` 在 continuous 配置下识别“点击 A，然后点击 B”一类受限语法，只有已完成的前置子句、焦点一致且稳定约 140 ms 时才可能启动第一步。条件、否定、改口和不完整后缀会冻结或取消。它支持边说边操作的路径，但不是每一个 ASR partial 都有执行权。

用户开始说话时，`VoiceOnset` 以约 50 ms 的声音活动触发输入 hold，先拦住后续鼠标键盘动作，再等待语义判断。它不会仅凭声音能量新建任务。决策为背景声音时可释放 hold；暂停、停止、改口分别路由到 Session。动作执行前再次检查 voice epoch、当前焦点与画面，避免用户在规划或复检期间插话后，旧动作继续发出。这些时间是代码参数，不能当作端到端实测延迟。

### 双脑具体做什么

规划模型负责“下一步怎么做”，决策模型负责结构化判断：这句话是否对助手说、指令是否完整、应开始还是修订、目标在哪里、动作是否生效、是否需要重规划。默认决策提供者是 Valen，代码也提供 Jev 等适配入口。

独立定位时，规划模型可看带编号的控件图，决策模型看原始截图；双方目标匹配后继续执行。`decisionQuestion()` 定义选择题，`verdict()` 将概率转换为判断。

**与 Jev 的连接点：把频繁、短输出的判断交给 Decision Model，让视觉规划模型承担动作生成。**可以比较单脑与双脑的成功率、首动作延迟、重规划次数和每任务推理成本。

## 怎么做出一个自己的版本

1. **跑通文字闭环。**复用 Open Skydive 的屏幕采集和输入驱动，连接视觉模型；支持 `click / type / key / scroll / done`，动作后读取新画面。
2. **加入并发与取消。**观察器独立更新最新帧；用户修订或界面变化使当前规划失效；执行器检查当前任务和规划归属。
3. **接入流式语音。**复用 `Speech → SpeechTurns → VoiceFlow`；稳定片段启动第一步，后续片段更新任务，“停”即时中断。
4. **接入决策模型。**先做语音路由与是否重规划，再做独立定位和步骤效果判断；通过单脑 / 双脑对照确定收益。

建议第一组任务：浏览器搜索、修改海报文字、调整位置；每个任务加入一次用户纠正。记录任务成功率、语音起点到首动作延迟、停止延迟、总耗时和模型调用成本。

## 从源码启动 Open Skydive

在有图形桌面的机器上准备 Node.js 22.12+；Linux 桌面控制使用 X11。

```bash
cd open-skydive
npm ci
npx install-electron
npm start
```

首次进入选择离线练习画布；随后配置视觉模型，尝试 Single，再比较 Dual。语音包按应用引导安装。

当前目录用于源码学习；已阅读核心调度与决策实现，桌面应用尚未启动。


## 分类阅读

模型与控制策略见 [research.md](research.md)，OmniPersona 见 [persona.md](persona.md)。数据来源与轨迹采集见 [dataset](../dataset/README.md)，实时任务基准见 [benchmark](../benchmark/README.md)，GPT-Live / Skydive 协议见 [live.md](../benchmark/live.md)。
