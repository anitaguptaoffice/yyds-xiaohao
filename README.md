# 《阴阳师》同区小号开荒资料

给后续视觉模型使用。目标是从已创建的国服小号开始，完成引导，在同区把阴阳师升到 40 级，储备至少 100 抽等值资源。这两个数字是备战目标，联动卡池和碎片转赠按当期国服规则核对。

- [playbook.json](playbook.json) 包含阶段目标、奖励核验、进度字段和续跑条件。先读 `start_here` 和 `evaluation.first_run`。
- [guide.html](guide.html) 包含开荒路线、来源和视频时间点。克隆后在本地浏览器打开，可以直接看 [screenshots](screenshots) 中的 14 张画面。
- [onmyoji_cn.txt](onmyoji_cn.txt) 是 Lumine 2 的中文游戏提示词。

## 在 4090 机器上接手

```sh
git clone https://github.com/anitaguptaoffice/yyds-xiaohao.git
cd yyds-xiaohao
```

1. 给视觉模型 `playbook.json` 和 `evaluation.reference_screens` 中列出的 7 个标注样本，逐个核对界面识别与下一步判断。
2. 使用已配置的 Lumine 2 时，将 `onmyoji_cn.txt` 放到其 `client/prompts/games/`，启动客户端时传 `--game onmyoji_cn`。每次通过 `--instruction` 指定一个阶段目标。[Lumine 2 客户端配置](https://github.com/LumineResearch/Lumine2/blob/main/client/docs/CONFIGURATION.md#e-prompts-and-new-games)
3. 从已登录且区服、角色都已确认的小号窗口开始。首轮依次核实进入庭院、完成一场探索、领取并核实一笔免费奖励。每段完成后按任务文件保存进度。

已经核对文件引用、截图和抽数算例。实机验收待执行。
