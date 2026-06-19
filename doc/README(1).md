# Bộ CSV đầy đủ cho các playlist học tập

## Nội dung

- Tuấn Khôi - Toán lớp 1: 35 bài.
- Tuấn Khôi - Tiếng Việt lớp 1: 126 vị trí playlist.
- Tuấn Khôi - Tiếng Anh lớp 1: 35 bài.
- Tuấn Khoa - Toán lớp 2: 70 bài.
- Tuấn Khoa - Tiếng Việt lớp 2: 70 bài.
- Tuấn Khoa - Tiếng Anh lớp 2: 35 bài.
- Kỹ năng giao tiếp dùng chung: 179 vị trí playlist.

## Cách phát video

Ưu tiên `direct_video_url` khi có.

Nếu `direct_video_url` trống, dùng:

- `playlist_id`
- `playlist_index_zero_based`
- `iframe_load_json`

Ví dụ JavaScript:

```javascript
player.loadPlaylist({
  listType: "playlist",
  list: row.playlist_id,
  index: Number(row.playlist_index_zero_based)
});
```

## Lưu ý dữ liệu

- Sáu playlist học thuật đã được điền đầy đủ tên bài chính và thời lượng theo danh mục chương trình.
- Playlist Tiếng Việt lớp 1 chứa cả video FULL và các đoạn bài nhỏ. Có 124 mục được xác minh từ danh mục nguồn; 2 vị trí cuối được giữ để đủ 126 vị trí playlist và chờ đồng bộ metadata trực tiếp.
- Playlist Kỹ năng giao tiếp có 179 mục. YouTube không công khai toàn bộ metadata trong trang tĩnh, nên CSV giữ đủ 179 vị trí để ứng dụng phát được bằng playlist index. File `ky-nang-giao-tiep-danh-sach-da-xac-minh.csv` chứa các video đã xác minh riêng.
- Các file dùng UTF-8 BOM để mở đúng tiếng Việt trong Excel.
