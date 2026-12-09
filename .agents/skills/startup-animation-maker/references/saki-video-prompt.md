# Saki's approved 4-second source

This is the exact prompt submitted to Wan 2.2 I2V Lightning for the source used by the installed Saki smooth-scan intro. The generation used the closed frame `src/retouched/2.png` and open frame `src/retouched/1-glow-reference3.png`. The request set 4 seconds and 8 inference steps. The downloaded source was saved as `src/video/saki-eye-open-take02-native.mp4`, 832×480 at 16 fps.

## Submitted prompt

```text
A single continuous, locked-off 4-second extreme close-up matching the supplied first and last keyframes. 0.0–0.8 s: the visible eye rests fully closed. 0.8–1.5 s: the upper eyelid lifts just enough to reveal a narrow amber sliver. 1.5–2.3 s: it passes gradually through a clearly half-open eye, revealing more of the gold iris. 2.3–3.2 s: it continues smoothly to the fully open end-frame pose. 3.2–4.0 s: the eye holds open with an unwavering gaze. Golden light is contained in the lower radial fibers of the iris. Hair, face, earring, camera and lighting stay fixed. One slow eye opening, no blinking or cuts.
```

## Observed result and edit

In the actual source, the iris began to show around 1.0 s. The visible gold area reached about 90% of its settled size around 1.38 s. The source also had subtle motion in the head and hair. In the original smooth-scan cut, the shot starts at 1.70 s on the composite timeline. In the faster cut shipped in plugin 1.0.4, it starts at 1.39 s and the scan ends at 2.19 s. Both cuts use source motion at its original speed up to the exclusive out-point of 2.375 s. The title sweep follows the measured iris reveal. Measure the same cues again for each new generation.
