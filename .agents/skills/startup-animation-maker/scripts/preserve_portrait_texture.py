"""Carry restrained luminance detail into an aligned portrait video upscale."""

import argparse
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np


def smoothstep(values):
    values = np.clip(values, 0, 1)
    return values * values * (3 - 2 * values)


def blend_frames(source, enhanced, target, ffmpeg, protection):
    original = cv2.VideoCapture(str(source))
    upscale = cv2.VideoCapture(str(enhanced))
    try:
        if not original.isOpened() or not upscale.isOpened():
            raise ValueError("Could not open both input videos.")
        dimensions = (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT)
        source_width, source_height = (int(original.get(prop)) for prop in dimensions)
        width, height = (int(upscale.get(prop)) for prop in dimensions)
        fps = upscale.get(cv2.CAP_PROP_FPS)
        frame_count = int(upscale.get(cv2.CAP_PROP_FRAME_COUNT))
        if fps <= 0 or frame_count <= 0 or not math.isclose(fps, original.get(cv2.CAP_PROP_FPS)):
            raise ValueError("Inputs need the same positive, constant frame rate.")
        if frame_count != int(original.get(cv2.CAP_PROP_FRAME_COUNT)):
            raise ValueError("Inputs must have the same frame count and matching frames.")
        if (width < source_width or height < source_height or width % 2 or height % 2
                or not math.isclose(width * source_height, height * source_width, rel_tol=0.002)):
            raise ValueError("The upscale must keep the original aspect ratio and have even dimensions.")

        left, top, right, bottom = protection
        columns = np.linspace(0, 1, width, dtype=np.float32)[None, :]
        rows = np.linspace(0, 1, height, dtype=np.float32)[:, None]
        face = smoothstep((columns - left) / (right - left)) * smoothstep((rows - top) / (bottom - top))
        detail_strength = np.float32(0.36) * (1 - face)
        command = [
            ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-f", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0",
            "-an", "-vf", "scale=out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264",
            "-preset", "fast", "-crf", "15", "-threads", "6", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", str(target),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                for index in range(frame_count):
                    ok, low = original.read()
                    enhanced_ok, ai = upscale.read()
                    if not ok or not enhanced_ok:
                        raise ValueError(f"Missing input frame {index}.")
                    base = cv2.resize(low, (width, height), interpolation=cv2.INTER_LANCZOS4)
                    ycrcb = cv2.cvtColor(base, cv2.COLOR_BGR2YCrCb)
                    luma = ycrcb[:, :, 0]
                    enhanced_luma = cv2.cvtColor(ai, cv2.COLOR_BGR2GRAY)
                    detail = cv2.subtract(enhanced_luma, luma, dtype=cv2.CV_32F)
                    detail -= cv2.GaussianBlur(detail, (0, 0), 2.2)
                    detail *= detail_strength
                    np.clip(detail, -5, 5, out=detail)
                    luma[:] = np.clip(np.rint(luma + detail), 0, 255).astype(np.uint8)
                    encoder.stdin.write(cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR).tobytes())
            finally:
                encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg could not encode the portrait clip.")
    finally:
        original.release()
        upscale.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Original model video.")
    parser.add_argument("--enhanced", type=Path, required=True, help="Frame-aligned upscale.")
    parser.add_argument("--output", type=Path, required=True, help="Path to a new silent MP4.")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg command or absolute path.")
    parser.add_argument("--protect", type=float, nargs=4, required=True,
                        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="Normalized upper-left feather bounds for a portrait at the right edge.")
    args = parser.parse_args()
    left, top, right, bottom = args.protect
    if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
        parser.error("Protection bounds must be ordered coordinates between 0 and 1.")
    if args.output.suffix.lower() != ".mp4" or args.output.exists():
        parser.error("Choose a new .mp4 output path.")
    ffmpeg = shutil.which(args.ffmpeg)
    if not ffmpeg:
        parser.error("FFmpeg was not found. Supply --ffmpeg with its executable path.")

    cv2.setNumThreads(4)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="portrait-texture-", dir=args.output.parent) as work:
        temporary_output = Path(work) / args.output.name
        blend_frames(args.source, args.enhanced, temporary_output, ffmpeg, args.protect)
        temporary_output.rename(args.output)
    print(args.output.resolve())


if __name__ == "__main__":
    main()
