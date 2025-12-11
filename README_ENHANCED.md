# Streamlit Video Search - Enhanced Version 🚀

## Tính năng mới

### ✨ Highlights
1. **Dynamic Context Inputs** - Thêm/xóa điều kiện tìm kiếm không giới hạn
2. **Image Search** - Upload ảnh để tìm ảnh tương tự
3. **Smart Filters** - Lọc nhanh theo đối tượng (cây, người, sông, núi, rác, ...)
4. **Auto Translation** - Dịch Việt → Anh tự động với Google Cloud Translation API
5. **Combined Search** - Kết hợp nhiều điều kiện với 2 phương thức:
   - **Temporal**: Tìm kiếm tuần tự theo thời gian (giống version cũ)
   - **Intersection**: Chỉ hiển thị kết quả thỏa mãn TẤT CẢ điều kiện

## So sánh với version cũ

| Tính năng | Cũ (`streamlit_app.py`) | Mới (`streamlit_app_enhanced.py`) |
|-----------|-------------------------|-----------------------------------|
| Số context | Cố định 3 ô | Không giới hạn, thêm/xóa tự do |
| Tìm kiếm ảnh | ❌ | ✅ Upload ảnh |
| Filters | ❌ | ✅ Tags + custom filter |
| Dịch Việt-Anh | ❌ | ✅ Google Cloud Translation |
| Kết hợp kết quả | Chỉ temporal | Temporal + Intersection |
| UI/UX | Basic | Modern với sections, icons |

## Cài đặt

### 1. Install dependencies
```bash
pip install -r requirements_streamlit.txt
```

### 2. Setup Google Cloud Translation (Optional)
Xem hướng dẫn chi tiết: [TRANSLATION_SETUP.md](TRANSLATION_SETUP.md)

**Lưu ý**: Nếu không setup, app vẫn chạy bình thường nhưng tính năng dịch sẽ không khả dụng.

### 3. Chạy app
```bash
# Version mới (khuyến nghị)
streamlit run streamlit_app_enhanced.py

# Hoặc version cũ
streamlit run streamlit_app.py
```

## Hướng dẫn sử dụng

### Tìm kiếm cơ bản
1. Chọn bộ lọc nhanh hoặc nhập mô tả tùy chỉnh
2. Nhập điều kiện tìm kiếm (text hoặc upload ảnh)
3. Click "🚀 Tìm kiếm"

### Tìm kiếm nâng cao

#### Thêm nhiều điều kiện
- Click "➕ Thêm điều kiện" để thêm ô mới
- Mỗi điều kiện có thể là:
  - **Text**: Nhập mô tả bằng Việt hoặc Anh
  - **Image**: Upload ảnh để tìm ảnh tương tự
- Click "❌" để xóa điều kiện không cần

#### Chọn phương thức kết hợp
- **Tuần tự (Temporal)**: Tìm các frame xuất hiện tuần tự theo thời gian
  - Phù hợp khi bạn mô tả cảnh theo thứ tự: "có cây", rồi sau đó "có người đi qua"
  - Sử dụng temporal relationships để tăng score cho kết quả gần nhau
  
- **Giao nhau (Intersection)**: Chỉ hiển thị kết quả thỏa mãn TẤT CẢ điều kiện
  - Phù hợp khi bạn muốn tìm frame có đầy đủ: "cây", "người", "sông"
  - Kết quả ít hơn nhưng chính xác hơn

#### Sử dụng Filters
1. **Quick Tags**: Chọn sẵn các đối tượng phổ biến (cây, người, sông, ...)
2. **Custom Filter**: Nhập mô tả chi tiết (ví dụ: "ảnh có nhiều rác trên bãi biển")
3. Filters sẽ được kết hợp với các điều kiện search khác

### Translation Settings (Sidebar)
- **Bật dịch tự động**: Tự động dịch text Việt sang Anh
- **Hiển thị bản dịch**: Show bản dịch để kiểm tra
- Nếu không có credentials, sẽ hiển thị warning nhưng vẫn search được

## Examples

### Example 1: Tìm kiếm đơn giản
```
Bộ lọc: "cây", "sông"
Phương thức: Temporal
→ Tìm các cảnh có cây và sông
```

### Example 2: Tìm kiếm phức tạp
```
Điều kiện 1 (text): "người đang đi bộ"
Điều kiện 2 (text): "có nhiều rác"
Điều kiện 3 (image): upload ảnh bãi biển
Phương thức: Intersection
→ Tìm frame có người + rác + giống ảnh bãi biển
```

### Example 3: Temporal search
```
Điều kiện 1: "xe đang chạy"
Điều kiện 2: "cây bên đường"
Điều kiện 3: "cầu"
Phương thức: Temporal
→ Tìm cảnh: xe chạy → qua cây → đến cầu (theo thứ tự thời gian)
```

## File Structure

```
CS336/
├── streamlit_app.py              # Version cũ (giữ lại để backup)
├── streamlit_app_enhanced.py     # Version mới ⭐
├── translation_helper.py         # Module dịch Việt-Anh
├── requirements_streamlit.txt    # Dependencies
├── TRANSLATION_SETUP.md          # Hướng dẫn setup Google Cloud
└── README_ENHANCED.md            # File này
```

## Troubleshooting

### App không dịch được
- Kiểm tra GOOGLE_APPLICATION_CREDENTIALS environment variable
- Xem hướng dẫn: [TRANSLATION_SETUP.md](TRANSLATION_SETUP.md)
- App vẫn chạy được nếu không có translation!

### Kết quả không như mong đợi
- Thử đổi phương thức kết hợp (Temporal ↔ Intersection)
- Thử dịch thủ công sang tiếng Anh nếu translation không chính xác
- Điều chỉnh filters để cụ thể hơn

### Performance chậm
- Giảm số điều kiện tìm kiếm
- Giảm số kết quả hiển thị (top_k)
- Sử dụng phương thức Intersection để giảm số kết quả

## Tips & Best Practices

1. **Khi nào dùng Temporal?**
   - Mô tả cảnh theo thứ tự thời gian
   - Muốn tìm sequence of events
   
2. **Khi nào dùng Intersection?**
   - Muốn tìm frame có đầy đủ nhiều yếu tố
   - Kết quả cần chính xác cao

3. **Tối ưu translation**
   - Text càng ngắn, dịch càng chính xác
   - Tránh slang, từ viết tắt
   - Có thể tự nhập tiếng Anh luôn

4. **Image search tips**
   - Upload ảnh rõ nét, không mờ
   - Ảnh càng giống target, kết quả càng tốt
   - Kết hợp image + text để tăng độ chính xác

## Credits

Powered by:
- CLIP (OpenAI) for multi-modal search
- Milvus for vector database
- Google Cloud Translation API for Vietnamese-English translation
- Streamlit for UI
