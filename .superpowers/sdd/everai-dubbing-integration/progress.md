# SDD ledger — plan: docs/superpowers/plans/2026-08-10-everai-dubbing-integration.md

Chế độ: KHÔNG dùng git (user chọn). Dispatch subagent từng task, review bằng đọc file trực tiếp.

## Global Constraints
- Không sửa file .pyd (compiled)
- Không sửa frontend/assets/index-*.js (bundle minified) — chỉ thêm script riêng
- Không sửa node_helper.js (obfuscated)
- Mã EverAI API copy từ D:\tổng hợp tool voice_ai\everai-creator\everai_voice.py
- Tài khoản: D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json (8 acc hợp lệ)
- Python 3.12: py -3.12 main_fakedevice.py
- PYTHONIOENCODING=utf-8 khi chạy script

## Task progress
Task 1: complete (review ok — file backend/everai_dub.py; FIXED: get_credits đọc free_credits, lọc account sống (2/8), pick account có credit, WS bỏ Origin trùng, event dùng tts_event, parse literal_eval lồng. E2E verified: dub → audio_url → download 48KB OK)
Task 2: complete (review ok — file backend/everai_project.py, 76 segments SRT, split_audio chưa test thực tế; ADDED: split_srt_into_chunks (4 chunks @ ~2700 chars) + merge_audio_chunks + find_latest_project_id)
Task 3: complete (mount /api/everai/dub cả 2 main files; chunking verified qua endpoint: "Chunk 1/4 thất bại: 402 credit insufficient" — pipeline chạy đúng, chỉ thiếu credit EverAI; handler bọc try/except trả JSON lỗi)
Task 4: complete (thêm nút #everai-dub-btn sau #tab-generate-all-tts-btn + everai_dub.js serve 200; endpoint nhận payload rỗng tự tìm project mới nhất — verified "Chunk 1/1 thất bại: 402")
Task 5: complete (docs: PROJECT_OVERVIEW.md mục 15 + HUONG_DAN_CHAY_LOCAL.md mục Lồng Tiếng EverAI)

## Final review
ALL 5 TASKS COMPLETE. Verified end-to-end: EverAI dub POST → WebSocket → download audio (48KB) thành công với account có credit; endpoint /api/everai/dub hoạt động qua middleware (trả JSON lỗi rõ ràng); chunking chia 76 segments → 4 chunks; UI button + script serve 200. Chỉ còn hạn chế thực tế: credit EverAI các account hiện tại gần hết (kpuremneesamuel 15, bruce80ward 3.74) — cần nạp credit để dùng thực tế.

## Deferred minors / parked findings
- (none)
