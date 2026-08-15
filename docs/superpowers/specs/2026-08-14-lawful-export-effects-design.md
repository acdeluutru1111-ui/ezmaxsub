# Thiết kế: Hiệu ứng xuất bản và metadata chính xác

## Phạm vi

Bổ sung một workflow export hợp pháp cho nội dung người dùng có quyền sử dụng, gồm:

- Xóa metadata nhạy cảm khỏi file xuất bản.
- Ghi metadata xuất bản chính xác do người dùng cung cấp.
- Crop video.
- Brightness, contrast, saturation.
- Speed và pitch.
- Sharpen và blur.
- Mirror ngang.

Không triển khai noise, metadata giả, hoặc logic nhằm né tránh hệ thống nhận diện bản quyền.

## Trải nghiệm người dùng

Các tùy chọn nằm trong panel Export hiện có, không tạo modal bắt buộc riêng. Nhóm “Thông tin xuất bản” gồm:

- Title
- Author
- Description
- Copyright
- Creation date
- Keywords
- Checkbox “Xóa metadata nhạy cảm”, bật mặc định

Giá trị mặc định được lấy từ project khi có thể; trường không xác định để trống thay vì tự bịa. Cấu hình được lưu cùng project và tái sử dụng cho lần export sau.

## Kiến trúc

Frontend giữ một object `exportOptions` trong project, gồm metadata và các hiệu ứng. Preview dùng cùng giá trị để phản ánh crop, màu, speed, pitch, sharpen, blur và mirror.

Backend nhận `exportOptions`, kiểm tra kiểu và giới hạn giá trị, sau đó xây dựng filtergraph FFmpeg từ các tùy chọn hợp lệ. Metadata được xử lý trong cùng job export:

1. Tắt metadata tự động khi chế độ xóa metadata nhạy cảm bật.
2. Ghi lại đúng các trường người dùng đã nhập bằng `-metadata`.
3. Giữ stream video/audio và đồng bộ duration sau khi áp dụng speed/pitch.
4. Xuất ra file mới, không ghi đè file nguồn.

Mỗi hiệu ứng là một tùy chọn độc lập; giá trị mặc định giữ nguyên hình ảnh và âm thanh (`crop` không đổi, màu trung tính, speed/pitch 1.0, sharpen/blur tắt, mirror tắt).

## Xử lý lỗi

- Giá trị ngoài giới hạn bị chuẩn hóa hoặc trả lỗi validation rõ ràng trước khi chạy FFmpeg.
- Nếu FFmpeg lỗi, giữ file nguồn và trả log ngắn gọn cho giao diện.
- Nếu metadata không hợp lệ, chỉ từ chối trường đó; không tự thay bằng dữ liệu không xác thực.
- Export không làm mất project state hoặc các layer timeline.

## Kiểm thử

- Kiểm tra serialize/deserialize `exportOptions` và backward compatibility với project cũ.
- Kiểm tra filtergraph cho từng hiệu ứng và các tổ hợp phổ biến.
- Kiểm tra metadata nhạy cảm không còn trong file khi bật tùy chọn.
- Kiểm tra metadata người dùng nhập được ghi chính xác.
- Kiểm tra export mặc định cho kết quả tương đương hiện tại.
- Kiểm tra file nguồn, timeline và preview không bị thay đổi ngoài chủ đích.

