# Codex Saki 启动动画

仓库包含 Windows 片头插件和从参考图制作新角色片头的 Codex 技能。插件使用 Saki 的 Wan 3.0 三秒原片，沿用加快开场的平滑扫描。正常播放约 4.91 秒，1080p / 60 fps。

## 使用插件

在仓库根目录运行：

```powershell
codex plugin marketplace add "$PWD"
codex plugin add codex-whale-intro@codex-whale-local
```

在 Windows 上运行 `powershell.exe -NoProfile -File .\plugins\codex-whale-intro\windows\native-startup.ps1`，即可让商店版 Codex 在冷启动时自动播放片头。片尾可以保持轻微的呼吸起伏和发丝摆动，等 Codex 界面就绪后淡出。也可通过独立启动器手动播放。停用方法、预览用法、构建方法和素材署名见 [插件说明](plugins/codex-whale-intro/README.md)。

## 制作新角色片头

从此仓库启动 Codex，调用 `$startup-animation-maker` 并提供人物参考图、动作参考片和目标构图。技能包含首尾帧制作、原速睁眼验收、扫描衔接、文字时间线和插件打包。执行参数和环境要求见 [制作技能](.agents/skills/startup-animation-maker/SKILL.md)。

## 中文文档

- [启动动画制作流程](docs/zh-CN/startup-animation-maker.md)
- [Saki 的 4 秒生成提示词与实测节奏](docs/zh-CN/saki-video-prompt.md)
- [Saki 启动动画预览说明](docs/zh-CN/whale-intro-preview.md)
- [素材许可证中文译文](docs/zh-CN/asset-licenses.md)
