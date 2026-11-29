# Microwave Amplifier Design Toolbox (Đề tài 9)

**Bài tập lớn Kỹ thuật Siêu cao tần (2026)** — Thiết kế mạch khuếch đại vi ba trên đồ thị Smith Chart.  
Toàn bộ thuật toán lõi (SFG Mason, ổn định, vòng tròn độ lợi/tạp âm, phối hợp trở kháng, vi dải, ghép tầng và co-simulation ABCD) được tự viết bằng **Pure Python + NumPy**, đối chuẩn độc lập với sách *Pozar (4th ed.)*, `scikit-rf` và `Qucs-S`.

---

## 1. Cách chạy nhanh trên Windows

### Cách 1: Chạy tự động 1-click (Khuyên dùng)
1. Cài đặt **Python 3.10+** (nhớ tích chọn **"Add Python to PATH"** khi cài).
2. Nhấn đúp vào file `run_windows.bat` trong thư mục `Project/`.
3. Script sẽ tự tạo môi trường ảo `.venv`, cài thư viện trong `requirements.txt` và mở Web App tại `http://localhost:8501`.

### Cách 2: Chạy bằng PowerShell / CMD
```powershell
cd Project
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

> **Lưu ý về Qucs-S trên Windows:** Toàn bộ tính năng thiết kế và mô phỏng ABCD Python hoạt động **không cần cài thêm phần mềm ngoài**. Nếu muốn bấm nút *"Chạy trực tiếp Qucs-S (`qucsator_rf`) trên Web"*, bạn chỉ cần cài Qucs-S bản Windows và thêm thư mục `bin` của Qucs-S vào biến môi trường `PATH`.

---

## 2. Cách chạy trên Linux / macOS

```bash
cd Project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

---

## 3. Chạy bộ kiểm thử tự động (Unit Tests)

Từ thư mục `Project/` (sau khi đã kích hoạt `.venv`):
```bash
python -m pytest tests
```

---

## 4. Cấu trúc thư mục chính

```text
Project/
├── app.py                  # Giao diện Web App Streamlit (4 bước thiết kế + ghép tầng)
├── run_windows.bat         # Script cài đặt và chạy nhanh trên Windows
├── requirements.txt        # Danh sách thư viện Python cần thiết
├── data/                   # Dữ liệu Touchstone .s2p (Pozar 12.2–12.5, ATF-34143)
├── src/
│   ├── core/               # Lõi toán học vi ba (Mason SFG, Stability, Circles, Matching, Co-Sim)
│   ├── io/                 # Bộ đọc file Touchstone .s2p
│   ├── pipeline/           # Luồng xử lý DAG & quản lý trạng thái thiết kế
│   └── viz/                # Đồ thị Smith tự dựng và biểu đồ đáp ứng tần số
├── tests/                  # Bộ kiểm thử đối chuẩn với Pozar, scikit-rf và Qucs-S
├── scripts/                # Script xuất hình phục vụ báo cáo
└── latex/                  # Mã nguồn báo cáo LaTeX và file main.pdf
```
