# Google Cloud Translation API Setup Guide

## Bước 1: Tạo Google Cloud Project

1. Truy cập: https://console.cloud.google.com/
2. Tạo project mới hoặc chọn project có sẵn
3. Enable Google Cloud Translation API:
   - Vào "APIs & Services" > "Library"
   - Tìm "Cloud Translation API"
   - Click "Enable"

## Bước 2: Tạo Service Account Credentials

1. Vào "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "Service Account"
3. Điền tên service account, click "Create"
4. Chọn role: "Cloud Translation API User"
5. Click "Done"
6. Click vào service account vừa tạo
7. Vào tab "Keys"
8. Click "Add Key" > "Create new key"
9. Chọn "JSON" format
10. File JSON sẽ được download về máy

## Bước 3: Setup Environment Variable

### Trên Windows (PowerShell):
```powershell
# Set permanent environment variable
[System.Environment]::SetEnvironmentVariable('GOOGLE_APPLICATION_CREDENTIALS', 'C:\path\to\your\credentials.json', 'User')

# Hoặc set cho session hiện tại:
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\your\credentials.json"
```

### Trên Linux/Mac:
```bash
# Thêm vào ~/.bashrc hoặc ~/.zshrc
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/credentials.json"

# Reload
source ~/.bashrc
```

## Bước 4: Cài đặt Dependencies

```powershell
cd d:\Data\CS336
pip install -r requirements_streamlit.txt
```

## Bước 5: Chạy App

```powershell
streamlit run streamlit_app_enhanced.py
```

## Pricing & Free Tier

- **Free Tier**: 500,000 ký tự/tháng miễn phí
- **Sau free tier**: $20/1 triệu ký tự
- **Ước tính**: Với personal use, thường nằm trong free tier

## Troubleshooting

### Lỗi "DefaultCredentialsError"
- Kiểm tra GOOGLE_APPLICATION_CREDENTIALS đã set đúng
- Verify file credentials.json tồn tại
- Restart terminal sau khi set environment variable

### Lỗi "PermissionDenied"
- Kiểm tra Translation API đã được enable
- Verify service account có đúng permissions

### App vẫn chạy được nếu không có credentials?
- Có! App sẽ tự động disable tính năng translation
- Bạn vẫn có thể search bằng tiếng Anh hoặc nhập trực tiếp
