# Nghiệp vụ Suri (Domain)

> **⚠️ Tài liệu LỊCH SỬ — mô tả mô hình 2 bé (`khoi`/`khoa`) + kho CSV đã bị thay thế.** Mô hình hiện tại: **1 admin + 1 người học** (`session_service.LEARNER_ID = "be"`), môn học động ở `data/subjects.json` (không còn CSV), giải trí/nghe nhạc do bố/mẹ tự tạo (`entertainment_topics_service`/`music_topics_service` trên `topic_store`), lời nhắc gắn trong `schedule.json`. Xem tóm tắt hiện trạng ở đầu `Claude.md` và `docs/spec-mvp.md`. Các mô-đun cũ `csv_loader.py`, `entertainment_service.py`, `browser_launcher.py` và thư mục `data/csv/` **đã bị xoá**; những phần dưới đây nhắc tới chúng chỉ để tham chiếu lịch sử.

Tài liệu mô tả **logic nghiệp vụ** của ứng dụng Suri. Tách riêng khỏi `Claude.md` (hướng dẫn kỹ thuật/cách chạy). Khi nghiệp vụ thay đổi, cập nhật file này **đồng thời** với code.

Suri là ứng dụng **học theo lịch trong ngày, dẫn dắt bằng giọng nói** cho hai bé cụ thể. Mỗi bé có **một đường link riêng** và học **độc lập** trên thiết bị riêng.

## Hai bé và khóa định danh (`child`)

`child` là chuỗi cố định: `khoi` (Tuấn Khôi, lớp 1) và `khoa` (Tuấn Khoa, lớp 2). Không còn khóa `chung`. Cấu hình per-bé ở `session_service.CHILD_CONFIG` (chỉ còn `grade`, `label`).

Mỗi bé truy cập app qua route riêng: `/khoi`, `/khoa` (bố bookmark trên máy của từng bé). Trang `/` là **dashboard** theo dõi cả hai bé; `/admin` là trang quản lý của bố.

## Ba module

1. **Học (step engine)** — luồng học theo bước, per-bé.
2. **Giọng nói Suri** — kịch bản tương tác, cấu hình ở `data/voice_scripts.json`.
3. **Nhắc học** — lịch nhắc, cấu hình ở `data/reminders.json`, dùng chung cho cả hai bé.

## Phiên học và các bước (`data/schedule.json`)

`session_service.get_current_session()` map giờ đồng hồ → phiên theo `cutoff` đọc từ `schedule.json`. Mỗi phiên là **chuỗi bước có thứ tự** (`steps`), mỗi bước có `type`:

| `type` | Ý nghĩa |
|--------|---------|
| `lesson` | Xem 1 video bài học của `subject`. Hoàn thành = **xem ≥ 90% thời lượng thật** (xem mục "Quy tắc hoàn thành video"); với bài chỉ có playlist (ky_nang) thì bấm nút "Xem xong". |
| `homework` | Làm bài tập trong vở (honor system). Có `minutes` (đếm giờ) và `min_minutes` (khoá nút "Đã hoàn thành" tới khi đủ phút). Hết `minutes` chưa bấm thì hỏi lại Rồi/Chưa. |
| `entertainment` | Giải trí có đếm giờ (`minutes`). Mốc bắt đầu lưu `step_started_at` để refresh không reset. |
| `reading` | Đọc sách có đếm giờ. |

Lịch hiện tại:

| Phiên | `cutoff` | Các bước |
|-------|----------|----------|
| `morning` | 11 | lesson `toan` → homework 45'/15' → lesson `ky_nang` → entertainment 60' |
| `afternoon` | 18 | lesson `tieng_viet` → homework 45'/15' → entertainment 60' |
| `evening` | 22 | lesson `tieng_anh` → entertainment 30' → reading 15' |

Qua giờ `cutoff` của phiên: phần giải trí chỉ còn nghe nhạc (`is_after_cutoff`).

## Môn học (`subject`)

*(LỊCH SỬ)* Mô hình cũ có các chuỗi môn cố định `toan`, `tieng_viet`, `tieng_anh`, `ky_nang` nạp từ CSV per-bé. Hiện môn học **động** do bố/mẹ tạo trong `data/subjects.json` (`subjects_service.py`) — tên/biểu tượng tuỳ ý, mỗi môn có danh sách bài giảng + bài tập; tiến độ theo từng môn lưu ở `progress.json`.

**Đã bỏ hoàn toàn quiz.** Hoàn thành bài chỉ dựa trên việc xem hết video, không chấm điểm, không có ngưỡng đậu.

## Quy tắc hoàn thành video (chống tua tới cuối)

`YouTubePlayer` đo **thời gian xem thật**: mỗi giây cộng dồn phần video tiến tự nhiên (delta < 2s); cú **tua** tạo delta lớn nên bị bỏ qua. Khi video kết thúc:

- `watched / duration ≥ 0.9` (`COMPLETE_RATIO`) → tính **hoàn thành** → advance bước + `mark_lesson_completed`.
- `< 0.9` (tua/chưa xem đủ) → **không tính**: phát giọng `lesson_incomplete` và quay về màn "Bắt đầu học" để bé xem lại từ đầu (bộ đếm reset).

Chỉ áp dụng cho video đơn (có `video_id`). Bài Kỹ năng dạng playlist không có thời lượng cố định → dùng nút "Mình xem xong rồi".

## Danh sách bài đánh số & kế hoạch hôm nay (`progress.json → topics`)

Mỗi `(child, subject)` lưu object `{planned, completed}` (index 0-based):

- `completed` = bài hoàn thành gần nhất (`-1` = chưa bài nào).
- `planned` = bài sẽ học hôm nay; mặc định `completed + 1`. Bố **đặt tay** qua `/admin` (`POST /api/lesson-plan`, nhận số bài 1-based, lưu 0-based, kẹp trong `[0, total-1]`).
- "Số bài" hiển thị cho người = index + 1.
- Khi xem hết video bài `planned`: `progress_service.mark_lesson_completed` đặt `completed = planned`, `planned = completed + 1` (**con trỏ tiến theo hoàn thành** — chưa xong thì hôm sau vẫn là bài đó).

## Trạng thái phiên per-bé (`progress.json → sessions`)

`sessions[YYYY-MM-DD][session][child]`:

```json
{ "step_index": 0, "started_at": null, "homework_confirmed": false, "step_started_at": null }
```

- `step_index`: bé đang ở bước nào trong phiên. `POST /api/step/complete` tăng bước (và `mark_lesson_completed` nếu bước vừa xong là lesson; ghi `homework_confirmed` nếu là homework; reset `step_started_at = None`).
- `started_at`: đặt khi bé bấm "Bắt đầu" bước học đầu (`POST /api/step/start`) — dùng cho điều kiện dừng nhắc `study_started`.
- `step_started_at`: mốc bắt đầu **bước hiện tại** (đặt 1 lần qua `ensure_step_started` ở lần GET đầu của các bước có đếm giờ: `homework`/`entertainment`/`reading`). Frontend tính giờ từ mốc này nên **reload trang không reset đồng hồ**.
- `is_entertainment_unlocked(child, session)` = `step_index >= index của bước entertainment` → **mở giải trí per-bé**, không chờ bé kia.

Mỗi lần ghi là đọc–sửa–ghi lại toàn bộ `progress.json`. `_ensure_today()` seed cấu trúc ngày mới.

## Module Giọng nói (`data/voice_scripts.json`)

Mỗi **event** (vd `session_greeting`, `lesson_intro`, `lesson_done`, `lesson_incomplete`, `homework_reminder`, `homework_ready`, `homework_ask`, `homework_not_yet`, `entertainment_unlock`, `entertainment_warn`, `entertainment_end`, `reading_intro`, `session_end`, `idle_nudge`) có **mảng biến thể**; app bốc ngẫu nhiên rồi điền biến `{ten}`, `{mon}`, `{so_bai}`, `{phut}` và đọc bằng TTS (vi-VN). `session_greeting` lồng theo phiên (`morning`/`afternoon`/`evening`) và **tóm tắt buổi** để bé biết phải làm gì. Lời nói phút giải trí dùng **số phút còn lại thật** (tính từ `step_started_at`), không phải tổng cứng.

Frontend tải scripts qua `GET /api/voice-scripts` (cache mức module), chọn + điền + đọc phía client (`useSuriVoice`). Mascot Suri (`SuriMascot`) đồng bộ trạng thái nói; có nút "🔁 Nghe lại".

**Màn chúc mừng:** khi bé vừa học xong buổi (lần đầu vào bước `entertainment`), hiện overlay `Celebration` (emoji nhảy múa + confetti) một lần/buổi/thiết bị (chống lặp bằng `sessionStorage`), kèm giọng `entertainment_unlock`.

## Module Nhắc học (`data/reminders.json`)

Cấu hình **theo từng buổi** (`sessions.morning/afternoon/evening`), mỗi buổi có: `study_at` (giờ học), `duration_minutes` (thời lượng), `prepare_before_minutes`, `repeat_every_minutes`, `snooze_minutes`, `max_reminders` (mặc định 3), `audience` (`both`/`khoi`/`khoa`), `days`, `enabled`, và `scripts` cho 3 tình huống (`prepare`/`not_started`/`overtime`).

**3 tình huống nhắc** (`reminder_service.evaluate(child, now)` trả tối đa 1 case/bé):
1. **prepare** — `study_at - prepare_before ≤ now < study_at` và bé **chưa** `is_session_started`.
2. **not_started** — `study_at ≤ now < study_at + duration` và bé **chưa** bắt đầu.
3. **overtime** — `now ≥ study_at + duration` (trước `cutoff`) và bé **chưa hoàn thành** (`is_entertainment_unlocked` = đã đi hết các bước học của buổi).
Câu nhắc luôn xưng tên bé (`_with_name`).

**Giới hạn & leo thang:** mỗi loại nhắc tối đa `max_reminders` lần (đếm trong `reminder_log_service`, **chỉ ngày hiện tại**, sang ngày mới tự reset). Bé bấm **"Con đã hiểu"** trên cửa sổ → `POST /api/remind/ack` → tạm hoãn `snooze_minutes` (vẫn tính vào số lần). Hết số lần mà `not_started`/`overtime` vẫn chưa làm → `messaging_service.notify_dad(...)` **(STUB — module nhắn tin sẽ làm sau)**, ghi nhật ký "đã báo bố". `prepare` không leo thang.

**Chạy nền + hiển thị in-page:** `reminder_scheduler` chạy ngầm trong `lifespan`, mỗi 30s gọi `evaluate`; tới hạn thì **chỉ ghi log + leo thang** (không bật cửa sổ — cơ chế popup `browser_launcher`/`/remind` cũ đã bị xoá). Trang bé poll `GET /api/remind/current/{child}` (mỗi 20s), khi có nhắc thì hiện **banner ngay trong nội dung** + rung chuông `tieng_chuong.mp3` + Suri đọc bằng **Web Speech (vi-VN)** + nút **🔕 Tắt lời nhắc** (`POST /api/remind/ack` → snooze). Cấu hình lời nhắc **nằm trong `schedule.json`** (mỗi buổi có khối `remind`, mỗi bước có cờ `remind`), sửa ở `/admin` tab "Thời khóa biểu" (`/api/schedule`); không còn endpoint `/api/reminders` riêng. Xem **"Nhật ký nhắc hôm nay"** trên Dashboard. *Giọng do web phát — không dùng PowerShell/TTS backend.*

## Nội dung giải trí

*(LỊCH SỬ: `entertainment_service` + playlist CSV per-bé đã bị xoá.)* Hiện giải trí là **kho chủ đề do bố/mẹ tự tạo**: `entertainment_topics_service` (video) và `music_topics_service` (nghe nhạc) trên lõi chung `topic_store` — mỗi kho là chủ đề (tên + ảnh) → danh sách video YouTube được đánh số. Bé xem qua `GET /api/entertainment/browse/{child}` / `GET /api/music/browse/{child}`, chọn bằng cách bấm hoặc **giữ SPACE để nói** (Claude chọn theo số/tên). Mỗi lần bé mở một video ghi nhận **1 lượt xem** (`.../videos/{id}/view`) để bố/mẹ biết sở thích. Bước `entertainment`/`music` đếm ngược theo `minutes`; cảnh báo còn 5', hết giờ tự sang bước kế.

## Dữ liệu bài học (LỊCH SỬ — đã thay CSV bằng `subjects.json`)

> Mô hình cũ dùng `csv_loader.load_all()` nạp CSV một lần lúc khởi động và lọc theo `lesson_type`/`metadata_status`. **Đã xoá.** Hiện môn học động do bố/mẹ tạo trong `data/subjects.json` (`subjects_service.py`): mỗi môn → danh sách bài giảng (link YouTube) → bài tập; không còn bước lọc CSV. `video_service.py` dựng video phát từ bài giảng đã đánh số.

## Nhánh giọng nói gốc

`/api/suri/ask` vẫn là nhánh riêng, đơn giản, **không** thuộc vòng học. Đây là endpoint **duy nhất** còn phụ thuộc `claude` CLI (luồng học mới không dùng claude CLI vì đã bỏ quiz).

## Nguồn dữ liệu

- Backend đọc khi chạy (đều là JSON dưới `suri-web/backend/data/`): `subjects.json`, `schedule.json` (kèm cấu hình lời nhắc), `learner.json`, `voice_scripts.json`, `progress.json`, kho giải trí/nghe nhạc (`entertainment_topics.json`, `music_topics.json`), và các log (`reminder_log.json`, `system_log.json`). Kho CSV cũ (`data/csv/`) đã bị xoá.
- `progress.json` là trạng thái lưu trữ duy nhất (xóa = reset tiến độ + con trỏ bài). Tất cả dữ liệu là JSON UTF-8.
