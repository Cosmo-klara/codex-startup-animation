# 预览 Saki 启动动画

这是 `whale-intro` 技能的中文阅读版。用户明确要求预览 Codex 片头时使用，也适用于沿用「鲸鱼娘片头」旧称的预览请求。 [英文原文](../../plugins/codex-whale-intro/skills/whale-intro/SKILL.md)

在有 Windows 桌面的本机上，以**英文技能文件所在目录**为起点，找到相对路径 `../../CodexWhaleIntro.exe`。将启动器的绝对路径传给 PowerShell 的 `Start-Process`，并附上 `-ArgumentList '--preview' -WindowStyle Hidden`。播放器会在独立窗口中打开，可以按 `Esc` 或点击画面关闭。

如果当前环境没有 Windows 桌面，可以在支持视频播放的环境中打开插件随附的 `intro.mp4`。直接打开文件会播出完整的待机段。 [片头视频](../../plugins/codex-whale-intro/assets/intro.mp4)
