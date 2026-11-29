# Microwave Amplifier Design Toolbox on Smith Chart (Đề tài 9)
### Bài Tập Lớn Môn Kỹ Thuật Siêu Cao Tần (2026) - Đề tài số 9

**Tác giả:** Lê Vĩnh Hưng (MSSV: 2010305)  
**Lead RF Orchestrator:** Antigravity (Google DeepMind)  
**Kiến trúc:** 100% Pure Python, NumPy, SciPy & Matplotlib (Không dùng bất kỳ thư viện vi ba ngoài nào cho thuật toán lõi)  
**Nền tảng giao diện:** Streamlit Interactive Web Application (Universal CAD Workbench - 6 Workspaces)  

---

## 🚀 Hướng Dẫn Khởi Chạy 1 Dòng Lệnh

### 1. Khởi chạy Giao diện Web App tương tác (Streamlit)
```bash
streamlit run /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/app.py
```
*Truy cập trình duyệt tại:* `http://localhost:8501`

### 2. Chạy toàn bộ Bộ kiểm thử TDD Đối chuẩn (27 Unit Tests - 100% Pass)
```bash
PYTHONPATH=/home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project pytest /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/tests
```

---

## 📂 Cấu Trúc Dự Án Chuẩn Mực

```
Project/
├── app.py                        # Giao diện Web App tương tác 6 Workspaces (Streamlit)
├── requirements.txt              # Danh mục thư viện Python
├── data/                         # Dữ liệu Touchstone .s2p chuẩn hóa
│   ├── pozar_ex12_2.s2p          # Khảo sát ổn định Triquint GaN HEMT 1.9 GHz (K < 1)
│   ├── pozar_ex12_3.s2p          # Phối hợp liên hợp đồng thời GaAs MESFET 3-5 GHz
│   ├── pozar_ex12_4.s2p          # Khuếch đại đơn hướng 3-5 GHz (S12 = 0)
│   ├── pozar_ex12_5.s2p          # Khuếch đại LNA có tham số nhiễu 4 GHz
│   └── bfp420.s2p                # Infineon SiGe HBT quét dải rộng 0.5 - 6 GHz
├── src/                          # Toàn bộ mã nguồn tự viết (100% Pure Python & NumPy)
│   ├── io/
│   │   └── s2p_parser.py         # Bộ bóc tách file Touchstone .s2p & khối Noise
│   ├── core/
│   │   ├── device.py             # Lớp RFDevice: Nhập tay MA/DB/RI hoặc nạp file .s2p, nội suy tần số
│   │   ├── sfg_mason.py          # Thuật toán đồ thị dòng tín hiệu SFG & quy tắc Mason giải tích
│   │   ├── power_gains.py        # Tính GT, GA, G, GTU, U và giới hạn sai số
│   │   ├── stability.py          # Rollett K, Delta, Mu, Mu', Vòng tròn ổn định CS, CL
│   │   ├── stabilization.py      # Ổn định hóa điện trở cho K < 1 (Series/Shunt In/Out, chuyển S <-> Z <-> Y)
│   │   ├── circles.py            # Vòng tròn đẳng Gain (Unilateral & Bilateral) và đẳng Noise
│   │   ├── matching.py           # Phối hợp liên hợp đồng thời, Single-stub & L-section LC
│   │   ├── microstrip.py         # Tổng hợp kích thước vi dải W, L (mm) Wheeler & Hammerstad
│   │   └── multistage.py         # Mở rộng A: Ghép N tầng, Friis Noise Budget & Mạng liên tầng
│   └── viz/
│       ├── smith_chart.py        # Engine vẽ đồ thị Smith tự dựng bằng Matplotlib
│       └── plotters.py           # Xuất hình 2 đồ thị Smith song song & đáp ứng tần số
├── tests/                        # Bộ kiểm thử đối chuẩn với Pozar và scikit-rf (27 Tests)
│   ├── test_s2p_parser.py        # Kiểm thử bộ nạp .s2p và khối Noise (4 tests)
│   ├── test_device_model.py      # Kiểm thử RFDevice nạp file, nhập tay, nội suy (3 tests)
│   ├── test_mason_sfg.py         # Kiểm thử rút gọn Mason SFG (3 tests)
│   ├── test_pozar_12_2.py        # Đối chuẩn Ví dụ 12.2 Pozar (1 test)
│   ├── test_pozar_12_3.py        # Đối chuẩn Ví dụ 12.3 Pozar (1 test)
│   ├── test_pozar_12_4.py        # Đối chuẩn Ví dụ 12.4 Pozar (1 test)
│   ├── test_pozar_12_5.py        # Đối chuẩn Ví dụ 12.5 Pozar (1 test)
│   ├── test_stabilization.py     # Kiểm thử ổn định hóa điện trở (2 tests)
│   ├── test_bilateral_circles.py # Kiểm thử vòng tròn độ lợi song hướng (2 tests)
│   ├── test_microstrip.py        # Kiểm thử tổng hợp vi dải ra milimet (2 tests)
│   ├── test_bfp420_design.py     # Thiết kế thực tế trên SiGe HBT BFP420 2.4 GHz (2 tests)
│   ├── test_multistage.py        # Kiểm thử ghép tầng 2 transistor & Friis (3 tests)
│   └── test_n_stage_cascade.py   # Kiểm thử ghép tổng quát N tầng & Noise Budget (2 tests)
└── docs/
    ├── PROGRESS.md               # Nhật ký tiến độ hoàn thành chi tiết
    └── report_ktsct_detai9.md    # Báo cáo kỹ thuật toàn văn (<= 25 trang)
```

---

## 🎯 Các Tính Năng Nổi Bật (Universal CAD Studio)

1. **Bộ nạp & Nhập liệu Vạn năng (`RFDevice`):** Hỗ trợ nạp file `.s2p` bất kỳ HOẶC gõ tay trực tiếp tham số $S$ từ datasheet/đề bài (các định dạng MA, DB, RI, trở kháng chuẩn $Z_0$ tùy biến), tích hợp nội suy đa thức theo dải tần số.
2. **Rút gọn SFG Mason tự động:** Tính giải tích chính xác $\Gamma_{\text{in}}, \Gamma_{\text{out}}, b_2/b_S, \Delta_{\text{SFG}}$ từ đồ thị dòng tín hiệu 6 nút.
3. **Phân tích Ổn định & Ổn định hóa Điện trở Chủ động:**
   - Đồng hồ đo Rollett $K$, $\Delta$, Edwards-Sinsky $\mu, \mu'$, tự động vẽ và tô bóng miền bất ổn định trên đồ thị Smith.
   - Khi linh kiện ổn định có điều kiện ($K < 1$, ví dụ BFP420 tại $2.4\text{ GHz}$ có $K=0.942$), thuật toán tự động tính toán điện trở thuần $R$ theo 4 topo (Series/Shunt In/Out) để đưa $K \ge 1.10$ với mức phạt độ lợi $\Delta G$ nhỏ nhất.
4. **Vòng tròn Đẳng Độ lợi Đơn hướng & Song hướng (Bilateral):**
   - Vẽ vòng tròn độ lợi $G_S, G_L$ cho trường hợp đơn hướng ($S_{12} = 0$).
   - Vẽ vòng tròn độ lợi vận hành $G_p = \text{const}$ (trên mặt phẳng $\Gamma_L$) và độ lợi khả dụng $G_a = \text{const}$ (trên mặt phẳng $\Gamma_S$) chính xác khi có hồi tiếp $S_{12} \neq 0$.
   - Vẽ vòng tròn đẳng tạp âm $F = \text{const}$ phục vụ thiết kế LNA tối ưu.
5. **Tổng hợp Mạch Vi Dải ra Kích thước Cơ khí Milimet:**
   - Tự động chuyển đổi $d/\lambda, l/\lambda$ của dây chêm vi dải sang kích thước thực tế ($W_{\text{phys}}, d_{\text{phys}}, l_{\text{phys}}$ tính bằng mm) trên các vật liệu bo mạch tiêu chuẩn (FR-4, Rogers RO4003C, RO4350B) theo công thức Wheeler & Hammerstad.
   - Hỗ trợ mạng L-section LC tập trung (8 cấu hình).
6. **Hướng mở rộng sáng tạo A (Ghép chuỗi $N$ Transistor):**
   - Đánh giá hệ thức tạp âm Friis $N$ tầng và định lượng % ngân sách tạp âm (Noise budget) từng tầng.
   - Tự động tổng hợp mạng phối hợp liên tầng (Interstage Matching) dùng tụ DC-block và cuộn cảm bù điện dung.
7. **Độ chính xác số học tuyệt đối:** Toàn bộ 27/27 testcase TDD đều vượt qua kiểm chuẩn so với Pozar và `scikit-rf` với sai số $< 0.1\%$.
