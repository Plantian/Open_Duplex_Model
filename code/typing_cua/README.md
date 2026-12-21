# 打字双工原型：Qwen3.5-4B + CUA

目标：在输入「请搜索一下北京的天气」时预填远端浏览器；**按一次 Enter 执行当前请求**。新输入使旧模型结果失效，停止撤销未执行的动作。输入到可见画面以 1 秒为优化目标，真实模型运行在 910B 上。

## 当前实现

- 网页对话窗通过 WebSocket 持续发送输入；100 ms 合并快速输入，中文输入法在 composition 完成时发送。
- Qwen3.5-4B 关闭 thinking，流式返回短 JSON，生成上限 96 tokens。明确的搜索指令保留完整原文参数；自然问句提取 `object` / `need`，将对象放在前面，减少搜索引擎误解整句问法。每个搜索词都必须来自当前输入。
- Chromium 运行在独立 X11 显示中。Playwright 管理窗口、定位已知搜索框并读取结果；**CUA Driver 负责原生键盘预填与 Enter 提交**。
- 默认直接打开真实 Bing 页面，原生键盘预填它的搜索框，按 Enter 后提交。取消在当前页面清空输入，避免重新导航打断后续输入。离线验收仍提供独立搜索入口与表单回执。
- Enter 在准备完成后执行；如果模型仍在规划，等待同一版本的结果。新请求撤销旧版本的等待和动作；同一版本防重复执行。Esc / 停止直接走规则，不等待模型。
- 停止不能撤销已经发送到浏览器的提交。动作前检查任务版本，浏览器输入与结果读取串行，取消时等待当前原生输入结束再释放锁。
- 页面显示输入到画面可见、模型提取、浏览器预填三种延迟；服务记录事件及浏览器真实表单请求。截图走独立锁，不占用键盘动作锁；支持 JPEG 92、无损 PNG、网页 / 完整桌面、原图 100% 与全屏。
- `ActionPlan` 带有任务 ID、版本、软件、动作和参数；`SoftwareAdapter` 定义准备、执行、观察和重置。当前实现 `BingAdapter`，用于接入后续软件适配器。

这是一套打字驱动的并发交互系统。当前 Qwen 只接收文本，Playwright 定位已知 Bing 搜索框，CUA 输入键盘动作；视觉规划、Jev 快控制模型、独立推理模型和多任务调度的接入方案见 [ARCHITECTURE.md](ARCHITECTURE.md)。

## 本地安装与测试

从项目根目录执行，使用 Python 3.11：

```bash
git clone --branch typing-cua-prototype https://github.com/Plantian/Open_Duplex_Model.git
cd Open_Duplex_Model
uv venv --python /usr/bin/python3.11 --system-site-packages .venv
uv pip install --python .venv/bin/python -e 'code/typing_cua[test,cua]'
sudo apt-get update
sudo apt-get install -y xvfb openbox dbus-x11 x11-utils fonts-noto-cjk libnss3 libasound2 libgbm1
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest code/typing_cua/tests -q
```

CUA Driver 的已验证 Python 包版本是 **0.73.7**；当前上游源码 0.80.0 尚未出现在本机可访问的包索引中。

启动离线链路测试，打开 `http://127.0.0.1:18080`：

```bash
bash code/typing_cua/scripts/run_local.sh --port 18080 \
  --fixture-model --driver cua --search-engine fixture \
  --output-dir code/typing_cua/outputs/local
```

离线模式明确显示 `offline-fixture`，不加载模型，不报告 4B 推理效果。真实 Chromium 和 CUA 输入仍运行。测试真实对话窗、原生输入与独立提交回执：

```bash
.venv/bin/python code/typing_cua/scripts/smoke.py \
  --output code/typing_cua/outputs/smoke
```

## 接入 910B

参考任务：`d7ee9e5be89742b6`，Trial `480184124`，当前已结束。新任务继承镜像 **`d918p6n1enlc2v6hct20`**、集群 20 / 用户组 96、单张 `ASCEND910B2` 与 BN 挂载；原任务不修改。

模型：`/mnt/bn/toutiao-arnold-hl/ymc/model/Qwen3.5-4B`。模型服务使用现有 `torch_npu` 与 Transformers，先以 eager 路径核实功能及延迟；网关也可接入已有的 OpenAI-compatible vLLM-Ascend 服务。

任务入口必须明确展示模型服务和网关的参数。模型先完成加载与 warmup，随后启动图形显示和浏览器。桌面、HTTP/WebSocket 网关使用 CPU，模型占一张 NPU。

可用手工启动入口（安装 wheel 和系统依赖之后）：

```bash
MODEL_PATH=/mnt/bn/toutiao-arnold-hl/ymc/model/Qwen3.5-4B \
OUTPUT_DIR=/mnt/bn/toutiao-arnold-hl/ymc/infer_results/duplex_typing/first_run \
bash code/typing_cua/scripts/run_910b.sh
```

从目标 Trial 实例复制 SSH 连接，保存为 `typing-cua-trial` 别名；本机转发网页端口：

```bash
ssh -N -L 18080:127.0.0.1:8080 typing-cua-trial
```

浏览器访问本机 `http://127.0.0.1:18080`。任务重试后按新的 Trial 重新连接。`execute-script` 用来检查进程和日志；持续交互使用独立 WebSocket 连接。

## 验收

检查增量预填、打字不提交、一次 Enter 执行、新输入替换旧内容、取消不提交。对真实 4B 报告 warmup 后的模型耗时、浏览器输入耗时与客户端可见耗时；20 个查询统计 P50 / P95 和小于 1 秒的比例。离线测试结果与 NPU 模型结果分别保存。

2026-12-21 本地初次闭环：真实 Chromium + CUA，四次输入到画面可见 **344–430 ms**，不含 4B 推理；独立表单回执确认只提交一次「北京的天气」。

最终 20 查询本地链路测试：**20/20 预填成功，客户端可见 P50 356 ms、P95 422 ms，20/20 小于 1 秒**。模型为明确标注的离线 fixture；这些数值用于测量真实桌面输入与显示开销，4B 在 910B 上的端到端指标另行测量。

## 真实 910B + Bing 验收与版本

2026-12-21 的旧版（额外 OK 提交）完成真实 Qwen3.5-4B 的端到端验收：

- 模型实际运行在 `npu:0`，浏览器与界面运行于独立 CPU / X11 环境，通过 SSH 隧道连接模型服务。
- 20 个公开查询全部成功，客户端可见预填 **P50 761 ms、P95 846 ms，20/20 小于 1 秒**。
- 实际私有分享链接的浏览器验证：北京天气 **823 ms** 可见，其中模型提取 359 ms、浏览器输入 275 ms。
- 真实 Bing 的增量预填、等待完整 OK、提交、重复 OK 防重和取消均通过；分享链接的 HTTP、WebSocket 和画面获取也已验证。

新版的操作是：输入搜索请求，观察右侧预填，按一次 Enter 执行；可在提交前改写请求，或按 Esc / 点击停止。新版实测记录与旧版分别列在 [VALIDATION.md](VALIDATION.md)，界面会显示使用者自己的可见延迟。

当前线上 Demo 将模型服务与桌面服务分开部署；`scripts/prepare_model_retry.py` 支持复用已经安装的 NPU 运行环境，并通过校验 SHA-256 的固定 wheel 运行代码。界面链接由 `mlx export` 创建，服务实际监听端口须使用导出命令返回的容器端口。
