# Codex Saki 启动动画

仓库包含 Windows 片头插件和从参考图制作新角色片头的 Codex 技能。插件当前使用已选定的 Saki 平滑扫描版。成片约 5.15 秒，1080p / 60 fps。

## 使用插件

在仓库根目录运行：

```powershell
codex plugin marketplace add "$PWD"
codex plugin add codex-whale-intro@codex-whale-local
```

双击 `plugins/codex-whale-intro/CodexWhaleIntro.exe` 可先播放片头再打开 Codex。预览用法、构建方法和素材署名见 [插件说明](plugins/codex-whale-intro/README.md)。

## 制作新角色片头

从此仓库启动 Codex，调用 `$startup-animation-maker` 并提供人物参考图、动作参考片和目标构图。技能包含首尾帧制作、原速睁眼验收、扫描衔接、文字时间线和插件打包。执行参数和环境要求见 [制作技能](.agents/skills/startup-animation-maker/SKILL.md)。
