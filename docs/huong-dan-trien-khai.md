# Hướng dẫn triển khai Suri

Tài liệu hướng dẫn **triển khai (deploy) – nhập dữ liệu – kiểm thử – sử dụng** ứng dụng Suri.
Dành cho người vận hành (bố/mẹ) và người cài đặt. Phần kỹ thuật chi tiết xem `Claude.md`.

- **Trang bé (người học):** `/`
- **Trang quản trị (bố/mẹ):** `/admin`
- **Trang tổng quan:** `/tong-quan`

Có **hai cách chạy**:

| | Dùng khi nào | Cổng | Yêu cầu máy |
|---|---|---|---|
| **A. Gói tự chứa (SuriApp)** | Máy bé dùng thật, không có Python/Node | `8000` (giao diện + API cùng cổng) | Windows 64-bit + Chrome/Edge |
| **B. Chạy dev** | Phát triển, chỉnh code | Frontend `3000`, Backend `8000` | Windows + Python 3.11 + Node.js |

---

## 1. Hướng dẫn deploy

### Cách A — Gói cài đặt tự chứa (khuyến nghị cho máy bé)

Gói `SuriApp` đã **đóng gói sẵn Python nhúng + thư viện + giao diện đã build + backend + dữ liệu**. Máy đích **không cần** cài Python, Node hay Internet để chạy.

#### Bước 1 — Build gói (làm trên MÁY CÓ Node + Internet)

```powershell
cd suri-web
powershell -ExecutionPolicy Bypass -File deploy\build.ps1
# Tuỳ chọn: -Zip để nén thành SuriApp.zip ; -PyVer "3.11.9" đổi phiên bản Python nhúng
```

Script `deploy/build.ps1` sẽ:
1. `npm run build` frontend (ra `frontend/dist`).
2. Tải Python nhúng + `pip install -r deploy/requirements-deploy.txt`.
3. Chép `backend/app`, `backend/data`, `web` (frontend build), `assets`, launcher vào `deploy/build/SuriApp/`.

Kết quả: thư mục **`suri-web/deploy/build/SuriApp/`**.

#### Bước 2 — Chuyển sang máy đích

- Chép **nguyên thư mục `SuriApp`** sang máy bé, ví dụ `C:\SuriApp`.
- ⚠️ Nên đặt ở đường dẫn **không dấu tiếng Việt / ký tự lạ** cho ổn định.

#### Bước 3 — Chạy trên máy đích

1. Bấm đúp `Tao-shortcut-Desktop.bat` → tạo icon **Suri** ngoài Desktop.
2. Bấm icon **Suri** (hoặc `Khoi-dong-Suri.vbs`). Sau vài giây trình duyệt tự mở `http://localhost:8000`.

> Gỡ lỗi: chạy `Suri-go-loi.bat` để xem nhật ký (log) trực tiếp trên cửa sổ đen.

#### Tắt ứng dụng

- Chạy nền (icon/VBS): mở **Task Manager → kết thúc `pythonw.exe`** (hoặc tắt máy).
- Chạy bằng `Suri-go-loi.bat`: đóng cửa sổ đen.
- Nếu báo **cổng 8000 đang bận**: đã có một bản Suri khác chạy → tắt `python.exe`/`pythonw.exe` cũ rồi chạy lại.

### Cách B — Chạy dev (máy có sẵn Python + Node)

**Tất cả cùng lúc:**
```bat
suri-web\start.bat
```
Tạo venv backend, cài dependency 2 phía, chạy backend `:8000` + frontend `:3000` (**mở ra LAN**), mở trình duyệt `http://localhost:3000`.

**Vào từ điện thoại (cùng Wi-Fi):** `start.bat` chạy Vite với `--host` (lắng nghe `0.0.0.0`) và tự in địa chỉ **`http://<IP-máy-tính>:3000`** — mở URL đó trên điện thoại. Vite tự proxy `/api` về backend `localhost:8000` nên **không cần mở backend ra LAN, không vướng CORS**. Nếu điện thoại không vào được, Windows Firewall đang chặn cổng 3000 → mở PowerShell (Admin) chạy một lần:
```powershell
netsh advfirewall firewall add rule name="Suri 3000" dir=in action=allow protocol=TCP localport=3000
```
> Lưu ý: tính năng **giọng nói** (đọc/nghe) chỉ chạy ổn trên `localhost` hoặc HTTPS; qua `http://<IP>` trình duyệt điện thoại có thể chặn micro.

**Chạy riêng backend:**
```bash
cd suri-web/backend
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Chạy riêng frontend:**
```bash
cd suri-web/frontend
npm install
npm run dev        # Vite dev server :3000, proxy /api → :8000
```

> Ở chế độ dev, mở giao diện qua **`http://localhost:3000`** (Vite proxy `/api` sang backend). Khi chạy gói tự chứa thì mọi thứ ở **`http://localhost:8000`**.

### Cách C — Chế độ Kiosk (khóa máy cho bé)

```bat
suri-web\start-kiosk.bat
```
Chạy frontend trước, rồi backend với biến môi trường `SURI_KIOSK=1`. Backend mở Chrome/Edge `--kiosk` ở trang bé và có watchdog: tự mở lại nếu bị đóng, khôi phục nếu bị thu nhỏ.

> Hạn chế: phím **Windows (Start menu)** là cấp hệ điều hành, không chặn được ở đây. Muốn khóa tuyệt đối, dùng **Windows Assigned Access**.

### Phụ thuộc `claude` CLI (chỉ phần giọng nói)

Hai chức năng **"hỏi Suri"** (`/api/suri/ask`) và **chọn giải trí/nhạc bằng giọng nói** cần công cụ dòng lệnh `claude` trên PATH. Nếu máy đích không có, ứng dụng **vẫn chạy bình thường**, chỉ riêng phần chọn-bằng-giọng-nói báo lỗi → dùng tay chọn thay thế.

---

## 2. Hướng dẫn nhập dữ liệu (input data)

Toàn bộ dữ liệu nằm trong **`backend/data/`** (gói deploy: `SuriApp/data/`) dưới dạng JSON. **Cách khuyến nghị là nhập qua giao diện `/admin`**, không sửa tay JSON.

### 2.1. Nhập qua trang quản trị `/admin`

| Tab | Nhập gì | Ghi vào |
|---|---|---|
| 👤 **Hồ sơ** | Họ tên, tên gọi (Suri xưng hô), lớp, ảnh đại diện | `learner.json` |
| 📚 **Môn học** | Tạo môn → thêm **bài giảng** (dán link YouTube, 1 video hoặc cả playlist) → thêm **bài tập** (tiêu đề + nội dung + ảnh) | `subjects.json` |
| 📌 **Bài hôm nay** | Chọn bài giảng số mấy sẽ học hôm nay cho từng môn (kế hoạch bài đánh số) | `progress.json` |
| ⏰ **Thời khóa biểu** | Các buổi học (giờ bắt đầu, ngày trong tuần, các bước) **và cấu hình lời nhắc** của từng buổi/bước | `schedule.json` |
| 🎬 **Giải trí** | Tạo chủ đề (tên + ảnh) → dán link YouTube (**mỗi link một dòng** để thêm nhiều cùng lúc) | `entertainment_topics.json` |
| 🎵 **Nghe nhạc** | Giống Giải trí nhưng kho nhạc riêng | `music_topics.json` |
| 🩺 **Hệ thống** | Chỉ xem (nhật ký sức khỏe hệ thống) | `system_log.json` |

**Quy trình nhập tối thiểu để chạy được một buổi học:**
1. Tab **Hồ sơ**: điền tên gọi + lớp.
2. Tab **Môn học**: tạo ít nhất 1 môn, thêm vài bài giảng (link YouTube).
3. Tab **Thời khóa biểu**: tạo 1 buổi, thêm bước `lesson`/`exercise`/`entertainment`/`reading`/`music`, đặt giờ bắt đầu.
4. Tab **Bài hôm nay**: chọn bài giảng cho hôm nay.
5. (Tuỳ chọn) Tab **Giải trí** / **Nghe nhạc**: thêm chủ đề + video.

**Ảnh tải lên** (ảnh đại diện, ảnh chủ đề, ảnh bài tập) lưu ở `data/uploads/`.

### 2.2. Định dạng file JSON (tham khảo — nhập nâng cao)

- **`learner.json`** — hồ sơ 1 người học:
  ```json
  { "name": "bé", "full_name": "Bé", "avatar": "", "grade": 1 }
  ```
- **`subjects.json`** — danh sách môn; mỗi môn có `lessons` (bài giảng = link YouTube), mỗi bài có `exercises`:
  ```json
  [{ "id": "sub_...", "name": "Môn Toán", "icon": "📚",
     "lessons": [{ "id": "les_...", "youtube_id": "...", "url": "...",
                   "title": "...", "goal": "", "exercises": [] }] }]
  ```
- **`schedule.json`** — `{ "sessions": [...] }`; mỗi buổi có `start_time`, `days`, `steps` và khối `remind`. Loại bước: `lesson`, `exercise`, `homework`, `break`, `entertainment`, `music`, `reading`.
- Kho giải trí/nhạc (`entertainment_topics.json`, `music_topics.json`): key `"all"` → danh sách chủ đề `{id,name,image,videos[]}`, mỗi video `{id,youtube_id,url,title,views}` (`views` = số lần xem, tự tăng khi bé mở).

> ⚠️ Sửa tay JSON: giữ đúng cú pháp, mã hóa **UTF-8**. Sai cú pháp có thể làm app không khởi động. Nên sao lưu trước khi sửa.

### 2.3. Sao lưu / chuyển máy

Chỉ cần **chép nguyên thư mục `data/`** (kèm `data/uploads/`) sang máy khác là giữ nguyên toàn bộ môn học, thời khóa biểu, kho giải trí, ảnh và tiến độ.
`progress.json` là trạng thái tiến độ thật — **xóa = reset tiến độ hôm nay**.

---

## 3. Hướng dẫn test (kiểm thử)

> Dự án **không có bộ test tự động / linter**. Kiểm thử bằng cách chạy app và quan sát (smoke test).

### 3.1. Kiểm tra nhanh backend còn sống

Mở trình duyệt (hoặc `curl`) các URL sau khi server chạy:

| URL | Kỳ vọng |
|---|---|
| `http://localhost:8000/` | Trả trang bé (gói deploy) hoặc `{"message": "..."}` (dev chưa build) |
| `http://localhost:8000/api/learner` | JSON hồ sơ người học |
| `http://localhost:8000/api/subjects` | JSON danh sách môn |
| `http://localhost:8000/api/dashboard` | JSON trạng thái buổi hiện tại |
| `http://localhost:8000/api/entertainment/browse/be` | JSON kho giải trí |
| `http://localhost:8000/docs` | Trang Swagger liệt kê toàn bộ API |

Ví dụ với `curl`:
```bash
curl http://localhost:8000/api/learner
curl http://localhost:8000/api/subjects
```

### 3.2. Checklist smoke test (chạy tay end-to-end)

1. **Khởi động** không lỗi (xem log: "Khoi dong Suri API...", "Schedule loaded OK").
2. **Hồ sơ**: `/admin` tab Hồ sơ → sửa tên → **Lưu** → thấy "✅ Đã lưu", tải lại vẫn còn.
3. **Môn học**: thêm 1 môn + 1 bài giảng (dán link YouTube) → bài xuất hiện trong danh sách.
4. **Giải trí/Nhạc**: thêm chủ đề + dán **nhiều link (mỗi dòng 1 link)** → tất cả video hiện ra kèm tiêu đề/ảnh; số **👁 lượt xem** = 0.
5. **Thời khóa biểu**: tạo buổi có giờ bắt đầu gần hiện tại → trang bé `/` hiển thị đúng buổi/bước.
6. **Trang bé** `/`: chạy hết một bước bài giảng (video kết thúc → tự sang bước sau), mở một video giải trí → quay lại `/admin` thấy **👁 lượt xem tăng**.
7. **Giọng nói** (Chrome/Edge): Suri đọc script; giữ **SPACE** để nói chọn video.
8. **Lời nhắc**: đặt buổi có `remind.enabled=true`, giờ đã tới, chưa bắt đầu → trang bé hiện **banner nhắc** + chuông + nút 🔕 Tắt lời nhắc.

### 3.3. Khi gặp lỗi

- Chạy `Suri-go-loi.bat` (gói deploy) hoặc xem cửa sổ backend (dev) để đọc log.
- Xem tab **🩺 Hệ thống** trong `/admin` (nhật ký cảnh báo/lỗi hôm nay).
- **Cổng 8000 đang bận**: có bản Suri cũ đang chạy → tắt tiến trình cũ.
- **Ảnh/giao diện không lên** (gói deploy): kiểm tra thư mục `web/` có `index.html` không (do build).

---

## 4. Hướng dẫn sử dụng

### 4.1. Ba trang chính

- **Trang bé `/`** — người học vào đây. Là "cỗ máy các bước": lần lượt qua bài giảng → bài tập → giải trí → nghe nhạc → đọc sách theo thời khóa biểu. Suri dẫn dắt bằng giọng nói.
- **Trang quản trị `/admin`** — bố/mẹ cấu hình mọi thứ (xem mục 2).
- **Trang tổng quan `/tong-quan`** — bố/mẹ theo dõi tiến độ + **Nhật ký nhắc hôm nay**.

### 4.2. Tương tác giọng nói (trang bé)

- Suri **tự đọc** hướng dẫn từng bước (Web Speech vi-VN — cần Chrome/Edge).
- Ở bước **Giải trí / Nghe nhạc**: **giữ phím SPACE rồi nói** tên hoặc số → Suri chọn video/bài giúp bé (cần `claude` CLI). Không có thì bấm chọn bằng tay.
- Mỗi lần mở một video/bài hát được **đếm 1 lượt xem** để bố/mẹ biết bé thích chủ đề nào (xem ở tab Giải trí/Nghe nhạc: 👁 mỗi video và tổng theo chủ đề).

### 4.3. Lời nhắc học (in-page)

- Cấu hình trong `/admin` → **Thời khóa biểu**: mỗi buổi bật/tắt nhắc, đặt nhắc-trước, lặp lại, hoãn (snooze), số lần tối đa, và câu nhắc; mỗi bước có thể bật cờ nhắc riêng.
- Khi tới hạn mà chưa học: trang bé hiện **banner** + rung chuông + Suri đọc câu nhắc + nút **🔕 Tắt lời nhắc** (hoãn lần nhắc kế).
- Quá số lần tối đa mà vẫn chưa làm: hệ thống ghi nhật ký "đã báo bố" (module nhắn tin thật sẽ bổ sung sau).

### 4.4. Tắt ứng dụng

- Gói deploy chạy nền: Task Manager → kết thúc `pythonw.exe`, hoặc tắt máy.
- Chạy dev: đóng 2 cửa sổ cmd (backend + frontend).

---

## Phụ lục — Cấu trúc gói deploy `SuriApp/`

```
SuriApp/
  python/         Python nhúng + thư viện (Lib/site-packages)
  app/            backend FastAPI
  web/            frontend đã build (vite)
  data/           dữ liệu (môn học, thời khóa biểu, kho giải trí, ảnh, tiến độ)
  assets/         icon
  run_server.py           điểm khởi động (uvicorn 127.0.0.1:8000, tự mở trình duyệt)
  Khoi-dong-Suri.vbs      chạy nền (không cửa sổ đen)
  Suri-go-loi.bat         chạy hiện log để gỡ lỗi
  Tao-shortcut-Desktop.bat tạo icon Desktop
  HUONG-DAN.txt           hướng dẫn ngắn cho người dùng cuối
```
