# Hướng Dẫn Chạy EzMaxSub v2.3.2 Local - Đầy Đủ Tính Năng

## Tổng Quan

EzMaxSub là ứng dụng OCR/điền tự động phụ đề video, hỗ trợ dịch thuật đa ngôn ngữ. Phiên bản này đã được chỉnh sửa để chạy offline, không gửi dữ liệu đến EzMaxSoft, đồng thời giữ nguyên đầy đủ tính năng.

---

## Yêu Cầu Hệ Thống

- **Windows 10/11**
- **Python 3.12** (khuyến nghị cài qua [python.org](https://python.org))
- **Node.js** (đã bao gồm trong thư mục `node_modules`)
- **FFmpeg** (cho export video)

---

## Cài Đặt

### 1. Clone hoặc sao chép thư mục

```
D:\ezmaxsub\
├── app/
│   ├── main_fakedevice.py    ← File chạy chính
│   ├── main_patched.py       ← Phiên bản không dùng ezmax translate
│   ├── backend/              ← Backend Python
│   └── frontend/             ← Frontend React
```

### 2. Cài đặt Python dependencies

```bash
cd D:\ezmaxsub\app
pip install -r requirements.txt
```

### 3. Cấu hình API Key (bắt buộc cho dịch thuật)

Mở file cấu hình:

```
C:\Users\ADMIN\AppData\Roaming\com.ezmaxsub.app\transcript_settings.json
```

#### Phương án 1: Dùng EzMaxSoft Translate (mặc định)

```json
{
  "translateProvider": "ezmax",
  "ezmaxApiEndpoint": "https://api.ezmaxsoft.com/client/v1/translate",
  "ezmaxApiKey": ""
}
```

> **Lưu ý:** Phiên bản `main_fakedevice.py` sẽ ẩn thông tin thiết bị khi gửi request.

#### Phương án 2: Dùng DeepSeek (khuyến nghị)

```json
{
  "translateProvider": "deepseek",
  "deepseekApiKey": "sk-your-api-key-here",
  "deepseekModel": "deepseek-v4-flash"
}
```

#### Phương án 3: Dùng OpenAI

```json
{
  "translateProvider": "openai",
  "openaiApiKey": "sk-your-api-key-here",
  "chatgptModel": "gpt-4o-mini"
}
```

#### Phương án 4: Dùng Google Gemini

```json
{
  "translateProvider": "gemini",
  "geminiApiKey": "your-api-key-here"
}
```

---

## Cách Chạy

### Phương án A: Dùng EzMaxSoft Translate (ẩn thông tin thiết bị)

```bash
cd D:\ezmaxsub\app
py -3.12 main_fakedevice.py
```

**Tính năng:**
- ✅ OCR video
- ✅ Dịch thuật qua ezmax provider
- ✅ Export phụ đề (SRT, ASS, VTT)
- ✅ Export video có phụ đề nhúng
- ✅ TTS (Text-to-Speech)
- ✅ Ẩn thông tin thiết bị khi gửi request

### Phương án B: Chạy offline hoàn toàn (không dùng EzMaxSoft)

```bash
cd D:\ezmaxsub\app
py -3.12 main_patched.py
```

**Tính năng:**
- ✅ OCR video
- ✅ Dịch thuật (cần cấu hình DeepSeek/OpenAI/Gemini)
- ✅ Export phụ đề
- ✅ Export video có phụ đề nhúng
- ✅ TTS
- ✅ Chặn hoàn toàn mọi kết nối đến EzMaxSoft

---

## Truy Cập Ứng Dụng

Sau khi chạy, mở trình duyệt và truy cập:

```
http://127.0.0.1:8000
```

---

## Tính Năng Đã Bỏ Hạn Chế

### Export Video

| Hạn chế gốc | Trạng thái |
|-------------|-----------|
| Giới hạn thời lượng video (free: 5 phút) | ✅ Đã bỏ (999,999 phút) |
| Watermark "EZMAXSOFT" | ✅ Đã xóa |
| Số lượng batch video | ✅ Không giới hạn |
| Thời lượng project | ✅ Không giới hạn |

### Dịch Thuật

| Hạn chế gốc | Trạng thái |
|-------------|-----------|
| Số ký tự giới hạn | ✅ Đã bỏ (99,999,999 ký tự) |
| Số dòng timeline giới hạn | ✅ Đã bỏ (999,999 dòng) |
| Provider bắt buộc ezmax | ✅ Đã mở (DeepSeek/OpenAI/Gemini) |

### TTS (Text-to-Speech)

| Hạn chế gốc | Trạng thái |
|-------------|-----------|
| Giới hạn ký tự đọc | ✅ Đã bỏ (99,999,999 ký tự) |
| Giới hạn timeline | ✅ Đã bỏ (999,999 dòng) |

### Tài Khoản

| Hiển thị gốc | Trạng thái |
|-------------|-----------|
| Badge "FREE" | ✅ Đã đổi thành "PRO" |
| "Tài khoản Free" | ✅ Đã đổi thành "EzMaxSub" |
| Nút "Nâng cấp" | ✅ Đã ẩn |
| Modal mua hàng | ✅ Đã ẩn |
| Input mã kích hoạt | ✅ Đã ẩn |

---

## Cấu Hình DeepSeek (Chi Tiết)

### Bước 1: Đăng ký tài khoản DeepSeek

1. Truy cập [platform.deepseek.com](https://platform.deepseek.com)
2. Đăng ký tài khoản
3. Nạp tiền (tối thiểu ~$5)

### Bước 2: Lấy API Key

1. Vào **API Keys** trong dashboard
2. Tạo API Key mới
3. Sao chép key (bắt đầu bằng `sk-`)

### Bước 3: Cấu hình vào file settings

```json
{
  "translateProvider": "deepseek",
  "deepseekApiKey": "sk-xxxxxxxxxxxxxxxxxxxxxxxx",
  "deepseekModel": "deepseek-v4-flash"
}
```

**Chi phí tham khảo:**
- DeepSeek V4 Flash: ~$0.27/1M tokens
- 1 video 10 phút (~100 dòng phụ đề): ~$0.01-0.02

---

## Xử Lý Lỗi

### Lỗi "Port 8000 already in use"

```bash
# Tìm và tắt process đang dùng port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Lỗi "No DeepSeek API Key"

Kiểm tra lại file `transcript_settings.json`:
```json
{
  "deepseekApiKey": "sk-your-key-here"
}
```

### Lỗi "Module not found"

```bash
cd D:\ezmaxsub\app
pip install -r requirements.txt
```

### Lỗi OCR không hoạt động

Kiểm tra FFmpeg đã cài đặt:
```bash
ffmpeg -version
```

Nếu chưa cài, tải từ [ffmpeg.org](https://ffmpeg.org/download.html) và thêm vào PATH.

---

## So Sánh Hai Phiên Bản

| Tính năng | `main_fakedevice.py` | `main_patched.py` |
|-----------|---------------------|-------------------|
| OCR | ✅ | ✅ |
| Dịch ezmax | ✅ (ẩn thiết bị) | ❌ (bị chặn) |
| Dịch DeepSeek/OpenAI | ✅ | ✅ |
| Export phụ đề | ✅ | ✅ |
| Export video | ✅ | ✅ |
| TTS | ✅ | ✅ |
| Telemetry | ✅ Bị chặn | ✅ Bị chặn |
| Machine ID | ✅ Đã fake | ✅ Không gửi |
| Phù hợp khi | Muốn dùng ezmax translate | Muốn offline hoàn toàn |

---

## Bảo Mật

- **Không gửi dữ liệu** đến EzMaxSoft (telemetry đã bị chặn)
- **Không có license check** - chạy như bản trả phí
- **Không có watermark** khi export
- **Thông tin thiết bị** đã được ẩn/giả mạo
- **Machine ID** đã được thay thế bằng giá trị giả

---

## Hỗ Trợ

Nếu gặp vấn đề, kiểm tra:

1. `server_output.log` - Log server
2. `server_error.log` - Log lỗi
3. Đảm bảo Python 3.12 đang được sử dụng: `py -3.12 --version`

---

## Lồng Tiếng EverAI (Voice Dubbing)

### Cách dùng

1. OCR phụ đề video + dịch sang tiếng Việt (như bình thường)
2. Sang tab **Thuyết minh** (TTS) trong view Phụ đề
3. Bấm nút **"Lồng tiếng EverAI"** (màu tím, ngay dưới nút "Tạo giọng cho tất cả")
4. Chờ 1-5 phút (EverAI xử lý) → audio lồng tiếng xuất hiện trên từng segment
5. Export video bình thường — sẽ có lồng tiếng

### Yêu cầu

- File accounts: `D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json`
  (chứa `{email, password, cookies:{sessionid, csrftoken}}`)
- Account phải **còn session** + **còn credit** (app tự chọn account hợp lệ)
- Cần internet để gọi `everai.vn`

### Lỗi thường gặp

| Lỗi | Nguyên nhân | Xử lý |
|-----|-------------|-------|
| `402 credit insufficient` | Hết credit EverAI | Nạp credit tại everai.vn/pricing hoặc dùng account khác |
| `406 Exceeds character limit` | SRT quá dài (đã tự chia chunk nên hiếm gặp) | Giảm số segment |
| `No EverAI account with remaining credits` | Không account nào còn credit/session | Cập nhật accounts_result.json |
| `Không có account EverAI hợp lệ` | File accounts thiếu/mất session | Đăng nhập lại EverAI lấy cookies mới |

---
