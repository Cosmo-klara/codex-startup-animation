"""Render a Windows Codex intro from a native-speed first/last-frame source."""

import argparse
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "assets"
width, height, fps = 1920, 1080, 60


def smooth(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)

def blend(first, second, weight):
    return cv2.addWeighted(first, 1 - weight, second, weight, 0)

def ass_time(seconds):
    centiseconds = round(seconds * 100)
    minutes, rem = divmod(centiseconds, 6000)
    secs, cents = divmod(rem, 100)
    return f"0:{minutes:02}:{secs:02}.{cents:02}"

def prepare_text_filters(work, fonts_dir, cue, title_cue, duration):
    for name in ("consola.ttf", "consolab.ttf", "msyh.ttc", "seguisb.ttf"):
        shutil.copyfile(fonts_dir / name, work / name)
    fonts = work / "fonts"
    fonts.mkdir(exist_ok=True)
    for name in ("arial.ttf", "arialbi.ttf"):
        shutil.copyfile(fonts_dir / name, fonts / name)

    outline_start = 1.60
    outline_end = title_cue + 0.62
    outline_duration = round((title_cue - outline_start)*1000)
    title = (ASSETS / "title.ass").read_text(encoding="utf-8-sig")
    title = title.replace("0:00:01.78,0:00:03.69", f"{ass_time(outline_start)},{ass_time(outline_end)}")
    title = title.replace("0:00:02.86,0:00:07.10", f"{ass_time(title_cue)},{ass_time(duration+0.10)}")
    title = title.replace(r"\t(0,1090,", f"\\t(0,{outline_duration},")

    sweep_start = ass_time(title_cue + 0.035)
    sweep_end = ass_time(title_cue + 0.55)
    for layer, width, paint in (
        (4, 130, r"\1c&HFFDCC1&\1a&H52&\3c&HFFC890&\3a&H9A&\bord3\blur5"),
        (5, 49, r"\1c&HFFF8E7&\1a&H2A&\bord0\blur0.9"),
    ):
        first_clip = f"\\clip({100-width},390,100,569)"
        last_clip = f"\\clip(946,390,{946+width},569)"
        travel = f"\\t(0,485,1,{last_clip})"
        tags = r"\an5\pos(524,480)" + paint + r"\fad(20,70)" + first_clip + travel
        title += f"\nDialogue: {layer},{sweep_start},{sweep_end},Title,,0,0,0,,{{{tags}}}CODEX"
    (work / "saki-continuous.ass").write_text(title, encoding="utf-8")


    captions = (
        ("seguisb.ttf", "Codex", "120", 71, 25, "EDF5FC", 0.00, 0.14),
        ("consolab.ttf", "AI CODING AGENT", "120", 110, 14, "DFEDF7", 0.02, 0.18),
        ("consolab.ttf", "WORKSPACE", "61", 195, 15, "DDEAF4", 0.20, 0.18),
        ("consolab.ttf", "CONTEXT", "61", 214, 15, "DDEAF4", 0.45, 0.18),
        ("consolab.ttf", "TOOLS", "61", 233, 15, "C6E8F3", 0.67, 0.18),
        ("consolab.ttf", "SESSION", "61", 252, 15, "DDEAF4", 0.95, 0.18),
        ("consolab.ttf", "DESKTOP", "1855-tw", 69, 15, "E8F5FF", 0.02, 0.18),
        ("consolab.ttf", "WINDOWS", "1855-tw", 88, 15, "E8F5FF", 0.05, 0.18),
        ("consolab.ttf", "ENVIRONMENT", "1804", 391, 14, "E8F5FF", 0.17, 0.18),
        ("consolab.ttf", "LOCAL", "1804", 409, 14, "E8F5FF", 0.74, 0.18),
        ("msyh.ttc", "进 入 工 作 区", "519-tw/2", 575, 30, "DDF3FF", cue, 0.28),
        ("consolab.ttf", "A I   C O D I N G   W O R K S P A C E", "514-tw/2", 626, 16, "EAF4FF", cue+0.05, 0.30),
        ("consola.ttf", "> loading workspace...", "155", 705, 16, "79E4D1", cue-0.47, 0.16),
        ("consola.ttf", "> initializing session...", "155", 729, 16, "79E4D1", cue+0.24, 0.16),
        ("consolab.ttf", "> ready", "155", 752, 16, "8DF8DD", cue+0.65, 0.13),
        ("consolab.ttf", "EDIT / REVIEW / TEST", "61", 971, 14, "DDEAF4", 0.03, 0.18),
    )
    filters = []
    for i, (font, caption, x, y, size, color, start, fade) in enumerate(captions):
        filename = f"caption-{i}.txt"
        (work / filename).write_text(caption, encoding="utf-8")
        conf = f"fontfile={font}:textfile={filename}:x='{x}':y={y}:fontsize={size}:fontcolor=0x{color}"
        filters.append(f"drawtext={conf}:alpha='clip((t-{start:.4f})/{fade:.4f},0,1)'")
    cursor_at = cue + 0.78
    filters.append(
        f"drawbox=x=218:y=752:w=8:h=12:color=0x8DF8DD:t=fill:"
        f"enable='gte(t,{cursor_at:.4f})*lt(mod(t-{cursor_at:.4f},0.88),0.54)'"
    )
    filters += ["ass=saki-continuous.ass:fontsdir=fonts",
                f"fade=t=out:st={duration-0.32:.4f}:d=0.32", "setsar=1"]
    (work / "intro.filter").write_text(",\n".join(filters), encoding="utf-8")


def prepare_idle_motion(anchor, motion_reference):
    half_size = (width // 2, height // 2)
    anchor_gray, reference_gray = [
        cv2.cvtColor(cv2.resize(image, half_size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        for image in (anchor, motion_reference)
    ]
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(anchor_gray, reference_gray, None)
    flow = cv2.resize(flow * 2, (width, height), interpolation=cv2.INTER_LINEAR)
    flow = cv2.GaussianBlur(flow, (0, 0), 7)
    rows, columns = np.mgrid[:height, :width].astype(np.float32)
    x, y = columns / width, rows / height
    # Move the loose strands below the bow. Feather to still hair before reaching the face and jewelry.
    hair = smooth((x-0.11)/0.16) * smooth((0.68-x)/0.11) * smooth((y-0.35)/0.22)
    strength = hair * np.minimum(1, 12 / np.maximum(1, np.linalg.norm(flow, axis=2)))
    return np.stack((columns, rows), axis=-1), flow * strength[..., None]


def prepare_idle_breath(grid, pixels):
    columns, rows = grid[..., 0], grid[..., 1]
    x, y = columns / width, rows / height
    subject = smooth((x-0.15)/0.40)
    roll = math.radians(pixels * 0.035)
    # The face moves as one piece. A slightly larger lift at the neckline gives the pose depth.
    collar = smooth((y-0.72)/0.23) * smooth((x-0.68)/0.20)
    dx = pixels*0.24 + roll*(rows-height*0.92)
    dy = -pixels*(1+0.24*collar) - roll*(columns-width*0.94)
    return np.stack((dx, dy), axis=-1) * subject[..., None]


def idle_hair_amount(seconds):
    phase = seconds*math.tau/2.65
    return -0.50*math.sin(phase) + 0.39*(1-math.cos(phase))


def prepare_idle_eye(grid, anchor, center):
    eye_x, eye_y = center[0]*width, center[1]*height
    region = np.s_[max(0, int(eye_y-67)):min(height, int(eye_y+75)),
                   max(0, int(eye_x-115)):min(width, int(eye_x+115))]
    dx = grid[region][..., 0] - eye_x
    dy = grid[region][..., 1] - eye_y
    radius = np.sqrt((dx/111)**2 + (dy/72)**2)
    eyelid_clearance = smooth((dy+37)/16) * smooth((60-dy)/15)
    iris = (1-smooth((radius-0.60)/0.40)) * eyelid_clearance
    luma = cv2.cvtColor(anchor[region], cv2.COLOR_BGR2GRAY).astype(np.float32)
    # Isolate the already painted corneal reflections above the lower amber fibers.
    right_glint = np.exp(-0.5*(((dx-48)/17)**2 + ((dy+2)/8)**2))
    left_glint = np.exp(-0.5*(((dx+54)/10)**2 + ((dy+19)/5)**2))
    reflections = np.maximum(right_glint, left_glint) * smooth((luma-143)/79)
    return region, iris[..., None]*np.array([-2.8, 0.45], dtype=np.float32), reflections, iris

# ---- Lifelike idle: blinks from the real eyelid frames, saccades, pupil hippus, organic head motion ----
BLINKS = ((2.90, 0.0), (7.40, 0.05))  # (idle seconds, lowest lid height)
FIXATIONS = ((0.00, 0.0, 0.0), (0.75, -2.6, 0.5), (2.60, 1.2, -0.5), (4.40, -1.6, 0.9),
             (6.50, 2.2, 0.2), (8.20, -2.4, -0.3), (10.0, 0.0, 0.0))  # (idle seconds, dx, dy) content shift in pixels


def prepare_blink(source, last, eye, source_fps, closed_at, open_at):
    """Eyelid look-up table: crops of the real source frames between closed and open, matched to the last frame."""
    ex, ey = eye[0]*width, eye[1]*height
    x0, x1 = max(0, int(ex-470)), min(width, int(ex+310))
    y0, y1 = max(0, int(ey-263)), min(height, int(ey+180))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    # Replace the visible brow and both lash lines in the same pose. Feather above the brow.
    horizontal = smooth((xx-ex+470)/130) * smooth((ex+310-xx)/65)
    vertical = smooth((yy-ey+263)/69) * smooth((ey+180-yy)/67)
    opacity = (horizontal * vertical).astype(np.float32)
    ring = (opacity > 0.15) & (opacity < 0.55)
    last_region = last[y0:y1, x0:x1].astype(np.float32)
    last_gray = cv2.cvtColor(last[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
    window = cv2.createHanningWindow(last_gray.shape[::-1], cv2.CV_32F)
    local_x, local_y = xx-x0, yy-y0
    # Stabilize the skin above and below the lids while leaving the brow, lashes and iris intact.
    upper_skin = smooth((yy-ey+129)/20) * smooth((ey-77-yy)/24)
    lower_skin = smooth((yy-ey-69)/35) * smooth((ey+170-yy)/40)
    cheek_width = smooth((xx-ex+270)/105) * smooth((ex+270-xx)/95)
    skin_weight = np.maximum(upper_skin, lower_skin)*cheek_width
    half_size = ((x1-x0)//2, (y1-y0)//2)
    reference_gray = cv2.resize(last_gray, half_size, interpolation=cv2.INTER_AREA).astype(np.uint8)
    skin_flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    brow_top, brow_bottom = int(ey-175)-y0, int(ey-123)-y0
    brow_left, brow_right = max(0, int(ex-113)-x0), min(x1-x0, int(ex+112)-x0)
    brow_search = 32
    if brow_top >= brow_search and brow_bottom+brow_search <= y1-y0 and brow_right-brow_left >= 16:
        brow_reference = last_gray[brow_top:brow_bottom, brow_left:brow_right]
        brow_weight = (smooth((xx-ex+300)/139) * smooth((ex+289-xx)/127) *
                       smooth((yy-ey+263)/80) * smooth((ey-34-yy)/86))
    else:
        brow_reference = None
    crops = []
    first_index = min(round(closed_at*source_fps), len(source)-2)
    open_index = min(round(open_at*source_fps), len(source)-1)
    for index in range(first_index, open_index):
        crop = source[index][y0:y1, x0:x1].astype(np.float32)
        gray = cv2.cvtColor(np.clip(crop, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
        (sx, sy), _ = cv2.phaseCorrelate(last_gray, gray, window)
        if abs(sx) < 3 and abs(sy) < 3:
            crop = cv2.warpAffine(crop, np.float32([[1, 0, -sx], [0, 1, -sy]]), (x1-x0, y1-y0), borderMode=cv2.BORDER_REFLECT)
        if brow_reference is not None:
            current_brow = cv2.cvtColor(
                crop[brow_top-brow_search:brow_bottom+brow_search, brow_left:brow_right],
                cv2.COLOR_BGR2GRAY)
            scores = cv2.matchTemplate(current_brow, brow_reference, cv2.TM_CCOEFF_NORMED)[:, 0]
            peak = int(np.argmax(scores))
            if scores[peak] >= 0.60:
                shift = float(peak-brow_search)
                if 0 < peak < len(scores)-1:
                    left, center, right = scores[peak-1:peak+2]
                    curvature = left-2*center+right
                    if curvature < -1e-6:
                        shift += float(0.5*(left-right)/curvature)
                # Retain part of the measured source motion by remapping the brow in one layer.
                crop = cv2.remap(crop, local_x, local_y+0.55*shift*brow_weight, None,
                                 cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        crop = crop + (last_region[ring].mean(axis=0) - crop[ring].mean(axis=0))
        crop_gray = cv2.cvtColor(np.clip(crop, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        sample_gray = cv2.resize(crop_gray, half_size, interpolation=cv2.INTER_AREA)
        displacement = cv2.resize(skin_flow.calc(reference_gray, sample_gray, None)*2,
                                  (x1-x0, y1-y0), interpolation=cv2.INTER_LINEAR)
        displacement = cv2.GaussianBlur(displacement, (0, 0), 9)
        displacement = np.clip(displacement*0.50, -5, 5)*skin_weight[..., None]
        crop = cv2.remap(crop, local_x+displacement[..., 0], local_y+displacement[..., 1],
                         None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # Ease the low-frequency shading shift without mixing fine lash or skin detail.
        shading = cv2.GaussianBlur(last_region-crop, (0, 0), 12)
        crop += skin_weight[..., None]*0.45*np.clip(shading, -18, 18)
        crops.append(crop)
    crops.append(last_region)
    return dict(box=(y0, y1, x0, x1), mask=opacity[..., None], crops=crops,
                last_region=last_region)


def prepare_life(source, last, grid, args, source_fps):
    columns, rows = grid[..., 0], grid[..., 1]
    x, y = columns/width, rows/height
    luma = cv2.cvtColor(last, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return dict(
        columns=columns, rows=rows, x=x, y=y,
        subject=smooth((x-0.15)/0.40),
        lower=0.25 + 0.75*smooth((y-0.22)/0.55),
        collar=smooth((y-0.72)/0.23) * smooth((x-0.68)/0.20),
        hair=smooth((luma-85)/95) * (1-smooth((x-0.70)/0.06)),
        blink=prepare_blink(source, last, args.idle_eye, source_fps, args.blink_range[0], args.blink_range[1]))


def lid_height(t, close=0.32, reopen=0.42, close_curve=smooth):
    height_now = 1.0
    for start, lowest in BLINKS:
        dt = t - start
        if dt < 0:
            continue
        hold = 0.04
        if dt < close:
            value = 1 - (1-lowest)*float(close_curve(dt/close))
        elif dt < close+hold:
            value = lowest
        elif dt < close+hold+reopen:
            value = lowest + (1-lowest)*float(smooth((dt-close-hold)/reopen))
        else:
            continue
        height_now = min(height_now, value)
    return height_now


def gaze_shift(t):
    index = max(i for i, f in enumerate(FIXATIONS) if f[0] <= t)
    _, gx, gy = FIXATIONS[index]
    if index:
        _, px, py = FIXATIONS[index-1]
        w = float(smooth((t-FIXATIONS[index][0])/0.07))
        gx, gy = px + (gx-px)*w, py + (gy-py)*w
    # Microtremor keeps a held gaze from looking painted on.
    gx += 0.22*math.sin(t*math.tau*6.3) + 0.14*math.sin(t*math.tau*9.1 + 1.0)
    gy += 0.16*math.sin(t*math.tau*7.2 + 2.0)
    return gx, gy


def life_frame(life, last, position, t, idle_eye, args):
    ramp = float(smooth(t/0.65))
    strength = args.idle_life*ramp
    y0, y1, x0, x1 = life["blink"]["box"]
    lid = lid_height(t)
    portrait = last
    if lid < 0.999:
        blink = life["blink"]
        crops = blink["crops"]
        # Use one source pose per frame so the anchor brow cannot bleed through.
        crop = crops[round(lid*(len(crops)-1))]
        mask = blink["mask"]
        portrait = last.copy()
        portrait[y0:y1, x0:x1] = np.clip(blink["last_region"]*(1-mask) + crop*mask, 0, 255).astype(np.uint8)
    region, _, reflections, iris = idle_eye
    # Catchlight shimmer fades while the lid covers it.
    phase = t*math.tau/3.65
    gaze_weight = ramp*float(smooth((lid-0.78)/0.22))
    glow = 16*(0.67*math.sin(phase) + 0.22*(1-math.cos(phase))) * gaze_weight
    if portrait is last:
        portrait = last.copy()
    portrait[region] = np.clip(np.rint(portrait[region] + glow*reflections[..., None]), 0, 255).astype(np.uint8)
    # Gaze: quick saccades between fixations. The pupil also breathes in size (hippus).
    gx, gy = gaze_shift(t)
    position[region] -= gaze_weight*iris[..., None]*np.array([gx, gy], dtype=np.float32)
    eye_x, eye_y = args.idle_eye[0]*width, args.idle_eye[1]*height
    vx, vy = life["columns"][region] - eye_x, life["rows"][region] - eye_y
    pupil = np.exp(-(vx**2 + vy**2)/(2*20.0**2))
    hippus = 0.05*math.sin(t*math.tau/2.7) + 0.03*math.sin(t*math.tau/1.3 + 1.0)
    position[region] -= gaze_weight*(hippus*pupil)[..., None]*np.stack((vx, vy), axis=-1)
    # Head: breathing deforms top to bottom, drift and tiny roll are never periodic, a blink dips the head slightly.
    breath = t*math.tau/4.1 + 0.35*math.sin(t*math.tau/13)
    breath += 0.23*(1-math.cos(breath))
    inhale = (1-math.cos(breath))/2
    amount = args.idle_breath*strength
    dx = amount*0.32*inhale
    nod_lid = lid_height(t, close=0.13, reopen=0.30, close_curve=lambda phase: phase**2)
    dy = -amount*inhale*(0.74 + 0.26*life["lower"] + 0.26*life["collar"]) + 1.5*strength*(1-nod_lid)*life["lower"]
    dx = dx + 2.2*strength*(0.6*math.sin(0.61*t+0.4) + 0.4*math.sin(1.07*t+2.1))
    dy = dy + 1.4*strength*(0.6*math.sin(0.47*t+1.3) + 0.4*math.sin(0.93*t+0.2))
    roll = 0.0034*strength*math.sin(0.38*t+0.9) + 0.0012*strength*math.sin(0.83*t)
    dx = dx - roll*(life["rows"]-height*0.95)
    dy = dy + roll*(life["columns"]-width*0.90)
    position[..., 0] -= dx*life["subject"]
    position[..., 1] -= dy*life["subject"]
    out = cv2.remap(portrait, position, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # Rim-light shimmer travels along the bright strands and the whole frame breathes in exposure.
    wave = np.sin(math.tau*(t/2.2 - 1.3*(life["x"] + 0.6*life["y"])))
    gain = 1 + strength*(0.07*life["hair"]*wave + 0.015*inhale)
    return np.clip(out.astype(np.float32)*gain[..., None], 0, 255).astype(np.uint8)


def render(args, work):
    capture = cv2.VideoCapture(str(args.video))
    source_fps = capture.get(cv2.CAP_PROP_FPS)
    if not math.isfinite(source_fps) or source_fps <= 0:
        capture.release()
        raise ValueError(f"Cannot read frame rate from {args.video}")
    decoded = []
    max_frames = math.ceil(args.end*source_fps-1e-6) if args.end else math.inf
    try:
        while len(decoded) < max_frames:
            ok, frame = capture.read()
            if not ok:
                break
            decoded.append(frame)
    finally:
        capture.release()
    if not decoded or (len(decoded)-1)/source_fps <= args.eye_onset:
        raise ValueError("The selected video must extend beyond the measured eye-opening onset.")
    source = [cv2.resize(frame, (width, height), interpolation=cv2.INTER_LANCZOS4) for frame in decoded]
    closed_until = args.closed_until if args.closed_until is not None else max(0, args.eye_onset - 0.065)
    closed_interp_end = max(0, min(len(source)-1, math.floor(closed_until*source_fps)))
    shot_start = args.lead
    cue = shot_start + args.eye_onset
    title_cue = args.title_cue if args.title_cue is not None else cue
    scan_duration = min(args.scan_end, cue - 0.12)
    if scan_duration <= 0 or title_cue <= 1.60:
        raise ValueError("The title cue must be later than 1.60 s and the scan must end before the cue.")
    # Estimate small closed-eye motion at model resolution for visual interpolation during the scan.
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    h, w = decoded[0].shape[:2]
    rows, columns = np.mgrid[:h, :w].astype(np.float32)
    grid = np.stack((columns, rows), axis=-1)
    grayscale = [cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) for frame in decoded[:closed_interp_end+1]]
    motion = [
        (flow.calc(a, b, None), flow.calc(b, a, None))
        for a, b in zip(grayscale, grayscale[1:])
    ]

    def closed_frame(index, fraction):
        forward, backward = motion[index]
        warp_a = cv2.remap(decoded[index], grid-fraction*forward, None,
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        warp_b = cv2.remap(decoded[index+1], grid-(1-fraction)*backward, None,
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        merged = blend(warp_a, warp_b, fraction)
        return cv2.resize(merged, (width, height), interpolation=cv2.INTER_LANCZOS4)
    first, last = source[0], source[-1]
    shot_end = shot_start + len(source)/source_fps
    handoff_at = math.ceil(shot_end*fps-1e-6)/fps
    idle_reference = int(args.idle_from * source_fps) if args.idle_from is not None else None
    if idle_reference is not None and idle_reference >= len(source)-1:
        raise ValueError("The idle motion reference must precede the last source frame.")
    frame_count = round((shot_end + args.tail)*fps)
    duration = frame_count/fps
    if title_cue >= shot_end:
        raise ValueError("The title cue must precede the end of the live portrait.")
    if idle_reference is not None:
        idle_grid, idle_flow = prepare_idle_motion(last, source[idle_reference])
        breath_flow = prepare_idle_breath(idle_grid, args.idle_breath) if args.idle_breath else None
        tip_flow = None
        if args.idle_hair_lag:
            tips = smooth((0.62-idle_grid[..., 0]/width)/0.28) * smooth((idle_grid[..., 1]/height-0.50)/0.28)
            tip_flow = tips[..., None]*idle_flow
            idle_flow -= tip_flow
        idle_eye = prepare_idle_eye(idle_grid, last, args.idle_eye) if args.idle_eye else None
        life = prepare_life(source, last, idle_grid, args, source_fps) if args.idle_life else None
        if life is not None:
            lookback = min(len(source)-1, max(1, round(source_fps*0.20)))
            closing_frames = [cv2.cvtColor(cv2.resize(image, (width//2, height//2), interpolation=cv2.INTER_AREA),
                                           cv2.COLOR_BGR2GRAY) for image in (last, source[-1-lookback])]
            outgoing = cv2.resize(flow.calc(*closing_frames, None)*2, (width, height),
                                  interpolation=cv2.INTER_LINEAR)
            outgoing = cv2.GaussianBlur(outgoing, (0, 0), 6)
            outgoing *= np.minimum(1, 10/np.maximum(1, np.linalg.norm(outgoing, axis=2)))[..., None]


    # Build the lines from the same native first frame used to start playback.
    scan_width, scan_height = width // 2, height // 2
    small = cv2.resize(first, (scan_width, scan_height), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

    def extract_lines(frame):
        reduced = cv2.resize(frame, (scan_width, scan_height), interpolation=cv2.INTER_AREA)
        luminance = cv2.cvtColor(reduced, cv2.COLOR_BGR2GRAY)
        smoothed = cv2.GaussianBlur(luminance, (0, 0), 0.72)
        detail = cv2.absdiff(luminance, cv2.GaussianBlur(luminance, (0, 0), 2.35)).astype(np.float32)
        fine = cv2.Canny(smoothed, 29, 77, L2gradient=True).astype(np.float32) / 255
        ridges = np.clip((detail - 2.0) / 31.0, 0, 1)
        lines = np.clip(fine * 0.60 + ridges * 0.57, 0, 1)
        return lines, cv2.GaussianBlur(lines, (0, 0), 1.9)

    scan_count = min(len(source), max(1, int((scan_duration - shot_start) * source_fps) + 2))
    source_lines = [extract_lines(frame) for frame in source[:scan_count]]

    y, x = np.mgrid[:scan_height, :scan_width].astype(np.float32)
    u, v = x / scan_width, y / scan_height
    face = smooth((u-0.735)/0.077) * smooth((v-0.21)/0.16) * smooth((0.94-v)/0.13)
    crown = 0.15 + 0.70*v + 0.29*(1-u)
    side = 0.51 + 0.48*v + 0.19*(1-u) + 0.044*np.sin(13*u + 6*v)
    lower = 0.72 + 0.32*(1-u) + 0.28*v
    delay = crown*(1-smooth((v-0.26)/0.26)) + side*smooth((v-0.26)/0.26)
    lower_weight = smooth((v-0.57)/0.25)
    delay = delay*(1-lower_weight) + lower*lower_weight
    face_delay = 0.91 + 0.23*(1-v) + 0.17*(1-u)
    delay = cv2.GaussianBlur(delay*(1-face) + face_delay*face, (0, 0), 7.5)

    # A few curved traces cross the shaded cheek as the closed eyelid is scanned.
    mesh = np.zeros_like(gray)
    xs = np.arange(728, scan_width, 4)
    for row in (186, 210, 237, 268, 303, 344, 388, 434):
        ys = row + 0.0010*(xs-890)**2 + 0.075*(xs-816)
        curve = np.column_stack((xs, ys)).astype(np.int32)
        cv2.polylines(mesh, [curve], False, 176, 1, cv2.LINE_AA)
    ys = np.arange(171, 455, 5)
    for col in (758, 797, 837, 877, 918, 957):
        xs = col + 0.00073*(ys-270)**2 - 0.16*(ys-270)
        curve = np.column_stack((xs, ys)).astype(np.int32)
        cv2.polylines(mesh, [curve], False, 146, 1, cv2.LINE_AA)
    if args.eye_center is not None:
        target_x, target_y = args.eye_center
        offset_x = (target_x - 0.86) * scan_width
        offset_y = (target_y - 0.48) * scan_height
        translate = np.float32([[1, 0, offset_x], [0, 1, offset_y]])
        mesh = cv2.warpAffine(mesh, translate, (scan_width, scan_height))
    cheek = np.exp(-0.5*(((u-0.923)/0.119)**2 + ((v-0.54)/0.22)**2))
    skin = smooth((gray.astype(np.float32)-25)/38)
    mesh_strength = mesh.astype(np.float32)/255 * face * cheek * skin
    tint = np.array(args.scan_color, np.float32)


    # The crown and blue rim fill first. Lower strands and the cheek retain their traced state longer.
    texture_start = 0.99 + 0.20*smooth((v-0.12)/0.64) + 0.052*(1-u) + 0.14*face
    difference = texture_start - (delay + 0.14)
    texture_start = 0.5*(texture_start + delay + 0.14 + np.sqrt(difference**2 + 0.045**2))
    texture_start = cv2.GaussianBlur(texture_start, (0, 0), 9.0)

    def scan_frame(t, native_frame, native_index, fraction):
        t *= 1.90 / scan_duration
        settled = float(smooth((t-1.78)/0.12))
        fill = smooth((t-texture_start)/0.46)
        exposure = 0.055*smooth(t/0.38)
        opacity = settled + (1-settled)*(exposure + (1-exposure)*fill)
        opacity = cv2.resize(opacity.astype(np.float32), (width, height), interpolation=cv2.INTER_LINEAR)
        base = np.clip(native_frame.astype(np.float32)*opacity[..., None] + 0.5, 0, 255).astype(np.uint8)

        elapsed = t - delay
        trace = smooth((elapsed+0.015)/0.26)
        front = np.exp(-0.5*((elapsed-0.058)/0.088)**2) * smooth((elapsed+0.085)/0.16)
        lines_a, halo_a = source_lines[native_index]
        lines_b, halo_b = source_lines[min(native_index+1, scan_count-1)]
        lines = blend(lines_a, lines_b, fraction)
        halo = blend(halo_a, halo_b, fraction)
        line_retention = 1-smooth((t-texture_start-0.045)/0.40)
        structure = ((0.50*lines+0.15*halo)*trace + (0.62*lines+0.25*halo)*front)*line_retention
        mesh_retention = 1-smooth((t-texture_start-0.13)/0.39)
        mesh_progress = smooth((t-face_delay)/0.15)*mesh_retention
        scan_light = (structure + mesh_strength*mesh_progress*0.38)*(1-settled)
        scan_light = cv2.resize(scan_light.astype(np.float32), (width, height), interpolation=cv2.INTER_LINEAR)
        colored = np.clip(scan_light[..., None]*tint, 0, 255).astype(np.uint8)
        return cv2.add(base, colored)

    def frame(t):
        if t >= shot_end:
            if idle_reference is None or t <= handoff_at:
                return last
            idle_time = t - handoff_at
            hair_ramp = float(smooth(idle_time/0.65)) if life is not None else 1
            position = idle_grid - hair_ramp*idle_hair_amount(idle_time)*idle_flow
            if tip_flow is not None:
                lag_ramp = max(0.45, 3*args.idle_hair_lag)
                lag = args.idle_hair_lag*float(smooth(idle_time/lag_ramp))
                position -= 1.20*hair_ramp*idle_hair_amount(idle_time-lag)*tip_flow
            if life is not None:
                # Preserve the outgoing pose's velocity while the procedural motion eases in.
                position += outgoing*(idle_time*source_fps/lookback)*math.exp(-idle_time/0.23)
                return life_frame(life, last, position, idle_time, idle_eye, args)
            if breath_flow is not None:
                phase = idle_time*math.tau/3.65
                phase += 0.23*(1-math.cos(phase))
                position -= (1-math.cos(phase))/2 * breath_flow
            portrait = last
            if idle_eye is not None:
                region, gaze_flow, reflections, _iris = idle_eye
                glance_time = idle_time % 5.2
                focus = float(smooth((glance_time-0.38)/0.70) * smooth((2.55-glance_time)/0.82))
                position[region] -= focus*gaze_flow
                phase = idle_time*math.tau/3.65
                glow = 16*(0.67*math.sin(phase) + 0.22*(1-math.cos(phase)))
                portrait = last.copy()
                portrait[region] = np.clip(np.rint(last[region]+glow*reflections[..., None]), 0, 255).astype(np.uint8)
            return cv2.remap(portrait, position, None, cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_REFLECT)
        # The scan reveals the live plate while the source is still in its closed-eye hold.
        position = max(0.0, (t - shot_start) * source_fps)
        source_index = min(len(source) - 1, int(position + 1e-6))
        fraction = max(0.0, position - source_index)
        native_frame = source[source_index]
        # Match poses between source frames only while the eye is closed.
        if source_index < closed_interp_end and fraction > 1e-6:
            native_frame = closed_frame(source_index, fraction)
        if t < scan_duration:
            return scan_frame(t, native_frame, source_index, fraction)
        return native_frame


    prepare_text_filters(work, args.fonts_dir, cue, title_cue, duration)
    cmd = [args.ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
           "-thread_queue_size", "32", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0"]
    if args.audio:
        audio_end = handoff_at if idle_reference is not None else duration
        audio_filter = f"apad,afade=t=out:st={audio_end-0.42:.4f}:d=0.42,atrim=duration={audio_end:.4f}"
        if idle_reference is not None:
            audio_filter += ",apad"
        cmd += ["-i", str(args.audio), "-map", "0:v:0", "-map", "1:a:0",
                "-af", audio_filter,
                "-c:a", "aac", "-b:a", "160k"]
    # FFmpeg 7 removed -filter_script in favor of -/filter.
    version = subprocess.run([args.ffmpeg, "-version"], capture_output=True, text=True).stdout
    match = re.search(r"version\s+n?(\d+)", version)
    script_option = "-/filter:v" if match and int(match.group(1)) >= 7 else "-filter_script:v"
    cmd += [script_option, "intro.filter", "-c:v", "libx264", "-preset", "fast",
            "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-t", f"{duration:.4f}", str(args.output)]
    with subprocess.Popen(cmd, cwd=work, stdin=subprocess.PIPE) as process:
        for index in range(frame_count):
            process.stdin.write(frame(index/fps).tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("FFmpeg export failed")
    if idle_reference is not None:
        args.handoff_marker.write_text(f"{round(handoff_at*1000)}\n", encoding="ascii")
    elif args.force:
        args.handoff_marker.unlink(missing_ok=True)
    print(f"{args.output} ({frame_count} frames / {duration:.2f} s)")


def parse_color(value):
    value = value.removeprefix("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError("Use an RRGGBB scan color.")
    try:
        return [int(value[i:i+2], 16) for i in (4, 2, 0)]
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use an RRGGBB scan color.") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True, help="Native source MP4.")
    parser.add_argument("--output", type=Path, required=True, help="Export MP4.")
    parser.add_argument("--eye-onset", type=float, required=True, help="First iris reveal in the source, in seconds.")
    parser.add_argument("--title-cue", type=float, help="When the wordmark begins lighting up, in export seconds.")
    parser.add_argument("--end", type=float, help="Exclusive source out-point in seconds.")
    parser.add_argument("--closed-until", type=float, help="Last source time at which closed-eye interpolation is allowed.")
    parser.add_argument("--lead", type=float, default=1.70, help="Position of source frame zero in the introduction.")
    parser.add_argument("--scan-end", type=float, default=2.51, help="Time the scan finishes.")
    parser.add_argument("--tail", type=float, default=1.075, help="Seconds to hold and fade after the source out-point.")
    parser.add_argument("--idle-from", type=float, help="Earlier hair motion reference for the idle, in source seconds.")
    parser.add_argument("--idle-breath", type=float, default=0,
                        help="Subtle portrait lift during idle, in output pixels.")
    parser.add_argument("--idle-eye", type=float, nargs=2, metavar=("X", "Y"),
                        help="Normalized pupil center for a small focus shift and catchlight variation.")
    parser.add_argument("--idle-hair-lag", type=float, default=0,
                        help="Seconds the outer tips lag behind the rest of the idle hair.")
    parser.add_argument("--idle-life", type=float, default=0,
                        help="Strength of lifelike idle: real-eyelid blinks, saccades, pupil hippus, organic head motion (1 = standard).")
    parser.add_argument("--blink-range", type=float, nargs=2, default=(0.55, 2.30), metavar=("CLOSED", "OPEN"),
                        help="Source seconds with the eye fully closed and fully open, used as the eyelid lookup for blinks.")
    parser.add_argument("--eye-center", type=float, nargs=2, metavar=("X", "Y"), help="Normalized center of the visible eye for grid placement.")
    parser.add_argument("--scan-color", type=parse_color, default="52ADE8", help="Scan RGB hex, default 52ADE8.")
    parser.add_argument("--audio", type=Path, help="Optional existing cue or clip with an audio stream.")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable or absolute path.")
    parser.add_argument("--fonts-dir", type=Path, default=Path(os.environ.get("WINDIR", "C:/Windows"))/"Fonts")
    parser.add_argument("--force", action="store_true", help="Replace the named output.")
    args = parser.parse_args()
    for attr in ("video", "output", "audio", "fonts_dir"):
        path = getattr(args, attr)
        if path:
            setattr(args, attr, path.resolve())
    args.ffmpeg = shutil.which(args.ffmpeg)
    if not args.ffmpeg:
        parser.error("FFmpeg was not found. Supply --ffmpeg with its executable path.")
    if args.output in {args.video, args.audio}:
        parser.error("The output path must differ from the inputs.")
    if args.output.exists() and not args.force:
        parser.error("Output already exists. Choose a different path or specify --force.")
    args.handoff_marker = args.output.with_suffix(".handoff-ms.txt")
    if args.handoff_marker.exists() and not args.force:
        parser.error("The handoff marker already exists. Choose a different path or specify --force.")
    if not all(math.isfinite(getattr(args, name)) for name in ("eye_onset", "lead", "scan_end", "tail")):
        parser.error("Timeline settings must be finite seconds.")
    if args.title_cue is not None and not math.isfinite(args.title_cue):
        parser.error("--title-cue must be a finite time in seconds.")
    if args.end is not None and (not math.isfinite(args.end) or args.end <= args.eye_onset):
        parser.error("--end must follow the start of the eye opening.")
    if args.eye_onset < 0 or args.lead < 0 or args.tail < 0.42:
        parser.error("Set valid lead, onset and tail times. Tail must be at least 0.42 s.")
    if args.closed_until is not None and not 0 <= args.closed_until <= args.eye_onset:
        parser.error("--closed-until must be between zero and --eye-onset.")
    if args.idle_from is not None and (not math.isfinite(args.idle_from) or args.idle_from <= args.eye_onset):
        parser.error("--idle-from must follow the eye opening.")
    if not math.isfinite(args.idle_breath) or args.idle_breath < 0:
        parser.error("--idle-breath must be a finite, nonnegative pixel distance.")
    if not math.isfinite(args.idle_hair_lag) or args.idle_hair_lag < 0:
        parser.error("--idle-hair-lag must be a finite, nonnegative time in seconds.")
    if args.idle_eye and any(not 0 < value < 1 for value in args.idle_eye):
        parser.error("--idle-eye needs a normalized pupil center inside the frame.")
    if args.idle_life and (args.idle_from is None or not args.idle_eye):
        parser.error("--idle-life requires --idle-from and --idle-eye.")
    closed_at, open_at = args.blink_range
    if not all(map(math.isfinite, args.blink_range)) or not 0 <= closed_at < open_at:
        parser.error("--blink-range requires increasing, nonnegative source times.")
    if (args.idle_breath or args.idle_eye or args.idle_hair_lag) and args.idle_from is None:
        parser.error("Idle breathing, eye motion, and hair lag require --idle-from.")
    if args.eye_center and any(not 0 <= value <= 1 for value in args.eye_center):
        parser.error("--eye-center needs normalized coordinates between zero and one.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(3)
    with tempfile.TemporaryDirectory(prefix="codex-intro-") as scratch:
        render(args, Path(scratch))


if __name__ == "__main__":
    main()
