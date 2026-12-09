---
name: startup-animation-maker
description: Create a Codex startup animation from character and lighting references, generate aligned eye-opening keyframes and native-speed video, composite a scan and title, and optionally package the selected take into the Windows startup plugin. Use for new characters or production changes to an existing Codex intro.
---

# Make a Codex startup animation

Use the user's reference clip to measure the action and scan pattern. Use the character references to build new keyframes. Deliver a playable preview with source assets and disclose any failed visual checks before changing the active plugin.

## Select references and make keyframes

1. Inspect the supplied images side by side. Assign identity, rendering style, lighting, and composition to references separately. Compare the candidate's actual face and lighting at a usable crop. For a new character, draw linework, shading, and color treatment from that character's references. If the previous character's frame is only a layout guide, describe the crop and landmarks or use a neutral layout sketch. An exact style match is appropriate only when intentionally requested.
2. Take the composition from the specified reference section. In the approved Saki layout, one lateral half of the face sits at the right edge, leaving space on the left for the wordmark. Check where the nose axis and eye land. Keep the backlit hair more luminous than the face, while a soft fill preserves readable, healthy skin midtones and dimensional eyelid shadows. Judge exposure in the cheek and forehead independently from the dark background. Aim for clear skin with gentle moisture and subtle texture. Carry forward the candidate's actual palette and use hair to cover the ear when it fits the design.
3. Establish the open-eye plate first. Make the closed plate from the same shot with a localized eyelid edit. Lock framing, skin exposure, eye position, iris size, gaze, hair, ornaments, and background across plates. If the edit drifts, retain the common base outside the eye and use a soft, eye-shaped mask strictly within the necessary lid and lash area. Match the edit's tone using unchanged skin near the boundary before compositing. At full size, compare equal crops of the eyebrow, lid, under-eye and cheek across the open frame, generated edit, and blended result. Check for visible bands, tint changes and seams even when pixels outside the mask are identical. Correct a visible seam before video generation.
4. For an internally lit gold iris, place warm gold along the lower radial fibers and retain a dark pupil, a strong upper-lid shadow and natural corneal catchlights. Let the lid reveal the light. The approved look uses no full glowing ring, halo, or exposure pulse over the face.

## Generate and select a native-speed take

1. Use a service with explicit first and last frame fields. Use the closed plate as Start and the open plate as End. Confirm the chosen service and model can use both. For an ordinary free web workflow, validate current access before uploading and avoid purchases or card prompts. If the authenticated embedded page cannot receive an image from the clipboard or its automated chooser times out, bring that specific tab to the foreground and use the visible upload control with the native file dialog. Verify both thumbnails before submitting. An embedded model page and its standalone URL can apply different quota even in the same browser.
2. Ask for a locked shot with one continuous upper-lid lift. Describe a thin amber sliver, a visible half-open eye, and an eased settle into the final pose. Ask the model to keep hair, gaze, earring, and lighting still. Keep text and scan effects out of the generation. A longer clip may only extend holds, so duration alone is not an action control.
3. Download an original MP4 and inspect equal eye crops at the first frame, during the lift, and after the eye settles. The reference action used for Saki went from a sliver around 2.75 s to fully open around 3.9 s. Measure those events in the new model output rather than assuming the prompt was followed. Compare under-eye and cheek color with both input plates before blaming the final render. Reject a distracting tone seam or flicker, a second blink, a jump out of the half-open phase, a shifted pupil or head, or an altered final iris. If prompts repeatedly miss the motion, evaluate a half-open keyframe or another qualified model. Stop retrying when the current path stops improving or hits a real access limit.
4. Keep the model's action at native speed. Use the full character frame for the moving shot. Keep only the useful part of the open hold and end on the exact last frame used. A model approximation or a local fallback can be shown as an explicitly labeled preview. Do not present a retimed or fabricated fallback as the model result.

## Composite, compare, and package

1. Use [the render helper](scripts/render_intro.py) with the accepted clip, the measured iris-onset time, the stable source out-point, and an optional authorized audio track. Run it with `--help` for concrete parameters. It expects a 16:9 or near-16:9 shot with the character on the right. Use an isolated render output. The lead-in and tail are adjustable, so there is no fixed seven-second target.
2. Build the scan from the model's own first frame, overlap it with the closed-eye hold, and keep the foreground live while it fades in. Inspect the reference for actual sweep direction, independent trace origins, and which regions acquire texture first. For the selected smooth Saki preset, hair gains texture first and the face and lashes follow. Smooth stepping during the closed scan without changing the timing or frames used for the eye opening. Avoid switching between a separately generated still and the native shot at either edit, which can look like a reset.
3. Align the wordmark light sweep with the first visible iris. Keep both centered subtitle lines and all three terminal status lines legible and check each timing individually, particularly the final ready line. The accepted design keeps CODEX as the main launch identity. Reserve a character-name title for a deliberately character-led version.
4. Check the scan-to-portrait junction, native eyelid sequence, timing of each line of text, static tail junction, audio, and full decode. Report observable shortcomings such as a fast eyelid lift or an eye that re-closes. For Windows delivery, test the launcher in preview mode with the packaged asset.
5. Update the active plugin only for the selected export. Use the existing local marketplace and enabled plugin identity. Keep one active MP4 in the package, source for the launcher, required attribution, and the reusable tooling. Keep reference boards, model drafts, render caches, and alternate previews outside the repository. Verify the installed asset matches the chosen export and distinguish the dedicated startup shortcut from the in-Codex preview skill.

## Run the helper

Use Python with `numpy` and `opencv-python-headless`, plus a local FFmpeg build with `drawtext`, `libass`, `libx264`, and AAC. Supply a Windows font directory or use `--fonts-dir` for compatible font files. Example using measured source times from the approved Saki version:

```powershell
python .agents/skills/startup-animation-maker/scripts/render_intro.py --video source.mp4 --output intro.mp4 --eye-onset 1.0 --end 2.375 --audio cue.mp4
```

The renderer outputs 1080p / 60 fps. It only interpolates frames up to `--closed-until`, and the visible eye-opening is sampled at its original presentation times.
