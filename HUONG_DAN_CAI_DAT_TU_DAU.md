# Hướng Dẫn Cài Đặt EzMaxSub FakeDevice Từ Đầu

> Dành cho máy Windows 10/11 chưa cài gì. Làm theo thứ tự từ trên xuống.

---

## Bước 0: Chuẩn Bị

### Cần có sẵn

| Thứ | Ghi chú |
|-----|---------|
| Máy Windows 10/11 | 64-bit |
| Bộ cài EzMaxSub | Thư mục `ezmaxsub` nguyên bản |
| Internet | Chỉ cần khi cài đặt + dịch thuật |

### Cấu hình khuyến nghị

- RAM: 8GB trở lên
- Ổ đĩa trống: ~5GB
- Card đồ hoạ NVIDIA (tùy chọn, tăng tốc OCR + tách giọng)

---

## Bước 1: Cài Python 3.12

### 1.1 Tải Python

Mở trình duyệt, vào:

```
https://www.python.org/downloads/
```

Tìm dòng **Python 3.12.x** → bấm nút **"Download"** (file `.exe`).

### 1.2 Cài đặt

1. Chạy file `.exe` vừa tải
2. **QUAN TRỌNG**: Tick vào ô **"Add python.exe to PATH"** (ô đầu tiên, mặc định tắt)
3. Bấm **"Install Now"**
4. Chờ cài xong → bấm **"Close"**

### 1.3 Kiểm tra

Mở **CMD** hoặc **PowerShell**, gõ:

```cmd
py -3.12 --version
```

Thấy `Python 3.12.x` là OK.

---

## Bước 2: Cài Node.js

App cần Node.js để xử lý phụ đề (transcript processor).

### 2.1 Tải Node.js

```
https://nodejs.org/en/download
```

Chọn bản **LTS** (v22 hoặc mới hơn) → tải file `.msi` cho Windows.

### 2.2 Cài đặt

1. Chạy file `.msi`
2. Next → Next → Install
3. Không cần thay đổi gì, cài mặc định là được

### 2.3 Kiểm tra

Mở CMD mới:

```cmd
node --version
```

Thấy `v22.x.x` hoặc mới hơn là OK.

---

## Bước 3: Copy Thư Mục EzMaxSub

### 3.1 Copy

Copy toàn bộ thư mục `ezmaxsub` vào máy mới. Vị trí nào cũng được, ví dụ:

```
D:\ezmaxsub\
```

**Lưu ý**: Copy **nguyên cả thư mục**, không copy riêng lẻ từng file.

### 3.2 Kiểm tra cấu trúc

Sau khi copy, đảm bảo máy mới có cấu trúc như sau:

```
D:\ezmaxsub\
├── ezmaxsub.exe
├── fake_devices.bat
├── local_full.bat
├── app\
│   ├── main_fakedevice.py        ← File chạy chính
│   ├── main_patched.py
│   ├── main.py
│   ├── app_entry.cp312-win_amd64.pyd
│   ├── app-manifest.json
│   ├── backend\                  ← Backend Python + Node
│   │   ├── requirements.txt
│   │   ├── transcript_processor\ ← Có node_modules bên trong
│   │   └── ...
│   ├── frontend\                 ← Giao diện web
│   │   ├── index.html
│   │   └── ...
│   └── tools\                    ← Công cụ đi kèm
│       ├── ffmpeg\               ← FFmpeg đã đóng gói sẵn
│       │   ├── ffmpeg.exe
│       │   └── ...
│       └── yt-dlp.exe
└── seed\                         ← Runtime seed (không cần thiết)
```

---

## Bước 4: Cài Python Dependencies

### 4.1 Mở terminal vào thư mục app

```cmd
cd /d D:\ezmaxsub\app
```

### 4.2 Cài dependencies

Chạy lệnh sau (chờ 3-10 phút tuỳ mạng):

```cmd
pip install fastapi uvicorn pydantic cryptography python-multipart soundfile numpy openai httpx edge-tts yt-dlp
```

### 4.3 Cài PyTorch (cho tách giọng / OCR)

**Nếu máy CÓ card NVIDIA (tăng tốc CUDA):**

```cmd
pip install torch --index-url https://download.pytorch.org/whl/cu121
```

**Nếu máy KHÔNG có card NVIDIA (chạy CPU):**

```cmd
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### 4.4 Cài RapidOCR (cho OCR phụ đề)

```cmd
pip install rapidocr
```

### 4.5 (Tùy chọn) Cài thêm nếu muốn đầy đủ tính năng

```cmd
pip install gmssl
```

### 4.6 Kiểm tra

```cmd
pip list
```

Đảm bảo có đủ: `fastapi`, `uvicorn`, `pydantic`, `torch`, `rapidocr`, `openai`, `edge-tts`, `yt-dlp`.

---

## Bước 5: Cấu Hình API Key Dịch Thuật (Tùy Chọn)

Nếu muốn dịch phụ đề video, cần cấu hình 1 trong các AI bên dưới.

Nếu **không cần dịch** (chỉ OCR + lồng tiếng), bỏ qua bước này.

### 5.1 Tạo file cấu hình

Tạo thư mục (nếu chưa có):

```cmd
mkdir "%APPDATA%\com.ezmaxsub.app"
```

Tạo file `transcript_settings.json` trong thư mục đó:

```cmd
notepad "%APPDATA%\com.ezmaxsub.app\transcript_settings.json"
```

### 5.2 Chọn 1 trong các phương án dưới đây và paste vào file

**Phương án A: Dùng EzMaxSoft Translate (ẩn thiết bị, miễn phí)**

```json
{
  "translateProvider": "ezmax",
  "ezmaxApiEndpoint": "https://api.ezmaxsoft.com/client/v1/translate",
  "ezmaxApiKey": ""
}
```

**Phương án B: DeepSeek (rẻ, khuyến nghị)**

```json
{
  "translateProvider": "deepseek",
  "deepseekApiKey": "sk-xxxxxxxxxxxxxxxxxxxxxxxx",
  "deepseekModel": "deepseek-v4-flash"
}
```

> Đăng ký + lấy key tại: https://platform.deepseek.com
> Nạp ~$5, dùng được hàng trăm video.

**Phương án C: OpenAI ChatGPT**

```json
{
  "translateProvider": "openai",
  "openaiApiKey": "sk-xxxxxxxxxxxxxxxxxxxxxxxx",
  "chatgptModel": "gpt-4o-mini"
}
```

**Phương án D: Google Gemini**

```json
{
  "translateProvider": "gemini",
  "geminiApiKey": "AIzaxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
}
```

Lưu file lại (Ctrl+S), đóng Notepad.

---

## Bước 6: Chạy App

### 6.1 Chạy chế độ FakeDevice (khuyến nghị)

Mở CMD, chạy:

```cmd
cd /d D:\ezmaxsub\app
py -3.12 main_fakedevice.py
```

Hoặc đơn giản: **double-click** file `D:\ezmaxsub\fake_devices.bat`

### 6.2 Chờ khởi động

Terminal sẽ hiện:

```
[local] Telemetry blocked, translate allowed with faked device info
[local] All security removed. Telemetry blocked. Running fully offline.
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 6.3 Mở trình duyệt

Vào địa chỉ:

```
http://127.0.0.1:8000
```

Giao diện EzMaxSub hiện ra là thành công.

---

## Bước 7: Kiểm Tra Tính Năng

### 7.1 Test OCR

1. Bấm **"Tạo dự án mới"** (hoặc kéo video vào)
2. Chọn file video có phụ đề
3. Chờ OCR chạy xong
4. Thấy phụ đề xuất hiện → OK

### 7.2 Test Dịch Thuật

1. Sau khi OCR xong, bấm nút **"Dịch"**
2. Chọn ngôn ngữ đích (VD: Tiếng Việt)
3. Chờ dịch xong
4. Nếu lỗi → kiểm tra lại API Key ở Bước 5

### 7.3 Test Export

1. Bấm **"Export"**
2. Chọn định dạng (SRT, ASS, VTT, hoặc video)
3. Chọn nơi lưu
4. Export thành công → OK

### 7.4 Test TTS (Text-to-Speech)

1. Sang tab **Thuyết minh**
2. Chọn giọng đọc
3. Bấm **"Tạo giọng"**
4. Nghe thử → OK

---

## Xử Lý Lỗi Thường Gặp

### Lỗi: `py không phải là lệnh nội bộ hoặc bên ngoài`

**Nguyên nhân**: Python chưa được thêm vào PATH.

**Cách sửa**:
```cmd
python --version
```
Nếu `python` chạy được, thay `py -3.12` bằng `python` trong tất cả lệnh.

Hoặc cài lại Python, tick chọn **"Add python.exe to PATH"**.

---

### Lỗi: `ModuleNotFoundError: No module named 'xxx'`

**Cách sửa**:
```cmd
cd /d D:\ezmaxsub\app
pip install -r backend\requirements.txt
```

Nếu vẫn lỗi, cài thủ công:
```cmd
pip install xxx
```
(thay `xxx` bằng tên module bị thiếu)

---

### Lỗi: `Port 8000 already in use`

**Nguyên nhân**: App khác đang dùng port 8000.

**Cách sửa**:
```cmd
netstat -ano | findstr :8000
taskkill /PID <số_PID> /F
```

Hoặc đổi port khi chạy:
```cmd
py -3.12 main_fakedevice.py --port 8001
```

---

### Lỗi: `torch not found` hoặc `CUDA not available`

**Nếu muốn chạy CPU**:
```cmd
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

**Nếu muốn chạy CUDA** (cần card NVIDIA):
```cmd
pip install torch --index-url https://download.pytorch.org/whl/cu121
```

---

### Lỗi: RapidOCR báo lỗi model

Lần đầu dùng OCR, RapidOCR sẽ tự tải model (~100MB). Cần internet.

Nếu tải lỗi, cài lại:
```cmd
pip uninstall rapidocr -y
pip install rapidocr
```

---

### Lỗi: Export video lỗi / không có video output

**Kiểm tra FFmpeg**:
```cmd
D:\ezmaxsub\app\tools\ffmpeg\ffmpeg.exe -version
```

Nếu không chạy được → file FFmpeg bị hỏng hoặc thiếu DLL. Copy lại thư mục `tools/ffmpeg/` từ máy gốc.

---

### Lỗi: `edge-tts` không hoạt động (TTS lỗi)

```cmd
pip install edge-tts
```

Cần internet để dùng edge-tts (dịch vụ TTS miễn phí của Microsoft).

---

### Lỗi: Không thấy giao diện / trang trắng

1. Kiểm tra terminal có dòng `Uvicorn running on http://127.0.0.1:8000` không
2. Thử `http://localhost:8000` thay vì `127.0.0.1:8000`
3. Thử trình duyệt khác (Chrome, Edge, Firefox)
4. Kiểm tra firewall có chặn port 8000 không

---

## Bảng Tổng Hợp Lệnh Cài Đặt Nhanh

Copy-paste nguyên bloc vào CMD (chạy từng lệnh hoặc nối bằng `&&`):

```cmd
:: Bước 4: Cài dependencies
cd /d D:\ezmaxsub\app
pip install fastapi uvicorn pydantic cryptography python-multipart soundfile numpy openai httpx edge-tts yt-dlp rapidocr gmssl

:: Bước 4.3: Cài PyTorch (chọn 1 trong 2 dòng dưới)

:: Dòng này cho máy KHÔNG có card NVIDIA:
pip install torch --index-url https://download.pytorch.org/whl/cpu

:: Dòng này cho máy CÓ card NVIDIA:
:: pip install torch --index-url https://download.pytorch.org/whl/cu121

:: Bước 6: Chạy app
py -3.12 main_fakedevice.py
```

---

## Bảng So Sánh 2 Chế Độ Chạy

| | `fake_devices.bat` | `local_full.bat` |
|---|---|---|
| File chạy | `main_fakedevice.py` | `main_patched.py` |
| Dịch EzMaxSoft | ✅ (ẩn thiết bị) | ❌ (bị chặn) |
| Dịch DeepSeek/OpenAI | ✅ | ✅ |
| Telemetry | Chặn | Chặn |
| License check | Bỏ qua | Bỏ qua |
| Watermark | Không có | Không có |
| Khi nào dùng | Muốn dùng EzMax translate | Muốn offline hoàn toàn |

---

## Ghi Chú

- **App chạy hoàn toàn local** trên máy bạn, không cần server bên ngoài (ngoại trừ API dịch thuật)
- **Không cần cài EzMaxSoft** gốc — app là phiên bản đã chỉnh sửa
- **Không có watermark** khi export video
- **Không giới hạn** thời lượng video, số ký tự, số batch
- **EverAI lồng tiếng**: Cần file `accounts_result.json` + internet đến `everai.vn`. Nếu không có thì bỏ qua, các tính năng khác vẫn hoạt động bình thường
- **Downloader** (tab tải video): Cần `yt-dlp.exe` trong `tools/` (đã có sẵn)
