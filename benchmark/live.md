# DuplexWorld-Omni、GPT-Live-1.2 与 Skydive：交互协议对齐

核对日期：2026-12-20。依据原论文、官方 API 文档、项目排行榜及公开适配器；本轮未运行模型。

## 结论

**DuplexWorld-Omni 就是这类实时视听个人 Agent 的直接 benchmark。**它将多轮语音、实时视频、全双工交流、工具执行和动态环境放在同一个任务闭环里。GPT-Live-1.2 适合接入全部五类环境，Skydive 对应其中的 computer use。[1](#s1)[2](#s2)[5](#s5)[8](#s8)

论文于 12 月 9 日提交，公开排行榜测试的是 **GPT Live 1 + GPT-6 Astra（medium）后端**；GPT-Live-1.2 于 12 月 18 日发布。Skydive 官方公开任务结果使用 OSWorld 2.1。已核对来源没有给出 GPT-Live-1.2 或 Skydive 在 DuplexWorld-Omni 上的结果。[1](#s1)[3](#s3)[5](#s5)[8](#s8)

此前把相关基准列出来后仍将讨论重点转向新 benchmark，是判断重心偏了。当前应先用这个基准明确输入、执行接口与模型版本，再做复现和比较。

## 三者输入输出

| 项目 | 输入 | 输出 | 多轮 / 并发 | 执行反馈 |
| --- | --- | --- | --- | --- |
| DuplexWorld-Omni 协议 | 模拟用户语音、环境声音、实时世界视频、工具结果 | 助手语音、转写文字、结构化工具调用 | 同一通话中三项关联请求，含澄清、改口、backchannel 和插话；世界在对话期间继续变化 | 工具修改世界，产生新画面 / 声音 / 状态 |
| GPT-Live-1.2 | 音频、文字、视频；摄像头 / 共享屏幕 / 画布 | 音频、文字；委托事件及后端事件 | 前端同时听、看、说，后台推理 / 工具工作时继续交流 | Responses 或自定义后端执行任务，回传结果 |
| Skydive | 用户语音或文字；持续桌面视频 | 点击、输入、导航；屏幕文字、绘图与标注 | 可在用户还没说完时开始；动作运行时继续看屏幕、接受纠正 | 桌面动作改变应用状态，反馈到持续视频 |

GPT-Live-1.2 的视频是**输入模态**，模型页列出的输出只有音频和文字。Skydive 官方文章明确描述的交流输出是屏幕文字和标注，没有在该文章中建立持续语音输出协议；其关键并发是听、看和操作。[5](#s5)[6](#s6)[8](#s8)

## DuplexWorld-Omni 怎样组织真实时间与多轮

360 个任务，每项三个关联阶段、三个音视频事件。五类环境为：computer use 134、smart home 68、Minecraft 68、pedestrian 45、in-car 45。用户在同一通话中提出后续请求，后续阶段需要前一阶段的产物；同时出现指向、通知、改口或背景声音。[2](#s2)

```text
模拟用户 ──持续语音 / 插话──→ 被测 Agent ──持续语音──→ 模拟用户
                                  ↑   │
                   实时画面 / 声音│   │工具调用
                                  │   ↓
                              动态环境
                                  │
                            状态与工具结果
```

这是真实时间运行的闭环：模型动作改变之后看到的世界，模拟用户也会随交互产生新话语和行为。用户由模型、语音合成及 VAP 听觉时序模块组织；包含在助手讲话时发 backchannel / cut-in 的机制。它是动态模拟交互，而非真人实时实验。[1](#s1)[2](#s2)

公开接入协议采用 Gemini Live 形状的 WebSocket：输入 `realtimeInput.audio` 为 16 kHz PCM16、`realtimeInput.video` 为 JPEG 帧，工具结果为 `toolResponse.functionResponses`；输出 24 kHz PCM16、转写、工具调用、轮次完成及打断事件。远程 API 使用流式适配器，本地 stepped 适配器每 1 秒接收一段音频和近期帧，不能把后者的步长当成所有模型的原生步长。[4](#s4)

Computer use 的公开标准设置为每秒一帧，长边 1280、JPEG 85，允许 zoom；这给出了可复现的视频节奏，不表示所有五类世界都用同一采样频率。[10](#s10)

评分包含三阶段全部完成的 `p_task@1`、阶段完成情况、视觉相关事件 / 干扰、用户音频事件 / 非用户声音，以及接话、backchannel、响应延迟和语音自然度。任务检查读取环境状态 / 文件，事件按各自 rubric 评分。未到达的阶段与事件计失败，基础设施损坏的通话计 void。[2](#s2)[3](#s3)[4](#s4)

## GPT-Live-1.2 怎样输入输出

浏览器通过一个 WebRTC 连接发送麦克风和视频轨道，接收生成语音；JSON 数据通道负责转写、会话更新和委托事件。服务器用 `POST /v1/live/sessions` 交换 SDP，模型 ID 为 `gpt-live-1.2`。[6](#s6)[7](#s7)

视频可以来自摄像头 `getUserMedia`、屏幕 / 窗口 `getDisplayMedia` 或画布 `captureStream`。在 SDP offer 前添加 sendonly 视频 transceiver，协商 H.264，随后通过 `replaceTrack` 切换 / 关闭视频源；音频会话可以继续。服务端会采样、缩放视频帧，官方没有在已核对文档中给出固定模型处理 FPS。[7](#s7)

```text
麦克风 + 摄像头 / 屏幕 ──WebRTC──→ GPT-Live-1.2
扬声器 + 转写文字       ←─────────      │
                                    异步委托
                                       ↓
                           Responses 模型 / 自定义 Agent
                                       ↓
                                  工具 → 世界
```

前端自己决定反馈时机和何时委托；复杂推理与工具选择由后端承担。Responses delegation 由 OpenAI 管理后端调用，client delegation 接应用自己的 Agent。应用执行自定义函数、维护任务状态并回传结果。[6](#s6)[9](#s9)

**后端不接收前端的实时视频轨道。**Responses 模式下，1.2 每次委托最多自动抽取 8 帧交给支持图像的后端；自定义后端需要应用组织视觉上下文。这一设计必须与“前端持续看视频”分开理解。[9](#s9)

用户打断助手语音，后台任务可以继续；用户修订目标后，应用更新任务并处理旧结果。它适合测整个“实时前端 + 任务后端”，结果需要标明后端版本、推理强度与工具接口。[6](#s6)[9](#s9)

官方 1.2 发布页列出的视听评测为 ProactiveVideoQA、Charades、RepCount-A、OmniInteract 和 AV-SpeakerBench；语音评测含 τ-Voice 2.0、τ-Entity、FDB 1.5。该页未报告 DuplexWorld-Omni 分数。[5](#s5)

## 论文里的旧 GPT Live 基线有什么不同

排行榜中的 GPT Live 1 全三阶段任务成功率为 **30.1%**，无视觉 GPT Live 基线为 **24.8%**，闭源级联为 **31.7%**，无音频 Text + Vision 为 **41.9%**。这些是各完整系统在该协议下的结果。[3](#s3)

| 条件 | 旧 GPT Live 1 基线 | 新 GPT-Live-1.2 能力 |
| --- | --- | --- |
| 语音前端 | 原生双向音频 | 原生音频 + 视频 |
| 前端能否持续看到画面 | 不能；适配器明确说明无图像输入 | 可以通过 WebRTC 视频轨道 |
| 桌面视觉进入哪里 | Astra 后端，离散关键帧 | 前端持续视频，后端委托时使用抽取帧 / 应用上下文 |
| 工具执行 | Astra 后端调用 | 配置的 Responses 或自定义后端调用 |

当前 computer use 运行指南、启动脚本和 client delegation 代码显示：GPT Live 1 的语音模型不接收帧，Astra 在委托时和工具结果后读取最新截图，保留最近三张图。底层 Responses 适配器的旧注释还写有“仅用户轮结束送帧”，与当前 client 模式不同；复现应以选定模式的启动参数和逐次日志为准。[10](#s10)[11](#s11)[12](#s12)[13](#s13)

因此，将 1.2 接入时，需要同时升级媒体传输和视觉输入路径。只改 `model=gpt-live-1.2` 会保留旧“音频前端 + 后端截图”的路径，无法测试原生持续视觉收益。

已有 30.1% / 24.8% 不能直接解释为 1.2 的视觉增益；应固定相同后端和工具，重跑“1.2 完整音视频”与“1.2 无视频”对照。

## Skydive 怎样输入输出，怎样对应桌面子集

官方明确说明：整个桌面以 live video 持续送入模型，用户语音以 audio token 流直接输入；点击 / 输入 / 导航动作运行期间，模型继续看屏幕。用户可以改口、接管鼠标或停止。屏幕 overlay 显示文字、绘图和标注。[8](#s8)

```text
用户语音 / 文字 + 持续桌面视频
                    ↓
                 Skydive
          ├─ 点击 / 输入 / 导航 → 应用状态 → 新桌面视频
          └─ 屏幕文字 / 图形标注 → 用户反馈
```

官方将模型能力归于 GPT-6 家族，速度与 OSWorld 2.1 比较使用 GPT-6.1 Terra；没有确立它的内部实现就是“GPT-Live-1.2 + CUA 后端”。文章报告任务约 2 分钟，对照约 11 分钟，准确率相近；这些是 OSWorld 任务耗时，不是全双工纠正延迟。[8](#s8)

DuplexWorld 的 computer use 子集直接匹配实时屏幕共享、语音任务与执行中纠正。**动作接口需对齐：基准主要使用按应用组织的工具，Skydive 使用通用桌面操作。**例如基准会通过应用工具更改单元格或导出媒体，工具还去掉读取内容的能力以要求读屏；这与纯鼠标键盘 Agent 的动作粒度不同。[14](#s14)

用 Skydive 或自建 CUA 测这些场景时，可复用任务、事件和最终状态检查；若改成鼠标键盘动作，需明确标为该动作接口下的桌面评测，并保证语音 / 屏幕反馈接回同一会话。现有 API 接入指南面向模型服务，没有给出将 Skydive 桌面产品直接接入 WebSocket harness 的适配器。[4](#s4)[8](#s8)[14](#s14)

## 下一步最有价值的验证

1. **先复现 GPT Live 1 + Astra 的一小组任务**，核对委托、截图时机、工具执行及评分，建立可运行的参考系统。
2. **接入 GPT-Live-1.2 的原生音视频前端**，复用相同模拟用户、任务、后端和工具，测试完整音视频与无视频；保留旧截图路径作为系统对照。
3. **优先查看动态事件改善**：用户指向、静默通知、执行时出现的新状态、改口后恢复。同时报告最终任务成功、视觉事件正确响应、误介入和响应延迟。
4. **再测自建 Skydive 类 CUA**：复用 134 项桌面任务与状态检查，明确应用工具或鼠标键盘接口；对准边执行边接受用户纠正的能力。

这给出了现成、实在的研究起点：**原生持续视觉进入实时前端后，能否改善多轮任务执行，而非仅改善视频问答？**DuplexWorld-Omni 已提供主要任务闭环；新增实验先围绕具体系统差异展开。

## 来源

<a id="s1"></a>1. [DuplexWorld-Omni 原论文，2026-12-09](https://arxiv.org/abs/2612.14354)。
<a id="s2"></a>2. [官方代码 README：任务、交互、用户、评分](https://github.com/duplexworld/duplexworld-benchmark/blob/main/omni/README.md)。
<a id="s3"></a>3. [官方排行榜：模型版本、任务与对话指标](https://duplexworld.github.io/omni/project_page/leaderboard.html)。
<a id="s4"></a>4. [自定义模型接入协议](https://github.com/duplexworld/duplexworld-benchmark/blob/main/omni/docs/EVALUATE_YOUR_MODEL.md)。
<a id="s5"></a>5. [GPT-Live-1.2 官方发布与评测](https://openai.com/index/introducing-gpt-live-1-2/)。
<a id="s6"></a>6. [GPT-Live-1.2 模型输入输出](https://developers.openai.com/api/docs/models/gpt-live-1.2)；[API 入门](https://developers.openai.com/api/docs/guides/live)。
<a id="s7"></a>7. [WebRTC：视频、屏幕、画布、媒体与事件](https://developers.openai.com/api/docs/guides/voice-webrtc?api=live#share-video)。
<a id="s8"></a>8. [Skydive 官方介绍与 OSWorld 2.1 结果](https://openai.com/index/meet-skydive/)。
<a id="s9"></a>9. [Live 委托：后端视频帧、工具与任务状态](https://developers.openai.com/api/docs/guides/live-delegation#add-images-and-visual-context)。
<a id="s10"></a>10. [Computer use 实际运行设置](https://github.com/duplexworld/duplexworld-benchmark/blob/main/omni/worlds/computeruseworld/docs/RUN_SETTINGS.md)。
<a id="s11"></a>11. [GPT Live client delegation 启动脚本](https://github.com/duplexworld/duplexworld-benchmark/blob/main/omni/baselines/open_runs/start_gptlive_azure_bridge.sh)。
<a id="s12"></a>12. [GPT Live Azure 后端循环代码](https://github.com/duplexworld/duplexworld-benchmark/blob/main/omni/baselines/live_bridge/backends/openai_client_delegation.py)。
<a id="s13"></a>13. [旧 Live / Realtime 媒体适配器](https://github.com/duplexworld/duplexworld-benchmark/blob/main/omni/baselines/live_bridge/backends/openai_rt.py)。
<a id="s14"></a>14. [Computer use 任务、应用工具与最终状态检查](https://github.com/duplexworld/duplexworld-benchmark/blob/main/omni/worlds/computeruseworld/README.md)。
