# Task 2 Report: `backend/everai_project.py` — Helpers đọc project, build SRT, cắt audio

**Status: DONE**

## Đã làm
- Tạo file `D:\ezmaxsub\app\backend\everai_project.py` với nội dung chính xác theo brief (copy nguyên văn, không sửa đổi gì).
- Nội dung gồm 6 hàm: `projects_dir()`, `load_project()`, `save_project()`, `build_srt_from_project()`, `_fmt_ts()`, `audio_dir_for_project()`, `split_audio_by_segments()`.
- KHÔNG commit git.
- KHÔNG chạy `split_audio_by_segments` (cần file audio thật — không có trong task).

## Output lệnh test
Command:
```
cd D:\ezmaxsub\app
set PYTHONIOENCODING=utf-8&& py -3.12 -c "import sys; sys.path.insert(0,'.'); from backend.everai_project import load_project,build_srt_from_project; p=load_project('p1_thu_n_h_a_qu_i_24e193d8'); srt,n=build_srt_from_project(p); print('segments:',n,'chars:',len(srt)); print(srt[:300])"
```

Kết quả:
```
segments: 76 chars: 10291
1
00:00:00,100 --> 00:00:04,732
Trọng sinh về ngày lập khế ước ngự thú, tôi lại thấy hoa khôi Liễu Như Yên đang ôm con Hắc Hồn Thú cấp thấp nhất.

2
00:00:04,799 --> 00:00:06,500
Khoảnh khắc này giúp tôi nhận ra Liễu Như Yên cũng trọng sinh.

3
00:00:06,633 --> 00:00:11,733
Kiếp trước, để lấy lòng h
```

Đúng expected: `segments: 76`, SRT tiếng Việt (dubbingText), bắt đầu bằng "Trọng sinh về ngày lập khế ước ngự thú...".

## Concerns
- Không có concern nào đáng kể. Lưu ý nhỏ: dòng đầu SRT dùng `dubbingText` nên là "Trọng sinh **về** ngày..." (khác bản `translation` là "Trọng sinh trở lại..." — đúng thiết kế ưu tiên `dubbingText` → `translation` → `text`).
- `split_audio_by_segments` chưa được test thực tế (chưa chạy — đúng yêu cầu); logic tham chiếu `ffmpeg` path do caller truyền vào.
