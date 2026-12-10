# 《阴阳师》同区小号开荒资料

给后续视觉模型使用。目标是从已创建的国服小号开始，完成引导，在同区把阴阳师升到 40 级，储备至少 100 抽等值资源。这两个数字是备战目标，联动卡池和碎片转赠按当期国服规则核对。

- [playbook.json](playbook.json) 包含阶段目标、奖励核验、进度字段和续跑条件。先读 `start_here` 和 `evaluation.live_comparison`。
- [guide.html](guide.html) 包含开荒路线、来源和视频时间点。克隆后在本地浏览器打开，可以直接看游戏画面。
- [onmyoji_cn.txt](onmyoji_cn.txt) 是 Lumine 2 的中文游戏提示词。
- [run_onmyoji.py](run_onmyoji.py) 是 GUI-Owl 的截图回放和 Windows 逐步点击入口。

## 在 4090 机器上接手

```sh
git clone https://github.com/anitaguptaoffice/yyds-xiaohao.git
git clone https://github.com/LumineResearch/Lumine2.git
```

### 首跑 Lumine 2

以 Windows 国服 PC 客户端为例。下载中文 `LumineResearch/Lumine2` 完整权重，按上游说明在 `Lumine2/server/` 安装并启动服务。RTX 4090 可用原生 Windows 安装路线。首轮使用 Adaptive Thinking，保留启动后的服务窗口。 [中文模型权重](https://huggingface.co/LumineResearch/Lumine2) · [原生 Windows 服务安装](https://github.com/LumineResearch/Lumine2/blob/main/server/docs/INSTALL.md#native-windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -ModelPath "C:\models\Lumine2"
powershell -ExecutionPolicy Bypass -File .\start.ps1 -ServerHost 127.0.0.1 --reasoning --idle-reset-secs 3600
```

在另一窗口打开 `Lumine2/client/`。先确认 `/health` 返回 `reasoning: true`，再从已登录、区服和角色已确认的新号开始。运行后的倒计时内切回游戏窗口，确认截图、鼠标移动和单击都作用在游戏里。 [Lumine 2 客户端安装](https://github.com/LumineResearch/Lumine2/blob/main/client/docs/INSTALL.md) · [自定义游戏提示词](https://github.com/LumineResearch/Lumine2/blob/main/client/docs/CONFIGURATION.md#prompts)

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
powershell -ExecutionPolicy Bypass -File .\install.ps1
Copy-Item ..\..\yyds-xiaohao\onmyoji_cn.txt .\prompts\games\onmyoji_cn.txt
$playbook = Get-Content ..\..\yyds-xiaohao\playbook.json -Raw -Encoding UTF8 | ConvertFrom-Json
$env:MODEL_API_URL = 'http://127.0.0.1:8000/v1/chat/completions'
$stage = 'tutorial'
$instruction = $playbook.lumine_usage.first_instruction
.\.venv\Scripts\python.exe run.py --game onmyoji_cn --instruction $instruction --start-delay 5 --execution-data-path "execution_data/onmyoji-$stage-$(Get-Date -Format 'yyyyMMdd-HHmmss').jsonl"
```

每段达标或需要接管时按 `Ctrl+F12` 停止，留一张截图并记下结果。强制召唤和画符由操作方完成，随后重跑最后一行继续教程。庭院可用后依次用 `$stage = 'first_exploration'`、`$stage = 'claim_first_reward'`，每次将 `$instruction` 设为 `$playbook.lumine_usage.followup_instructions.$stage` 后重跑最后一行。Lumine 客户端保存动作日志，操作方按 `progress_record` 保存游戏进度和到账证据。

### 实机对照怎么验收

按 `evaluation.live_comparison` 记录四项结果。单项在相近的起始界面和解锁状态下对照，分别记录完成、卡住或不可用，以及误点和接管次数。租借以「我的借用」显示系统待宵姑获鸟为准。探索以胜利结算为准。领奖以到账提示或余额变化为准。

NorthCUA-Nano 是待接入的通用 GUI 对照，当前仓库还没有它的适配和游戏实测。它的官方运行入口和模型说明见上游。 [NorthCUA](https://github.com/beipo-ai/NorthCUA) · [NorthCUA-Nano 模型卡](https://huggingface.co/beipo-ai/NorthCUA-Nano)

### GUI-Owl 1.5 8B Instruct 对照

用支持截图输入的 OpenAI 兼容服务启动模型。例如在 4090 的 Linux 环境中，可从 vLLM 启动。Windows 客户端与推理服务可分开运行，由 `--api` 指定 Windows 可访问的 `/v1` 地址。以下是起步配置，目标机器尚未实测。 [GUI-Owl 模型与部署说明](https://huggingface.co/mPLUG/GUI-Owl-1.5-8B-Instruct)

```sh
cd yyds-xiaohao
vllm serve mPLUG/GUI-Owl-1.5-8B-Instruct --max-model-len 8192 --port 8000
```

模型服务就绪后，在仓库目录的另一个终端运行回放。

```sh
python run_onmyoji.py --replay
```

回放使用 [replay_cases.json](replay_cases.json) 中的 8 个独立视频片段。它逐项输出界面、动作、余额或点击范围的判定。视频有剪辑，片段用于验证判断，连续交互需要在实际窗口验收。

实际在 Windows 上，从已登录且区服、角色已确认的小号窗口开始。先观察一帧，再用 `--apply` 逐步执行。

```powershell
python -m pip install -r requirements.txt
python run_onmyoji.py --window "阴阳师"
python run_onmyoji.py --window "阴阳师" --apply
```

首轮验收进入庭院、打一场探索、领取并核实一笔免费奖励。出现新手教程强制召唤或画符时，手动完成后用相同命令续跑。程序将进度与截图写入 `progress.json` 和 `progress-evidence/`，重启后先读实际画面。首轮通过后，可用 `--through-reserve` 继续验证 40 级与 100 抽储备。花勾、抽卡和赠予在本流程之外。

运行 `python -m unittest -v` 可检查视频文件引用、模型响应接入、领奖验收、续跑与停止条件。测试使用本地模拟服务，实机和真实模型评分待在 4090 上执行。
