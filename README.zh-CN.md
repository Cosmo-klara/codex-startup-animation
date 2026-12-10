# Codex Saki 启动动画

[English](README.md)

仓库包含 Windows 片头插件和从参考图制作新角色片头的 Codex 技能。插件使用 Saki 的 Wan 3.0 三秒原片，沿用加快开场的平滑扫描。正常播放约 4.91 秒，1080p / 60 fps。

## 让 Codex 安装

需要在 Windows 上使用 Microsoft Store 版 Codex，并让本机的 Codex 可以运行 Git 和 PowerShell。将下面整段复制到 Codex 聊天：

```text
请在这台 Windows 电脑上安装 Codex Saki 启动动画，并启用原生 Codex 冷启动时自动播放。

1. 从 https://github.com/Cosmo-klara/codex-startup-animation.git 获取 main 分支，放在会长期保留的本地目录。如果已有同一仓库，优先使用现有副本并更新，保留我的本地改动。
2. 在仓库根目录用 PowerShell 运行：
   codex plugin marketplace add "$PWD"
   codex plugin add codex-whale-intro@codex-whale-local
   如果已注册指向同一目录的 codex-whale-local，直接执行第二条。
3. 在仓库根目录运行以下命令，为当前 Windows 用户启用自动播放：
   powershell.exe -NoProfile -File .\plugins\codex-whale-intro\windows\native-startup.ps1
4. 检查插件安装结果，确认脚本输出监听已启用和启动快捷方式路径。告诉我安装版本和仓库路径。保留当前 Codex 会话运行。
```

安装完成后，从托盘完全退出 Codex，再用原来的开始菜单、任务栏或桌面图标打开。Codex 会先最大化，再播放片头，任务栏保持可见。保留仓库目录，因为冷启动监听会从那里运行。

## 手动安装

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

## 致谢

- 感谢 **LeeRolling** 提供扫描睁眼的创作参考和集成模板。Saki 片头音效取自其中的 2K 原片音轨。 [原视频 0:27](https://www.bilibili.com/video/BV1wspE6EE8b/?t=27) · [dsh-boot-suite](https://github.com/LeeRolling/dsh-boot-suite) · [2K 模板素材说明](https://github.com/LeeRolling/dsh-boot-suite/blob/5aa5cde893e7abc0fe4e38fde6eeb176da580cb9/templates/whale-girl-scan/NOTICE.md)
- 感谢 **NativeDog1** 的片库收录并分发原始参考片段。模板说明中，原始动画的创作者仍待确认。 [dsh-boot-animation](https://github.com/NativeDog1/dsh-boot-animation) · [上游 BSD-3-Clause 声明](plugins/codex-whale-intro/assets/LICENSE-NATIVEDOG1.txt)
- 感谢 **1catmint1** 制作参考片段的 8K 超分版。 [dsh-boot-animation-8k](https://github.com/1catmint1/dsh-boot-animation-8k) · [上游 BSD-3-Clause 声明](plugins/codex-whale-intro/assets/LICENSE-1CATMINT1.txt)

仓库附有上游素材的 BSD-3-Clause 声明。目前仓库尚未设定项目整体许可证。片头音效的原作者和单独授权条款仍待核实。 [LeeRolling 的许可与致谢](https://github.com/LeeRolling/dsh-boot-suite#许可与致谢)
