# Codex Saki Startup Animation

[简体中文](README.zh-CN.md)

A community-made startup animation for the Microsoft Store edition of Codex on Windows. It opens with a scan, followed by Saki opening her eye and the CODEX wordmark lighting up. The animation is 1080p at 60 fps and normally takes about five seconds. If Codex is still loading, Saki stays in motion until the window is ready or the wait limit is reached.

## Ask Codex to install it

Open a Codex chat on the Windows PC where you want the animation and paste this prompt.

```text
Install the Codex Saki Startup Animation on this Windows PC and enable automatic playback when the Microsoft Store edition of Codex starts.

1. Get the main branch of https://github.com/Cosmo-klara/codex-startup-animation.git in a permanent local directory. If this repository is already cloned, reuse it and preserve my local changes.
2. From the repository root, run these commands in PowerShell:
   codex plugin marketplace add "$PWD"
   codex plugin add codex-whale-intro@codex-whale-local
   If codex-whale-local is already registered to the same directory, run only the second command.
3. Enable automatic playback for the current Windows user:
   powershell.exe -NoProfile -File .\plugins\codex-whale-intro\windows\native-startup.ps1
4. Verify the installed plugin version, that the watcher is running, and where its Startup shortcut points. Report the version and local repository path. Keep the current Codex session running.
```

After installation, quit Codex from the system tray and reopen it from your usual Start menu, taskbar, or desktop shortcut. The launcher maximizes the Codex window and plays the animation inside the display's work area, leaving the taskbar visible. Keep the repository in place because the Startup shortcut points to its launcher.

## Install manually

Clone the repository and run the following commands from its root in PowerShell.

```powershell
codex plugin marketplace add "$PWD"
codex plugin add codex-whale-intro@codex-whale-local
powershell.exe -NoProfile -File .\plugins\codex-whale-intro\windows\native-startup.ps1
```

Ask Codex to “preview the Codex startup animation” for a manual preview. To disable automatic playback, run the last command again with `-Uninstall`. See the [plugin guide](plugins/codex-whale-intro/README.md) for troubleshooting and build instructions.

## Make an animation with a different character

Open this repository in Codex and invoke [`$startup-animation-maker`](.agents/skills/startup-animation-maker/SKILL.md) with character references, a motion reference, and your intended framing. The skill covers the first and last frames, reviewing the eye-opening motion at native speed, compositing the scan and wordmark, and packaging the result. Saki's eye-opening shot uses Wan 3.0.

## Acknowledgements

- **LeeRolling** for the project that inspired the scan and eye-opening sequence, and for maintaining the 2K template. The Saki intro uses audio extracted from the clip bundled with that template. [Reference video, starting at 0:27](https://www.bilibili.com/video/BV1wspE6EE8b/?t=27) · [dsh-boot-suite](https://github.com/LeeRolling/dsh-boot-suite) · [2K template credits](https://github.com/LeeRolling/dsh-boot-suite/blob/5aa5cde893e7abc0fe4e38fde6eeb176da580cb9/templates/whale-girl-scan/NOTICE.md)
- **NativeDog1** for distributing the original reference clip in the upstream clip library. The template credits leave the original animation creator unconfirmed. [dsh-boot-animation](https://github.com/NativeDog1/dsh-boot-animation) · [Upstream BSD-3-Clause notice](plugins/codex-whale-intro/assets/LICENSE-NATIVEDOG1.txt)
- **1catmint1** for the 8K upscale of the reference clip. [dsh-boot-animation-8k](https://github.com/1catmint1/dsh-boot-animation-8k) · [Upstream BSD-3-Clause notice](plugins/codex-whale-intro/assets/LICENSE-1CATMINT1.txt)

The BSD-3-Clause notices document upstream media terms. This repository currently has no project-wide license. The audio's original creator and separate reuse terms have yet to be verified. [LeeRolling's license and credits](https://github.com/LeeRolling/dsh-boot-suite#许可与致谢)
