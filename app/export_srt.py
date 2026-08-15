"""Export SRT from EZMAXSUB project.json and render video with ffmpeg."""
import json
import os
import subprocess
import sys

PROJECT_DIR = r"C:\Users\ADMIN\AppData\Roaming\com.ezmaxsub.app\projects\p1_thu_n_h_a_qu_i_24e193d8"
FFMPEG = r"D:\ezmaxsub\app\tools\ffmpeg\ffmpeg.exe"
FFPROBE = r"D:\ezmaxsub\app\tools\ffmpeg\ffprobe.exe"

def format_srt_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def main():
    # Read project.json
    with open(os.path.join(PROJECT_DIR, "project.json"), "r", encoding="utf-8") as f:
        project = json.load(f)

    video_path = project["videoPath"]
    segments = project["segments"]
    subtitle_style = project.get("subtitleStyle", {})

    print(f"Video: {video_path}")
    print(f"Segments: {len(segments)}")

    # Check video exists
    if not os.path.exists(video_path):
        print(f"ERROR: Video not found: {video_path}")
        return

    # Generate SRT from translation
    srt_lines = []
    valid_count = 0
    for i, seg in enumerate(segments, 1):
        text = seg.get("translation") or seg.get("dubbingText") or seg.get("text", "")
        if not text or not text.strip():
            continue
        start = seg.get("startTime", 0)
        end = seg.get("endTime", 0)
        if end <= start:
            continue
        valid_count += 1
        srt_lines.append(str(valid_count))
        srt_lines.append(f"{format_srt_time(start)} --> {format_srt_time(end)}")
        srt_lines.append(text.strip())
        srt_lines.append("")

    srt_content = "\n".join(srt_lines)
    srt_path = os.path.join(PROJECT_DIR, "subtitles_translated.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(srt_content)
    print(f"SRT saved: {srt_path} ({valid_count} segments)")

    # Output video path
    output_dir = r"D:\ezmaxsub\app\export_output"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "p1_thu_n_hoa_quai_subbed.mp4")

    # Build ffmpeg command
    font_size = subtitle_style.get("fontSize", 35)
    font_color = subtitle_style.get("fontColor", "#ffff00").replace("#", "&H00")
    outline_color = subtitle_style.get("outlineColor", "#000000").replace("#", "&H00")
    font_family = subtitle_style.get("fontFamily", "Arial")

    # Convert #RRGGBB to ASS format &HBBGGRR
    def hex_to_ass(color):
        c = color.replace("#", "")
        if len(c) == 6:
            r, g, b = c[0:2], c[2:4], c[4:6]
            return f"&H00{b}{g}{r}"
        return color

    primary_color = hex_to_ass(subtitle_style.get("fontColor", "#ffff00"))
    outline_color_ass = hex_to_ass(subtitle_style.get("outlineColor", "#000000"))

    # Scale font size: preview canvas (270x151) → actual video resolution
    # Get video height for proportional scaling
    probe_cmd = [FFPROBE, "-v", "quiet",
                 "-print_format", "json", "-show_streams", video_path]
    probe = subprocess.run(probe_cmd, capture_output=True, text=True)
    video_h = 720  # default
    for s in json.loads(probe.stdout).get("streams", []):
        if s.get("codec_type") == "video":
            video_h = s.get("height", 720)
            break

    ref_h = project.get("refCanvasH", 151)
    scale = video_h / ref_h
    scaled_font_size = max(16, int(font_size * scale * 0.35))  # 0.35 factor for readable size
    print(f"Font: {font_size} (preview) → {scaled_font_size} (video {video_h}p)")

    # Escape path for ffmpeg filter
    srt_escaped = srt_path.replace("\\", "/").replace(":", "\\:")

    vf = (
        f"subtitles='{srt_escaped}'"
        f":force_style='FontName={font_family},"
        f"FontSize={scaled_font_size},"
        f"PrimaryColour={primary_color},"
        f"OutlineColour={outline_color_ass},"
        f"BorderStyle=1,Outline=2,Shadow=0'"
    )

    cmd = [
        FFMPEG,
        "-i", video_path,
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-c:a", "copy",
        "-y",
        output_path
    ]

    print(f"\nRunning ffmpeg...")
    print(f"Output: {output_path}")

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

    if result.returncode == 0:
        size_mb = os.path.getsize(output_path) / 1024 / 1024
        print(f"\nSUCCESS! Output: {output_path} ({size_mb:.1f} MB)")
    else:
        print(f"\nFFMPEG ERROR:")
        print(result.stderr[-2000:] if len(result.stderr) > 2000 else result.stderr)

if __name__ == "__main__":
    main()
