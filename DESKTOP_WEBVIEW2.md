# EzMaxSub WebView2 launcher

Launcher này dùng `pywebview` với backend WebView2 (`edgechromium`). Nó không mở Chrome và không cần Rust, Visual Studio hoặc .NET SDK.

## Chạy trực tiếp

```powershell
py -3.12 -m pip install -r desktop_webview_requirements.txt
py -3.12 desktop_webview.py
```

Yêu cầu Windows có WebView2 Evergreen Runtime.

## Đóng gói EXE

Do backend hiện tại chứa Python modules và file `.pyd`, cách ổn định nhất là đóng gói launcher dạng `onedir` và giữ thư mục `app` bên cạnh EXE:

```powershell
py -3.12 -m PyInstaller --noconsole --onedir --name EzMaxSub desktop_webview.py
Copy-Item -Recurse -Force app dist\EzMaxSub\app
```

Chạy `dist\EzMaxSub\EzMaxSub.exe`. Backend được khởi động ẩn, giao diện hiển thị trong WebView2 và process tree được dừng khi đóng cửa sổ.

Nếu Python không nằm trong PATH, đặt:

```powershell
$env:EZMAXSUB_PYTHON = 'C:\Path\To\python.exe'
```

Bản phân phối đã bỏ model và nút tách vocal để giảm dung lượng.
