# 《阴阳师》同区小号开荒资料

给后续视觉模型使用。目标是从已创建的国服小号开始，完成引导，在同区把阴阳师升到 40 级，储备至少 100 抽等值资源。这两个数字是备战目标，联动卡池和碎片转赠按当期国服规则核对。

- [playbook.json](playbook.json) 包含阶段目标、奖励核验、进度字段和续跑条件。先读 `start_here` 和 `evaluation.first_run`。
- [guide.html](guide.html) 包含开荒路线、来源和视频时间点。克隆后在本地浏览器打开，可以直接看游戏画面。
- [onmyoji_cn.txt](onmyoji_cn.txt) 是 Lumine 2 的中文游戏提示词。
- [run_onmyoji.py](run_onmyoji.py) 将 `playbook.json` 的当前任务交给视觉模型，支持截图回放、Windows 游戏窗口观察和逐步点击。

## 在 4090 机器上接手

```sh
git clone https://github.com/anitaguptaoffice/yyds-xiaohao.git
cd yyds-xiaohao
```

### GUI-Owl 1.5 8B Instruct

用支持截图输入的 OpenAI 兼容服务启动模型。例如在 4090 的 Linux 环境中，可从 vLLM 启动。Windows 客户端与推理服务可分开运行，由 `--api` 指定 Windows 可访问的 `/v1` 地址。以下是起步配置，目标机器尚未实测。 [GUI-Owl 模型与部署说明](https://huggingface.co/mPLUG/GUI-Owl-1.5-8B-Instruct)

```sh
vllm serve mPLUG/GUI-Owl-1.5-8B-Instruct --max-model-len 8192 --port 8000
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

### Lumine 2

将 `onmyoji_cn.txt` 放到 Lumine 2 的 `client/prompts/games/`，启动时传 `--game onmyoji_cn`。通过 `--instruction` 一次指定一个阶段，由操作方核对画面并按任务文件保存进度。 [Lumine 2 客户端配置](https://github.com/LumineResearch/Lumine2/blob/main/client/docs/CONFIGURATION.md#e-prompts-and-new-games)

运行 `python -m unittest -v` 可检查视频文件引用、模型响应接入、领奖验收、续跑与停止条件。测试使用本地模拟服务，实机和真实模型评分待在 4090 上执行。
