# EzMaxSub v2.3.2 — Patched Desktop App

Ứng dụng desktop Windows chuyên OCR phụ đề video, dịch thuật đa ngôn ngữ, TTS (Text-to-Speech) và export video có phụ đề nhúng.

## Yêu cầu

- Windows 10/11
- Python 3.12
- Git + [Git LFS](https://git-lfs.com/)

## Cài đặt

```bash
# 1. Clone repo (cần Git LFS để pull binary files)
git lfs install
git clone https://github.com/acdeluutru1111-ui/ezmaxsub.git
cd ezmaxsub

# 2. Download runtime seed (voice models, ~600MB)
# Tải từ nguồn gốc EzMaxSub hoặc yêu cầu từ maintainer
# Giải nén vào thư mục seed/

# 3. Cài Python dependencies
pip install -r app/backend/requirements.txt

# 4. (Tùy chọn) Cài Node.js dependencies cho transcript processor
cd app/backend/transcript_processor
npm install
cd ../../..
```

## Chạy ứng dụng

```bash
cd app

# Chế độ offline hoàn toàn (khuyến nghị)
py -3.12 main_patched.py

# Chế độ giữ EzMaxSoft translate (nếu cần)
py -3.12 main_fakedevice.py
```

Sau đó mở trình duyệt: **http://127.0.0.1:8000**

Hoặc chạy qua desktop shell (WebView2):
```bash
py desktop_webview.py
```

## Cấu trúc thư mục

```
ezmaxsub/
├── app/                          # Source code chính
│   ├── main_patched.py           # Entry point (offline)
│   ├── main_fakedevice.py        # Entry point (giữ translate)
│   ├── main.py                   # Entry point gốc (không dùng)
│   ├── preview_metadata.py       # Media metadata probing
│   ├── backend/                  # Python backend (FastAPI)
│   │   ├── core/                 # 26 modules lõi (.pyd compiled)
│   │   ├── routers/              # 22 API endpoint routers
│   │   ├── services/             # Business logic
│   │   └── transcript_processor/ # Node.js helper (translation, TTS)
│   ├── frontend/                 # React SPA
│   │   ├── index.html            # Single-page app shell
│   │   ├── assets/               # JS/CSS bundles (Vite build)
│   │   ├── runtime_preview.js    # Runtime composited preview
│   │   ├── media_edit.js         # Overlay property editing
│   │   ├── export_effects.js     # Export effects + one-click preview
│   │   └── *.js                  # Custom JS patches
│   ├── tools/                    # External tools
│   │   ├── ffmpeg/               # Video processing
│   │   └── yt-dlp.exe            # Video downloader
│   └── seed/                     # Voice models & data
├── seed/                         # Runtime seed (download riêng)
├── docs/                         # Documentation
│   ├── PROJECT_OVERVIEW.md       # Tổng quan project
│   └── superpowers/              # Design specs & plans
├── desktop_webview.py            # Desktop shell (pywebview/WebView2)
├── ezmaxsub.exe                  # Installer/launcher gốc
└── uninstall.exe                 # Gỡ cài đặt
```

## Tính năng chính

- **OCR phụ đề**: 7 engines (Ezmax OCR, CapCut, BCut, Groq Whisper)
- **Dịch thuật**: 7 providers (DeepSeek, OpenAI, Gemini, Grok, Groq, Custom)
- **TTS**: Edge TTS, OmniVoice, VieNeu (Vietnamese optimized)
- **Lồng tiếng EverAI**: Gửi phụ đề lên EverAI để tạo voice dubbing
- **Export video**: Phụ đề nhúng, blur, filter, background, overlay
- **Preview runtime**: Real-time composited preview (không cần FFmpeg render)

## Patch đã áp dụng

Ứng dụng gốc có nhiều lớp bảo mật (license, telemetry, device attestation). Các patch đã vô hiệu hóa:

- License verification → always paid
- Telemetry → disabled
- Export limits → unlimited
- Path guards → passthrough
- Device attestation → bypassed

Xem chi tiết trong `PROJECT_OVERVIEW.md` §8.

## Scripts hữu ích

| Script | Chức năng |
|--------|-----------|
| `app/check_api.py` | Test API endpoints |
| `app/check_frontend.py` | Test frontend loading |
| `app/check_translate_auth.py` | Test translation auth |
| `app/export_srt.py` | SRT export utility |
| `app/dev_run.py` | Development run script |

## License

Patch files: MIT License. Ứng dụng gốc: proprietary EzMaxSoft.
