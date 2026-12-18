#!/usr/bin/env python3
import argparse
from array import array
import math
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import wave


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Miniature_red_train_on_tracks_3ee794ee_1080p_7d82f5f3.mp4"
RATE = 48_000
BEAT = 0.625
FPS = 24
SOURCE_FRAMES = 311
PREROLL = 18          # opening frames (empty globe) used for the loop dissolve
EMPTY_START = 264     # 11.0 s: train has left, globe is empty
EMPTY_REPEATS = 3
EMPTY_FADE = 14
LOOP_FRAMES = SOURCE_FRAMES - PREROLL + EMPTY_REPEATS * (SOURCE_FRAMES - EMPTY_START - EMPTY_FADE)
LOOP_SECONDS = LOOP_FRAMES / FPS


class Sound:
    def __init__(self, seconds):
        self.tracks = [array("f", [0.0]) * round(seconds * RATE) for _ in range(2)]

    def add(self, start, length, volume, pan, voice):
        offset = round(start * RATE)
        left, right = self.tracks
        l_gain = volume * math.sqrt((1 - pan) / 2)
        r_gain = volume * math.sqrt((1 + pan) / 2)
        for i in range(round(length * RATE)):
            t = i / RATE
            envelope = min(1.0, t / 0.009, (length - t) / 0.05)
            value = envelope * voice(t)
            at = (offset + i) % len(left)
            left[at] += value * l_gain
            right[at] += value * r_gain

    def write(self, path, echo=False):
        left, right = self.tracks
        samples = array("h")
        for i, (l_sample, r_sample) in enumerate(zip(left, right)):
            if echo:
                l_sample += 0.15 * right[(i - 7200) % len(right)]
                r_sample += 0.15 * left[(i - 8640) % len(left)]
            samples.append(round(32767 * max(-1, min(1, l_sample))))
            samples.append(round(32767 * max(-1, min(1, r_sample))))
        if sys.byteorder != "little":
            samples.byteswap()
        with wave.open(str(path), "wb") as output:
            output.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            output.writeframes(samples.tobytes())


def tone(note, bell=False):
    angular = math.tau * 440 * 2 ** ((note - 69) / 12)

    def voice(t):
        phase = angular * t
        if bell:
            return (math.sin(phase) * math.exp(-3.2 * t)
                    + 0.40 * math.sin(phase * 2.01) * math.exp(-8 * t)
                    + 0.18 * math.sin(phase * 3.98) * math.exp(-14 * t))
        return (math.sin(phase) + 0.20 * math.sin(phase * 2)) * math.exp(-4.2 * t)

    return voice


def jingle(rng):
    phases = [(math.tau * frequency, rng.uniform(0, math.tau))
              for frequency in (1951, 2683, 3229, 4297, 5869)]

    def voice(t):
        ring = sum(math.sin(angular * t + phase) for angular, phase in phases) / len(phases)
        return math.exp(-24 * t) * (ring + 0.22 * rng.uniform(-1, 1))

    return voice


def music(path):
    chords = {
        "C": (48, 60, 64, 67), "G": (43, 59, 62, 67),
        "Am": (45, 57, 60, 64), "Em": (40, 55, 59, 64),
        "F": (41, 57, 60, 65), "Dm": (50, 57, 62, 65),
    }
    # Each row is a bar: accompaniment chord and (beat, MIDI note) melody.
    score = (
        ("C", ((0, 76), (1, 79), (2, 84), (3.5, 79))),
        ("G", ((0, 74), (1.5, 79), (2, 83), (3, 81))),
        ("Am", ((0, 76), (1, 81), (2.5, 84), (3.5, 83))),
        ("Em", ((0, 79), (1.5, 76), (3, 71))),
        ("F", ((0, 77), (1, 81), (2, 84), (3.5, 86))),
        ("C", ((0, 84), (1.5, 79), (3, 76))),
        ("Dm", ((0, 77), (1.5, 74), (2.5, 69))),
        ("G", ((0, 74), (1, 79), (2.5, 83))),
        ("C", ((0, 84), (1, 88), (2.5, 86), (3.5, 84))),
        ("G", ((0, 83), (1.5, 79), (2.5, 74), (3.5, 79))),
        ("Am", ((0, 81), (1, 84), (2, 88), (3.5, 84))),
        ("F", ((0, 81), (1.5, 77), (3, 72))),
        ("Dm", ((0, 74), (1, 77), (2, 81), (3, 86))),
        ("C", ((0, 84), (1, 79), (2.5, 76))),
        ("G", ((0, 74), (1, 79), (2, 77), (3, 74))),
        ("C", ((0, 72), (1.5, 76), (2.5, 72))),
    )
    bed = Sound(len(score) * 4 * BEAT)
    rng = random.Random(24)
    for bar, (chord, notes) in enumerate(score):
        start = bar * 4 * BEAT
        bass, low, middle, high = chords[chord]
        for beat, note in enumerate((bass, low, middle, high)):
            bed.add(start + beat * BEAT, 0.9, 0.09 if beat == 0 else 0.048, -0.25, tone(note))
        for beat, note in notes:
            bed.add(start + beat * BEAT, 1.16, 0.135, 0.25, tone(note, bell=True))
        for beat in (0.5, 1.5, 2.5, 3.0, 3.5):
            bed.add(start + beat * BEAT, 0.19, 0.064, rng.uniform(-0.55, 0.55), jingle(rng))
    bed.write(path, echo=True)


def steam_noise(rng):
    low, slow = 0.0, 0.0

    def voice(t):
        nonlocal low, slow
        low += 0.09 * (rng.uniform(-1, 1) - low)
        slow += 0.012 * (low - slow)
        pressure = (1 - math.exp(-85 * t)) * math.exp(-10 * t)
        click = math.sin(math.tau * 117 * t) * math.exp(-66 * t)
        return pressure * (3.4 * (low - slow) + 2.0 * slow) + 0.26 * click

    return voice


def whistle(t):
    phase = math.tau * (400 * t + 6 * math.sin(5.5 * t) / 5.5)
    breath = min(1.0, t / 0.17, (1.1 - t) / 0.33)
    return breath * (math.sin(phase) + 0.42 * math.sin(phase * 1.24)
                     + 0.20 * math.sin(phase * 2))


def steam(path):
    bed = Sound(LOOP_SECONDS)
    rng = random.Random(1830)
    for i in range(28):
        progress = i / 27
        volume = 0.13 * min(1, (progress + 0.04) * 5, (1.03 - progress) * 4)
        bed.add(0.15 + i * 0.37, 0.35, volume, 0.72 - 1.44 * progress, steam_noise(rng))
    bed.add(0.85, 1.1, 0.055, 0.58, whistle)
    bed.write(path)


def ffmpeg(*args):
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", *map(str, args)],
        check=True,
    )


def render_cycle(output, size, codec):
    # Register to the tight end framing so stabilization never exposes a border.
    t = f"(on/{FPS})"
    zoom = f"(1+0.00425*{t}-0.00006*max({t}-5,0)+0.00205*max({t}-10.5,0))/1.062"
    dx = f"-0.5*min({t}/4,1)+0.04*max({t}-10,0)"
    dy = f"-0.08*{t}"
    corners = []
    for i in range(4):
        x_sign = "+" if i % 2 else "-"
        y_sign = "+" if i >= 2 else "-"
        corners += [f"x{i}='W/2{x_sign}W/2*({zoom})+({dx})'",
                    f"y{i}='H/2{y_sign}H/2*({zoom})+({dy})'"]
    perspective = ":".join([*corners, "interpolation=cubic", "eval=frame"])

    # Everything plays at the source's real speed. The empty-globe ending is
    # lengthened by dissolving repeats of the real-time empty section, so the
    # snow keeps falling instead of slowing down. The last PREROLL frames
    # dissolve into the opening frames; the next loop starts right after them.
    segments = 2 + EMPTY_REPEATS
    labels = "".join(f"[s{i}]" for i in range(segments))
    filters = [f"[0:v]perspective={perspective},format=yuv444p,split={segments}{labels}",
               f"[s0]trim=start_frame={PREROLL},setpts=PTS-STARTPTS[c0]",
               f"[s1]trim=end_frame={PREROLL},setpts=PTS-STARTPTS[head]"]
    length = SOURCE_FRAMES - PREROLL
    chain = "c0"
    for i in range(EMPTY_REPEATS):
        filters.append(f"[s{i + 2}]trim=start_frame={EMPTY_START},setpts=PTS-STARTPTS[e{i}]")
        filters.append(f"[{chain}][e{i}]xfade=duration={EMPTY_FADE / FPS:.6f}:"
                       f"offset={(length - EMPTY_FADE) / FPS:.6f}[c{i + 1}]")
        length += SOURCE_FRAMES - EMPTY_START - EMPTY_FADE
        chain = f"c{i + 1}"
    filters.append(
        f"[{chain}][head]xfade=duration={PREROLL / FPS:.6f}:"
        f"offset={(length - PREROLL) / FPS:.6f},"
        f"scale={size.replace('x', ':')}:flags=lanczos,setsar=1,format=yuv420p[out]"
    )
    ffmpeg(
        "-i", SOURCE, "-filter_complex", ";".join(filters),
        "-map", "[out]", "-an", "-frames:v", LOOP_FRAMES,
        *codec, output,
    )


# The 4K source is upscaled 720p, so HEVC at CRF 24 is visually identical to
# high-bitrate H.264 at about a third of the size (~7.5 Mb/s, ~3.5 GB/hour).
HEVC = ("-c:v", "libx265", "-preset", "slow", "-crf", "24", "-tag:v", "hvc1",
        "-x265-params", f"log-level=error:keyint={2 * FPS}:vbv-maxrate=20000:vbv-bufsize=40000")
H264 = ("-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "high",
        "-g", 2 * FPS, "-maxrate", "30M", "-bufsize", "60M")


def mux(video, music_track, steam_track, seconds, output):
    ffmpeg(
        "-stream_loop", "-1", "-i", video,
        "-stream_loop", "-1", "-i", music_track,
        "-stream_loop", "-1", "-i", steam_track,
        "-filter_complex", "[1:a][2:a]amix=inputs=2:normalize=0[audio]",
        "-map", "0:v", "-map", "[audio]", "-t", seconds,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        output,
    )


def main():
    parser = argparse.ArgumentParser(description="Render the Christmas globe TV loop.")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--preview", action="store_true", help="Render two loops at 1080p.")
    modes.add_argument("--full", action="store_true", help="Render one hour at 3840x2160.")
    parser.add_argument("--h264", action="store_true",
                        help="Use H.264 instead of HEVC for older TVs (about 6.6 GB per hour).")
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        parser.exit(1, "FFmpeg with libx265 and libx264 is required. On Ubuntu: sudo apt install ffmpeg\n")
    if not SOURCE.is_file():
        parser.exit(1, f"Source video not found: {SOURCE}\n")

    size = "1920x1080" if args.preview else "3840x2160"
    seconds = 2 * LOOP_SECONDS if args.preview else 3600
    name = "christmas_globe_preview.mp4" if args.preview else "christmas_globe_4k_1hour.mp4"
    output = ROOT / name
    try:
        with tempfile.TemporaryDirectory(prefix=".globe-render-", dir=ROOT) as folder:
            temp = Path(folder)
            cycle = temp / "cycle.mp4"
            score = temp / "music.wav"
            train = temp / "steam.wav"
            print(f"Rendering one {LOOP_SECONDS:.2f}-second loop at {size}...", flush=True)
            render_cycle(cycle, size, H264 if args.h264 else HEVC)
            print("Synthesizing bells, sleigh jingles, and steam train sounds...", flush=True)
            music(score)
            steam(train)
            print(f"Assembling the {seconds}-second MP4 without re-encoding video...", flush=True)
            mux(cycle, score, train, seconds, temp / name)
            (temp / name).replace(output)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"FFmpeg failed with exit status {error.returncode}; see the error above.\n")
    print(output)


if __name__ == "__main__":
    main()
