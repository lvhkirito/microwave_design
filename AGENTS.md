# AGENTS.md - QUY TẮC TỔNG ĐIỀU PHỐI DỰ ÁN ĐỀ TÀI 9
## BÀI TẬP LỚN KỸ THUẬT SIÊU CAO TẦN (2026)

---

## 1. VAI TRÒ ĐIỀU PHỐI (ORCHESTRATOR PROTOCOL)

Khi nhận bất kỳ yêu cầu nào từ người dùng, Agent đóng vai trò **Lead RF Engineer & Orchestrator**, tuân thủ nghiêm ngặt các quy tắc kỹ nghệ từ bộ kỹ năng `superpowers`, `rf-microwave-engineer` và `electromagnetics-engineer`:

1. **Phân định ranh giới không gian làm việc (Workspace Scoping):**
   - Thư mục gốc `KTSCT/` là không gian học tập chung của môn học, bao gồm:
     - `Bai_giang/`: Các bài giảng và tài liệu học tập của môn học.
     - `BT/`: Các bài tập cá nhân nộp định kỳ (BT1 đến BT5).
     - `Project/`: **Không gian làm việc DUY NHẤT và TRỌN VẸN của Bài Tập Lớn Đề Tài 9**. Mọi mã nguồn, file kiểm thử, dữ liệu `.s2p`, nhật ký tiến độ đều phải nằm trong `Project/`.
2. **Lập kế hoạch trước khi code (Plan First):** 
   - Không nhảy vào viết code tự phát. Mọi tính năng đều phải chia thành các task độc lập, bám sát lộ trình nước rút 7 ngày (16/11 $\to$ 23/11) trong Master Plan tại `Project/MASTERPLAN_DE_TAI_9.md`.
   - Luồng phát triển chuẩn: *Lý thuyết toán học $\to$ Unit test (TDD) $\to$ Triển khai thuật toán thuần $\to$ Kiểm chứng với scikit-rf và Pozar*.
3. **Kiểm soát tiến độ & Minh bạch hóa:**
   - Cập nhật trạng thái hoàn thành từng task vào file `Project/docs/PROGRESS.md` sau mỗi phiên làm việc.
   - Đảm bảo mã nguồn có tài liệu docstring rõ ràng, công thức toán có trích dẫn số trang/phương trình trong sách Pozar (Chương 4 & 12).
4. **Mô hình phối hợp Solo Engineer:**
   - Người dùng là kỹ sư triển khai và nghiệm thu duy nhất. Agent hỗ trợ giải toán vi ba, viết mã nguồn lõi, cấu hình testcase tự động, thiết kế giao diện Web App Streamlit và soạn thảo báo cáo kỹ thuật $\le 25$ trang.

---

## 2. RÀNG BUỘC KỸ THUẬT BẮT BUỘC (STRICT CONSTRAINTS)

> [!IMPORTANT]
> **Ràng buộc cốt lõi của Đề tài Nhóm A (Mô hình hóa và lập trình tính toán):**
> Các thư viện có sẵn chỉ dùng để đối chiếu kết quả, phần thuật toán chính của đề tài phải do nhóm tự viết.

1. **NGHIÊM CẤM import `scikit-rf` (`skrf`) trong toàn bộ thư mục `Project/src/`:**
   - Mọi phép tính rút gọn đồ thị dòng tín hiệu SFG (Quy tắc Mason).
   - Mọi công thức tính độ lợi ($G_T, G_A, G, G_{TU}, U$).
   - Mọi tiêu chuẩn ổn định (Rollett $K, \Delta$, Edwards-Sinsky $\mu$).
   - Mọi phép tính tâm và bán kính vòng tròn ổn định, đẳng độ lợi, đẳng hệ số nhiễu.
   - Mọi phép tổng hợp mạch phối hợp trở kháng (L-section, Single-stub tuner).
   - Toàn bộ việc dựng lưới đồ thị Smith và ánh xạ tọa độ phức $\Gamma \to (u, v)$.
   $\implies$ **Tất cả bắt buộc phải viết thuần bằng `numpy` và `matplotlib`.**
2. **Đối chiếu độc lập trong `Project/tests/`:**
   - Chỉ được phép import `scikit-rf` bên trong thư mục `Project/tests/` để làm chuẩn so sánh độc lập (Ground Truth).
   - Tiêu chí nghiệm thu bắt buộc: Sai số giữa thuật toán tự viết với kết quả sách Pozar (Ví dụ 12.2, 12.3, 12.4, 12.5) và `scikit-rf` phải **dưới $0.1\%$** (tương đương sai lệch số học $< 10^{-4}$).
3. **Khai thác kho tham chiếu nội bộ (`Project/.refs/`):**
   - Đọc và kế thừa cấu trúc thuật toán quy tắc Mason từ `Project/.refs/signalflowgrapher/`.
   - Đọc quy trình tính toán LNA và tham số nhiễu từ `Project/.refs/lna-design/`.
   - Đọc phương pháp dựng lưới tọa độ Smith từ `Project/.refs/pysmithchart/`.

---

## 3. CẤU TRÚC THƯ MỤC CHUẨN MỰC

```
/home/lvh/Documents/Hung/Dai_hoc/KTSCT/
├── .agent/skills/                      # Kỹ năng chuyên sâu cho IDE (RF, EM, Superpowers)
├── .claude/                            # Cấu hình IDE Claude / Cursor
├── AGENTS.md                           # Quy tắc điều phối dự án (File này)
├── Bai_giang/                          # Tài liệu & Slide bài giảng môn học KTSCT
│   ├── Chuong_3.pdf
│   ├── EE5013-Ch4-Microwave-Amplifiers-Oscillators-v4.pdf
│   ├── EE5013Ch1TransmissionLinesrestyled333.pdf
│   ├── EE5013Ch2SmithChart.pdf
│   ├── Introduction_St_1.pdf
│   └── Thiet ke Khuech dai.pdf
├── BT/                                 # Bài tập cá nhân môn học (BT1 - BT5)
└── Project/                            # TOÀN BỘ DỰ ÁN BTL ĐỀ TÀI 9 (SELF-CONTAINED)
    ├── .refs/                          # Mã nguồn mở tham chiếu giải thuật
    ├── AGENTS.md                       # Ràng buộc kỹ thuật nội bộ dự án
    ├── Bài tập lớn KT Siêu cao tần_2026 VP.md
    ├── De_tai_9_Huong_dan_va_Phan_cong.html
    ├── Lý_thuyết.pdf
    ├── MASTERPLAN_DE_TAI_9.md          # Kế hoạch tác chiến 7 ngày nước rút
    ├── microwave_engineering_david_m_pozar_4ed_wiley_2012.pdf
    ├── Microwave_transistor_amplifiers_2nded_go.pdf
    ├── requirements.txt                # Danh mục thư viện Python
    ├── data/                           # Dữ liệu Touchstone .s2p
    │   ├── pozar_ex12_2.s2p
    │   ├── pozar_ex12_3.s2p
    │   ├── pozar_ex12_4.s2p
    │   ├── pozar_ex12_5.s2p
    │   └── bfp420.s2p                  # Transistor SiGe thực tế có khối Noise
    ├── src/                            # Toàn bộ mã nguồn tự viết (100% Pure Python)
    │   ├── core/                       # Lõi toán học vi ba
    │   │   ├── sfg_mason.py            # Thuật toán Mason SFG tự động
    │   │   ├── power_gains.py          # Tính GT, GA, G, GTU, U
    │   │   ├── stability.py            # K, Delta, Mu, Circles (CS, RS, CL, RL)
    │   │   ├── circles.py              # Vòng tròn Gain (GS, GL, GA) & Noise (F)
    │   │   ├── matching.py             # Tổng hợp L-section (LC) & Stubs vi dải
    │   │   └── multistage.py           # HƯỚNG MỞ RỘNG A: Khuếch đại 2 tầng liên tầng
    │   ├── io/                         # Xử lý file
    │   │   └── s2p_parser.py           # Parser chuẩn Touchstone .s2p + Noise block
    │   └── viz/                        # Trực quan hóa
    │       ├── smith_chart.py          # Engine vẽ đồ thị Smith tự dựng bằng Matplotlib
    │       └── plotters.py             # Vẽ đè các vòng tròn, đáp ứng tần số S(f), K(f)
    ├── tests/                          # Bộ kiểm thử đối chuẩn với Pozar & scikit-rf
    │   ├── test_s2p_parser.py
    │   ├── test_mason_sfg.py
    │   ├── test_pozar_12_2.py
    │   ├── test_pozar_12_3.py
    │   ├── test_pozar_12_4.py
    │   ├── test_pozar_12_5.py
    │   ├── test_bfp420_design.py
    │   └── test_multistage.py
    ├── docs/                           # Tài liệu & Báo cáo
    │   ├── PROGRESS.md                 # Nhật ký tiến độ theo từng mốc ngày
    │   └── report_ktsct_detai9.md      # Bản thảo báo cáo kỹ thuật <= 25 trang
    ├── app.py                          # Giao diện Web App tương tác (Streamlit)
    └── README.md                       # Hướng dẫn chạy 1 dòng lệnh & Demo
```

---

## 4. QUY TRÌNH KIỂM CHỨNG & TIÊU CHÍ NGHIỆM THU (DOD - DEFINITION OF DONE)

Một tính năng được coi là hoàn thành khi và chỉ khi:
1. Thuật toán chạy ổn định không phụ thuộc thư viện ngoài (`scikit-rf`).
2. Có file unit test tương ứng trong `Project/tests/`.
3. Toàn bộ `pytest Project/tests/` vượt qua 100% với sai số đối chuẩn $< 0.1\%$.
4. Hiển thị trực quan chính xác trên đồ thị Smith và Web App Streamlit.
5. Cập nhật trạng thái vào `Project/docs/PROGRESS.md`.
