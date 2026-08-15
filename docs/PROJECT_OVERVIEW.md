# EzMaxSub v2.3.2 — Project Overview

> **Cập nhật:** 2026-08-11
> **Mục đích:** Tài liệu tham khảo cho các phiên làm việc tiếp theo. Đọc file này trước khi bắt đầu bất kỳ task nào trên project.

---

## 1. EzMaxSub Là Gì?

EzMaxSub là ứng dụng desktop **Windows** chuyên về:
- **OCR phụ đề video** — trích xuất phụ đề từ video (nhận dạng ký tự quang học)
- **Dịch thuật đa ngôn ngữ** — dịch phụ đề sang nhiều ngôn ngữ
- **TTS (Text-to-Speech)** — chuyển văn bản thành giọng nói
- **Export video** — xuất video có phụ đề nhúng

**Version:** 2.3.2 (stable channel)
**Platform:** Windows 10/11, Python 3.12
**Frontend:** React SPA served tại `http://127.0.0.1:8000`

**Desktop shell:** `desktop_webview.py` chứa launcher pywebview/WebView2. Shell mở frontend trong cửa sổ native, còn FastAPI vẫn chạy ẩn trên loopback để giữ nguyên API/WebSocket.

---

## 2. Cấu Trúc Thư Mục

```
D:\ezmaxsub\
├── ezmaxsub.exe                    ← Installer/launcher gốc (không dùng)
├── uninstall.exe                   ← Gỡ cài đặt
├── seed/                           ← Runtime seed (runtime-base-1.4.0.zip)
│
└── app/                            ← SOURCE CODE CHÍNH
    ├── main.py                     ← Entry point gốc (gọi app_entry.pyd)
    ├── main_fakedevice.py          ← PATCH: chặn telemetry, GIỮ translate, fake device info
    ├── main_patched.py             ← PATCH: chặn TẤT CẢ kết nối EzMaxSoft (offline hoàn toàn)
    ├── app_entry.pyd               ← Compiled Python entry (Cython, không sửa được)
    ├── app-manifest.json           ← Manifest version, file checksums
    │
    ├── backend/                    ← PYTHON BACKEND (FastAPI + Uvicorn)
    │   ├── core/                   ← 26 modules lõi (security, license, config, paths...)
    │   ├── models/                 ← Data models (config, tts, user)
    │   ├── routers/                ← 22 API endpoint routers
    │   ├── services/               ← Business logic (diarization, separation, tts, douyin...)
    │   ├── transcript_processor/   ← Node.js helper (translation, TTS routing)
    │   ├── vendor/                 ← EzMaxSoft client SDK
    │   ├── requirements.txt        ← Python dependencies
    │   └── *.pyd                   ← Compiled modules (Cython)
    │
    ├── frontend/                   ← REACT SPA
    │   ├── index.html              ← Single-page app shell
    │   ├── assets/                 ← JS/CSS bundles (Vite build)
    │   ├── fonts/, logo.*          ← Static assets
    │   └── favicon.ico
    │
    ├── tools/                      ← External tools
    │   ├── ffmpeg/                 ← Video processing
    │   ├── yt-dlp.exe              ← Video downloader
    │   └── audiocpp/               ← Audio processing
    │
    ├── seed/                       ← Voice models & data
    │   ├── voices.json             ← Voice definitions
    │   ├── xvectors.sealed         ← Voice vectors (encrypted)
    │   ├── audiocpp/               ← Audio C++ libs
    │   └── separation/             ← Source separation models
    │
    ├── HUONG_DAN_CHAY_LOCAL.md     ← Hướng dẫn chạy local (đã có)
    ├── check_*.py                  ← Debug/test scripts
    ├── find_*.py                   ← Search/analysis scripts
    ├── export_srt.py               ← SRT export utility
    ├── intercept_*.py              ← Network intercept scripts
    └── render_video.py             ← Video rendering utility
```

---

## 3. Entry Points — Ba Cách Chạy

| File | Mô tả | Khi nào dùng |
|------|--------|---------------|
| `main.py` | Gốc, gọi `app_entry.pyd` trực tiếp | Không dùng (thiếu security patches) |
| `main_fakedevice.py` | Chặn telemetry, **GIỮ** EzMaxSoft translate | Muốn dùng EzMaxSoft translate với fake device |
| `main_patched.py` | Chặn **TẤT CẢ** EzMaxSoft connections | Offline hoàn toàn, dùng DeepSeek/OpenAI/Gemini |

**Chạy lệnh:**
```bash
cd D:\ezmaxsub\app
py -3.12 main_fakedevice.py   # hoặc main_patched.py
```
Sau đó mở trình duyệt: `http://127.0.0.1:8000`

---

## 4. Backend Architecture

### 4.1 Core Modules (`backend/core/`) — 26 modules

Tất cả đều là `.pyd` (compiled Cython), **không thể sửa trực tiếp**.

| Module | Chức năng | Patch đã áp dụng |
|--------|-----------|------------------|
| `security.pyd` | Token auth, path guards, origin checks | `_is_guarded_path → False`, `require_token → noop` |
| `license.pyd` | License verification, plan management, machine_id | `verify_license → noop`, `is_paid_plan → True` |
| `ezmaxsoft.pyd` | Telemetry, update checks, error reporting | `telemetry_enabled → False`, `check_update → False` |
| `self_digest.pyd` | Integrity verification, shell attestation | `is_attested → True`, `install_integrity → noop` |
| `path_auth.pyd` | File path validation, output authorization | `validate_local_file_path → passthrough` |
| `time_anchor.pyd` | Anti-clock tamper (MAC verification) | `mac_verify → True` |
| `local_seal.pyd` | Seal verification, export authority | `export_authority → {granted: True}` |
| `sealed_asset.pyd` | Asset encryption/decryption | `unseal_bytes → passthrough` |
| `node_bridge.pyd` | Bridge to Node.js transcript processor | `_is_attested → True`, `_LockedFiles → noop` |
| `runtime_state.pyd` | Runtime state (is_paid, plan) | `is_paid → True`, `plan → "lifetime"` |
| `storage.pyd` | App storage management | — |
| `paths.pyd` | File path resolution | — |
| `config.pyd` | Configuration management | — |
| `ws.pyd` | WebSocket handling | — |
| `activity.pyd` | Activity tracking | — |
| `cuda_dlls.pyd` | CUDA GPU acceleration | — |
| `executables.pyd` | External executable management | — |
| `window_provider.pyd` | Window/UI provider | — |
| `version.pyd` | Version info | — |
| `safe_log.pyd` | Safe logging | — |

### 4.2 API Routers (`backend/routers/`) — 22 endpoints

| Router | Endpoint | Chức năng |
|--------|----------|-----------|
| `pipeline.pyd` | `/api/pipeline/*` | **Main processing pipeline** — OCR → translate → export video |
| `generate.pyd` | `/api/generate/*` | TTS generation (text/SRT → audio) |
| `voices.pyd` | `/api/voices/*` | Voice library CRUD, voice cloning |
| `tts_engines.pyd` | `/api/tts-engines/*` | TTS engine management |
| `downloader.pyd` | `/api/downloader/*` | Video download (yt-dlp wrapper) |
| `batch.pyd` | `/api/batch/*` | Batch video processing |
| `account.pyd` | `/api/account/*` | Account status, license, activation |
| `config.pyd` | `/api/config/*` | App configuration |
| `project.pyd` | `/api/project/*` | Project management |
| `history.pyd` | `/api/history/*` | Processing history |
| `queue.pyd` | `/api/queue/*` | Processing queue |
| `folders.pyd` | `/api/folders/*` | Folder management |
| `hardware.pyd` | `/api/hardware/*` | Hardware info (GPU detection) |
| `accel.pyd` | `/api/accel/*` | GPU acceleration settings |
| `branding.pyd` | `/api/branding/*` | App branding |
| `dialogs.pyd` | `/api/dialogs/*` | Dialog/modal management |
| `language_pack.pyd` | `/api/language-pack/*` | Language pack management |
| `openai_compat.pyd` | `/api/openai/*` | OpenAI-compatible API proxy |
| `prompts.pyd` | `/api/prompts/*` | Translation prompt management |
| `transcript_meta.pyd` | `/api/transcript-meta/*` | Transcript metadata |
| `app_lifecycle.pyd` | `/api/lifecycle/*` | App lifecycle events |

### 4.3 Services (`backend/services/`)

#### Diarization (`services/diarization/`)
Phân biệt người nói trong audio:
- `engine.pyd` — Core diarization engine
- `service.pyd` — Service orchestration
- `assign.pyd` — Speaker assignment
- `audio.pyd` — Audio preprocessing
- `gender.pyd` — Gender detection
- `pins.pyd` — Speaker pinning
- `types.pyd` — Data types

#### Audio Separation (`services/separation/`)
Tách nguồn âm thanh (voice, music, effects):
- `engine.pyd` — Separation engine
- `service.pyd` — Service orchestration
- `audio.pyd` — Audio processing
- `types.pyd` — Data types

#### TTS Engines (`services/tts/`)
| Engine | File | Mô tả |
|--------|------|-------|
| Edge TTS | `edge_engine.pyd` | Microsoft Edge voices (online) |
| OmniVoice | `omnivoice_engine.pyd` | Clone voices, high quality |
| VieNeu | `vieneu_batch.pyd`, `vieneu_cluster.pyd` | Vietnamese optimized |
| SRT Engine | `srt_engine.pyd` | SRT-based TTS |
| Cluster Render | `cluster_render.pyd` | Multi-cluster rendering |
| Cue Clustering | `cue_clustering.pyd` | Audio cue clustering |
| Longform | `generate_longform.pyd` | Long text generation |
| Parallel | `parallel.pyd` | Parallel processing |
| Trace | `trace.pyd` | Execution tracing |

#### Douyin Engine (`services/douyin/`)
Download video từ Douyin (TikTok Trung Quốc):
- `engine.pyd` — Main engine
- `_abogus.pyd` — ABogus signature generation
- `_xbogus.pyd` — XBogus signature generation
- `_sm3.pyd` — SM3 hash (vendored, pure Python)

#### Other Services
| Service | Chức năng |
|---------|-----------|
| `downloader.pyd` | Video download orchestration (yt-dlp) |
| `audio.pyd` | Audio processing utilities |
| `text.pyd` | Text processing |
| `export_policy.pyd` | Export constraints (duration, watermark, batch limits) |
| `export_grant.pyd` | Export authorization |
| `batch_session.pyd` | Batch session management |
| `project_store.pyd` | Project storage |
| `history.pyd` | History management |
| `queue.pyd` | Processing queue |
| `folders.pyd` | Folder management |
| `cookies_store.pyd` | Cookie storage (for downloads) |
| `bilibili_cookies.pyd` | Bilibili-specific cookies |
| `hardware_info.pyd` | Hardware detection (GPU, CPU) |
| `voices.pyd` | Voice management |
| `voice_previews.pyd` | Voice preview generation |
| `components.pyd` | Component management |
| `store_catalog.pyd` | Store catalog |
| `transcript_settings.pyd` | Transcript settings |
| `preview_proxy.pyd` | Preview proxy |
| `activities.pyd` | Activity tracking |

### 4.4 Transcript Processor (`backend/transcript_processor/`)

Node.js-based helper for translation and TTS routing:

```
transcript_processor/
├── node_helper.js          ← Main Node.js helper
├── node_helper.js.bak      ← Backup
├── ezmax_node.node         ← Native Node addon
├── package.json            ← Dependencies: axios, form-data, ws
├── node_modules/           ← Node dependencies
├── native-algorithms.json  ← Algorithm configs
├── assets/                 ← Static assets
├── translation/
│   └── prompts.json        ← 10 genre-specific translation prompts
└── tts/
    └── ttsVoices.js        ← Voice configuration
```

---

## 5. Translation System

### 5.1 Providers

| Provider | Config Key | Model Key | Notes |
|----------|-----------|-----------|-------|
| EzMaxSoft | `translateProvider: "ezmax"` | — | Default, needs API endpoint |
| DeepSeek | `translateProvider: "deepseek"` | `deepseekModel` | Recommended, ~$0.01-0.02/video |
| OpenAI | `translateProvider: "openai"` | `chatgptModel` | GPT-4o-mini |
| Gemini | `translateProvider: "gemini"` | — | Google Gemini |

**Config file:** `C:\Users\ADMIN\AppData\Roaming\com.ezmaxsub.app\transcript_settings.json`

### 5.2 Genre-Specific Prompts (`translation/prompts.json`)

10 prompts cho cả `vi` (Vietnamese) và `en` (English):

| Prompt ID | Thể loại | Đặc điểm |
|-----------|----------|-----------|
| `ai_tong_hop_thong_minh` | Tổng hợp thông minh | Auto-detect genre từ context |
| `ke_truyen` | Kể chuyện / Tóm tắt phim | Ngôi thứ ba, giọng kể lôi cuốn |
| `review_phim_co_trang` | Cổ trang / Cung đấu | Trang trọng, Hán-Việt, Trẫm/Thần |
| `review_phim_kiem_hiep` | Kiếm hiệp / Tiên hiệp | Hào sảng, cấp bậc tu luyện |
| `review_phim_xuyen_khong` | Xuyên không | Hai tầng ngôn ngữ (hiện đại + cổ trang) |
| `review_phim_hien_dai` | Phim hiện đại | Đời thường, công sở, hành động |
| `review_phim_kinh_di` | Kinh dị | Câu ngắn, suspense, rợn người |
| `review_anime_nhat_ban` | Anime / Hoạt hình | Giữ Romaji, kính ngữ Nhật |
| `review_phim_han_quoc` | Phim Hàn Quốc | Kính ngữ = tín hiệu quan hệ |
| `review_phim_au_my_chuan` | Phim Âu Mỹ | Giữ tên tiếng Anh, không phiên âm |

---

## 6. TTS (Text-to-Speech) System

### 6.1 Engines

| Engine | Type | Language | Notes |
|--------|------|----------|-------|
| **Edge TTS** | Online | Multi | Microsoft Edge voices, free |
| **OmniVoice** | Local | Multi | Clone voices, needs GPU |
| **VieNeu** | Local | Vietnamese | Optimized for Vietnamese |
| **SRT Engine** | Local | Multi | SRT-based synthesis |

### 6.2 Voice Configuration

- **Voice definitions:** `app/seed/voices.json`
- **Voice vectors:** `app/seed/xvectors.sealed` (encrypted)
- **Voice previews:** `app/audio/prelisten_*.mp3`

### 6.3 TTS Features

- Speed control: 0.8× → 2×
- Pronunciation dictionary (từ điển phát âm)
- Voice cloning (OmniVoice/VieNeu)
- Batch TTS generation
- SRT-based TTS (sync with subtitles)

---

## 7. Frontend Architecture

### 7.1 Tech Stack

- **Framework:** React (SPA)
- **Build tool:** Vite
- **CSS:** Tailwind CSS + custom CSS layers
- **Icons:** Material Symbols Rounded, Font Awesome
- **Fonts:** Inter (UI), custom display font

### 7.2 Views (5 tabs)

| View ID | Tab Name | Chức năng |
|---------|----------|-----------|
| `view-transcript` | Phụ đề | OCR → translate → timeline editor → export |
| `view-generate` | Giọng nói | Text/SRT → TTS → audio export |
| `view-voices` | Kho giọng | Browse, filter, clone voices |
| `view-downloader` | Tải về | Download videos (yt-dlp) |
| `view-settings` | Tài khoản | Account, settings, GPU acceleration |

### 7.3 Key DOM Elements (Load-bearing IDs)

These IDs are referenced by JS — **do not rename without updating all JS files**:

```javascript
// Window chrome
#window-chrome, #window-minimize, #window-maximize, #window-close
#app-version, #ez-upgrade-cta

// Topbar
#app-topbar, #app-sidebar, #logo-icon-element
#import-btn, #project-filename, #project-duration-header
#batch-header-chip, #batch-header-chip-label, #close-video-btn
#export-subs-wrap, #export-subs-btn, #export-subs-menu
#export-btn, #sidebar-accel-btn, #topbar-settings-btn
#reset-video-btn, #btn-show-upload-voice

// TTS View
#view-generate, #generated-text-output, #srt-text-input
#mode-text-tab, #mode-srt-tab, #btn-render-audio
#ts-selected-voice, #ts-change-voice-btn
#ts-speed-slider, #ts-speed-val
#ts-apikey-input, #ts-apikey-group
#status-box, #status-message
#history-card, #history-container
#generate-history-dock, #generate-history-toggle
#generate-history-count, #generate-history-active

// Voice Library
#view-voices, #voice-library-search, #voice-library-grid
#voice-filters-row, #voice-language-filter
#voice-results-count, #voice-library-pagination
#user-upload-voice-form-wrap, #user-voice-upload-form

// Transcript View
#view-transcript (referenced in JS)
```

### 7.4 CSS Architecture

```
@layer order: reset → legacy → tokens → base → components → utilities → overrides → a11y
```

- `style.css` — Legacy light base (wrapped in `@layer legacy-base`)
- `customlocal.css` — Layer declarations + studio module imports
- `tailwind.css` — Tailwind utilities (PostCSS build)
- `studio/*.css` — Component-specific styles

---

## 8. Patch System (Chạy Offline)

### 8.1 `main_fakedevice.py` — Selective Blocking

**Chặn:**
- Telemetry endpoints: `/heartbeat`, `/events`, `/license`, `/update`, `/activate`, `/deactivate`

**Giữ lại:**
- Translate API: `/client/v1/translate`

**Fake device info:**
```python
FAKE_MACHINE_ID = "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2"
FAKE_DEVICE_NAME = "USER-PC"
FAKE_UID = "00000000000000000000000000000000"
```

**Monkey-patches:**
- `urllib.request.urlopen` — selective URL blocking
- `requests.Session.post/get` — selective URL blocking
- `httpx.Client.post/get` — selective URL blocking

### 8.2 `main_patched.py` — Full Offline

**Chặn TẤT CẢ** kết nối đến `ezmaxsoft.com` (không phân biệt endpoint).

**Thêm patches:**
- FastAPI middleware cho account bypass
- Starlette router interception
- Uvicorn ASGI app wrapper

### 8.3 Security Modules Neutered (Cả hai file)

**Phase 1 — Core:**
| Module | Functions Patched |
|--------|------------------|
| `path_auth` | `validate_local_file_path → passthrough`, `is_output_location_authorized → True` |
| `security` | `require_token → noop`, `_is_guarded_path → False`, `shell_attest → True` |
| `self_digest` | `install_integrity → noop`, `is_attested → True`, `attested → True` |
| `time_anchor` | `mac_verify → True` |
| `local_seal` | `mac_verify → True`, `export_authority → {granted: True}` |
| `sealed_asset` | `unseal_bytes → passthrough`, `seal_bytes → passthrough` |
| `license` | `verify_license → noop`, `is_export_allowed → True`, `is_paid_plan → True` |
| `ezmaxsoft` | `check_update → False`, `telemetry_enabled → False`, `track → noop` |
| `shell_attest` | All attest/verify functions → `True` |
| `runtime_state` | `is_paid → True`, `plan → "lifetime"` |
| `node_bridge` | `assert_pipeline_integrity → noop`, `_is_attested → True` |

**Phase 2 — Services:**
| Module | Constants/Functions Patched |
|--------|----------------------------|
| `export_policy` | `paid_active → True`, `free_watermarked → False`, all limits → 999999 |
| `export_grant` | `EXPORT_LEASE_REQUIRED → False`, `lease_enforced → False` |

**Phase 3 — Routers:**
| Module | Functions Patched |
|--------|------------------|
| `pipeline` | `_require_paid_for_separation → noop`, `can_export → True` |
| `generate` | `_guard_free_text_budget → noop`, `_guard_free_srt_timeline → noop` |
| `account` | `get_account → {plan: "paid", status: "active"}`, FastAPI middleware |

### 8.4 Export Constraints (Full Access)

```python
_FULL_CONSTRAINTS = {
    "schema": 1,
    "tier": "lifetime",
    "mode": "full",
    "can_export": True,
    "allowed": True,
    "reason": None,
    "reason_code": "",
    "block_code": None,
    "watermark": False,
    "watermark_profile": "",
    "batch_allowed": True,
    "subtitle_export_allowed": True,
    "max_output_duration_sec": 999999,
    "max_project_duration_sec": 999999,
    "max_batch_videos": 9999,
    "max_creation_duration_sec": 999999,
    "max_creation_text_chars": 99999999,
    "requires_online_grant": False,
}
```

---

## 9. Dependencies

### 9.1 Python (`backend/requirements.txt`)

```
openai>=1.0.0
edge-tts>=6.0.0
fastapi>=0.100.0
uvicorn>=0.20.0
pydantic>=2.0.0
cryptography>=42.0.0
python-multipart>=0.0.18
soundfile>=0.12.0
numpy>=1.20.0
rapidocr>=3.9.1,<4
yt-dlp>=2026.7.4
httpx>=0.25
gmssl>=3.2.2  # optional, SM3 has vendored fallback
```

**Optional (local TTS):**
```
faster-whisper>=1.0.0   # ASR verify loop
vieneu                  # VieNeu-TTS
pyannote.audio==3.3.2   # Speaker diarization
```

### 9.2 Node.js (`transcript_processor/package.json`)

```json
{
  "dependencies": {
    "axios": "^1.18.1",
    "form-data": "^4.0.6",
    "ws": "^8.21.0"
  }
}
```

---

## 10. Known Scripts & Utilities

| File | Chức năng |
|------|-----------|
| `check_api.py` | Test API endpoints |
| `check_frontend.py` | Test frontend loading |
| `check_translate_auth.py` | Test translation auth |
| `check_translate_detail.py` | Test translation details |
| `dev_run.py` | Development run script |
| `export_srt.py` | SRT export utility |
| `ezmax_export_ui.py` | Export UI helper |
| `find_account_text.py` | Find account-related text |
| `find_export_message.py` | Find export messages |
| `find_export_policy.py` | Find export policy references |
| `find_other_upgrades.py` | Find upgrade prompts |
| `find_plan_text.py` | Find plan-related text |
| `find_sidebar_upgrade.py` | Find sidebar upgrade UI |
| `find_upgrade_btn.py` | Find upgrade buttons |
| `find_upgrade_prompts.py` | Find upgrade prompts |
| `find_upgrade_show.py` | Find upgrade display logic |
| `find_upgrade.py` | General upgrade finder |
| `find_upgrade2.py` | Upgrade finder v2 |
| `find_watermark_check.py` | Find watermark checks |
| `find_watermark.py` | Find watermark references |
| `intercept_translate.py` | Intercept translation requests |
| `render_video.py` | Video rendering utility |

---

## 11. Important Notes

### 11.1 Compiled Modules (.pyd)

Hầu hết backend code là `.pyd` (Cython compiled) — **không thể đọc source code trực tiếp**. Chỉ có thể:
- Patch tại runtime (như `main_fakedevice.py` và `main_patched.py` đang làm)
- Đọc function signatures qua `dir()` hoặc `help()`
- Trace behavior qua logging

### 11.2 Node.js Bridge

Backend Python gọi Node.js helper (`node_helper.js`) cho:
- Translation processing
- TTS routing
- Some transcript operations

Bridge đi qua `backend/core/node_bridge.pyd` → `transcript_processor/node_helper.js`.

### 11.3 Security Model

App gốc có nhiều lớp bảo mật:
1. **License verification** — online check với EzMaxSoft server
2. **Device attestation** — machine_id, shell integrity
3. **Export authorization** — lease-based export grants
4. **Path authorization** — restrict file access locations
5. **Telemetry** — send usage data to EzMaxSoft

Tất cả đã bị neuter trong các file patch.

### 11.4 Voice System

- Voice data được **seal** (encrypted) trong `xvectors.sealed`
- Voice previews là `.mp3` files trong `app/audio/`
- Voice cloning hoạt động qua OmniVoice/VieNeu engines
- Cần GPU cho OmniVoice local processing

### 11.5 Download System

- **yt-dlp** — primary video downloader
- **Douyin engine** — specialized for Douyin/TikTok (ABogus/XBogus signature)
- **Bilibili cookies** — cookie management for Bilibili
- Auto-updater for yt-dlp binary

---

## 12. Quick Reference — Cần Làm Gì?

| Muốn... | Đọc/Chỉnh sửa |
|---------|---------------|
| Thêm translation provider | `transcript_processor/translation/prompts.json` + `intercept_translate.py` |
| Thêm TTS voice | `seed/voices.json` + `services/tts/` |
| Sửa export constraints | `main_fakedevice.py` hoặc `main_patched.py` → `_FULL_CONSTRAINTS` |
| Thêm API endpoint | `backend/routers/` (cần tạo router mới) |
| Sửa frontend UI | `frontend/index.html` + `frontend/assets/` |
| Debug API | `check_api.py` hoặc browser DevTools |
| Kiểm tra translation | `check_translate_auth.py`, `check_translate_detail.py` |
| Tìm watermark references | `find_watermark.py`, `find_watermark_check.py` |
| Tìm upgrade prompts | `find_upgrade*.py` series |

---

## 13. File Encoding Notes

- `app-manifest.json` — UTF-8 with BOM (`﻿` at start)
- Vietnamese text trong prompts.json — UTF-8
- Some audio filenames có Unicode characters (Vietnamese diacritics)

---

---

## 14. Tab "Phụ Đề" — Chi Tiết Sâu

> Phần này mô tả chi tiết toàn bộ UI, workflow, và data flow của tab chính (view-transcript).

### 14.1 Layout Tổng Thể (3-Panel + Timeline)

```
┌─────────────────────────────────────────────────────────────────────┐
│  TOPBAR: Logo | Tabs | Import Video | Export Subs | Export Video    │
├──────────┬──────────────────────────┬───────────────────────────────┤
│  LEFT    │       CENTER             │        RIGHT                  │
│  300px   │       flex-1             │        320px                  │
│          │                          │                               │
│ Nhận dạng│   Video Preview Canvas   │  Tab: Phụ đề / Thuộc tính    │
│ Giọng nói│   + Toolbar (zoom/tools) │                               │
│          │   + Blur/Filter menus    │  Danh sách phụ đề             │
│ Dịch thuật│  + Process status       │  + Search & Replace           │
│          │                          │  + Filter chips               │
│ Nút xử lý│  ┌──────────────────┐   │  + Segment list               │
│ Hoàn tác │  │                  │   │                               │
│          │  │   Video Player   │   │  Properties panel             │
│ TTS tab  │  │   + Canvas       │   │  + Style (font, color, fx)    │
│ (Thuyết  │  │   overlays       │   │  + Transform (pos, timing)    │
│  minh)   │  │                  │   │                               │
│          │  └──────────────────┘   │                               │
├──────────┴──────────────────────────┴───────────────────────────────┤
│  TIMELINE (263px): Filmstrip + Audio waveform + Subtitle tracks    │
│  + Playhead + Zoom + Batch mode                                    │
└─────────────────────────────────────────────────────────────────────┘
```

### 14.2 Left Panel — Cấu Hình Xử Lý

#### Tab "Phụ đề" (Default)

**A. NHẬN DẠNG GIỌNG NÓI (Collapsible)**

| Control | ID | Mô tả |
|---------|-----|-------|
| Ngôn ngữ gốc | `#source-lang-select` | Auto-detect hoặc chọn ngôn ngữ video |
| Mô hình nhận dạng | `#transcribeEngineSelect` | 7 options xem bên dưới |
| Hiện vùng OCR | `#ocr-crop-toggle` | Toggle hiển thị khung crop OCR trên video |
| Ghép câu | `#ocr-merge-toggle` | Ghép caption OCR thành câu thoại (default ON) |
| API Key (STT) | `#stt-key-input` | Chỉ hiện khi engine cần key (Groq) |
| Phân biệt người nói | `#diarize-toggle` | Speaker diarization (pyannote) |
| Số người nói | `#diarize-num-speakers` | 1-10 hoặc Tự động |

**Recognition Engines (7 options):**

| Value | Engine | Ghi chú |
|-------|--------|---------|
| `ocr_lite` | Ezmax OCR Lite | Sub cứng, máy yếu, siêu nhanh (default) |
| `ocr` | Ezmax OCR Pro | Sub cứng, chính xác nhất |
| `ocr_promax` | Ezmax OCR Pro Max | Sub cứng, cần mạng, chính xác tối đa |
| `auto` | Tự động | Chọn theo ngôn ngữ gốc |
| `capcut` | CapCut ASR | Trung / Anh |
| `bcut` | BCut Bilibili | Trung / Anh |
| `groq` | Groq Whisper | Đa ngôn ngữ, cần API key |

**B. DỊCH THUẬT (Collapsible, default collapsed)**

| Control | ID | Mô tả |
|---------|-----|-------|
| Ngôn ngữ đích | `#translation-lang-select` | Target language code (vi, en, ja, ko, zh...) |
| Nhà cung cấp AI | `#translationProviderSelect` | 7 providers xem bên dưới |
| Model dịch | `#translationModelSelect` | Dynamic options theo provider |
| API Key | `#translate-key-input` | Hiện khi provider cần key |
| Custom API Endpoint | `#customApiEndpointInput` | Chỉ hiện khi provider=custom |
| Custom API Key | `#customApiKeyInput` | Chỉ hiện khi provider=custom |
| Phong cách dịch | `#promptPresetSelect` | 10 presets xem bên dưới |
| Hồ sơ phim (AI học) | `#bible-summary` | Names + pronouns AI learned |

**Translation Providers (7 options):**

| Value | Provider | Ghi chú |
|-------|----------|---------|
| `ezmax` | ★ Ezmax Translate (beta) | Default, cần endpoint |
| `deepseek` | DeepSeek | Recommended |
| `openai` | OpenAI ChatGPT | GPT-4o-mini |
| `gemini` | Gemini | Google |
| `grok` | Grok (xAI) | — |
| `groq` | AI Cloud (Groq) | — |
| `custom` | Custom (OpenAI-compatible) | Cần endpoint + key |

**Translation Style Presets (10 options):**

| Value | Label |
|-------|-------|
| `default` | Default (Universal) |
| `ai_tong_hop_thong_minh` | ⭐ AI Tổng hợp thông minh |
| `ke_truyen` | Tóm Tắt / Kể Truyện Phim |
| `review_phim_hien_dai` | Phim Hiện Đại / Hành Động / Hài |
| `review_phim_co_trang` | Phim Cổ Trang / Cung Đấu |
| `review_phim_kiem_hiep` | Phim Kiếm Hiệp / Tiên Hiệp |
| `review_phim_xuyen_khong` | Phim Xuyên Không |
| `review_phim_kinh_di` | Phim Kinh Dị / Linh Dị |
| `review_anime_nhat_ban` | 🎌 Anime / Hoạt hình |
| `review_phim_han_quoc` | Phim Hàn Quốc |
| `review_phim_au_my_chuan` | Phim Âu Mỹ (Hollywood) |

**C. ACTION BUTTONS**

| Button | ID | Chức năng |
|--------|-----|-----------|
| Xử lý video | `#transcribe-btn` | **MAIN BUTTON** — OCR + Translate + Full pipeline |
| Nhận dạng | `#transcribe-only-btn` | Chỉ OCR (không dịch) |
| Dịch | `#translate-btn` | Chỉ dịch (đã có transcript) |

**D. HOÀN TÁC (Revert Tools)**

| Button | ID | Chức năng |
|--------|-----|-----------|
| Audio | `#revert-audio-btn` | Xóa toàn bộ audio TTS đã tạo |
| Bản dịch | `#revert-translate-btn` | Khôi phục bản dịch về transcript gốc |
| Phụ đề | `#revert-transcript-btn` | Xóa toàn bộ phân đoạn phụ đề |

#### Tab "Thuyết minh" (TTS)

**Mode sub-tabs:**
- **Một giọng** (`#tts-mode-single`): Chọn 1 giọng cho tất cả segments
- **Phân vai** (`#tts-mode-cast`): Gán giọng khác nhau cho từng speaker

**Single voice pane:**
- Voice trigger button (`#active-voice-trigger`) → mở voice picker popup

**Cast voice pane:**
- Speaker diarization controls (`#casting-num-speakers`, `#diarize-run-btn`)
- Per-speaker voice rows (`#voice-casting-rows`)

**Generation Parameters (shared):**
- Tốc độ đọc (`#tts-rate-mode`, `#tab-speed-slider`)
  - Auto: app tự chọn 1.0-1.3x để khớp timeline
  - Manual: slider 0-16 steps
- Rà khớp thời lượng sau khi tạo (`#tts-fit-recheck-toggle`)
- Từ điển phát âm (`#edit-pron-dict-btn`)

**Machine Performance (shared with Giọng nói view):**
- 3 levels: Nhẹ máy / Tiêu chuẩn / Tối đa (`#tts-speedup-chips`)
- Keys: `localTts.vieneu.engine` + `localTts.vieneu.gpuSlot`

**Generate button:** `#tab-generate-all-tts-btn` — "Tạo giọng cho tất cả"

### 14.3 Center Panel — Video Preview & Canvas

**Canvas Toolbar:**
| Control | ID | Chức năng |
|---------|-----|-----------|
| Tỷ lệ khung hình | `#ratio-select` | Original, 16:9, 9:16, 1:1, 4:3, 3:4, 21:9 |
| Thu nhỏ / Phóng to | `#preview-zoom-out/in` | Zoom controls |
| Khôi phục 100% | `#preview-zoom-reset` | Reset zoom |
| Tool pill group | 8 tools | Select, Hand, Text, Blur, Rect, Media, Filter, Background |

**Canvas Tools (8 tools):**

| Tool | Button ID | Icon | Chức năng |
|------|-----------|------|-----------|
| Select | `#toolbar-select` | arrow_selector_tool | Chọn phần tử |
| Hand | `#toolbar-hand` | pan_tool | Kéo di chuyển khung nhìn |
| Text | `#toolbar-text` | title | Thêm lớp chữ |
| Blur | `#toolbar-blur` | blur_on | Thêm vùng làm mờ |
| Rect | `#toolbar-rect` | crop_square | Thêm khối màu |
| Media | `#toolbar-media` | perm_media | Thêm ảnh/GIF/audio/video |
| Filter | `#toolbar-filter` | palette | Thêm lớp filter màu |
| Background | `#toolbar-background` | wallpaper | Nền video |

**Blur/Effect Styles (5 options):**
- Pixelate (ô khảm pixel)
- Blur Strip (Gaussian + phủ tối)
- Frosted Glass (kính mờ)
- Remove Logo (xoá logo delogo)
- Remove Subtitle (xoá phụ đề/vật thể)

**Background Modes (4 options):**
- Không nền (đen mặc định)
- Màu đơn
- Gradient (2 màu, 4 hướng)
- Làm mờ video (video chính phóng to + blur)

**Video Preview Area:**
- `#video-preview-wrapper` — 16:9 aspect ratio, max 820px
- `#preview-frame` — Inner frame with overflow:hidden
- `#preview-video` — HTML5 video element
- `#preview-canvas` — Overlay canvas for subtitles/effects
- `#preview-selection-canvas` — Resize handles layer
- `#preview-watermark` — EzMaxSoft watermark (patched to hidden)
- `#video-empty-state` — Empty state overlay (import prompt)
- `#preview-media-error` — Undecodable video overlay + proxy progress

**Process Status:**
- `#process-status-indicator` — Floating status (bottom-right)
- `#cancel-ocr-btn` — Cancel OCR button

### 14.4 Right Panel — Subtitle List & Properties

#### Tab "Phụ đề" (Subtitle List)

**Toolbar:**
| Control | ID | Chức năng |
|---------|-----|-----------|
| Search input | `#segment-search-input` | Tìm trong phụ đề |
| Replace toggle | `#replace-toggle-btn` | Tìm & thay thế |
| Follow playback | `#follow-playback-toggle` | Tự cuộn theo phát (default ON) |
| QA check | `#qa-open-btn` | Kiểm tra chất lượng bản dịch |
| Shortcuts help | `#shortcut-help-btn` | Xem phím tắt |

**Replace Panel (`#replace-panel`):**
- Replace input (`#segment-replace-input`)
- Scope select (`#segment-replace-scope`): Dịch / Gốc / Cả hai
- Replace one / Replace all buttons

**Filter Chips (`#segment-status-chips`):**
- Tất cả
- Chưa dịch
- Cần chú ý
- Thiếu audio

**Audio Status Row:**
- Counter (`#audio-status-counter`)
- Dịch thiếu button (`#translate-missing-btn`)
- Tạo giọng thiếu button (`#generate-missing-tts-btn`)
- Nhập file button (`#import-subtitles-btn`) — accepts .srt, .vtt

**Segment List:**
- `#segment-scroll-parent` — Scrollable container
- `#segment-container` — Dynamic segment cards

#### Tab "Thuộc tính" (Properties)

**Sub-tabs:**
1. **Kiểu** (`#prop-tab-style-btn`) — Style & text effects
2. **Vị trí** (`#prop-tab-transform-btn`) — Position & timing

**Style Tab Controls:**
- Nội dung (`#prop-text-input`)
- Cỡ chữ (`#prop-font-size-input`) — 10-100px slider
- Phông chữ (`#prop-font-family-select`) — 25+ fonts in 5 groups:
  - Phổ biến: Arial, Segoe UI, Tahoma, Verdana, Calibri, Times New Roman, Georgia
  - Không chân: Arial Black, Bahnschrift, Candara, Corbel, Franklin Gothic Medium, Trebuchet MS, Roboto, Montserrat, Be Vietnam Pro
  - Có chân: Cambria, Constantia, Palatino Linotype, Sitka Text
  - Trang trí: Impact, Comic Sans MS, Gabriola, Ink Free, Segoe Print, Segoe Script
  - Đơn cách: Consolas, Courier New, Lucida Console
- Từ/dòng (`#prop-words-per-line`), Dòng/câu (`#prop-lines-per-segment`)
- Màu chữ (`#prop-text-color-input` + hex)
- Màu nền (`#prop-bg-color-input` + opacity)

**Subtitle Style Effects (CapCut-style):**
- Preset grid (`#prop-preset-grid`)
- Blend: Độ mờ (`#prop-opacity-input`)
- Stroke: Màu + Độ dày (`#prop-stroke-color-input`, `#prop-stroke-width-input`)
- Background: Màu + Độ mờ (`#prop-subbg-color-input`, `#prop-subbg-opacity-input`)
- Glow: Màu + Cường độ (`#prop-glow-color-input`, `#prop-glow-strength-input`)
- Shadow: Màu + Nhòe + Khoảng cách + Góc (`#prop-shadow-*`)
- Curve: Mức độ uốn (`#prop-curve-amount-input`)

**Blur/Effect Properties:**
- Style icon + label
- Softness (all styles)
- Blur % (gaussian/blurStrip/frostedGlass)
- Pixel block size (pixelate)
- Darkness (blurStrip)
- Grain (frostedGlass)
- Sampling band (removeLogo/removeSubtitle)
- Sync with subtitles toggle
- Per-edge erase offsets (removeSubtitle): Top/Bottom/Left/Right

**Transform Tab Controls:**
- Tỷ lệ (`#prop-scale-input`) — 25-300%
- Media opacity (`#prop-media-opacity-input`) — 0-100% for video/image/audio layers; audio value is metadata-only and never changes volume
- Horizontal mirror (`#prop-media-mirror-btn`) — main video and image/video overlays
- Media defaults: missing `opacity` is `1`, missing `mirrorX` is `false`
- Xoay (`#prop-rotation-input`) — -180 to 180°
- Alignment (6 buttons): left, center-h, right, top, middle-v, bottom
- Tọa độ X/Y (`#prop-pos-x/y-input`)
- Chiều rộng/cao (`#prop-width/height-input`)
- Lớp hiển thị (`#prop-layer-select`) — 1/2/3
- Thời lượng khi áp dụng video mẫu (`#prop-timing-mode`)
- Bắt đầu/Kết thúc (s) (`#prop-start/end-input`)

**Apply to All Toggle:**
- `#prop-apply-all-toggle` — Default ON, edits apply to ALL subtitles

### 14.5 Timeline Panel (263px)

**Layout:**
```
┌─────────────────────────────────────────────────────────────┐
│  TIMELINE TOOLBAR (42px)                                     │
│  [Timestamp] [Cut/Trim/Duplicate/Expand/Delete/Bookmark]     │
│  [Play] [Batch Mode] [Speed] [Zoom] [Tracks]                │
├─────────────────────────────────────────────────────────────┤
│  FILMSTRIP (Video frames thumbnail strip)                    │
├─────────────────────────────────────────────────────────────┤
│  AUDIO TRACK (Waveform visualization)                        │
├─────────────────────────────────────────────────────────────┤
│  SUBTITLE TRACKS (Subtitle segments as colored blocks)       │
│  + Playhead indicator                                        │
├─────────────────────────────────────────────────────────────┤
│  HORIZONTAL SCROLL (Themed scrollbar)                        │
└─────────────────────────────────────────────────────────────┘
```

**Timeline Toolbar Controls:**

| Control | ID | Chức năng |
|---------|-----|-----------|
| Timestamp | `#timestamp-viewer` | Current position (00:00.00) |
| Split at playhead | `#timeline-split-btn` | Cut segment at cursor (S key) |
| Split left | `#timeline-split-left-btn` | Cut left portion |
| Split right | `#timeline-split-right-btn` | Cut right portion |
| Duplicate | `#timeline-duplicate-btn` | Duplicate segment |
| Expand | `#timeline-expand-btn` | Expand to fill video |
| Delete | `#timeline-delete-btn` | Delete segment |
| Bookmark | `#timeline-bookmark-btn` | Add bookmark |
| Play/Pause | `#play-btn` | Space key |
| Batch Mode | `#batch-toggle-btn` | Toggle batch processing |
| Speed | `#speed-slider` | 0.8x - 2x playback speed |
| Zoom | Timeline zoom controls | Zoom in/out |

**Resize Handle:**
- `#timeline-panel-resize-handle` — Drag to resize, double-click to reset

### 14.6 Data Flow — Processing Pipeline

```
User clicks "Xử lý video"
         │
         ▼
┌─────────────────────────┐
│  1. IMPORT VIDEO         │  ← #import-btn or drag-drop
│     → /api/pipeline/import│
└─────────┬───────────────┘
          │
          ▼
┌─────────────────────────┐
│  2. OCR / TRANSCRIBE     │  ← #transcribeEngineSelect
│     → /api/pipeline/ocr  │
│     Engine: ocr_lite/ocr │
│     /ocr_promax/capcut/  │
│     bcut/groq/auto       │
└─────────┬───────────────┘
          │
          ▼
┌─────────────────────────┐
│  3. (Optional) DIARIZE   │  ← #diarize-toggle
│     → /api/pipeline/     │
│        diarize           │
│     Speakers: auto or 1-10│
└─────────┬───────────────┘
          │
          ▼
┌─────────────────────────┐
│  4. (Optional) MERGE     │  ← #ocr-merge-toggle
│     Merge OCR captions   │
│     into dialogue turns  │
└─────────┬───────────────┘
          │
          ▼
┌─────────────────────────┐
│  5. TRANSLATE            │  ← #translationProviderSelect
│     → /api/pipeline/     │
│        translate         │
│     Provider: ezmax/     │
│     deepseek/openai/     │
│     gemini/grok/groq/    │
│     custom               │
│     + Preset: 10 styles  │
│     + Bible (AI learned) │
└─────────┬───────────────┘
          │
          ▼
┌─────────────────────────┐
│  6. TTS (Optional)       │  ← #tab-generate-all-tts-btn
│     → /api/generate/tts  │
│     Engine: edge/omnivoice│
│     /vieneu/srt          │
│     + Speed: auto/manual │
│     + Fit recheck        │
│     + Cast/single mode   │
└─────────┬───────────────┘
          │
          ▼
┌─────────────────────────┐
│  7. EXPORT               │  ← #export-btn (topbar)
│     → /api/pipeline/     │
│        export-video      │
│     + Subtitle overlay   │
│     + Background/effects │
│     + Blur layers        │
│     + Color filters      │
└─────────────────────────┘
```

### 14.7 API Endpoints Used by Transcript Tab

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/pipeline/import` | POST | Import video file |
| `/api/pipeline/ocr` | POST | Run OCR/transcription |
| `/api/pipeline/diarize` | POST | Speaker diarization |
| `/api/pipeline/translate` | POST | Translate subtitles |
| `/api/pipeline/export-video` | POST | Export video with subtitles |
| `/api/pipeline/export-subs` | POST | Export SRT/VTT subtitles |
| `/api/generate/tts` | POST | Generate TTS audio |
| `/api/generate/tts-single` | POST | Generate TTS for single segment |
| `/api/voices/*` | GET/POST | Voice library CRUD |
| `/api/config` | GET/POST | App configuration |
| `/api/account/status` | GET | Account/plan status |
| `/api/hardware` | GET | GPU/hardware info |

### 14.8 Keyboard Shortcuts (Transcript Tab)

| Key | Action |
|-----|--------|
| Space | Play/Pause |
| S | Split at playhead |
| Delete | Delete selected segment |
| Ctrl+F | Focus search input |
| Ctrl+Z | Undo |
| Ctrl+Shift+Z | Redo |

---

## 15. EverAI Dubbing — Lồng Tiếng Tự Động

> Tích hợp 2026-08-10, cập nhật 2026-08-11. Cho phép gửi phụ đề tiếng Việt (đã dịch) lên EverAI (`everai.vn`) để tạo lồng tiếng (voice dubbing), sau đó gắn audio trả về vào từng segment trong project.

### 15.1 Flow hoạt động

```
OCR phụ đề → Dịch sang tiếng Việt (translation) → Bấm "Lồng tiếng EverAI"
  → Frontend gửi segmentIds (id các card được chọn) hoặc để trống (lồng tất cả)
  → Backend build SRT từ segments cần TTS (dubbingText → translation → text)
  → Chia SRT thành các chunk mục tiêu ≤2600 ký tự, không cắt cue
  → Gọi POST /voice-dubbing/create-request (EverAI)
  → Chờ kết quả qua WebSocket wss://www.everai.vn/wstts/authenticated
  → Tải từng file audio nguyên bản và chèn overlay tại timelineStart gốc
  → ffmpeg cắt theo startTime/endTime từng segment → tts_<segmentId>.mp3
  → Merge kết quả vào FULL project (không ghi đè) → cập nhật audioPath, audioValid, audioDuration, voiceId
  → Tự tăng linesPerSegment để preview/export hiển thị ĐẦY ĐỦ text
  → Frontend load lại → audio hiển thị trên từng segment → export video có lồng tiếng
```

### 15.2 File mới / đã sửa

| File | Chức năng |
|------|-----------|
| `app/backend/everai_dub.py` | EverAI client: load accounts, dub_srt, WebSocket wait, download audio, 51 voice IDs |
| `app/backend/everai_project.py` | Đọc project.json, build SRT, chia chunk (≤2800 ký tự), merge audio, cắt theo segment |
| `app/frontend/everai_dub.js` | UI: dropdown engine/account/voice, chọn segment (click hoặc đọc từ `data-id`), gửi dub |
| `app/frontend/index.html` | UI EverAI: dropdown engine, account + credit, voiceId (datalist 51 giọng), style_id, nút tím, badge "Đã chọn N câu" |
| `app/main_fakedevice.py` + `main_patched.py` | 3 endpoint EverAI qua `BaseHTTPMiddleware` |

### 15.3 Endpoint

**3 endpoint (mount qua FastAPI `BaseHTTPMiddleware`):**

| Endpoint | Method | Chức năng |
|----------|--------|-----------|
| `/api/everai/speakers` | GET | Trả danh sách 51 giọng EverAI `{label, voice_id}` |
| `/api/everai/accounts` | GET | Trả danh sách account + credit thật (tự refresh) |
| `/api/everai/dub` | POST | Lồng tiếng cho project/segments |

**`POST /api/everai/dub`** — request `{accountEmail, voiceId, styleId, projectId?, segmentIds?, selectedText?}`:
- `segmentIds` (ưu tiên): id chính xác các segment được chọn → lọc trực tiếp theo id
- `selectedText`: text bôi đen → tìm segment khớp
- Không có cả hai → dùng project mới nhất, lồng tất cả
- Response thành công: `{ok: true, updated: N, total: N}`
- Response lỗi: `{ok: false, error: "..."}`

### 15.4 Cách chọn câu (UI)

- **Click vào từng card** trong danh sách phụ đề → card được highlight (viền tím) → badge "Đã chọn N câu"
- **Không chọn câu nào** → app hỏi xác nhận "lồng tiếng TẤT CẢ"
- Chỉ các câu được chọn mới được lồng tiếng (gửi `segmentIds` chính xác theo `data-id`)

### 15.5 Yêu cầu

- File `D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json` chứa accounts EverAI
  (`{email, password, cookies:{sessionid, csrftoken, ...}}`)
- Account phải **còn session**; client nạp account theo cookie trước, rồi kiểm tra session/credit ngay trước mỗi request TTS
- Account phải **còn credit** (dubbing tốn credit theo ký tự; tự pick account round-robin còn credit, hoặc theo `accountEmail`)
- FFmpeg: `app/tools/ffmpeg/ffmpeg.exe`
- Hiện có 2 account, credit rất ít (15 + 3.74) — lỗi 402 "insufficient credit" là hết credit, không phải lỗi code

### 15.6 Lưu ý / giới hạn

- **Chunk**: EverAI Dubbing giới hạn ký tự/request — SRT chia tuần tự thành chunk mục tiêu ≤2600 ký tự, không cắt cue và giữ khoảng lặng tương đối
- **Audio**: mỗi chunk trả 1 link audio → download nguyên bản → chèn một overlay tại `timelineStart` gốc; không concat, không cắt, không stretch và không gán vào segment
- **`style_id`**: `dub_create` KHÔNG nhận style_id (chỉ `tts_create` nhận) — ô style_id giữ để khớp giao diện tool gốc, API bỏ qua
- **Field text**: TTS gửi theo `translation (đầy đủ) → dubbingText → text`; preview/export hiển thị theo `subtitleText → translation → text`. Khi EverAI gắn audio, code tự set `linesPerSegment` đủ lớn (max 8 dòng) để text dài không bị cắt cụt trên preview/export
- **Bỏ bản rút gọn câu (2026-08-11)**: app gốc tạo `dubbingText` (bản đọc rút gọn) khi dịch → audio ngắn hơn text hiển thị. Đã chặn:
  - Backend middleware thêm `condense:false, noDubbing:true, dubbing:false` vào request `/api/transcript/translate-segments`
  - `no_dubbing.js` (frontend) lọc `dubbing` khỏi WS `translate-chunk-result` + fetch response
  - Chặn `/api/transcript/condense-lines` (nén sâu) và `/api/transcript/verify-dubbing-fit` (trả rỗng)
  - `build_srt_from_project` + `segment_text` + `split_audio_by_segments` ưu tiên `translation` (bản đầy đủ)
- **BUG đã fix (2026-08-11)**: trước đây code lọc project chỉ giữ segments được chọn rồi `save_project` → **mất các segments khác**. Nay luôn load full project, chỉ build SRT từ target segments, merge kết quả vào full project
- **Session hết hạn**: nếu account trả 402/406 hoặc login page, cần đăng nhập lại EverAI lấy cookies mới
- **TTS cũ (CapCut...)**: đã bị ẩn (giữ DOM để bundle JS không lỗi), không xóa khỏi file
- **Model TTS local (~1.7GB)**: đã xóa + chặn tải lại bằng file read-only chặn đường dẫn

---

## Export effects and publication metadata

The Export Video panel supports lawful post-processing for owned or licensed media:

- `stripSensitiveMetadata` removes container metadata before export.
- `metadata` stores exact user-provided `title`, `author`, `description`, `copyright`, `creationDate`, and `keywords` values.
- `effects` stores crop, brightness, contrast, saturation, speed, pitch, sharpen, blur, and horizontal mirror settings.
- The settings are sent with `/api/transcript/export-video`; neutral defaults preserve the existing output behavior.
- Export always writes a new output file and leaves the source media and project timeline unchanged.
- One-click Edit creates a temporary preview of the main video only; it mirrors horizontally, removes two frames from each end, and crops 1px from each edge. The preview is non-destructive, can be canceled, and the final export is started separately from the original source after review.
- The normal `app/main.py` and development `app/dev_run.py` entrypoints import `main_patched`; starting the raw `app_entry` module bypasses the preview middleware and is unsupported.

## Debugging conclusions (2026-08-15)

### Full session change summary

This section records the complete feature/debugging context from the editing-tools work onward. The transformation tools are intended for media the user owns or is licensed to edit; they are not a guarantee of avoiding platform copyright detection.

#### Export editing and publication metadata

- Added export controls for sensitive-metadata removal and exact publication metadata: title, author, description, copyright, creation date, and keywords.
- Added FFmpeg export controls for crop, brightness, contrast, saturation, speed, pitch, sharpen, blur, and horizontal mirror.
- Neutral values preserve the original behavior: crop `0`, brightness `0`, contrast/saturation `1`, speed/pitch `1`, sharpen/blur `0`, mirror disabled.
- Metadata handling is separate from visual editing: `-map_metadata -1` removes inherited metadata, then only explicitly entered publication fields are written.
- Added a random metadata-draft button for quickly generating different title/description/keyword drafts. It is a convenience generator, not a source of factual metadata; users must replace generated values with accurate publication information.
- Preview/export settings are persisted in browser storage and sent through `exportOptions`, `publicationMetadata`, `stripSensitiveMetadata`, and `effects`.

#### Timeline editing controls

- Added horizontal mirror controls for the main video and image/video overlay layers.
- Mirror state is stored per element rather than toggled cumulatively during every redraw. Rendering uses the element's current mirror state, preventing the flip-flip bug after repeated clicks.
- Added opacity controls for visual overlays and audio/video layers. Visual opacity is separate from audio volume; changing opacity must not mute an audio layer.
- Import-audio creates a real audio overlay, saves it in the project, and refreshes timeline/preview state. The overlay source is streamed through `/api/transcript/stream-file` when a local path is used.
- Imported audio is copied to the project/video working directory with a generated filename. TTS audio and uploaded/imported audio use the same local-file streaming mechanism, but have different filename prefixes and source metadata.

#### Remove Logo / watermark region

- The `removeLogo` tool uses FFmpeg `delogo` on the selected region.
- The selection rectangle is normalized from preview coordinates to source/output coordinates before export.
- Micro-adjustment requires preserving floating-point coordinates until the final FFmpeg filter is built; early integer rounding makes small regions appear uneditable.
- The region must be clamped to the actual frame dimensions and retain a minimum valid width/height. The `delogoBand`/softness values control edge treatment, not the region geometry.

#### EverAI TTS and chunked timeline audio

- EverAI uses model `everai-v1.6` and sends SRT-style timed cues rather than assigning one returned file to one subtitle segment.
- Explicit `segmentIds` are authoritative. The frontend must send only selected IDs; the backend must not fall back to all project segments when IDs are present.
- “TTS all” builds ordered SRT chunks below the request limit (target `2600`, safely below `2800` characters), without splitting a subtitle cue.
- Each chunk is sent independently, downloaded as its own MP3, probed for duration, and inserted as an audio overlay at that chunk's original `timelineStart`.
- Returned chunk audio is intentionally not assigned to any segment, concatenated, stretched, or cut by segment. Each overlay stores `batchId`, `chunkIndex`, and `segmentIds` for traceability.
- The project merge always loads and saves the full project. It appends new overlays without deleting unrelated segments, overlays, video state, or existing audio.
- The common failure pattern was a payload containing every `segmentId` with empty `selectedText`; logs showing a large ID list confirm the frontend selection state was wrong before the EverAI request, not that EverAI expanded the selection.
- Audio files are stored beside the project/video working data with names such as `everai_dub_<project>_chunk_<index>.mp3`; the timeline references the absolute local path and the frontend converts it to the stream-file URL for playback.

#### Import, reload, and persistence lessons

- Importing video/audio or triggering auto-save can cause a redraw/reload. The project state must be saved before destructive reset and restored after media metadata is ready.
- The main video, video segments, overlays, audio paths, and current project data directory are separate state fields; resetting one must not clear the others unintentionally.
- `auto-save-project` returning `200` does not prove the UI has rendered the new layer. The correct completion sequence is: merge state → normalize overlay → render timeline/preview → schedule autosave.
- Repeated `206 Partial Content` responses from `stream-file` are normal browser range requests and are not evidence that the audio import failed.
- Import lag is primarily caused by copying/probing a large audio file and forcing repeated preview/timeline redraws. Avoid duplicate imports, use one probe, update state once, and defer nonessential waveform work.

#### Vocal separation

- The separation engine's MDX/STFT path requires PyTorch. `ModuleNotFoundError: No module named 'torch'` is an environment dependency failure, not an FFmpeg failure.
- The feature was later removed from the lightweight distribution to avoid shipping the heavy model/runtime. A build that still exposes the separation UI may still require Torch unless the feature is disabled at both frontend and backend levels.

#### Desktop packaging

- The lightweight desktop architecture is a WebView2 shell plus a hidden local Python backend; it is lighter than bundling a full browser runtime.
- The EXE does not contain an independently updated copy of editable source unless the `app` directory is copied into `dist\\EzMaxSub\\app` after rebuilding.
- Therefore source fixes must be followed by a launcher rebuild/copy step before testing the packaged EXE. Testing an old EXE can reproduce already-fixed errors.

### Routing and frozen backend

- The packaged backend contains several router modules as `.pyd` files. Their route set can differ from the editable Python integration layer.
- When a `POST` URL is not registered, FastAPI continues to the frontend `StaticFiles` mount. The characteristic error is `starlette.staticfiles.HTTPException: 405: Method Not Allowed`; this does not indicate an FFmpeg failure.
- `POST /api/folders` was called by the settings UI, while the frozen router exposed only `GET /api/folders`. A compatibility handler was added in `app/main_patched.py`.
- `POST /api/transcript/preview-oneclick-edit` had the same failure mode in an older/lazy router configuration. The compatibility endpoint is now registered directly on the FastAPI app before the frontend mount, in addition to the middleware handler.
- Always start the application through `app/main.py`, `app/dev_run.py`, or the WebView2 launcher. Do not start `app_entry` directly because it can bypass the Python compatibility layer.

### One-click preview

- The frontend sends `{sourceVideo, oneClickEdit: true}` to `/api/transcript/preview-oneclick-edit`.
- The backend validates the source path and the bundled FFmpeg path, then creates a temporary MP4 under the system temp directory.
- The preview filter is non-destructive: remove two frames at the beginning/end, crop one pixel from each edge, and apply horizontal mirror (`hflip`). Audio is copied through AAC encoding when present.
- The preview path is only for review. The original source remains the export input; canceling the preview restores the original video element.
- A successful response is `{success: true, previewPath, sourceVideo}`. Missing source or FFmpeg returns a JSON error instead of falling through to `StaticFiles`.

### EXE distribution

- Editing `app/main_patched.py` does not update an existing `dist\\EzMaxSub\\EzMaxSub.exe` automatically.
- The supported WebView2 distribution process is:
  1. Build the launcher with `C:\\Users\\ADMIN\\AppData\\Local\\Programs\\Python\\Python312\\python.exe -m PyInstaller --noconsole --onedir --name EzMaxSub --noconfirm desktop_webview.py`.
  2. Copy the complete edited `app` directory to `dist\\EzMaxSub\\app`.
  3. Start `dist\\EzMaxSub\\EzMaxSub.exe` after closing any previous instance.
- The EXE is a lightweight WebView2 shell. It starts `app/main_patched.py` as a hidden local backend process and displays the frontend at `http://127.0.0.1:8000`.
- Verification should inspect the copied `dist\\EzMaxSub\\app\\main_patched.py` and confirm the preview route exists before distributing the EXE.

### Validation checklist

- Run `python -m py_compile app/main_patched.py` after backend edits.
- Confirm the route list contains `POST /api/transcript/preview-oneclick-edit`.
- Restart the backend after every source or copied-app change; an already-running process retains the old route table.
- If the log still shows a 405, check the actual process path and rebuild/copy `dist` rather than testing an older EXE.

*End of PROJECT_OVERVIEW.md*
