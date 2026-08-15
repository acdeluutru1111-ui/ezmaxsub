"""EZMAXSUB Export UI - Export video with burned subtitles from any project.json."""
import json
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

FFMPEG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffmpeg.exe")
FFPROBE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffprobe.exe")

# Preview canvas reference size (from EZMAXSUB app)
REF_W = 270
REF_H = 151

# Encoder options: (label, ffmpeg vc, extra_args)
ENCODERS = [
    ("libx264 fast (CPU - recommended)", "libx264", ["-preset", "fast", "-crf", "23"]),
    ("libx264 ultrafast (CPU - fastest)", "libx264", ["-preset", "ultrafast", "-crf", "23"]),
    ("libx264 medium (CPU - balanced)", "libx264", ["-preset", "medium", "-crf", "23"]),
    ("libx264 slow (CPU - small file)", "libx264", ["-preset", "slow", "-crf", "23"]),
    ("QSV (Intel GPU)", "h264_qsv", ["-preset", "veryfast", "-look_ahead", "0"]),
    ("NVENC (NVIDIA GPU)", "h264_nvenc", ["-preset", "p1", "-tune", "hq"]),
]


def format_srt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def hex_to_ass(color: str) -> str:
    """Convert #RRGGBB to ASS &HBBGGRR format."""
    c = color.replace("#", "").strip()
    if len(c) == 6:
        r, g, b = c[0:2], c[2:4], c[4:6]
        return f"&H00{b}{g}{r}"
    return "&H00FFFFFF"


def get_video_height(video_path: str) -> int:
    try:
        cmd = [FFPROBE, "-v", "quiet", "-print_format", "json", "-show_streams", video_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        for s in json.loads(result.stdout).get("streams", []):
            if s.get("codec_type") == "video":
                return s.get("height", 720)
    except Exception:
        pass
    return 720


class ExportApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("EZMAXSUB Export")
        self.root.geometry("620x370")
        self.root.resizable(False, False)

        self.project_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.status_text = tk.StringVar(value="Ready")
        self.encoder_var = tk.StringVar(value=ENCODERS[0][0])
        self.is_rendering = False

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}

        # --- Project JSON ---
        frm1 = ttk.LabelFrame(self.root, text="Project", padding=8)
        frm1.pack(fill="x", **pad)

        ttk.Entry(frm1, textvariable=self.project_path, state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(frm1, text="Browse...", command=self._browse_project).pack(side="right", padx=(6, 0))

        # --- Output file ---
        frm2 = ttk.LabelFrame(self.root, text="Output", padding=8)
        frm2.pack(fill="x", **pad)

        ttk.Entry(frm2, textvariable=self.output_path, state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(frm2, text="Save as...", command=self._browse_output).pack(side="right", padx=(6, 0))

        # --- Info labels ---
        self.info_label = ttk.Label(self.root, text="", foreground="gray")
        self.info_label.pack(fill="x", padx=12)

        # --- Encoder selection ---
        frm_enc = ttk.LabelFrame(self.root, text="Encoder", padding=8)
        frm_enc.pack(fill="x", padx=10, pady=5)
        enc_combo = ttk.Combobox(frm_enc, textvariable=self.encoder_var, state="readonly",
                                 values=[e[0] for e in ENCODERS], width=40)
        enc_combo.pack(side="left")

        # --- Render button ---
        self.btn_render = ttk.Button(self.root, text="Render", command=self._start_render)
        self.btn_render.pack(pady=(10, 4))

        # --- Progress bar ---
        self.progress = ttk.Progressbar(self.root, mode="indeterminate", length=580)
        self.progress.pack(padx=10, pady=(0, 4))

        # --- Status ---
        ttk.Label(self.root, textvariable=self.status_text, foreground="blue").pack(fill="x", padx=12)

    def _browse_project(self):
        path = filedialog.askopenfilename(
            title="Select project.json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        self.project_path.set(path)

        # Auto-set output path
        proj_dir = os.path.dirname(path)
        proj_name = os.path.basename(proj_dir)
        output = os.path.join(proj_dir, f"{proj_name}_subbed.mp4")
        self.output_path.set(output)

        # Show project info
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            segs = data.get("segments", [])
            video = data.get("videoPath", "")
            has_video = os.path.exists(video)
            translated = sum(1 for s in segs if (s.get("translation") or s.get("dubbingText", "")).strip())
            self.info_label.config(
                text=f"Segments: {len(segs)} | Translated: {translated} | "
                     f"Video: {'Found' if has_video else 'NOT FOUND'} ({os.path.basename(video)})"
            )
        except Exception as e:
            self.info_label.config(text=f"Error reading project: {e}")

    def _browse_output(self):
        path = filedialog.asksaveasfilename(
            title="Save video as",
            defaultextension=".mp4",
            filetypes=[("MP4 video", "*.mp4"), ("All files", "*.*")],
        )
        if path:
            self.output_path.set(path)

    def _start_render(self):
        if self.is_rendering:
            return
        proj = self.project_path.get()
        out = self.output_path.get()
        if not proj or not os.path.isfile(proj):
            messagebox.showerror("Error", "Please select a valid project.json file.")
            return
        if not out:
            messagebox.showerror("Error", "Please select an output file path.")
            return
        if not os.path.isfile(FFMPEG):
            messagebox.showerror("Error", f"ffmpeg not found:\n{FFMPEG}")
            return

        self.is_rendering = True
        self.btn_render.config(state="disabled")
        self.progress.start(15)
        self.status_text.set("Starting render...")
        threading.Thread(target=self._render, args=(proj, out), daemon=True).start()

    def _render(self, project_path: str, output_path: str):
        try:
            # 1. Load project
            self._set_status("Loading project...")
            with open(project_path, "r", encoding="utf-8") as f:
                project = json.load(f)

            video_path = project.get("videoPath", "")
            if not os.path.isfile(video_path):
                self._finish(f"ERROR: Video not found: {video_path}", error=True)
                return

            segments = project.get("segments", [])
            subtitle_style = project.get("subtitleStyle", {})

            # 2. Generate SRT
            self._set_status("Generating subtitles...")
            srt_lines = []
            valid = 0
            for seg in segments:
                text = seg.get("translation") or seg.get("dubbingText") or seg.get("text", "")
                if not text or not text.strip():
                    continue
                start = seg.get("startTime", 0)
                end = seg.get("endTime", 0)
                if end <= start:
                    continue
                valid += 1
                srt_lines.append(str(valid))
                srt_lines.append(f"{format_srt_time(start)} --> {format_srt_time(end)}")
                srt_lines.append(text.strip())
                srt_lines.append("")

            if valid == 0:
                self._finish("ERROR: No valid subtitle segments found.", error=True)
                return

            srt_path = os.path.splitext(output_path)[0] + ".srt"
            with open(srt_path, "w", encoding="utf-8") as f:
                f.write("\n".join(srt_lines))

            # 3. Compute font scaling
            video_h = get_video_height(video_path)
            ref_h = project.get("refCanvasH", REF_H)
            font_size = subtitle_style.get("fontSize", 35)
            scale = video_h / ref_h
            scaled_size = max(16, int(font_size * scale * 0.35))

            font_family = subtitle_style.get("fontFamily", "Arial")
            primary_color = hex_to_ass(subtitle_style.get("fontColor", "#ffff00"))
            outline_color = hex_to_ass(subtitle_style.get("outlineColor", "#000000"))

            # 4. Run ffmpeg
            # Get selected encoder
            enc_label = self.encoder_var.get()
            enc_info = ENCODERS[2]  # fallback: libx264 fast
            for e in ENCODERS:
                if e[0] == enc_label:
                    enc_info = e
                    break
            _, vc, vc_args = enc_info

            self._set_status(f"Rendering ({video_h}p, {vc})...")
            srt_escaped = srt_path.replace("\\", "/").replace(":", "\\:")
            vf = (
                f"subtitles='{srt_escaped}'"
                f":force_style='FontName={font_family},"
                f"FontSize={scaled_size},"
                f"PrimaryColour={primary_color},"
                f"OutlineColour={outline_color},"
                f"BorderStyle=1,Outline=2,Shadow=0'"
            )

            os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

            cmd = [
                FFMPEG, "-y",
                "-i", video_path,
                "-vf", vf,
                "-c:v", vc,
                *vc_args,
                "-c:a", "copy",
                output_path,
            ]

            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)

            if proc.returncode == 0:
                size_mb = os.path.getsize(output_path) / 1024 / 1024
                self._finish(f"Done! {os.path.basename(output_path)} ({size_mb:.1f} MB)")
            else:
                err = proc.stderr[-1500:] if len(proc.stderr) > 1500 else proc.stderr
                self._finish(f"FFmpeg error:\n{err}", error=True)

        except Exception as e:
            self._finish(f"Error: {e}", error=True)

    def _set_status(self, msg: str):
        self.root.after(0, lambda: self.status_text.set(msg))

    def _finish(self, msg: str, error: bool = False):
        def _update():
            self.progress.stop()
            self.btn_render.config(state="normal")
            self.is_rendering = False
            self.status_text.set(msg)
            if error:
                messagebox.showerror("Export Failed", msg)
            else:
                messagebox.showinfo("Export Complete", msg)
        self.root.after(0, _update)


def main():
    root = tk.Tk()
    ExportApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
