# Codex Saki 启动动画

当前版采用同一条 4 秒素材中的原速睁眼段。平滑扫描在约 2.19 秒结束，金瞳露出时点亮 `CODEX` 字标。成片约 4.83 秒，1920×1080，60 fps。

## 启动 Codex

在本目录运行以下命令，为当前 Windows 用户启用冷启动片头。

```powershell
powershell.exe -NoProfile -File .\windows\native-startup.ps1
```

通过开始菜单、任务栏或桌面现有入口启动 Microsoft Store 版 ChatGPT / Codex，每个新启动的 Codex 主进程只播放一次片头。从托盘完全退出后再打开，会启动一个新的主进程。只关闭窗口、缩到托盘、最小化或切回原窗口时，沿用当前主进程。监听程序等待 Windows 的窗口事件，收到事件后核对 Codex 的应用包和进程创建时间。片尾如果仍检测不到输入框等可交互控件，画面会停在淡出前，最长额外等待 10 秒。按 `Esc`、空格、回车或点击画面可随时跳过。监听随登录启动，商店应用仍照常更新。

要停用监听及其登录启动项，给安装命令加上 `-Uninstall`。双击 `CodexWhaleIntro.exe` 也可使用手动片头入口。移动插件目录后，从新位置再次运行安装命令以更新启动路径。

排查漏播时，可以打开 `%LOCALAPPDATA%\CodexWhaleIntro\startup.log`，查看主窗口检测、播放器启动和结束的记录。

## 安装手动预览插件

在包含 `.agents` 和 `plugins` 的工作目录中执行以下命令。安装后，在 Codex 的插件列表中选择「Codex Saki 启动动画」，发送「预览 Codex 启动动画」。

```powershell
codex plugin marketplace add "$PWD"
codex plugin add codex-whale-intro@codex-whale-local
```

也可以直接打开 `assets/intro.mp4`，或从本目录运行 `Start-Process .\CodexWhaleIntro.exe -ArgumentList '--preview' -WindowStyle Hidden` 只播放动画。

## 素材与构建

角色段使用 Wan 2.2 从 Saki 闭眼和睁眼关键帧生成的原速视频。开场扫描从模型视频首帧开始，覆盖原片闭眼段的大部分。睁眼稳定后，以剪辑点的同一帧停留并淡出。音效沿用参考素材，`assets` 附上游授权声明和署名。

用制作技能的合成脚本复现当前节奏时，角色段入点设为 `--lead 1.39`，扫描结束设为 `--scan-end 2.19`。原片使用 `--eye-onset 1.0 --closed-until 0.9375 --end 2.375`。

- 演示与时间范围。[黑色大肥鱼启动，0:27](https://www.bilibili.com/video/BV1wspE6EE8b/?t=27)
- LeeRolling 集成的参考素材。[2K 音频来源](https://github.com/LeeRolling/dsh-boot-suite/tree/5aa5cde893e7abc0fe4e38fde6eeb176da580cb9/templates/whale-girl-scan)
- 片库与超分版。[NativeDog1](https://github.com/NativeDog1/dsh-boot-animation) · [1catmint1](https://github.com/1catmint1/dsh-boot-animation-8k)

在本目录运行 `powershell.exe -NoProfile -File .\windows\build.ps1` 可用 Windows .NET Framework 附带的 C# 编译器重新构建启动器。
