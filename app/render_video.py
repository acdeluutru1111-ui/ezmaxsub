import json, os, subprocess

PROJECT = r"C:\Users\ADMIN\AppData\Roaming\com.ezmaxsub.app\projects\p1_thu_n_h_a_qu_i_24e193d8\project.json"
FFMPEG = r"D:\ezmaxsub\app\tools\ffmpeg\ffmpeg.exe"
OUTPUT = r"D:\ezmaxsub\app\export_output\p1_thu_n_hoa_quai_subbed.mp4"

with open(PROJECT, encoding="utf-8") as f:
    p = json.load(f)

video = p["videoPath"]
style = p.get("subtitleStyle", {})
ref_h = p.get("refCanvasH", 151)

# Build SRT in memory
srt_lines, n = [], 0
for seg in p["segments"]:
    text = seg.get("translation") or seg.get("dubbingText") or ""
    if not text.strip(): continue
    n += 1
    s, e = seg["startTime"], seg["endTime"]
    srt_lines.append(f"{n}\n{int(s//3600):02d}:{int(s%3600//60):02d}:{s%60:06.3f} --> {int(e//3600):02d}:{int(e%3600//60):02d}:{e%60:06.3f}\n{text.strip()}\n")

srt_path = os.path.join(os.path.dirname(PROJECT), "_temp.srt")
with open(srt_path, "w", encoding="utf-8") as f:
    f.write("\n".join(srt_lines))

# Scale font
font_size = int(style.get("fontSize", 35) * 0.35)
srt_esc = srt_path.replace("\\", "/").replace(":", "\\:")
vf = f"subtitles='{srt_esc}':force_style='FontSize={font_size},PrimaryColour=&H00FFFF00,OutlineColour=&H00000000,Outline=2'"

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
cmd = [FFMPEG, "-i", video, "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "copy", "-y", OUTPUT]

print(f"Rendering {n} subs → {OUTPUT}")
result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
os.remove(srt_path)

if result.returncode == 0:
    mb = os.path.getsize(OUTPUT) / 1024 / 1024
    print(f"Done! {mb:.1f} MB → {OUTPUT}")
else:
    print("FAILED:", result.stderr[-1000:])
