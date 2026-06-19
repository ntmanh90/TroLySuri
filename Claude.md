# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> **Business logic / nghiệp vụ lives in [`docs/domain.md`](docs/domain.md)** — sessions, the learn-then-reward flow, child/subject keys, quiz thresholds, entertainment gating, progress semantics, and CSV filtering rules. This file (`Claude.md`) covers only how to run, build, and navigate the code. Read `docs/domain.md` before changing any rule about who-can-watch-what or how progress advances.
>
> The original MVP product spec is preserved below under **"Yêu cầu xây dựng ứng dụng Suri Web MVP"**. The codebase has grown well past it — it is now a structured *learn-then-reward* app for two specific children, not just a voice Q&A toy.

## Run / build

There is no test suite or linter. Develop by running the two servers.

- **Everything at once (Windows):** `suri-web/start.bat` — creates the backend venv, installs both dependency sets, launches backend on `:8000` and frontend on `:3000`, opens the browser.
- **Backend only:** from `suri-web/backend`, activate `venv`, then `uvicorn app.main:app --reload --port 8000`. Deps: `pip install -r requirements.txt`.
- **Frontend only:** from `suri-web/frontend`, `npm run dev` (Vite dev server on `:3000`). Build with `npm run build`, preview with `npm run preview`.
- The Vite dev server proxies `/api/*` → `http://localhost:8000` (see `vite.config.js`), so the frontend calls relative `/api` paths with no base URL. CORS on the backend only allows `localhost:3000`.

**Hard dependency:** the backend shells out to the `claude` CLI (`subprocess.run(["claude", "-p", prompt, "--model", "claude-haiku-4-5-20251001"])`) for both the voice brain and quiz generation. The `claude` binary must be on PATH or those endpoints return error JSON. There is no Anthropic API key / SDK — all LLM calls go through the CLI.

## Architecture

**Backend (FastAPI, `suri-web/backend/app`)** — all routes live in `main.py`; logic is split into single-responsibility modules under `services/`, each a stateless module of functions (no classes, imported as `import ... as ss/ps/vs/...`). What each module is responsible for:

- `claude_client.py` — voice brain. Shells the transcript to the `claude` CLI, regex-extracts the first `{...}` JSON block from stdout, returns `{type: answer|youtube|error, ...}`. All failures degrade to an `error`-type dict (never raises).
- `youtube_service.py` — `search_youtube(query)` via `youtube-search-python`, returns first `videoId` or `None`.
- `csv_loader.py` — lesson/entertainment CSV store, **loaded once at startup** (`lifespan` → `load_all()`) into in-memory dicts keyed by `(child, subject)` / `(child, playlist)`. (Filtering rules: `docs/domain.md`.)
- `session_service.py` — time → session logic and per-child config (`CHILD_CONFIG`).
- `progress_service.py` — reads/writes the only persistent state, `backend/data/progress.json` (read-modify-write the whole file per mutation; `_ensure_today()` seeds today).
- `video_service.py` — turns a CSV topic row into a playable video dict (YouTube id/embed resolution).
- `quiz_service.py` — generates N multiple-choice questions for a topic via the `claude` CLI (expects a JSON array back).
- `entertainment_service.py` — reward content selection (per-child playlists + shared music).

The endpoints split into two flows: the **learning loop** (`/api/session/*`, `/api/topic/*`, `/api/lesson/*`, `/api/quiz/*`, `/api/entertainment/*`) and the separate, simpler **voice** path (`/api/suri/ask`). How these fit together — sessions, the learn-then-reward gate, progress advancement — is **business logic; see `docs/domain.md`.**

**Frontend (React 18 + Vite, `suri-web/frontend/src`)** — plain React, **no router** and no state library. `App.jsx` is a manual page switch (`home` / `learning` / `entertainment`) over `useState`, passing nav callbacks down. Pages live in `pages/`, reusable UI in `components/`, browser-API logic in `hooks/` (`useSpeechRecognition` for vi-VN STT via the Web Speech API, `useSpeechSynthesis` for TTS, `useSession`). All HTTP goes through two thin fetch wrappers: `api/learningApi.js` (learning/quiz/entertainment endpoints) and `api/suriApi.js` (the voice `/ask`). Styling is a single `App.css`.

## Conventions & gotchas

- **`child` / `subject` keys are fixed strings** with a second parallel set of keys used by progress; the exact values and their mappings are domain rules — see `docs/domain.md`. The code bridges them via `main._subject_to_key()` and `session_service.get_session_subject_key()`; touching one mapping means touching both.
- Vietnamese is used throughout — user-facing strings, log messages, and code comments. Match that. Source files and CSVs are UTF-8 (CSVs are UTF-8 **BOM**, read with `utf-8-sig`).
- CSV data lives in **two** places: the canonical copies the backend reads are `suri-web/backend/data/csv/`; the top-level `doc/` folder holds source data + the data spec. Edit the `backend/data/csv/` copies for runtime behavior.
- `progress.json` is real saved state, not a fixture — deleting it resets all children's progress for the day.

---

# Yêu cầu xây dựng ứng dụng Suri Web MVP

> Đặc tả sản phẩm gốc (MVP). Một số phần đã được mở rộng/thay thế bởi luồng học-rồi-thưởng mô tả ở trên; giữ lại làm tham chiếu sản phẩm.

## 1. Mục tiêu

Xây dựng ứng dụng web tên **Suri**, là trợ lý giọng nói tiếng Việt dành cho trẻ em.

Ứng dụng chạy trên website với:

* Frontend: React
* Backend: Python FastAPI
* AI xử lý chính: Claude Code CLI
* Speech-to-Text: Google Web Speech API trên trình duyệt
* Text-to-Speech: Web Speech API trên trình duyệt
* Video: phát trong iframe YouTube

Người dùng sẽ nhấn giữ phím **Enter** để nói. Khi thả phím **Enter**, hệ thống dừng ghi âm, lấy văn bản đã nhận diện, gửi về backend. Backend gọi **Claude Code CLI** để Claude tự phân tích toàn bộ yêu cầu và quyết định luồng xử lý phù hợp.

---

## 2. Luồng hoạt động chính

```text
Người dùng nhấn giữ Enter
    ↓
Frontend bật Google Web Speech API
    ↓
Người dùng nói tiếng Việt
    ↓
Người dùng thả Enter
    ↓
Frontend dừng Speech-to-Text
    ↓
Frontend gửi transcript về backend
    ↓
Backend gọi Claude Code CLI
    ↓
Claude phân tích:
    - Người dùng muốn mở video / ca nhạc / hoạt hình
    - Hoặc người dùng muốn hỏi đáp / trợ giúp thông thường
    ↓
Backend trả JSON về frontend
    ↓
Frontend:
    - Nếu là câu trả lời text: hiển thị + đọc bằng Web Speech API
    - Nếu là YouTube: mở video trong iframe
```

---

## 3. Yêu cầu Frontend React

### 3.1. Chức năng nhấn giữ Enter để nói

Frontend cần xử lý:

* `keydown Enter`: bắt đầu nghe
* `keyup Enter`: dừng nghe và gửi yêu cầu
* Tránh trigger lặp khi giữ phím Enter lâu
* Không gửi request nếu transcript rỗng

Trạng thái UI:

```text
idle        = Đang chờ
listening   = Đang nghe
processing  = Suri đang suy nghĩ
speaking    = Suri đang trả lời
playing     = Đang phát video
error       = Có lỗi
```

---

### 3.2. Speech-to-Text

Dùng Google Web Speech API:

```js
window.SpeechRecognition || window.webkitSpeechRecognition
```

Cấu hình:

```js
recognition.lang = "vi-VN";
recognition.continuous = true;
recognition.interimResults = true;
```

Hiển thị realtime nội dung người dùng đang nói.

---

### 3.3. Text-to-Speech

Dùng Web Speech API để đọc phản hồi:

```js
speechSynthesis.speak(new SpeechSynthesisUtterance(text));
```

Cấu hình:

```js
utterance.lang = "vi-VN";
utterance.rate = 1;
utterance.pitch = 1;
```

Nếu có voice tiếng Việt thì ưu tiên chọn voice `vi-VN`.

---

### 3.4. YouTube iframe

Khi backend trả về response dạng YouTube, frontend mở video trong iframe:

```html
<iframe
  src="https://www.youtube.com/embed/{videoId}?autoplay=1"
  allow="autoplay; encrypted-media"
  allowfullscreen>
</iframe>
```

Nếu video iframe không phát được hoặc bị chặn embed, hiển thị thông báo:

```text
Video này không xem được, bạn hãy chọn video khác.
```

Không tự động mở tab mới, không đóng trình duyệt, không dùng pywhatkit.

---

## 4. Yêu cầu Backend Python FastAPI

Tạo API:

```http
POST /api/suri/ask
```

Request:

```json
{
  "text": "mở bài Baby Shark tiếng Việt"
}
```

Backend sẽ gọi Claude Code CLI bằng `subprocess`.

Backend không tự rule cứng ý định. Claude CLI sẽ làm toàn bộ việc:

* Phân tích yêu cầu người dùng
* Xác định intent
* Nếu là YouTube: tạo từ khóa tìm kiếm video phù hợp
* Nếu là hỏi đáp: tạo câu trả lời ngắn gọn cho trẻ em
* Trả về JSON chuẩn

---

## 5. Gọi Claude Code CLI

Tạo module:

```text
backend/app/services/claude_client.py
```

Hàm chính:

```python
def ask_claude(user_text: str) -> dict:
    ...
```

Gọi Claude CLI bằng:

```python
subprocess.run(
    ["claude", "-p", full_prompt],
    capture_output=True,
    text=True,
    encoding="utf-8",
    timeout=30
)
```

Nếu Claude timeout hoặc lỗi, trả về:

```json
{
  "type": "error",
  "text": "Xin lỗi, Suri đang bận. Bạn hỏi lại nhé."
}
```

---

## 6. Prompt cho Claude CLI

Claude phải luôn trả về JSON hợp lệ, không markdown, không giải thích ngoài JSON.

Prompt:

```text
Bạn là bộ não của trợ lý Suri, một trợ lý giọng nói tiếng Việt dành cho trẻ em từ 5 đến 12 tuổi.

Nhiệm vụ của bạn:
1. Đọc câu nói của người dùng.
2. Tự xác định người dùng muốn:
   - mở video / bài hát / ca nhạc / hoạt hình / YouTube
   - hoặc hỏi đáp / học tập / trò chuyện / trợ giúp thông thường
3. Trả về duy nhất một JSON hợp lệ.

Quy tắc an toàn:
- Nội dung trả lời phải phù hợp trẻ em.
- Nếu câu hỏi không phù hợp với trẻ em, từ chối nhẹ nhàng.
- Câu trả lời tiếng Việt, ngắn gọn, tối đa 3 câu.
- Không dùng nội dung bạo lực, người lớn, nguy hiểm.
- Không hướng dẫn hành vi gây hại.

Nếu người dùng muốn mở video, nhạc, hoạt hình, phim, bài hát, YouTube:
Trả về JSON dạng:

{
  "type": "youtube",
  "text": "Suri đang tìm video cho bạn.",
  "query": "từ khóa tìm kiếm YouTube phù hợp"
}

Nếu người dùng hỏi đáp hoặc cần trợ giúp:
Trả về JSON dạng:

{
  "type": "answer",
  "text": "câu trả lời ngắn gọn, dễ hiểu cho trẻ em"
}

Nếu không hiểu yêu cầu:
Trả về JSON dạng:

{
  "type": "error",
  "text": "Suri chưa hiểu rõ, bạn nói lại nhé."
}

Câu nói của người dùng:
"{USER_TEXT}"
```

---

## 7. Tìm kiếm YouTube

Khi Claude trả:

```json
{
  "type": "youtube",
  "query": "Baby Shark tiếng Việt"
}
```

Backend cần tìm video YouTube và trả về `videoId`.

Có thể dùng thư viện Python nhẹ như `yt-dlp` hoặc package tìm kiếm YouTube phù hợp.

Response cuối cùng về frontend:

```json
{
  "type": "youtube",
  "text": "Suri đang mở Baby Shark tiếng Việt cho bạn.",
  "query": "Baby Shark tiếng Việt",
  "videoId": "VIDEO_ID"
}
```

Nếu không tìm được video:

```json
{
  "type": "error",
  "text": "Suri chưa tìm được video phù hợp, bạn thử nói tên video khác nhé."
}
```

---

## 8. Response chuẩn của Backend

### Hỏi đáp

```json
{
  "type": "answer",
  "text": "Cá sống dưới nước vì cá có mang để thở trong nước."
}
```

### YouTube

```json
{
  "type": "youtube",
  "text": "Suri đang mở video cho bạn.",
  "query": "Baby Shark tiếng Việt",
  "videoId": "XqZsoesa55w"
}
```

### Lỗi

```json
{
  "type": "error",
  "text": "Suri chưa nghe rõ, bạn nói lại nhé."
}
```

---

## 9. Cấu trúc thư mục đề xuất

```text
suri-web/
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── hooks/
│   │   │   ├── useSpeechRecognition.js
│   │   │   └── useSpeechSynthesis.js
│   │   ├── components/
│   │   │   ├── SuriStatus.jsx
│   │   │   ├── TranscriptBox.jsx
│   │   │   ├── AnswerBox.jsx
│   │   │   └── YouTubePlayer.jsx
│   │   └── api/
│   │       └── suriApi.js
│   ├── package.json
│   └── vite.config.js
│
└── backend/
    ├── app/
    │   ├── main.py
    │   ├── schemas.py
    │   └── services/
    │       ├── claude_client.py
    │       └── youtube_service.py
    ├── requirements.txt
    └── README.md
```

---

## 10. Yêu cầu giao diện

Giao diện đơn giản, phù hợp trẻ em:

```text
SURI
Nhấn giữ ENTER để nói

Trạng thái: Đang chờ...

Bạn nói:
"..."

Suri trả lời:
"..."

[Khung phát YouTube nếu có]
```

Yêu cầu UI:

* Nút hướng dẫn lớn: “Nhấn giữ Enter để nói”
* Có màu sắc thân thiện
* Hiển thị trạng thái rõ ràng
* Hiển thị transcript người dùng
* Hiển thị câu trả lời của Suri
* Có khu vực iframe YouTube
* Có nút dừng video
* Có nút đọc lại câu trả lời

---

## 11. Xử lý lỗi

Frontend cần xử lý:

* Trình duyệt không hỗ trợ SpeechRecognition
* Người dùng chưa cấp quyền microphone
* Transcript rỗng
* Backend lỗi
* Claude timeout
* Không tìm thấy video
* Video YouTube không phát được trong iframe

Thông báo khi video không phát được:

```text
Video này không xem được, bạn hãy chọn video khác.
```

---

## 12. Tiêu chí hoàn thành MVP

MVP được coi là hoàn thành khi:

1. Người dùng nhấn giữ Enter để nói được tiếng Việt.
2. Thả Enter thì transcript được gửi về backend.
3. Backend gọi Claude Code CLI.
4. Claude tự phân loại yêu cầu.
5. Nếu là hỏi đáp, Suri hiển thị và đọc câu trả lời.
6. Nếu là YouTube, Suri mở video trong iframe.
7. Nếu video không phát được, Suri báo: “Video này không xem được, bạn hãy chọn video khác.”
8. Không mở tab mới.
9. Không dùng wake word.
10. Không cần giao diện phức tạp.
Suri V1.3