# Codex Saki 启动动画

当前版使用 Wan 3.0 三秒原片的睁眼段。平滑扫描在约 2.19 秒结束。金瞳先露出，`CODEX` 字标约在 2.98 秒开始逐渐点亮。正常播放约 4.91 秒，输出为 1920×1080、60 fps。

## 启动 Codex

在本目录运行以下命令，为当前 Windows 用户启用冷启动片头。

```powershell
powershell.exe -NoProfile -File .\windows\native-startup.ps1
```

通过开始菜单、任务栏或桌面现有入口启动 Microsoft Store 版 ChatGPT / Codex，每个新启动的 Codex 主进程只播放一次片头。从托盘完全退出后再打开，会启动一个新的主进程。只关闭窗口、缩到托盘、最小化或切回原窗口时，沿用当前主进程。监听程序等待 Windows 的窗口事件，收到事件后核对 Codex 的应用包和进程创建时间。冷启动时，播放器先请求将 Codex 主窗口最大化，再在该显示器的工作区内播放，给任务栏留出空间。如果窗口未及时完成最大化，播放器会使用当时的窗口范围并继续跟随其变化。手动预览沿用独立窗口。

窗口宽高比在 16∶9 至 2.05∶1 之间时，片头铺满播放区域。其他窗口比例完整显示视频，留边使用接近画面暗部的深蓝黑色。

播到片尾时，若 Codex 仍在加载，角色保持轻微的待机动作。播放器检测对话输入框或登录控件，信号持续约 0.9 秒才视为就绪。界面就绪后，片头直接淡入下方的 Codex 窗口。额外等待满 10 秒时也会退场。按 `Esc`、空格、回车或点击画面可随时跳过。监听随登录启动，商店应用仍照常更新。

要停用监听及其登录启动项，给安装命令加上 `-Uninstall`。双击 `CodexWhaleIntro.exe` 也可使用手动片头入口。移动插件目录后，从新位置再次运行安装命令以更新启动路径。

排查漏播时，可以打开 `%LOCALAPPDATA%\CodexWhaleIntro\startup.log`，查看主窗口检测、播放器启动和结束的记录。

## 安装手动预览插件

在包含 `.agents` 和 `plugins` 的工作目录中执行以下命令。安装后，在 Codex 的插件列表中选择「Codex Saki 启动动画」，发送「预览 Codex 启动动画」。

```powershell
codex plugin marketplace add "$PWD"
codex plugin add codex-whale-intro@codex-whale-local
```

也可以从本目录运行 `Start-Process .\CodexWhaleIntro.exe -ArgumentList '--preview' -WindowStyle Hidden` 预览正常播放。直接打开 `assets/intro.mp4` 会看到完整的待机缓冲段。

## 素材与构建

角色段使用 Wan 3.0 的原速视频。开场扫描从模型视频首帧开始。待机从最后一张使用的源帧接入。头部和领口随呼吸起伏，角膜原有高光轻微明暗变化，虹膜缓慢移开一点再回正。外侧发梢稍晚回落。待机预先写入同一个视频。`assets/intro.handoff-ms.txt` 指明播放器接管淡出和等待的位置。音效在进入待机前淡出，`assets` 附上游授权声明和署名。

待机开始时沿用原片末尾的运动方向，让头部起伏逐渐接上。两次浅眨眼分别从待机第 2.90 秒和第 7.40 秒开始，眼睑用 0.30 秒降至约 40% 和 43% 的开度，再用 0.60 秒缓慢睁开。眨眼取自开场睁眼段的眼睑帧，眉毛、前额、脸颊跟随待机整体运动，头部呼吸独立运行。

用制作技能的合成脚本复现当前版本时，以修整过脸颊轮廓的 1080p 三秒原片作为 `--video`，使用 `--lead 1.64 --scan-end 2.19 --eye-onset 0.75 --title-cue 2.98 --closed-until 0.633333333 --end 2.90 --idle-from 2.43 --idle-breath 9 --idle-eye 0.86875 0.45370 --idle-hair-lag 0.19 --tail 11 --idle-life 1.0 --blink-range 0.40 2.40 --blink-skip 1.60 1.70`。重渲已有素材时，可先导出至临时路径，再用 FFmpeg 的 `-map 0:v -map 1:a -c copy` 从原成片保留一份完整音轨。

- 演示与时间范围。[黑色大肥鱼启动，0:27](https://www.bilibili.com/video/BV1wspE6EE8b/?t=27)
- LeeRolling 集成的参考素材。[2K 音频来源](https://github.com/LeeRolling/dsh-boot-suite/tree/5aa5cde893e7abc0fe4e38fde6eeb176da580cb9/templates/whale-girl-scan)
- 片库与超分版。[NativeDog1](https://github.com/NativeDog1/dsh-boot-animation) · [1catmint1](https://github.com/1catmint1/dsh-boot-animation-8k)

在本目录运行 `powershell.exe -NoProfile -File .\windows\build.ps1` 可用 Windows .NET Framework 附带的 C# 编译器重新构建启动器。
