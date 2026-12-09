# Codex Saki 启动动画

最终版采用 4 秒素材中的睁眼段和已选定的平滑扫描开场。成片包含 Saki 金瞳睁开、`CODEX` 字标掠光、启动状态文字和音效，约 5.15 秒，1920×1080，60 fps。

## 启动 Codex

在 Windows 双击桌面的「Codex（Saki 启动动画）」或本目录的 `CodexWhaleIntro.exe`。片头播完后会打开本机通过 Microsoft Store 安装的 ChatGPT / Codex。按 `Esc`、空格、回车，或点击画面可提前进入。移动启动器时，请将 `assets` 目录一同移动。

## 安装手动预览插件

在包含 `.agents` 和 `plugins` 的工作目录中执行以下命令。安装后，在 Codex 的插件列表中选择「Codex Saki 启动动画」，发送「预览 Codex 启动动画」。

```powershell
codex plugin marketplace add "$PWD"
codex plugin add codex-whale-intro@codex-whale-local
```

也可以直接打开 `assets/intro.mp4`，或从本目录运行 `Start-Process .\CodexWhaleIntro.exe -ArgumentList '--preview' -WindowStyle Hidden` 只播放动画。

## 素材与构建

角色段使用 Wan 2.2 从 Saki 闭眼和睁眼关键帧生成的原速视频。开场扫描从模型视频首帧开始，覆盖原片闭眼段的大部分。睁眼稳定后，以剪辑点的同一帧停留并淡出。音效沿用参考素材，`assets` 附上游授权声明和署名。

- 演示与时间范围。[黑色大肥鱼启动，0:27](https://www.bilibili.com/video/BV1wspE6EE8b/?t=27)
- LeeRolling 集成的参考素材。[2K 音频来源](https://github.com/LeeRolling/dsh-boot-suite/tree/5aa5cde893e7abc0fe4e38fde6eeb176da580cb9/templates/whale-girl-scan)
- 片库与超分版。[NativeDog1](https://github.com/NativeDog1/dsh-boot-animation) · [1catmint1](https://github.com/1catmint1/dsh-boot-animation-8k)

在本目录运行 `powershell.exe -NoProfile -File .\windows\build.ps1` 可用 Windows .NET Framework 附带的 C# 编译器重新构建启动器。
