# Đặc tả nghiệp vụ Suri

> Đặc tả **yêu cầu sản phẩm** (nghiệp vụ) đang áp dụng. Quy tắc vận hành chi tiết / ánh xạ kỹ thuật xem [`domain.md`](domain.md); cách chạy & kiến trúc code xem [`../Claude.md`](../Claude.md).
>
> Bản trước của file này là MVP "trợ lý giọng nói hỏi–đáp". Sản phẩm đã chuyển hẳn thành ứng dụng **học theo lịch – thưởng sau, dẫn dắt bằng giọng nói** cho hai bé. Phần MVP cũ đã bỏ được liệt kê ở mục 11.

## 1. Mục tiêu

Ứng dụng web **Suri** giúp hai bé (Tuấn Khôi – lớp 1, Tuấn Khoa – lớp 2) **tự học theo lịch trong ngày** rồi **được giải trí** sau khi hoàn thành. App **trò chuyện dẫn dắt bằng giọng nói**; bé chỉ cần **bấm nút to** (không cần micro). Tối ưu cho **máy tính bảng đặt ngang**.

- Frontend: React + Vite + react-router.
- Backend: Python FastAPI (trạng thái lưu file JSON, không DB).
- Giọng nói: Web Speech API (TTS tiếng Việt) — chỉ phát ra, không thu.
- Video bài học & giải trí: nhúng iframe YouTube.

## 2. Hai bé và đường link riêng

- `khoi` = Tuấn Khôi (lớp 1), `khoa` = Tuấn Khoa (lớp 2). Không có khóa dùng chung.
- Mỗi bé vào app bằng **link riêng**: `/khoi`, `/khoa` (bố bookmark trên máy của từng bé). Hai bé **học độc lập**, mỗi bé một thiết bị.
- `/` = **bảng theo dõi cho bố mẹ** (tình hình học của cả hai + lối vào quản lý). `/admin` = trang quản lý.

## 3. Lịch học theo bước

Mỗi ngày có 3 phiên, mỗi phiên là **chuỗi bước có thứ tự**:

| Phiên | Giờ | Chuỗi bước |
|-------|-----|-----------|
| Sáng | < 11h | Video **Toán** → **bài tập vở 45'** → Video **Kỹ năng** → 🎉 **Giải trí 60'** |
| Chiều | 11–18h | Video **Tiếng Việt** → **bài tập 45'** → 🎉 **Giải trí 60'** |
| Tối | ≥ 18h | Video **Tiếng Anh** → 🎉 **Giải trí 30'** → 📖 **Đọc sách 15'** |

Loại bước: `lesson` (video môn học), `homework` (bài tập trong vở), `entertainment` (giải trí có đếm giờ), `reading` (đọc sách). Lịch cấu hình ở `schedule.json` (bố sửa được mà không động code).

## 4. Quy tắc hoàn thành bài học

- **Hoàn thành 1 video bài học = xem ≥ 90% thời lượng thật.** Nếu kết thúc mà chưa đủ 90% (tua tới cuối) thì **không tính**, Suri nhắc và cho xem lại từ đầu. (Bài **Kỹ năng** dạng playlist không có thời lượng cố định → dùng nút "Mình xem xong rồi".)
- **Không còn quiz**; hoàn thành chỉ dựa trên việc xem hết video.

## 5. Bài tập (honor system)

- Sau video, bé làm bài tập trong vở in (bố giao ngoài app). Bước `homework` đếm 45'.
- Nút **"Đã hoàn thành"** mở khóa sau **15'** (chống bấm bừa); bé bấm để đi tiếp.
- Hết **45'** chưa bấm → Suri hỏi lại **Rồi / Chưa**; chọn "Chưa" thì ở lại làm tiếp.

## 6. Mở khóa giải trí (per-bé)

- Bé nào hoàn thành phần học của bé đó thì **bé đó** được giải trí, **không chờ bé kia**.
- Thời lượng thưởng **cố định**: sáng 60', chiều 60', tối 30' (không tính theo điểm).
- Bé chọn video từ lưới gợi ý, có nút **🔄 đổi video khác**. Hết giờ tự chuyển bước kế (tối → đọc sách).
- Đồng hồ đếm giờ **lưu vào file**, reload trang không bị reset.

## 7. Danh sách bài đánh số & kế hoạch hôm nay

- Mỗi môn có danh sách bài **đánh số 1..N** (theo thứ tự dữ liệu).
- Bố vào `/admin` đặt **"bài hôm nay"** cho từng môn/bé.
- Con trỏ tiến **theo hoàn thành**: học xong bài hôm nay thì bài kế +1; chưa xong thì hôm sau vẫn là bài đó.

## 8. Module Giọng nói (Suri)

- Suri **nói dẫn dắt ở từng khoảnh khắc**: chào & **tóm tắt buổi học**, vào bài, đang học, **khen khi xong**, nhắc làm bài tập, mở giải trí, sắp hết giờ, đọc sách, kết thúc buổi, và **chúc mừng khi học xong buổi**.
- Lời thoại để trong `voice_scripts.json` (nhiều biến thể, có biến `{ten}`, `{mon}`, `{so_bai}`, `{phut}`), bố sửa được.
- Bé tương tác bằng **nút to** + nút **🔁 Nghe lại**. Có nhân vật Suri (mascot) thể hiện trạng thái. **Không dùng micro/giọng nói đầu vào** trong luồng học.

## 9. Module Nhắc học

- Lịch nhắc cấu hình riêng ở `reminders.json`, sửa ở `/admin` (tab Lịch nhắc).
- Mỗi lời nhắc leo thang: **báo nhẹ (`notify_at`) → bắt buộc (`enforce_at`) → lặp mỗi `repeat_every_minutes`**.
- Dùng **chung cho cả hai bé** nhưng nhắc **riêng từng bé**, và **tự tắt khi chính bé đó đã bắt đầu học** (`stop_when: study_started`). Bố thêm lời nhắc bất kỳ (đọc sách, đi ngủ…) với `stop_when: manual`.
- Lưu ý: nhắc **bằng giọng nói, chỉ khi tab của bé đang mở** (không chạy khi đóng tab).

## 10. Giao diện cho bé (máy tính bảng nằm ngang)

- **Full màn hình, không scroll.** Bố cục 2 phần: **content bên trái** (video bài học to, xem ngay không cần full screen) + **sidebar dọc bên phải**.
- Thứ tự sidebar (các ô **vuông**, to, nhiều icon): **ảnh bé → icon buổi → tiến độ (Bài học/Giải trí/Đọc sách) → icon trạng thái (Suri) → nút Nghe lại → nút hành động**.
- Trạng thái tiến độ bằng màu: **đang học = xanh dương**, **đã xong = xanh lá**, chưa tới = trắng.
- **Icon buổi đổi màu theo buổi** (sáng/chiều/tối) để bé nhận ra ngay; **nền trang cũng đổi theo buổi**. Ảnh bé hiển thị từ `public/images/tuan-khoi.png`, `tuan-khoa.png`.
- 2 nút bấm được (Nghe lại + hành động) tách bằng đường kẻ và cách nhau để tránh nhấn nhầm.
- Trang của bé **không có nút về trang chủ** (để bé tập trung).

## 11. Đã bỏ so với MVP gốc

- **Nhấn giữ Enter để nói / Speech-to-Text** làm luồng chính — bỏ khỏi giao diện học.
- **Trang trợ lý hỏi–đáp bằng giọng nói** làm UI chính. Endpoint `/api/suri/ask` (gọi `claude` CLI) **vẫn còn ở backend** nhưng **không có giao diện** và không thuộc luồng học.
- **Quiz** (sinh câu hỏi, ngưỡng đậu) và **tính phút thưởng theo điểm**.
- **Bắt buộc cả hai bé cùng xong mới mở giải trí** → đổi sang per-bé.
- Khóa **`chung`** cho tiến độ; Kỹ năng giờ tách **per-bé**.
- Nút **"Đã xem xong" thủ công** cho video học thuật → thay bằng đo xem **≥ 90%**.
- Trang **chọn bé + môn thủ công** trước đây.

## 12. Tiêu chí hoàn thành

1. Mỗi bé vào link riêng, học độc lập theo lịch từng buổi.
2. Suri nói dẫn dắt ở mỗi bước; bé chỉ bấm nút.
3. Hoàn thành video khi xem ≥ 90%; tua tới cuối không được tính.
4. Làm xong bài tập (xác nhận) mới vào giải trí; giải trí per-bé, đếm giờ, lưu trạng thái.
5. Nhắc học bằng giọng nói theo lịch, tự tắt khi bé bắt đầu học.
6. Bố đặt bài hôm nay và lịch nhắc qua `/admin`; theo dõi hai bé ở `/`.
7. Giao diện máy tính bảng nằm ngang, full màn, không scroll.
