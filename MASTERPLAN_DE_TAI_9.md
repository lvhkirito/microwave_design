# MASTER PLAN: BÀI TẬP LỚN KỸ THUẬT SIÊU CAO TẦN
## ĐỀ TÀI SỐ 9: ĐỒ THỊ DÒNG TÍN HIỆU, QUY TẮC MASON VÀ BỘ CÔNG CỤ THIẾT KẾ KHUẾCH ĐẠI TRÊN ĐỒ THỊ SMITH

---

> [!IMPORTANT]
> **Mục tiêu tối thượng của Master Plan:** Đạt điểm tối đa (A+ / 10.0) dựa trên 5 tiêu chí đánh giá chính thức của môn học:
> 1. **Mức độ hoàn thiện thiết kế, mô hình, chương trình, mô phỏng (30%):** Thuật toán tự viết từ đầu (from scratch), hoạt động chính xác, giao diện trực quan, code sạch và có thể tái hiện 100%.
> 2. **Phân tích lý thuyết, tính toán ban đầu (20%):** Diễn giải toán học chặt chẽ, chứng minh công thức từ Đồ thị dòng tín hiệu (SFG) / quy tắc Mason đến các vòng tròn trên đồ thị Smith.
> 3. **Báo cáo và trình bày (20%):** Báo cáo khoa học không quá 25 trang, đồ họa kỹ thuật chuẩn vector, bảng biểu chỉ tiêu so sánh rõ ràng, slide thuyết trình chuyên nghiệp.
> 4. **Sáng tạo, mở rộng đề tài (20%):** Thiết kế khuếch đại 2 tầng có phối hợp liên tầng, ổn định hóa băng rộng, phân tích dung sai Monte-Carlo và kiểm chứng mô phỏng mạch vi dải (Microstrip Layout / Co-simulation).
> 5. **Thực hiện đề tài độ sâu & khối lượng công việc (10%):** Tự động hóa toàn chu trình từ file `.s2p` thô đến sơ đồ nguyên lý mạch phối hợp thực tế.

---

## 1. TỔNG QUAN ĐỀ TÀI VÀ PHẠM VI DỰ ÁN

### 1.1. Phạm vi cốt lõi (Core Scope)
* **Bộ giải đồ thị dòng tín hiệu (SFG Engine):** Tự động xây dựng đồ thị dòng tín hiệu từ mạng 2-port nối nguồn và tải; áp dụng thuật toán quy tắc Mason (tìm đường tiến $P_k$, các vòng lặp đơn $L_i$, các cặp vòng lặp không chạm nhau $L_j L_k$, tính định thức $\Delta$) để trích xuất biểu thức giải tích của $\Gamma_{\text{in}}$, $\Gamma_{\text{out}}$, $b_2/b_s$ và 4 loại hệ số độ lợi ($G_T, G_A, G, G_{TU}$).
* **Module Phân tích Ổn định (Stability Analysis):**
  * Tính toán hệ số ổn định Rollett ($K$), định thức $\Delta$, và hệ số bổ trợ $\mu$ (Edwards-Sinsky).
  * Tính tọa độ tâm và bán kính vòng tròn ổn định ngõ vào/nguồn ($C_S, R_S$) và ngõ ra/tải ($C_L, R_L$).
  * Thuật toán xác định miền ổn định (kiểm tra điều kiện gốc tọa độ $\Gamma=0$).
* **Engine Đồ thị Smith Tự Dựng (Custom Smith Chart Engine):**
  * Tự vẽ lưới đồ thị Smith bằng `matplotlib` (vòng tròn $r = \text{const}$, cung tròn $x = \text{const}$, thang đo chuẩn). Không dùng ảnh tĩnh hay thư viện đen.
  * Vẽ đè các vòng tròn ổn định, vòng tròn đẳng độ lợi (Gain circles: $G_S, G_L$ đơn hướng hoặc song hướng), vòng tròn đẳng hệ số nhiễu (Noise circles: $F$).
* **Công cụ Đánh đổi Thiết kế (Trade-off Optimization Tool):**
  * Cho phép người dùng trực tiếp chọn hoặc tự động quét tìm điểm $(\Gamma_S, \Gamma_L)$ tối ưu theo tiêu chí đánh đổi: Độ lợi cực đại vs. Hệ số nhiễu tối thiểu vs. Phối hợp trở kháng (VSWR vào/ra $\le 1.5$ hoặc $2.0$).
* **Bộ Tổng hợp Mạch Phối hợp Trở kháng (Matching Network Synthesis):**
  * Tự động tổng hợp mạch phần tử tập trung (L-section: 8 cấu hình LC).
  * Tự động tổng hợp mạch phần tử phân bố vi dải (Single-stub tuner: đường truyền chính dài $d$, dây chêm hở mạch / ngắn mạch dài $l$).
* **Bộ Đối chuẩn & Kiểm chứng (Benchmarking Suite):**
  * Đối chiếu tự động với **4 bài toán mẫu trong Pozar (Chương 12): Ví dụ 12.2, 12.3, 12.4, 12.5**.
  * Chạy trên file `.s2p` thực tế của transistor RF công nghiệp (ví dụ: Infineon BFP420 hoặc Avago/Broadcom ATF-34143 có kèm khối Noise parameters).
  * Đối chiếu độ chính xác với thư viện tham chiếu độc lập `scikit-rf` (sai số yêu cầu $< 0.1\%$).

### 1.2. Phạm vi Mở rộng (Bonus / Extension Scope - 20% điểm)
1. **Thiết kế Khuếch đại Hai Tầng (2-Stage Cascade Amplifier):**
   * Tầng 1: Tối ưu hệ số nhiễu thấp (LNA).
   * Tầng 2: Tối ưu độ lợi cao (High Gain).
   * Tổng hợp mạng phối hợp liên tầng (Interstage matching network).
2. **Ổn định hóa Băng Rộng (Broadband Resistive Stabilization):**
   * Thêm mạng điện trở suy hao song song/nối tiếp ở ngõ vào/ra để đưa $K > 1$ trên toàn dải tần từ $100\text{ MHz}$ đến $10\text{ GHz}$.
3. **Phân tích Dung sai Monte-Carlo & Độ nhạy:**
   * Khảo sát ảnh hưởng của sai số linh kiện thực tế (tụ, cuộn cảm $\pm 5\%$, độ dày đế, hằng số điện môi $\varepsilon_r \pm 2\%$) lên độ lợi và độ ổn định.
4. **Kiểm chứng Mô phỏng Sau Thiết Kế (Microstrip Layout & ADS/Qucs-S Verification):**
   * Chuyển đổi tham số $d, l$ sang kích thước vật lý $(W, L)$ trên đế FR-4 / Rogers RO4003C.
   * Xuất netlist hoặc schematic mô phỏng trên ADS/Qucs-S để chứng minh tính khả thi vật lý.

---

## 2. KIẾN TRÚC PHẦN MỀM VÀ CẤU TRÚC MÃ NGUỒN

Ứng dụng được tổ chức dạng Python Package mô-đun hóa cao, phân tách rõ ràng giữa **Thuật toán lõi (Core Backend)**, **Mô hình tính toán (RF Engine)**, **Giao diện/Trực quan hóa (Visualization/UI)** và **Bộ kiểm thử (Testsuite)**.

```
Project/
│
├── .refs/                              # Mã nguồn mở tham chiếu giải thuật vi ba
├── AGENTS.md                           # Ràng buộc kỹ thuật & quy tắc điều phối
├── requirements.txt                    # Danh mục thư viện Python
├── app.py                              # Giao diện Web App tương tác (Streamlit)
├── README.md                           # Hướng dẫn chạy 1 dòng lệnh & Demo
│
├── data/                               # Dữ liệu Touchstone .s2p và cấu hình
│   ├── bfp420.s2p                      # Transistor Infineon BFP420 (có Noise)
│   ├── atf34143.s2p                    # Transistor Avago ATF-34143 (có Noise)
│   ├── pozar_ex12_2.s2p
│   ├── pozar_ex12_3.s2p
│   ├── pozar_ex12_4.s2p
│   └── pozar_ex12_5.s2p
│
├── src/                                # Toàn bộ mã nguồn tự viết (100% Pure Python)
│   ├── core/                           # Lõi toán học vi ba
│   │   ├── __init__.py
│   │   ├── sfg_mason.py                # Thuật toán rút gọn SFG & Mason's Rule tự viết
│   │   ├── power_gains.py              # Tính GT, GA, G, GTU, Unilateral metric U
│   │   ├── stability.py                # K, Delta, Mu, tính tâm/bán kính CS, RS, CL, RL
│   │   ├── circles.py                  # Vòng tròn đẳng độ lợi (GS, GL, GA) & đẳng nhiễu (F)
│   │   ├── matching.py                 # Tổng hợp L-section (LC) và Microstrip Stubs (d, l)
│   │   └── multistage.py               # HƯỚNG MỞ RỘNG A: Khuếch đại 2 tầng & liên tầng
│   ├── io/                             # Xử lý tệp
│   │   ├── __init__.py
│   │   └── s2p_parser.py               # Parser file .s2p (RI, MA, DB) + Noise block
│   └── viz/                            # Trực quan hóa
│       ├── __init__.py
│       ├── smith_chart.py              # Engine vẽ đồ thị Smith tự dựng bằng Matplotlib
│       └── plotters.py                 # Vẽ đè Stability, Gain, Noise circles, Trade-off point
│
├── tests/                              # KIỂM CHỨNG ĐỘC LẬP & TỰ ĐỘNG HÓA
│   ├── __init__.py
│   ├── test_s2p_parser.py              # Kiểm thử bộ đọc Touchstone .s2p
│   ├── test_mason_sfg.py               # Kiểm thử rút gọn SFG bằng Mason
│   ├── test_pozar_12_2.py              # Test case Pozar Ví dụ 12.2 (Stability)
│   ├── test_pozar_12_3.py              # Test case Pozar Ví dụ 12.3 (Conjugate Match)
│   ├── test_pozar_12_4.py              # Test case Pozar Ví dụ 12.4 (Unilateral Gain)
│   ├── test_pozar_12_5.py              # Test case Pozar Ví dụ 12.5 (LNA Noise/Gain)
│   ├── test_bfp420_design.py           # Test case transistor thực tế BFP420
│   └── test_multistage.py              # Test case khuếch đại 2 tầng
│
└── docs/                               # TÀI LIỆU & BÁO CÁO (< 25 trang)
    ├── PROGRESS.md                     # Nhật ký tiến độ theo từng ngày nước rút
    └── report_ktsct_detai9.md          # Bản thảo báo cáo kỹ thuật <= 25 trang
```

---

## 3. PHÂN CÔNG TRÁCH NHIỆM VÀ NHIỆM VỤ CHI TIẾT (WBS)

Đề tài có thể triển khai hoàn hảo cho nhóm **2 thành viên** (như trong hướng dẫn hiện có) hoặc **3 thành viên** (theo quy định tối đa của BTL). Dưới đây là phương án phân công chi tiết cho cả hai trường hợp:

### Phương án A: Nhóm 2 Thành viên (Khuyến nghị chuẩn)
* **Thành viên 1: Lõi Thuật toán, SFG & Toán học Vi ba (Backend / Algorithms)**
  1. *Nhiệm vụ 1.1 (Quy tắc Mason & SFG):* Lập trình thuật toán rút gọn đồ thị dòng tín hiệu tự động bằng quy tắc Mason để tính toán tự động hệ số phản xạ vào $\Gamma_{\text{in}}$, hệ số phản xạ ra $\Gamma_{\text{out}}$ và các hàm truyền đạt $b_2/b_s$.
  2. *Nhiệm vụ 1.2 (Tính toán Độ lợi Công suất):* Cài đặt các hàm tính 4 loại độ lợi: $G_T$, $G_A$, $G$, và $G_{TU}$ kèm hệ số phẩm chất đơn hướng $U$.
  3. *Nhiệm vụ 1.3 (Phân tích Ổn định & Vòng tròn Ổn định):* Cài đặt tiêu chuẩn Rollett ($K-\Delta$) và $\mu$-factor; lập trình tính tọa độ tâm và bán kính vòng tròn ổn định nguồn ($C_S, R_S$) và vòng tròn ổn định tải ($C_L, R_L$).
  4. *Nhiệm vụ 1.4 (Vòng tròn Độ Lợi & Vòng tròn Nhiễu):* Cài đặt công thức tính tâm và bán kính các vòng tròn đẳng độ lợi ($G_S, G_L, G_T$) và vòng tròn đẳng hệ số nhiễu ($C_F, R_F$) từ 4 tham số nhiễu ($F_{\min}, \Gamma_{\text{opt}}, r_n$).
  5. *Nhiệm vụ 1.5 (Tổng hợp Phối hợp Trở kháng):* Viết thuật toán giải điều kiện phối hợp liên hợp đồng thời ($\Gamma_{S,\text{opt}}, \Gamma_{L,\text{opt}}$ khi $K > 1$) và module tự động tính thông số mạch chữ L (L-section: tụ $C$, cuộn cảm $L$) hoặc đoạn dây chêm (Single stub tuner).
  6. *Nhiệm vụ 1.6 (Phần mở rộng):* Phối hợp liên tầng khuếch đại 2 tầng.

* **Thành viên 2: Xử lý Dữ liệu, Đồ thị Smith & Kiểm chứng Hệ thống (Data, Visualization & Verification)**
  1. *Nhiệm vụ 2.1 (Parser file Touchstone .s2p):* Xây dựng module đọc/ghi file S2P hoàn chỉnh (hỗ trợ các định dạng RI, MA, DB; trích xuất ma trận S theo tần số và bóc tách khối 4 tham số nhiễu ở cuối file).
  2. *Nhiệm vụ 2.2 (Engine Đồ thị Smith Tự Dựng):* Lập trình engine vẽ đồ thị Smith chuẩn bằng Matplotlib (tự động vẽ lưới các vòng tròn điện trở thuần $r = \text{const}$, cung tròn điện kháng $x = \text{const}$, thang đo hệ số phản xạ).
  3. *Nhiệm vụ 2.3 (Trực quan hóa & Giao diện Đánh đổi):* Vẽ đè đồng thời các Vòng tròn Ổn định, Vòng tròn Đẳng Độ Lợi và Vòng tròn Đẳng Nhiễu lên đồ thị Smith. Tạo giao diện tương tác cho phép chọn điểm $\Gamma_S, \Gamma_L$ và cập nhật thời gian thực các chỉ số đánh đổi ($G, F, \text{VSWR}$).
  4. *Nhiệm vụ 2.4 (Bộ Kiểm thử & Đối chuẩn):* Chạy kiểm chứng toàn diện 4 bài toán mẫu trong sách Pozar (Ví dụ 12.2, 12.3, 12.4, 12.5) và chạy trên dữ liệu transistor thực tế (Infineon BFP420 hoặc Avago ATF-34143); đối chiếu sai số với thư viện `scikit-rf`.
  5. *Nhiệm vụ 2.5 (Phần mở rộng):* Phân tích dung sai Monte Carlo & vẽ đáp ứng tần số dải rộng.

### Phương án B: Nhóm 3 Thành viên (Nếu nhóm có 3 người)
1. **Thành viên 1 (Lead Algorithm & RF Math):** Parser Touchstone, Thuật toán Mason SFG, Phân tích ổn định ($K, \Delta, \mu$), Vòng tròn độ lợi, Vòng tròn nhiễu và Module phối hợp liên hợp đồng thời.
2. **Thành viên 2 (Visualization, UI & Smith Engine):** Engine đồ thị Smith vector, công cụ vẽ các vòng tròn lên Smith Chart, giao diện tương tác (Streamlit App) hỗ trợ thao tác kéo thả hoặc chọn tham số đánh đổi $G - F - \text{VSWR}$, xuất sơ đồ mạch matching.
3. **Thành viên 3 (Verification, Benchmark, Extensions & Microstrip Layout):** Bộ testcase tự động kiểm chứng 4 ví dụ Pozar; đối chuẩn scikit-rf; thực hiện phần mở rộng (Khuếch đại 2 tầng, Phân tích Monte-Carlo, Ổn định hóa băng rộng) và thiết kế/mô phỏng Layout vi dải trên ADS/Qucs-S.

---

## 4. BỘ ĐỐI CHUẨN KIỂM CHỨNG CHI TIẾT (POZAR BENCHMARKS)

Mục tiêu kiểm chứng là sai khác số học giữa công cụ tự viết với lý thuyết và bài tập sách Pozar phải **dưới 0.1%**.

| Ví dụ trong Pozar | Tần số & Loại Transistor | Thông số S & Nhiễu | Giá trị Lý thuyết / Mục tiêu đối chiếu | Tiêu chí nghiệm thu (Pass Criteria) |
|---|---|---|---|---|
| **Ví dụ 12.2**<br>*(Khảo sát ổn định)* | $4\text{ GHz}$<br>GaAs FET<br>$Z_0 = 50\ \Omega$ | $S_{11}=0.72\angle-116^\circ$<br>$S_{21}=2.60\angle 76^\circ$<br>$S_{12}=0.03\angle 57^\circ$<br>$S_{22}=0.73\angle-54^\circ$ | • $\Delta = 0.488\angle-162^\circ$<br>• $K = 1.195 > 1$ và $|\Delta| = 0.488 < 1 \implies$ Ổn định vô điều kiện.<br>• Tải: $C_L = 1.18\angle 84^\circ$, $R_L = 0.275$<br>• Nguồn: $C_S = 1.34\angle 141^\circ$, $R_S = 0.280$ | Sai số $|K| < 10^{-4}$<br>Tọa độ tâm sai lệch $< 0.005$<br>Vẽ đúng vùng ổn định chứa tâm Smith. |
| **Ví dụ 12.3**<br>*(Độ lợi cực đại - Conjugate)* | $4\text{ GHz}$<br>GaAs FET<br>$Z_0 = 50\ \Omega$ | $S_{11}=0.60\angle-160^\circ$<br>$S_{21}=2.50\angle 30^\circ$<br>$S_{12}=0.045\angle 16^\circ$<br>$S_{22}=0.50\angle-90^\circ$ | • $K = 1.04 > 1, |\Delta| = 0.21 < 1$<br>• $\Gamma_{S,\text{opt}} = 0.872\angle 123^\circ$<br>• $\Gamma_{L,\text{opt}} = 0.824\angle 77^\circ$<br>• $G_{T,\max} = 13.7\text{ dB}$<br>• Mạch vi dải stub: $d_1, l_1, d_2, l_2$ | Sai số $G_{T,\max} < 0.05\text{ dB}$<br>$\Gamma_{S,\text{opt}}, \Gamma_{L,\text{opt}}$ sai lệch $< 0.002$<br>Stub lengths khớp lý thuyết. |
| **Ví dụ 12.4**<br>*(Độ lợi chỉ định - Unilateral)* | $4\text{ GHz}$<br>FET (giả thiết $S_{12}=0$)<br>Yêu cầu: $G_S=1\text{ dB}$, $G_L=2\text{ dB}$ | $S_{11}=0.60\angle-160^\circ$<br>$S_{21}=2.50\angle 30^\circ$<br>$S_{12}=0$<br>$S_{22}=0.50\angle-90^\circ$ | • $G_0 = 7.96\text{ dB}, G_{S,\max}=1.94\text{ dB}, G_{L,\max}=1.25\text{ dB}$<br>• $G_{\text{total}} = 10.96\text{ dB}$<br>• Vòng $G_S=1\text{ dB}$: $C_{gS} = 0.52\angle 160^\circ, R_{gS} = 0.30$<br>• Vòng $G_L=2\text{ dB}$: $C_{gL} = 0.44\angle 90^\circ, R_{gL} = 0.44$ | Tọa độ tâm & bán kính khớp hoàn toàn số Pozar.<br>Tự động đề xuất điểm $\Gamma_S, \Gamma_L$ nằm trên vòng tròn. |
| **Ví dụ 12.5**<br>*(LNA Đánh đổi Độ lợi - Nhiễu)* | $4\text{ GHz}$<br>GaAs FET có tham số nhiễu | $S_{11}=0.60\angle-60^\circ$<br>$S_{21}=1.90\angle 100^\circ$<br>$S_{12}=0.05\angle 26^\circ$<br>$S_{22}=0.50\angle-60^\circ$<br>$F_{\min}=1.6\text{ dB}, \Gamma_{\text{opt}}=0.62\angle 100^\circ, R_n=20\ \Omega$ | • Vòng tròn $F = 1.7\text{ dB}, 1.8\text{ dB}$<br>• Vòng tròn $G_A = 8\text{ dB}, 9\text{ dB}$<br>• Đánh đổi chọn: $\Gamma_S = 0.50\angle 110^\circ \implies F = 1.7\text{ dB}, G_A = 8.3\text{ dB}$<br>• Tải liên hợp: $\Gamma_L = \Gamma_{\text{out}}^* = 0.59\angle 72^\circ$ | Hiển thị đồng thời cả vòng tròn $F$ và $G_A$ trên đồ thị Smith.<br>Tính đúng $F$ và $G_A$ tại điểm chọn. |
| **Transistor thực tế**<br>*(Infineon BFP420)* | $100\text{ MHz} - 10\text{ GHz}$<br>Dữ liệu file `.s2p` đo thực | Bóc tách từ file `bfp420.s2p` gồm $S$-matrix theo tần số và 4 Noise params ($F_{\min}, \Gamma_{\text{opt}}, r_n$) | • Quét $K(f), \mu(f)$ xác định dải tần ổn định.<br>• Thiết kế mạch LNA tại $2.4\text{ GHz}$ hoặc $5.8\text{ GHz}$.<br>• Tổng hợp mạch phối hợp microstrip và đối chuẩn scikit-rf. | Toàn chu trình tự động hóa không can thiệp thủ công. |

---

## 5. LỘ TRÌNH THỰC HIỆN CHI TIẾT 10 TUẦN (TUẦN 4 ĐẾN TUẦN 15)

* **Tuần 4 (Khởi động & Nền tảng Toán học):**
  * Đọc kỹ Pozar mục 4.5 (SFG) và chương 12 (Amplifier Design), tài liệu Gonzalez và bài giảng EE5013 Chapter 4.
  * Thiết lập GitHub Repository của nhóm, cấu trúc thư mục, môi trường ảo Python (`venv`, `pytest`).
  * *Nộp báo cáo tuần 4:* Đề cương chi tiết và kế hoạch phân công công việc.
* **Tuần 5 (Parser Dữ liệu & SFG Engine):**
  * TV1: Viết module `sfg_mason.py` thực hiện đại số nút, phát hiện vòng khép kín và áp dụng công thức Mason tổng quát để tự động suy ra $\Gamma_{\text{in}}, \Gamma_{\text{out}}, b_2/b_s$.
  * TV2: Viết `touchstone_parser.py` bóc tách dữ liệu S-parameter (tần số, độ lớn/pha, thực/ảo) và Noise parameters ($F_{\min}, |\Gamma_{\text{opt}}|, \angle\Gamma_{\text{opt}}, r_n$).
  * *Nộp báo cáo tuần 5:* Demo chạy parser đọc đúng 4 ví dụ và kiểm chứng rút gọn SFG.
* **Tuần 6 (Độ lợi & Ổn định):**
  * TV1: Cài đặt các hàm tính $G_T, G_A, G, G_{TU}$, chỉ số đơn hướng $U$. Cài đặt tiêu chuẩn Rollett ($K, \Delta$) và $\mu$-factor. Tính tâm và bán kính vòng tròn ổn định $C_S, R_S, C_L, R_L$.
  * TV2: Xây dựng `smith_chart_engine.py` vẽ hệ tọa độ Smith chuẩn vector bằng Matplotlib.
  * *Nộp báo cáo tuần 6:* Kết quả tính $K, \Delta$ và hình vẽ vòng tròn ổn định ví dụ 12.2 trên Smith Chart tự dựng.
* **Tuần 7 (Vòng tròn Độ lợi, Vòng tròn Nhiễu & Trade-off):**
  * TV1: Viết module tính các vòng tròn $G_S, G_L$ (unilateral) và $G_A, G$ (bilateral); vòng tròn đẳng hệ số nhiễu $F$. Viết hàm giải đồng thời liên hợp $\Gamma_{S,\text{opt}}, \Gamma_{L,\text{opt}}$ khi $K > 1$.
  * TV2: Vẽ đè các vòng tròn lên đồ thị Smith. Tạo cơ chế tương tác chọn điểm $\Gamma_S, \Gamma_L$ và cập nhật tức thời $(G, F, \text{VSWR}_{\text{in}}, \text{VSWR}_{\text{out}})$.
  * *Nộp báo cáo tuần 7:* Kết quả ví dụ 12.4 (Gain circles) và ví dụ 12.5 (Noise circles vs Available gain).
* **Tuần 8 (Tổng hợp Mạch Phối Hợp Trở Kháng):**
  * Cài đặt module `matching.py`:
    * Chuyển đổi trở kháng từ $\Gamma$: $Z = Z_0 \frac{1+\Gamma}{1-\Gamma}$.
    * Mạch phần tử tập trung chữ L (8 trường hợp tụ/cuộn nối tiếp - song song).
    * Mạch vi dải dây chêm đơn (Single stub tuner: tính khoảng cách $d$ và chiều dài stub $l$ cho cả stub hở mạch và ngắn mạch).
  * *Nộp báo cáo tuần 8:* Minh họa sơ đồ matching cho ví dụ 12.3 và 12.5.
* **Tuần 9 (Kiểm chứng Tự động hóa & Đối chuẩn scikit-rf):**
  * Xây dựng bộ testcase Pytest tự động chạy 4 ví dụ 12.2, 12.3, 12.4, 12.5. Lập bảng so sánh đối đầu giữa: *Tính tay lý thuyết Pozar* vs. *Chương trình tự viết* vs. *Thư viện scikit-rf*.
  * Kiểm tra sai số: bảo đảm mọi thông số đều khớp dưới $0.1\%$.
  * *Nộp báo cáo tuần 9:* Bảng tổng hợp đối chuẩn và độ tin cậy của mã nguồn.
* **Tuần 10 (Ứng dụng Transistor Thực tế BFP420):**
  * Đưa file `bfp420.s2p` vào hệ thống.
  * Khảo sát độ ổn định $K(f)$ từ $100\text{ MHz}$ đến $10\text{ GHz}$. Nhận xét dải tần ổn định vô điều kiện và dải tần tiềm ẩn tự kích.
  * Thiết kế hoàn chỉnh một bộ khuếch đại LNA tại $2.4\text{ GHz}$ (băng tần ISM / WiFi / Bluetooth) hoặc $5.8\text{ GHz}$: chọn điểm đánh đổi, tổng hợp mạch matching vi dải.
  * *Nộp báo cáo tuần 10:* Thiết kế hoàn thiện cho transistor thương mại.
* **Tuần 11 (Thực hiện Nội dung Mở rộng - Sáng tạo 20%):**
  * Ghép tầng khuếch đại 2 tầng: tầng 1 dùng BFP420 tối ưu nhiễu, tầng 2 tối ưu độ lợi; thiết kế mạng phối hợp liên tầng (inter-stage matching).
  * Thực hiện phân tích Monte-Carlo đánh giá ảnh hưởng của dung sai linh kiện.
  * (Tùy chọn nâng cao): Chuyển thông số sang mạch vi dải trên đế Rogers RO4003C ($\varepsilon_r = 3.55, h = 0.813\text{ mm}$), xuất sơ đồ layout và kiểm chứng trên ADS hoặc Qucs-S.
  * *Nộp báo cáo tuần 11:* Kết quả mô phỏng mở rộng và phân tích nâng cao.
* **Tuần 12 (Hoàn thiện Giao diện & Đóng gói Phần mềm):**
  * Tích hợp thành ứng dụng hoàn chỉnh có Web UI (Streamlit) hoặc GUI: cho phép người dùng upload file `.s2p`, chọn tần số, hiển thị đồ thị Smith tương tác, điều chỉnh thanh trượt trade-off và bấm nút xuất schematic mạch matching kèm thông số linh kiện.
  * Đóng gói mã nguồn, viết file `README.md` hướng dẫn cài đặt và chạy thử 1 dòng lệnh.
* **Tuần 13 (Soạn thảo Báo cáo Kỹ thuật Chuẩn mực):**
  * Viết báo cáo khoa học không quá 25 trang (không kể phụ lục) theo đúng quy định.
  * Trích dẫn tài nguyên, nguồn số liệu, bảng phân công nhiệm vụ đóng góp phần trăm của từng thành viên.
  * Soát lỗi chính tả, định dạng công thức KaTeX/LaTeX, hình vẽ vector sắc nét.
* **Tuần 14 - 15 (Bảo vệ Đề tài & Thuyết trình):**
  * Chuẩn bị slide thuyết trình (15-20 slide súc tích, trực quan, video demo phần mềm).
  * Thuyết trình trước hội đồng và trả lời phản biện của Giảng viên.

---

## 6. KHUNG BÁO CÁO KỸ THUẬT (< 25 TRANG CHUẨN MỰC)

Theo quy định bắt buộc: **Báo cáo không quá 25 trang không kể phụ lục, trích dẫn đầy đủ nguồn hình vẽ và số liệu, ghi rõ phần việc của từng thành viên**. Bố cục bài báo cáo được thiết kế tối ưu hóa số trang như sau:

* **Trang bìa & Bảng phân công nhiệm vụ (1 trang):** Tên đề tài, thông tin sinh viên, bảng tỷ lệ đóng góp (%) và chữ ký xác nhận của từng thành viên.
* **Mục lục & Danh mục ký hiệu, từ viết tắt (1 trang).**
* **Chương 1: Giới thiệu & Cơ sở Lý thuyết (4 trang):**
  * Đồ thị dòng tín hiệu (SFG) và chứng minh công thức Mason.
  * Định nghĩa 4 loại độ lợi công suất ($G_T, G_A, G, G_{TU}$) và ý nghĩa vật lý.
  * Lý thuyết ổn định mạng 2-port: tiêu chuẩn Rollett $K-\Delta$, tiêu chuẩn $\mu$ và các vòng tròn ổn định.
  * Lý thuyết vòng tròn đẳng độ lợi và vòng tròn đẳng hệ số nhiễu.
* **Chương 2: Kiến trúc Thuật toán & Thiết kế Phần mềm (5 trang):**
  * Sơ đồ khối hoạt động toàn hệ thống (Data flow diagram).
  * Thuật toán bóc tách Touchstone và phân tích SFG tự động.
  * Thuật toán dựng đồ thị Smith thuần toán học và ánh xạ tọa độ phức $\Gamma \to (u, v)$.
  * Thuật toán tổng hợp mạch phối hợp trở kháng L-section và Single-stub.
* **Chương 3: Kiểm chứng Độc lập với Sách Pozar & scikit-rf (5 trang):**
  * Phân tích và đối chiếu chi tiết 4 ví dụ: 12.2, 12.3, 12.4, 12.5.
  * Bảng so sánh sai số định lượng (Lý thuyết Pozar vs Chương trình vs scikit-rf).
  * Đồ thị Smith đối chứng trực quan cho từng trường hợp.
* **Chương 4: Ứng dụng Thiết kế Khuếch đại Transistor Thực tế (4 trang):**
  * Lựa chọn linh kiện: Transistor Infineon BFP420 (SiGe RF BJT) tại $2.4\text{ GHz}$.
  * Khảo sát đáp ứng tần số, ổn định hóa, lựa chọn điểm làm việc đánh đổi $(G, F, \text{VSWR})$.
  * Thiết kế hoàn chỉnh mạch phối hợp ngõ vào và ngõ ra.
* **Chương 5: Nội dung Mở rộng & Sáng tạo (3 trang):**
  * Thiết kế khuếch đại 2 tầng ghép nối tiếp có phối hợp liên tầng.
  * Phân tích độ nhạy Monte-Carlo với dung sai linh kiện $\pm 5\%$.
  * Layout mạch vi dải trên đế Rogers RO4003C và kiểm chứng mô phỏng mạch.
* **Chương 6: Kết luận & Hướng phát triển (1 trang):** Tóm tắt kết quả đạt được, tự đánh giá mức độ hoàn thiện so với mục tiêu.
* **Tài liệu tham khảo (1 trang):** Chuẩn IEEE (Pozar, Gonzalez, Razavi, scikit-rf documentation).
* **Phụ lục (Không tính vào giới hạn 25 trang):** Toàn bộ mã nguồn Python lõi, hướng dẫn cài đặt và nhật ký chạy chương trình.

---

## 7. QUẢN LÝ RỦI RO VÀ GIẢI PHÁP PHÒNG NGỪA

| Rủi ro kỹ thuật / Tiến độ | Khả năng | Mức độ ảnh hưởng | Giải pháp kiểm soát và phòng ngừa |
|---|---|---|---|
| **Thuật toán Mason bị lặp vô hạn hoặc sót vòng** | Trung bình | Rất cao | Mạng 2-port khuếch đại có cấu trúc liên kết topo cố định gồm 4 nút chính ($a_1, b_1, a_2, b_2$) và 2 nút nguồn/tải. Xây dựng thuật toán DFS tìm chu trình trên đồ thị có hướng (Directed Graph) với số nút nhỏ ($N \le 6$) đảm bảo chạy tức thì, không bị sót vòng lặp không chạm nhau. |
| **Đồ thị Smith tự vẽ bị méo hoặc sai lệch tọa độ** | Trung bình | Cao | Sử dụng ánh xạ tọa độ toán học chuẩn: $\Gamma = u + jv$, vòng tròn điện trở $r$ có tâm $(r/(1+r), 0)$ bán kính $1/(1+r)$; cung điện kháng $x$ có tâm $(1, 1/x)$ bán kính $1/|x|$. Khóa tỷ lệ khung hình `ax.set_aspect('equal')` để đảm bảo đồ thị luôn tròn tuyệt đối. |
| **Dữ liệu Noise trong file .s2p bị parse sai định dạng** | Thấp | Cao | Viết parser tuân thủ nghiêm ngặt chuẩn kỹ thuật Touchstone v1.1 / v2.0. Tham chiếu trực tiếp cách đọc khối `! NOISE PARAMETERS` của `scikit-rf.Network` để đối chiếu kết quả bóc tách. |
| **Không đáp ứng kịp phần mở rộng do quá tải thời gian** | Trung bình | Trung bình | Ưu tiên hoàn thành 100% phần lõi (Core) và 4 ví dụ Pozar trước tuần 9. Phần mở rộng được thiết kế dạng module độc lập (chọn làm Monte Carlo trước vì dễ lập trình trong Python, sau đó đến khuếch đại 2 tầng). |
| **Báo cáo vượt quá giới hạn 25 trang** | Cao | Trung bình | Tuân thủ bố cục phân trang đã vạch sẵn ở Mục 6. Đưa phần code chi tiết, log số liệu dài và bảng dữ liệu tần số thô vào phần Phụ lục (Appendices). |

---

## 8. HÀNH ĐỘNG CẦN TRIỂN KHAI NGAY HÔM NAY (IMMEDIATE NEXT STEPS)

1. **Khởi tạo Repo & Cấu trúc thư mục:** Tạo thư mục dự án theo cấu trúc đã định nghĩa tại Mục 2.
2. **Cài đặt môi trường:** Tạo file `requirements.txt` (`numpy`, `scipy`, `matplotlib`, `scikit-rf`, `streamlit`, `pytest`) và kích hoạt virtual environment.
3. **Chuẩn bị Dữ liệu mẫu:** Tải và chuẩn bị sẵn 4 file `.s2p` mô phỏng cho 4 ví dụ của Pozar cùng file `bfp420.s2p` thực tế.
4. **Bắt đầu Sprint 1 (Tuần 4 - 5):**
   * TV1 bắt tay vào viết hàm giải thuật Mason và các công thức độ lợi $G_T, G_A, G$.
   * TV2 bắt tay vào xây dựng `touchstone_parser.py` và khung vẽ Smith Chart bằng Matplotlib.



---

# PHẦN BỔ SUNG & ĐIỀU CHỈNH ĐẶC TẢ CHI TIẾT
*(Cập nhật theo điều kiện thực tế: Solo 1 thành viên – Deadline 23/11 – Web App – Hướng mở rộng A)*

---

## 9. CHIẾN LƯỢC TẬN DỤNG NGUỒN MỞ & TĂNG TỐC TRIỂN KHAI (ACCELERATION STRATEGY)

Để đảm bảo hoàn thành dự án xuất sắc đúng hạn **23/11** bởi **01 thành viên duy nhất**, chúng ta áp dụng nguyên tắc kỹ nghệ phần mềm: **"Không tái phát minh bánh xe, tập trung năng lượng vào lõi toán học và yêu cầu cốt lõi của đề tài"**:

1. **Về Đồ thị Smith (Smith Chart Visualization):**
   * Thay vì vẽ thủ công từng đường cong nguyên thủy từ canvas trắng, chúng ta kế thừa hệ tọa độ Smith chuẩn từ mã nguồn mở Python (như `pysmithchart` hoặc projection `smith` của Matplotlib).
   * Tập trung code phần nghiệp vụ vi ba chuyên biệt: giải thuật vẽ vòng tròn ổn định, vòng tròn đẳng độ lợi (unilateral & bilateral), vòng tròn đẳng nhiễu, điểm chọn $(\Gamma_S, \Gamma_L)$ tương tác và quỹ đạo phối hợp trở kháng.
2. **Về Rút gọn Đồ thị dòng tín hiệu (SFG Mason's Rule):**
   * Mạng 2 cổng vi ba có topology xác định gồm các nút sóng tới/sóng phản xạ: $a_1, b_1, a_2, b_2$ cùng nguồn $b_s, \Gamma_S$ và tải $\Gamma_L$.
   * Xây dựng bộ giải Mason dựa trên thuật toán tìm chu trình đơn (elementary cycles) và đường tiến (forward paths), hoặc tham khảo cấu trúc giải tích của `signalflowgrapher` để tự động hóa hoàn toàn việc suy ra biểu thức giải tích của $\Gamma_{\text{in}}, \Gamma_{\text{out}}, b_2/b_s$.
3. **Về Kiểm chuẩn & Đối soát (Benchmarking):**
   * Sử dụng thư viện vi ba chuẩn mực `scikit-rf` làm nền tảng kiểm thử độc lập (ground truth). Viết các testcase tự động (Pytest) so sánh kết quả tính của thuật toán tự viết với `scikit-rf` và 4 bài tập sách Pozar. Nếu sai lệch $< 0.1\%$, hệ thống tự động đánh dấu PASS.

---

## 10. PHÂN TÍCH VÀ LỰA CHỌN TRANSISTOR THỰC TẾ (DATASHEET & S2P)

### 10.1. Mục đích sử dụng linh kiện trong đề tài
Trong Đề tài số 9 (thuộc **Nhóm A: Mô hình hóa và lập trình tính toán**), sinh viên **không phải mua linh kiện vật lý để hàn mạch**, mà nhiệm vụ là:
> *"Từ file S2P kèm tham số nhiễu của một transistor thực tế, chương trình tính các hệ số ổn định, vẽ các vòng tròn thiết kế, đề xuất hệ số phản xạ nguồn/tải và tổng hợp mạch phối hợp trở kháng."*

Dữ liệu đầu vào bắt buộc là **file Touchstone (.s2p)** chuẩn do nhà sản xuất phát hành (gồm bảng thông số ma trận $[S]$ theo dải tần và khối 4 tham số nhiễu `! NOISE PARAMETERS`: $F_{\min}, |\Gamma_{\text{opt}}|, \angle\Gamma_{\text{opt}}, r_n$).

### 10.2. So sánh Ưu - Nhược điểm giữa 2 dòng Transistor tiêu biểu

| Tiêu chí so sánh | **Infineon BFP420** *(Khuyên dùng số 1)* | **Avago / Broadcom ATF-34143** |
|---|---|---|
| **Công nghệ bán dẫn** | SiGe (Silicon-Germanium) Heterojunction Bipolar Transistor (HBT) | GaAs (Gallium Arsenide) Pseudomorphic HEMT (pHEMT) |
| **Ứng dụng chính** | Khuếch đại cao tần dải rộng, LNA thương mại, Wi-Fi 2.4 GHz, Bluetooth | LNA siêu nhiễu thấp (Ultra Low Noise), trạm thu GPS, vệ tinh, radar |
| **Đặc tính Nhiễu ($NF$)** | $NF \approx 1.1\text{ dB}$ tại $1.8 - 2.4\text{ GHz}$ *(Rất tốt)* | $NF \approx 0.5 - 0.7\text{ dB}$ tại $2\text{ GHz}$ *(Cực kỳ thấp)* |
| **Độ lợi công suất ($G$)** | $G \approx 15 - 17\text{ dB}$ tại $2.4\text{ GHz}$ | $G \approx 16 - 19\text{ dB}$ tại $2\text{ GHz}$ |
| **Độ ổn định ($K$-factor)** | Rất ổn định ở dải $1.5 - 3\text{ GHz}$, ít bị tự kích | Rất nhạy cảm, dễ bị mất ổn định ($K < 1$) ở tần số thấp $< 1\text{ GHz}$ |
| **Độ phức tạp phân cực** | **Rất dễ:** Phân cực đơn nguồn dương ($V_{CE} = 2\text{V}, I_C = 20\text{mA}$) | **Phức tạp hơn:** Cần phân cực tự động bằng điện trở Source hoặc nguồn âm Gate |
| **Chất lượng file .s2p** | File `.s2p` chính hãng Infineon rất sạch, đầy đủ tham số nhiễu chuẩn | File `.s2p` đầy đủ nhưng có nhiều file ứng với nhiều dòng $I_{DS}$ khác nhau |

> [!TIP]
> **Quyết định đề xuất:** Chọn **Infineon BFP420** tại tần số trung tâm $2.4\text{ GHz}$ (băng tần ISM / Wi-Fi). Đây là transistor kinh điển trong công nghiệp, mạch phân cực đơn giản, dữ liệu Touchstone sạch sẽ, kết quả mô phỏng tính toán ổn định và thể hiện rõ nét tính đánh đổi giữa Độ lợi và Hệ số nhiễu.

---

## 11. ĐẶC TẢ CHI TIẾT HƯỚNG MỞ RỘNG A: KHUẾCH ĐẠI 2 TẦNG & PHỐI HỢP LIÊN TẦNG

Để đạt trọn vẹn **20% điểm Sáng tạo & Mở rộng** của BTL, chúng ta triển khai **Bộ khuếch đại 2 tầng ghép chuỗi (Two-Stage Cascaded Amplifier)**:

```
[ Nguồn Z0=50Ω ] ---> [ Mạng Input Matching ] ---> [ TẦNG 1: LNA (BFP420) ] 
                     ---> [ Mạng Interstage Matching ] 
                     ---> [ TẦNG 2: High-Gain (BFP420) ] ---> [ Mạng Output Matching ] ---> [ Tải ZL=50Ω ]
```

### Nguyên lý thiết kế:
1. **Tầng 1 (Tối ưu Hệ số Nhiễu - Low Noise Stage):**
   * Chọn $\Gamma_{S1} = \Gamma_{\text{opt}}$ (hoặc điểm đánh đổi $F \approx 1.2\text{ dB}, G_{A1} \ge 12\text{ dB}$) để đè nén nhiễu toàn hệ thống.
   * Tính hệ số phản xạ ngõ ra của Tầng 1: $\Gamma_{\text{out1}} = S_{22}^{(1)} + \frac{S_{12}^{(1)}S_{21}^{(1)}\Gamma_{S1}}{1 - S_{11}^{(1)}\Gamma_{S1}}$.
2. **Tầng 2 (Tối ưu Độ Lợi Công Suất - High Gain Stage):**
   * Transistor tầng 2 được phối hợp ngõ ra để đạt độ lợi cực đại: chọn $\Gamma_{L2} = \Gamma_{\text{out2}}^*$.
   * Xác định hệ số phản xạ ngõ vào tối ưu cần nhìn thấy từ tầng 2: $\Gamma_{S2,\text{req}} = \Gamma_{\text{in2}}^* = \left(S_{11}^{(2)} + \frac{S_{12}^{(2)}S_{21}^{(2)}\Gamma_{L2}}{1 - S_{22}^{(2)}\Gamma_{L2}}\right)^*$.
3. **Mạng Phối Hợp Liên Tầng (Interstage Matching Network):**
   * Nhiệm vụ: Biến đổi trở kháng tương ứng từ $\Gamma_{\text{out1}}$ sang $\Gamma_{S2,\text{req}}$ (không qua $50\ \Omega$ trung gian để giảm kích thước và suy hao chèn).
   * Thuật toán: Dùng mạng chữ L tập trung hoặc đoạn dây vi dải + dây chêm.
4. **Hệ chỉ tiêu toàn hệ thống (Kiểm chứng qua công thức Friis):**
   * **Hệ số nhiễu tổng:** $F_{\text{total}} = F_1 + \frac{F_2 - 1}{G_{A1}}$. Vì $G_{A1} \ge 12\text{ dB} \approx 16$ lần, nhiễu của tầng 2 bị suy giảm mạnh, giúp $F_{\text{total}} \approx F_1$.
   * **Độ lợi tổng:** $G_{T,\text{total}}\ (\text{dB}) \approx G_{T1}\ (\text{dB}) + G_{T2}\ (\text{dB}) \approx 28 - 30\text{ dB}$.

---

## 12. LỘ TRÌNH NƯỚC RÚT 7 NGÀY (16/11 ĐẾN 23/11 HOÀN THÀNH TOÀN DIỆN)

Dự án được phân bổ khoa học cho 1 người thực hiện liên tục trong 7 ngày:

```
[16/11: Khởi tạo & Parser] ---> [17/11: Mason SFG & Gains] ---> [18/11: Stability & Circles]
       ---> [19/11: Matching & Pozar Tests] ---> [20/11: Real Transistor & 2 Tầng]
       ---> [21/11: Web App Streamlit] ---> [22/11: Báo cáo <25 trang] ---> [23/11: Nghiệm thu & Slide]
```

### Kế hoạch hành động từng ngày:

* **Ngày 1 (Thứ Hai - 16/11): Thiết lập Nền tảng & Parser Dữ liệu**
  * Thiết lập môi trường Python (`requirements.txt`: `numpy`, `scipy`, `matplotlib`, `streamlit`, `scikit-rf`, `pytest`).
  * Tích hợp module hiển thị đồ thị Smith vector bằng `matplotlib`.
  * Viết module `touchstone_parser.py`: đọc và bóc tách dữ liệu $[S]$ và khối `! NOISE PARAMETERS` cho 4 file Pozar và file `bfp420.s2p`.
* **Ngày 2 (Thứ Ba - 17/11): Thuật toán Rút gọn SFG (Mason's Rule) & Độ lợi**
  * Lập trình bộ giải Mason SFG: tự động tìm đường tiến, các vòng lặp, tính định thức $\Delta$ và suy ra công thức giải tích của $\Gamma_{\text{in}}, \Gamma_{\text{out}}, b_2/b_s$.
  * Lập trình các hàm tính 4 loại độ lợi: $G_T, G_A, G, G_{TU}$ và hệ số đơn hướng $U$.
* **Ngày 3 (Thứ Tư - 18/11): Độ Ổn Định, Vòng Tròn Độ Lợi & Vòng Tròn Nhiễu**
  * Lập trình tính toán $K, \Delta, \mu$.
  * Viết thuật toán tính tâm và bán kính vòng tròn ổn định ($C_S, R_S, C_L, R_L$), vòng tròn đẳng độ lợi ($C_g, R_g$) và vòng tròn đẳng nhiễu ($C_F, R_F$).
  * Vẽ đè các vòng tròn lên đồ thị Smith và tô màu phân biệt miền ổn định / không ổn định.
* **Ngày 4 (Thứ Năm - 19/11): Mạch Phối Hợp Trở Kháng & Kiểm Chứng 4 Ví Dụ Pozar**
  * Lập trình thuật toán tổng hợp mạng chữ L (8 cấu hình LC) và Single-stub tuner vi dải (dây chêm hở/ngắn mạch: $d, l$).
  * Viết bộ testcase tự động kiểm chứng 4 ví dụ trong Pozar:
    * *Ví dụ 12.2:* Khảo sát ổn định GaAs FET 4 GHz ($K = 1.195, |\Delta| = 0.488$).
    * *Ví dụ 12.3:* Phối hợp liên hợp đồng thời ($G_{T,\max} = 13.7\text{ dB}$).
    * *Ví dụ 12.4:* Độ lợi chỉ định $G_S=1\text{ dB}, G_L=2\text{ dB}$.
    * *Ví dụ 12.5:* Thiết kế LNA đánh đổi giữa $F=1.7\text{ dB}$ và $G_A=8.3\text{ dB}$.
  * Chạy testcase đối chuẩn với `scikit-rf`, đảm bảo sai số $< 0.1\%$.
* **Ngày 5 (Thứ Sáu - 20/11): Ứng Dụng Transistor Thực Tế & Thiết Kế Khuếch Đại 2 Tầng**
  * Đưa file `bfp420.s2p` vào công cụ: quét đáp ứng $K(f)$ từ $100\text{ MHz} - 10\text{ GHz}$, xác định điểm làm việc tại $2.4\text{ GHz}$.
  * Thực hiện thiết kế **Khuếch đại 2 tầng (Hướng mở rộng A)**:
    * Tầng 1: LNA tối ưu nhiễu.
    * Tầng 2: Khuếch đại độ lợi cao.
    * Tổng hợp mạng phối hợp liên tầng (Interstage matching).
    * Đánh giá hệ chỉ tiêu toàn hệ thống: $G_{\text{total}} \approx 28\text{ dB}, F_{\text{total}} \approx 1.2\text{ dB}$.
* **Ngày 6 (Thứ Bảy - 21/11): Hoàn Thiện Web App Tương Tác Bằng Streamlit**
  * Xây dựng giao diện Web App:
    * Khối tải file: Upload file `.s2p` bất kỳ.
    * Khối tham số: Chọn tần số làm việc, hiển thị ma trận S và tham số nhiễu.
    * Khối đồ thị Smith tương tác: Hiển thị vòng tròn ổn định, gain, noise; có thanh trượt kéo chọn $\Gamma_S, \Gamma_L$.
    * Khối kết quả: Bảng số liệu tức thời ($G_T, F, \text{VSWR}_{\text{in}}, \text{VSWR}_{\text{out}}$) và sơ đồ nguyên lý mạch matching xuất tự động.
* **Ngày 7 (Chủ Nhật - 22/11): Soạn Thảo Báo Cáo Kỹ Thuật (< 25 Trang)**
  * Soạn thảo báo cáo chuẩn mực khoa học (dưới 25 trang theo đúng quy định):
    * Trình bày lý thuyết toán học (Mason, Rollett, Friis).
    * Bảng đối chuẩn kết quả 4 ví dụ Pozar và scikit-rf.
    * Kết quả thiết kế transistor thực tế BFP420 và mạch khuếch đại 2 tầng.
    * Trích dẫn tài liệu tham khảo và phụ lục mã nguồn.
* **Ngày 8 (Thứ Hai - 23/11): Đóng Gói Sản Phẩm, Chuẩn Bị Slide & Hoàn Tất Dự Án**
  * Chuẩn bị Slide thuyết trình bảo vệ (15-20 slide súc tích, hình vẽ chất lượng cao).
  * Chạy thử nghiệm toàn bộ hệ thống (dry-run demo Web App).
  * Đóng gói mã nguồn sạch, file `README.md` hướng dẫn chạy 1 dòng lệnh.
  * Hoàn thành 100% dự án sẵn sàng nộp bài!
