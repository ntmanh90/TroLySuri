# Nghiệp vụ Suri (Domain)

Tài liệu mô tả **logic nghiệp vụ** của ứng dụng Suri. Tách riêng khỏi `Claude.md` (hướng dẫn kỹ thuật/cách chạy) để dễ commit và review độc lập. Khi nghiệp vụ thay đổi, cập nhật file này **đồng thời** với code.

Suri đã phát triển vượt qua bản MVP "trợ lý giọng nói" ban đầu: hiện tại nó là ứng dụng **học trước – thưởng sau** cho hai bé cụ thể.

## Hai bé và khóa định danh (`child`)

`child` là chuỗi cố định, dùng xuyên suốt backend/frontend:

| key | Bé | Lớp (`grade`) | Ghi chú |
|-----|-----|------|---------|
| `khoi` | Tuấn Khôi | 1 | |
| `khoa` | Tuấn Khoa | 2 | |
| `chung` | "Hai bạn" (dùng chung) | 0 | Dùng cho môn `ky_nang` và nhạc chung |

Nhiều route remap `actual_child = "chung" if subject == "ky_nang" else child`. Giữ đúng quy ước này khi thêm xử lý theo môn. Cấu hình per-bé nằm ở `session_service.CHILD_CONFIG`.

## Phiên học theo giờ (`session`)

`session_service.get_current_session()` map giờ đồng hồ → phiên. Mỗi phiên có giờ `cutoff` và bộ môn bắt buộc:

| Phiên | Giờ | `cutoff` | Môn của phiên |
|-------|-----|----------|---------------|
| `morning` | < 11h | 11 | `toan` + `ky_nang` |
| `afternoon` | 11h–18h | 18 | `tieng_viet` |
| `evening` | ≥ 18h | 22 | `tieng_anh` |

Sau giờ `cutoff` của phiên, phần giải trí bị giới hạn chỉ còn **nghe nhạc** (`music_only`).

## Môn học (`subject`)

Các chuỗi môn: `toan`, `tieng_viet`, `tieng_anh`, `ky_nang`.

Tiến độ (progress) dùng **bộ key khác**: `math_done`, `viet_done`, `english_done`, `comm_done`. Hai bộ này được bắc cầu qua `main._subject_to_key()` và `session_service.get_session_subject_key()`. **Sửa một mapping thì phải sửa mapping còn lại.**

## Luồng nghiệp vụ chính: học → thưởng

```
Bé xem video bài học
   ↓ POST /api/lesson/watched  (hoặc làm quiz: POST /api/quiz/submit)
Đánh dấu môn đã xong cho bé đó + đẩy con trỏ bài (topic cursor) sang bài kế
   ↓
Khi CẢ HAI bé hoàn thành môn bắt buộc của phiên
   ↓ is_entertainment_unlocked()
Mở cổng giải trí (reward gate)
   - morning: cấp thêm 10–15 phút, tỉ lệ theo điểm quiz
   - sau cutoff: chỉ còn nghe nhạc
```

Endpoint giọng nói `/api/suri/ask` là một nhánh **riêng, đơn giản hơn**, không thuộc vòng lặp học–thưởng này.

## Quiz

Sinh câu hỏi trắc nghiệm cho một topic qua `claude` CLI (`quiz_service.generate_quiz`). Ngưỡng đậu theo từng bé (`CHILD_CONFIG`):

| Bé | `question_count` | `session_pass` (đủ để mở giải trí) | `topic_pass` (đủ để qua bài mới) |
|----|------|--------------|------------|
| `khoi` | 5 | 3 | 4 |
| `khoa` | 10 | 6 | 8 |
| `chung` | 3 | 2 | 2 |

Chấm điểm **tin client**: `/api/quiz/submit` đếm các phần tử `first_attempt_answers >= 0` là đúng (frontend gửi `-1` cho lần đầu sai). Câu hỏi **không** được cache phía server. Đạt `topic_pass` thì con trỏ bài được advance.

## Mở khóa giải trí

`progress_service.is_entertainment_unlocked(session)` trả `(unlocked, minutes)`:

- `morning`: cần `math_done` của **cả** khoi & khoa **và** `comm_done` → mở; số phút = `entertainment_minutes` đã lưu hoặc tính `max(10, min(15, điểm_khoi + điểm_khoa))`.
- `afternoon`: cần `viet_done` của cả hai bé → mở, không có bộ đếm phút (`0`).
- `evening`: cần `english_done` của cả hai bé → mở, không có bộ đếm phút (`0`).

Time-gate: qua giờ `cutoff` thì `entertainment/status` báo `music_only=True` dù đã mở.

## Nội dung giải trí

Playlist theo bé (`entertainment_service.CHILD_PLAYLISTS`) + nhạc dùng chung:

- `khoi`: `wolfoo`, `lego`
- `khoa`: `boonie`, `doraemon`
- nhạc chung: `ca_nhac` (dùng cho cả hai, và là nội dung duy nhất sau cutoff)

## Tiến độ (`progress.json`)

`backend/data/progress.json` là **trạng thái lưu trữ duy nhất** (không phải fixture — xóa file = reset tiến độ trong ngày của cả hai bé). Cấu trúc:

- `sessions[YYYY-MM-DD][session]`: trạng thái hoàn thành từng môn theo ngày/phiên (`_ensure_today()` tự seed cấu trúc của ngày hôm nay).
- `topics`: con trỏ bài học toàn cục theo `child`/`subject` (đang ở bài index nào).
- `history`: log append-only mỗi lần xem/làm quiz.

Mỗi lần ghi là đọc–sửa–ghi lại toàn bộ file.

## Lọc dữ liệu bài học (CSV)

`csv_loader.load_all()` nạp CSV **một lần lúc khởi động** vào bộ nhớ. Quy tắc lọc quyết định bài nào "hợp lệ" để học:

- Môn học thuật (`toan`, `tieng_viet`, `tieng_anh`): chỉ giữ row có `lesson_type ∈ {full_lesson, reading_lesson}` **và** `metadata_status` bắt đầu bằng `verified`.
- `ky_nang`: giữ mọi row có `playlist_id` hoặc `playlist_url`.

Vì vậy số bài trong code thường ít hơn số dòng thô của CSV.

Khi phát video, ưu tiên nguồn theo thứ tự `direct_video_url` → `playlist_video_url` → `playlist_url` → `playlist_id` (embed playlist).

## Nguồn dữ liệu

- Bản canonical backend đọc khi chạy: `suri-web/backend/data/csv/`.
- Dữ liệu nguồn + đặc tả: thư mục `doc/` ở gốc workspace (`doc/README(1).md`, `doc/quy-dinh-hoc-tap-va-xem-video.md`).

Sửa bản trong `backend/data/csv/` để thay đổi hành vi runtime. CSV dùng UTF-8 **BOM** (đọc bằng `utf-8-sig`).
