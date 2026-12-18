import json
import math
import os
import subprocess
import wave
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[2] / ".demo-build")
import imageio_ffmpeg

ff = imageio_ffmpeg.get_ffmpeg_exe()
items = json.loads(Path("list.json").read_text())
dur = 0.0
starts = []
frames = []
with wave.open("narration.wav", "wb") as out:
    for i, (title, voice) in enumerate(items):
        with wave.open(f"{i}.wav", "rb") as w:
            hz = w.getframerate()
            if not i:
                out.setparams(w.getparams())
            assert w.getsampwidth() == 2 and w.getnchannels() == 1
            n = w.getnframes()
            length = math.ceil((n / hz + 0.45) * 10) / 10
            out.writeframes(
                b"\0\0" * (hz // 10)
                + w.readframes(n)
                + b"\0\0" * (round(length * hz) - n - hz // 10)
            )
            frames.append(f"file 'f{i}.png'\noption framerate 10\nduration {length}\n")
            starts.append(round(1000 * dur))
            print(round(dur, 1), title)
            dur += length
Path("corrected.txt").write_text(
    "".join(frames) + f"file 'f{i}.png'\noption framerate 10\n"
)
video = "LeadPilot.mp4"
chapters = [
    (0, "Overview"),
    (3, "Instagram and scoring"),
    (8, "Booking and Sales"),
    (13, "Website follow-up"),
    (17, "Cold and incomplete enquiries"),
    (21, "Human review and opt-out"),
    (28, "Filters and closing leads"),
    (33, "Deals and deletion"),
    (38, "Mobile layout"),
]
meta = ";FFMETADATA1\ntitle=LeadPilot | Full product demo\n"
for j, (idx, name) in enumerate(chapters):
    end = starts[chapters[j + 1][0]] if j + 1 < len(chapters) else round(dur * 1000)
    meta += (
        f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={starts[idx]}\nEND={end}\ntitle={name}\n"
    )
Path("chapters.txt").write_text(meta)
print(dur, flush=True)
subprocess.run(
    [
        ff,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        "corrected.txt",
        "-i",
        "narration.wav",
        "-i",
        "chapters.txt",
        "-map_metadata",
        "2",
        "-map_chapters",
        "2",
        "-filter_complex",
        f"[0:v]fps=10,format=yuv420p[base];color=c=0x71e6c1:s=1920x8:r=10[bar];[base][bar]overlay=x=-1920+1920*t/{dur}:y=1072:shortest=1[v]",
        "-map",
        "[v]",
        "-map",
        "1:a",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "15",
        "-af",
        "volume=1.0",
        "-c:a",
        "aac",
        "-b:a",
        "96k",
        "-movflags",
        "+faststart",
        "-shortest",
        video,
    ],
    check=True,
)
subprocess.run(
    [
        ff,
        "-hide_banner",
        "-nostats",
        "-i",
        video,
        "-af",
        "volumedetect",
        "-f",
        "null",
        "-",
    ],
    check=True,
)
