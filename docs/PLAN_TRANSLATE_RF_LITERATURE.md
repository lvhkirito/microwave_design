# KẾ HOẠCH TÁC CHIẾN: DỊCH CÓ CHỌN LỌC TÀI LIỆU POZAR & GONZALEZ CHO ĐỀ TÀI 9
## QUẢN TRỊ DỰ ÁN & ĐIỀU PHỐI SUB-AGENTS (LEAD ORCHESTRATOR)

> **Mục tiêu:** Thiết lập công cụ dịch tài liệu khoa học bảo toàn công thức toán `PDFMathTranslate` trong không gian làm việc độc lập `PDF_Trans/` (đồng cấp với `Project/`), trích xuất đầy đủ nội dung Chương 4 (phục vụ các buổi học trước) và Chương 12 của Pozar, cùng các chương cốt lõi của Gonzalez thành **2 tệp PDF tiếng Việt duy nhất**, bảo toàn 100% công thức toán học và sơ đồ mạch, dọn dẹp toàn bộ file trung gian sau khi Boss nghiệm thu.

---

### 1. BẢNG SO SÁNH: PHƯƠNG ÁN 6 TỆP PHÂN MẢNH VS. PHƯƠNG ÁN GOM 2 TỆP (THEO GÓP Ý CỦA BOSS)

| Tiêu chí so sánh | Phương án 6 tệp phân mảnh | Phương án gom 2 tệp trọng tâm (CHỐT THEO BOSS) |
| :--- | :--- | :--- |
| **Đầu ra bàn giao** | 6 file `-mono.pdf` + 6 file `-dual.pdf` (12 file rời) | **Đúng 2 file duy nhất: `pozar_vi.pdf` và `gonzalez_vi.pdf`** |
| **Trải nghiệm tra cứu** | Rời rạc, phải chuyển qua lại giữa nhiều file | **Liền mạch 100%, 1 file tra cứu trọn vẹn toàn bộ đề tài** |
| **Overhead nạp mô hình AI** | Nạp mô hình Layout/ONNX 6 lần riêng biệt | **Chỉ nạp mô hình 2 lần (tiết kiệm ~45 giây thời gian chờ nạp)** |
| **Tốc độ dịch qua API** | Gửi nhiều file nhỏ | **Tương đương hoàn toàn (do tận dụng `-t 8` đa luồng nội bộ của `pdf2zh`)** |
| **Khả năng chạy song song** | Chạy song song Pozar // Gonzalez | **Vẫn chạy song song 2 luồng: Luồng 1 (Pozar) // Luồng 2 (Gonzalez)** |
| **Dọn dẹp rác (Cleanup)** | Phức tạp, nhiều file trung gian | **Cực kỳ tinh gọn: Boss duyệt xong là xóa sạch toàn bộ file trung gian** |

---

### 2. PHÂN BỔ TRỌNG TÂM 2 TỆP ĐẦU VÀO CẦN DỊCH (CẬP NHẬT TRỌN VẸN CHƯƠNG 4 POZAR)

Theo chỉ đạo của Boss, tệp Pozar được mở rộng **cắt trọn vẹn toàn bộ Chương 4 (Phân tích mạng vi ba)** để phục vụ đầy đủ kiến thức các buổi học trước trên lớp, kết hợp cùng Chương 12 (Thiết kế khuếch đại vi ba):

| Tên tệp đầu vào | Nguồn tài liệu | Các chương mục trọng tâm được gộp | Trang PDF thực tế | Tổng số trang | Tính chất tài liệu |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **`pozar_focus.pdf`** | Pozar 4th ed | • **TOÀN BỘ CHƯƠNG 4 (Mạng vi ba):**<br/>  - 4.1: Điện áp, dòng điện tương đương & trở kháng<br/>  - 4.2: Ma trận trở kháng và dẫn nạp [Z], [Y]<br/>  - 4.3: Ma trận tán xạ [S], tính đối hỗ, không tổn hao, sóng công suất<br/>  - 4.4: Ma trận truyền sóng [ABCD]<br/>  - 4.5: Đồ thị dòng tín hiệu SFG & Quy tắc Mason, Hiệu chuẩn TRL<br/>  - 4.6 – 4.8: Bất liên tục & kích thích ống dẫn sóng<br/>• **CHƯƠNG 12 (Thiết kế Khuếch đại vi ba):**<br/>  - 12.1: 4 loại độ lợi ($G, G_T, G_A, G_{TU}$)<br/>  - 12.2: Phân tích ổn định ($K, \Delta, \mu$, vòng tròn ổn định)<br/>  - 12.3: Thiết kế 1 tầng (Độ lợi cực đại, Vòng tròn Gain/Noise, LNA)<br/>  - 12.4: Khuếch đại băng rộng & Hai tầng liên tầng | 185 – 242<br/>(Chương 4)<br/>&<br/>578 – 616<br/>(Chương 12) | **97 trang** | PDF số native (Vector, Text gốc) |
| **`gonzalez_focus.pdf`** | Gonzalez 2nd ed | • **Mục 2.6 – 2.7:** Biểu diễn SFG vi ba, chứng minh biểu thức độ lợi<br/>• **Chương 3 (3.1 – 3.7):** Thiết kế khuếch đại (SCM, VSWR)<br/>• **Mục 4.2, 4.3, 4.8:** Tạp âm LNA & Mạch 2 tầng liên tầng | 186 – 205<br/>&<br/>223 – 275<br/>&<br/>306–334, 383–385 | **105 trang** | PDF scan hình ảnh (Chạy qua OCR) |

*Tổng khối lượng cần xử lý: 202 trang tinh hoa kỹ thuật.*

---

### 3. ĐIỀU PHỐI DỊCH THUẬT: ĐỘI HÌNH BING TRANSLATE ENGINE

- **Engine dịch:** Sử dụng dịch vụ **Bing (`-s bing`)** sau khi đã kiểm thử thực tế đạt tốc độ cao, độ chính xác chuyên ngành vi ba xuất sắc ("Phân Tích Mạng Vi Sóng và Các Tham Số Tán Xạ"), hoàn toàn miễn phí và không bị chặn rate-limit hay Captcha như Google Translate web.
- **Tiêu thụ Token LLM:** **0 Token LLM** (bảo toàn 100% quota cho lập trình và viết báo cáo).
- **Chế độ thực thi:** Chạy song song mặc định (Pozar // Gonzalez) với 8 luồng CPU.

---

### 4. CẤU TRÚC THƯ MỤC & QUY TRÌNH DỌN DẸP TRUNG GIAN

```
KTSCT/
├── Bai_giang/
├── BT/
├── Project/                 # Không gian Đề tài 9 hoàn toàn sạch sẽ
└── PDF_Trans/               # Không gian dịch thuật
    ├── PDFMathTranslate/    # Repo công cụ
    ├── inputs/              # Chứa 2 file gộp: pozar_focus.pdf (97 trang), gonzalez_focus.pdf (105 trang)
    └── outputs/             # Chứa 2 bản dịch cuối cùng: pozar_vi.pdf, gonzalez_vi.pdf
```

#### Quy trình Nghiệm thu & Tự động Dọn dẹp:
1. **Bước 1:** Xuất ra 2 tệp hoàn chỉnh: `PDF_Trans/outputs/pozar_vi.pdf` và `PDF_Trans/outputs/gonzalez_vi.pdf`.
2. **Bước 2:** Bàn giao cho Boss kiểm tra chất lượng (văn phong, công thức toán và sơ đồ mạch).
3. **Bước 3:** **Khi Boss chốt "OK":** Kích hoạt script dọn dẹp xóa sạch toàn bộ thư mục `inputs/` và cache trung gian, chỉ giữ lại duy nhất 2 file PDF dịch hoàn chỉnh.
