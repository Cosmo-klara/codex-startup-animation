---
name: whale-intro
description: Preview the Saki startup animation in a local Windows window when the user explicitly asks to play or preview the Codex intro, including requests under its former whale intro name.
---

# Preview the Saki startup animation

On the local Windows host, resolve `../../CodexWhaleIntro.exe` relative to this
skill's own directory. Pass its absolute path to `Start-Process` with
`-ArgumentList '--preview' -WindowStyle Hidden`. Launch the preview only when requested. The video
plays in a separate window and can be dismissed with Escape or a click.

On hosts without a Windows desktop, point the user to `../../assets/intro.mp4`
in the plugin directory. The packaged video includes the full waiting section.
