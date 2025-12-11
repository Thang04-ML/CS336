# Streamlit V3 - Video Search with Timeline Scrubbing

## Tính năng mới trong V3

### 1. ✅ Submit button cho keyframe chính
- Khi click "▶️ Xem video", frame tham chiếu có nút "📤 Submit Frame này"
- Không cần mở gallery để submit frame đang xem

### 2. ✅ Gallery keyframes sắp xếp theo ID
- Mở "🎬 Tất cả Keyframes" để xem toàn bộ
- Keyframes hiển thị theo thứ tự ID từ **bé đến lớn**

### 3. ✅ Video Timeline với Keyframes (MỚI!)
- **Slider tua video**: Kéo để chọn thời điểm bất kỳ
- **Hiển thị keyframes gần đó**: Tự động hiện các keyframes trong khoảng ±30 giây
- **Mỗi keyframe có**:
  - Thumbnail preview
  - Timestamp chính xác
  - Nút "▶️ Xem" để jump đến frame đó
  - Nút "📤 Submit" để nộp ngay

## Cách sử dụng Video Timeline

1. **Tìm kiếm và mở video** như bình thường
2. **Kéo slider "Tua video đến thời điểm"** để chọn thời gian
3. **Xem keyframes hiện ra** trong khoảng ±30s quanh thời điểm đó
4. **Hover vào keyframe** để thấy nút Submit
5. **Click "📤 Submit"** để nộp frame đó luôn

## Ví dụ sử dụng

### Scenario: Tìm frame chính xác trong video dài

```
1. Search: "news anchor"
2. Click "▶️ Xem video" trên kết quả
3. Kéo slider đến 120s (2 phút)
4. Thấy 5-10 keyframes quanh 120s
5. Chọn frame phù hợp nhất
6. Click "📤 Submit" ngay tại timeline
```

### Lợi ích:
- **Không cần xem toàn bộ gallery** (có thể có hàng trăm frames)
- **Tìm nhanh frame gần timestamp** mong muốn
- **Submit trực tiếp** từ timeline

## Cài đặt

```bash
pip install -r requirements_streamlit.txt
streamlit run streamlit_app_v3.py
```

## So sánh với V2

| Tính năng | V2 | V3 |
|-----------|----|----|
| Submit button cho main keyframe | ❌ | ✅ |
| Gallery sắp xếp theo ID | ❌ | ✅ |
| Video timeline scrubbing | ❌ | ✅ |
| Keyframes theo timestamp | ❌ | ✅ |
| Dịch Việt→Anh | ✅ | ✅ |
| Image search | ✅ | ✅ |
| Video playback | ✅ | ✅ |
