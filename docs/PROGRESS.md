# NHẬT KÝ TIẾN ĐỘ DỰ ÁN BTL KỸ THUẬT SIÊU CAO TẦN (ĐỀ TÀI SỐ 9)
**Hạn chót hoàn thành:** 23/11/2026 | **Hình thức:** Solo 1 Thành viên + Web App + Hướng A (Khuếch đại Ghép tầng)

---

## BẢNG TIẾN ĐỘ THEO LỘ TRÌNH 7 NGÀY NƯỚC RÚT

| Ngày | Mục tiêu công việc chính | Trạng thái | Ghi chú & Sản phẩm đầu ra |
| :---: | :--- | :---: | :--- |
| **16/11** | Thiết lập môi trường, cấu trúc chuẩn, chuẩn hóa Agent Skills & Bộ nạp `s2p_parser.py` | 🟢 Đã hoàn thành | Đã dọn dẹp thư mục, cấu hình skills, cài đặt thư viện (`numpy`, `scipy`, `matplotlib`, `skrf`, `streamlit`, `pytest`). Viết xong `s2p_parser.py` chuẩn Touchstone + Noise Block. |
| **17/11** | Thuật toán Quy tắc Mason SFG & Tính toán 4 loại Độ lợi ($G_T, G_A, G, G_{TU}, U$) | 🟢 Đã hoàn thành | Hoàn thành `src/core/sfg_mason.py` & `src/core/power_gains.py`. Đối chiếu chuẩn xác với Pozar. |
| **18/11** | Module Phân tích Ổn định ($K, \Delta, \mu$), Vòng tròn Stability, Gain & Noise Circles | 🟢 Đã hoàn thành | Hoàn thành `src/core/stability.py` & `src/core/circles.py`. Pass testcase Ví dụ 12.2, 12.4, 12.5. |
| **19/11** | Mạch Phối hợp Trở kháng (L-section & Stub) + Pass 4 Testcase Pozar (12.2 - 12.5) | 🟢 Đã hoàn thành | Hoàn thành `src/core/matching.py`. Tổng hợp Single-stub open/short & L-section, pass Ví dụ 12.3. |
| **20/11** | Khảo sát Transistor thực tế BFP420 & Thiết kế Khuếch đại 2 Tầng (Hướng mở rộng A) | 🟢 Đã hoàn thành | Hoàn thành `src/core/multistage.py`. Tính hệ số nhiễu tầng Friis và phối hợp liên tầng. |
| **21/11** | Xây dựng Giao diện Web App Tương tác bằng Streamlit (`app.py`) | 🟢 Đã hoàn thành | Hoàn thiện Web App với Smith Chart tương tác tại `Project/app.py`. |
| **22/11** | Nâng cấp Bộ Công cụ CAD Vạn năng (Universal CAD Studio) & Hoàn thiện Báo cáo | 🟢 Đã hoàn thành | Triển khai `RFDevice` nhập tay tùy biến, Ổn định hóa điện trở `stabilization.py`, Vòng tròn song hướng `circles.py`, Tổng hợp vi dải ra milimet `microstrip.py`, Ghép tầng $N$ transistor. Pass **27/27 tests (100% GREEN)**. |
| **23/11** | Đóng gói mã nguồn, diễn tập Demo, chuẩn bị Slide thuyết trình & Nghiệm thu | 🟡 Đang chuẩn bị | Đã hoàn tất 100% tính năng kỹ thuật, sẵn sàng nghiệm thu và thuyết trình. |

---

## LOG CHI TIẾT CÁC CÔNG VIỆC ĐÃ HOÀN THÀNH

### [2026-11-29] Kiểm Thử Độc Lập, Chuẩn Hóa Flow Thiết Kế 4 Bước & Vá Lỗi Toàn Diện (Từ gốc `77d44e7`)
- [x] **Tái cấu trúc luồng UX/UI 4 bước nhân quả (`app.py`):**
  - Rút gọn Sidebar chỉ còn **Bước 0** (Nạp linh kiện `.s2p`/Preset/Nhập tay & chọn tần số $f_0$ + hộp tóm tắt cấu hình đang chạy), đưa các quyết định thiết kế về đúng vị trí theo trình tự kỹ sư vi ba.
  - **Tab 1:** Hiển thị bảng `[S]` & Noise đầu vào, bảng Ổn định đầy đủ ($K, |\Delta|, \mu, \mu', C_S/R_S, C_L/R_L$), hệ số $U$ kèm gợi ý & công tắc chọn Song hướng / Đơn hướng, bỏ nhãn `"Steps A → D"` chuyển thành trình tự các bước thực hiện tường minh (bổ sung $L_1 L_2$ và $a_1/b_S$).
  - **Tab 2:** Bổ sung `suggest_tradeoff_candidates()` trong `src/core/matching.py` đề xuất **dải phương án đánh đổi khả thi (Pareto)** dạng bảng để người dùng chủ động chọn phương án; đồ thị Smith kép mặc định **hiển thị đầy đủ tất cả các họ vòng tròn** (Ổn định có `PathPatch` rỗng ruột đúng hướng, Độ lợi nhiều mức, Nhiễu nhiều mức + $C_F$, Đẳng VSWR) kèm **nhãn thông số ghi trực tiếp ngay trên từng vòng tròn** (`smith_chart.py`, `plotters.py`).
  - **Tab 3:** Cho chọn kiểu mạch (Single-Stub Open/Short hoặc L-Section LC kèm chọn Nghiệm 1/2) & phiến đế ngay trong tab, hiển thị $Z_0$ động và **vẽ trực tiếp sơ đồ mạch phối hợp** (`create_matching_schematic_figure()` theo mẫu Pozar Fig. 12.22b).
  - **Tab 4:** Chạy trực tiếp `qucsator_rf` ngay trên Web cho **cả Single-Stub (Open/Short) lẫn L-Section (LC)** (fallback sạch về Python ABCD nếu thiếu Qucs-S), bổ sung bảng đối chiếu sai số tại $f_0$, xuất chuẩn `.sch` / `.net` cho cả 2 kiểu mạch (đã kiểm chứng sạch lỗi qua CLI `qucs-s -n`) và xuất `.s2p` toàn mạch đủ góc pha thật.
- [x] **Vá toàn bộ lỗi lõi phát hiện tại `77d44e7`:**
  - Sửa crash thiếu `TouchstoneData` (`app.py`) và bổ sung `RFDevice.get_noise_at_freq()` (`src/core/device.py`).
  - Sửa 3 lỗi toán học trong `synthesize_l_section()` (`src/core/matching.py`: Pozar Eq. 5.3a `- R_L**2`, $L/C \ge 0$, biên $R_L = Z_0$) và bỏ heuristic đảo $L \leftrightarrow C$ trong `run_l_section_cosim()` (`src/core/cosim.py`).
  - Sửa `TouchstoneParser.freq_unit` & tự động nhận diện khối Noise Touchstone 1.1 (`src/io/s2p_parser.py`); tổng quát hóa `compute_graph_determinant()` ($k$ vòng bất kỳ, `sfg_mason.py`); thêm fallback $|\Gamma_{\text{in/out}}|<1$ khi $R_{S/L}=\infty$ (`stability.py`).
- [x] **Kiểm chứng độc lập (`tests/test_independent_audit.py`) & Bộ test cứng đa tần (`tests/test_textbook_benchmarks_strict.py`):**
  - Viết test cứng theo đúng TDD (RED $\to$ GREEN) khóa chặt thông số sách Pozar Ví dụ 12.2, 12.3 (3–5 GHz, BW 1 dB $\approx 2.5\%$, kiểm tra ổn định tại 3 GHz), 12.4 (3–5 GHz, thiết kế 11 dB, RL $\approx 5\text{ dB}$, BW $\pm 1\text{ dB} \approx 25\%$), 12.5 (4 GHz & dây chêm Hình 12.9b), slide EE5013 (`hxtr6102.s2p`), và `bfp420.s2p` (0.5–6.0 GHz).
  - Nâng cấp toàn bộ nội suy đa tần sang **tọa độ cực (Polar: $|S|$ + pha liên tục `unwrap`)** trong `cosim.py`, `state.py`, `device.py`, giảm sai lệch toàn dải 3–5 GHz giữa Python ABCD và Qucs-S từ **0.368 dB xuống $< 0.0001\text{ dB}$**.
  - Bổ sung `verify_broadband_stability()` (`cosim.py`) và tùy chọn giới hạn dải quét trong dải đo `.s2p` trên Tab 4 (`app.py`).
- [x] **Khớp tuyệt đối 4 bài toán sách Pozar (Ex 12.2–12.5) & Nâng cấp Đồ thị Smith (`plan_fix_problem_conditions.md`):**
  - Bổ sung `design_for_specified_gain()` (`matching.py`) & chế độ `Thiết kế theo Độ lợi chỉ định (Specified Gain)` trong `dag_engine.py` và Tab 2 (`app.py`), chọn điểm tối thiểu phản xạ ($|C| - R$) đạt đúng cấu hình Pozar Ex 12.4 ($G_S=2\text{ dB}, G_L\approx 1\text{ dB}, \text{BW } \pm 1\text{ dB} \approx 25\%, \text{RL}_{\text{in}} \approx 5\text{ dB}$).
  - Tách biệt rạch ròi **giả định thiết kế đơn hướng** ($S_{12}=0$ dùng cho vòng tròn và chọn $\Gamma_S, \Gamma_L$) khỏi **mô phỏng vật lý song hướng** ($S_{12}\neq 0$ thật của linh kiện dùng cho Mason SFG và ABCD/Qucs-S Co-Sim ở Tab 4), tái hiện chính xác sai lệch $G_{TU} = 8.53\text{ dB}$ vs $G_T = 8.36\text{ dB}$ trong Pozar Ex 12.5.
  - Bổ sung `RFDevice.from_manual_table()` (`device.py`) hỗ trợ bảng nhập tay đa tần (`st.data_editor`) & đơn vị nhiễu $R_N$ ($\Omega$) hoặc $r_n$ (chuẩn hóa); bổ sung bảng ổn định đa tần ở Tab 1 và `calculate_cosim_bandwidth_and_rl()` (`RL_in`, `RL_out`, `BW 1-dB`, `BW ±1 dB`) ở Tab 4.
  - Bổ sung `create_single_smith_chart_figure()` (gộp 1 mặt phẳng chuẩn Pozar) + chuyển đổi qua lại `1 Đồ thị gộp ↔ 2 Đồ thị tách`, điều khiển `Zoom In / Zoom Out (0.5× – 5.0×)` & `Tâm phóng to` thuần `numpy`/`matplotlib` (`smith_chart.py`, `plotters.py`, `app.py`).
  - Triển khai bộ định tuyến nhãn bằng đường kẻ dẫn chống chồng lấn (`add_callout()`, `_score_callout_candidate()` trong `smith_chart.py`), chống trùng nhãn cho điểm đang chọn và tách màu `VSWR_in` / `VSWR_out` (`plotters.py`, `app.py`), kèm test TDD kiểm tra pixel bounding-box giao cắt $= 0$.
- [x] **Ghi chú đối chiếu mạch phối hợp với sách (đưa vào báo cáo, KHÔNG chỉnh code):**
  - Ex 12.4 (Fig 12.8b): sách `d1/l1=0.179λ/0.100λ`, `d2/l2=0.045λ/0.432λ`; app `0.1811λ/0.0986λ`, `0.2596λ/0.0694λ`.
  - Nguyên nhân ngõ ra: bài stub có 2 nghiệm (`d=0.2604λ,l=0.0666λ` và `d=0.0452λ,l=0.4334λ`), cả hai đều cho đúng $\Gamma_L=0.217\angle70^\circ$ (kiểm chứng ABCD). App chọn nghiệm stub ngắn nhất, sách chọn nghiệm kia (giả thuyết: ưu tiên băng rộng, chưa đo).
  - Ngõ vào lệch ~0.002λ do sách đọc đồ thị Smith ($\Gamma_S=0.333\angle120^\circ$) so với app ($0.336\angle120^\circ$).
  - Ex 12.5 (Fig 12.9b): khớp sách (`0.226/0.144/0.250/0.136`) khi dùng điểm thiết kế của sách.
- [x] **Loại bỏ dữ liệu ngoài sách (`bfp420.s2p`, `hxtr6102.s2p`) khỏi preset & bộ test:** chỉ giữ 4 bộ dữ liệu chuẩn Pozar Ví dụ 12.2–12.5 + chế độ tải `.s2p` / nhập tay `[S]`.
  - Pass **67/67 Unit Tests (100% GREEN)** bao gồm AST check 0 import `skrf`, đối chiếu `scikit-rf` & `qucsator_rf`, `qucs-s -n` (Single-Stub & L-Section `.sch`), bộ test cứng 4 ví dụ Pozar, kiểm chứng không chồng nhãn Smith, định dạng công thức KaTeX chuẩn trên UI, và test headless `AppTest` đầy đủ mọi luồng mới.

### [2026-11-29] Tái Cấu Trúc Luồng Cốt Lõi (Nhánh `dev`) & Kiểm Chứng Qucs-S
- [x] **Backup Git (`release` & `dev`):** Khởi tạo Git tại `Project/` (ignore `.refs/` và `/*.pdf`), push nhánh gốc `release` lên `https://github.com/lvhkirito/microwave_design.git` và tách nhánh `dev`.
- [x] **Hoàn thiện Mô hình I/O Cốt Lõi (Phương án 1 - Tạm ẩn phần mở rộng khỏi UI chính):**
  - Hợp nhất tầng `src/pipeline/` (`state.py` với nội suy tần số, `watchdog.py`, `dag_engine.py`) điều phối thuần `src/core/`.
  - Bổ sung `get_sfg_mason_breakdown()` (Steps A $\to$ D) vào `src/core/sfg_mason.py` và `calculate_unilateral_transducer_gain()` vào `src/core/power_gains.py`.
  - Bổ sung **Vòng tròn đẳng VSWR (`calculate_vswr_circle`, `calculate_input_output_vswr`)** vào `src/core/circles.py`.
  - Sửa lỗi dấu điện dẫn stub ngắn mạch (`short` stub) và bổ sung **Bộ tối ưu Cách A (Gain–Noise–VSWR)** `optimize_gain_noise_vswr_tradeoff()` hỗ trợ cả **Song hướng / Đơn hướng** và **Chọn tay $(\Gamma_S, \Gamma_L)$** trong `src/core/matching.py`.
  - Xây dựng `src/core/cosim.py`: Co-simulation ABCD hỗ trợ đầy đủ **Single-stub Open/Short & L-section LC**, tích hợp trình xuất netlist/sơ đồ Qucs-S (`.net`, `.sch`), xuất `.s2p` và chạy kiểm chứng trực tiếp qua `qucsator_rf`.
  - Bổ sung `data/hxtr6102.s2p` giữ song song cùng `data/bfp420.s2p` và `pozar_ex12_2..5.s2p`.
  - Nâng cấp `src/viz/smith_chart.py`, `src/viz/plotters.py` và `app.py` (4 Tabs cốt lõi).
- [x] **Kiểm chứng:** Pass **42/42 Unit Tests (100% GREEN)** bao gồm cả đối chiếu `qucsator_rf` (sai lệch $< 0.05\text{ dB}$ với ABCD Python tại Pozar 12.3).

### [2026-11-23] Hiệu Chỉnh Chuẩn Xác 100% Bộ Thông Số Pozar 12.2 - 12.5 & Khắc Phục Inotify Queue
Bám sát đề bài gốc sách Pozar 4th Edition (trích xuất trực tiếp từ textbook PDF và hình ảnh đề bài):
- [x] **Hiệu chỉnh Ví dụ 12.2 (Triquint GaN HEMT 1.9 GHz):**
  - Cập nhật file `data/pozar_ex12_2.s2p` với thông số $S_{11}=0.869\angle-159^\circ, S_{12}=0.031\angle-9^\circ, S_{21}=4.250\angle 61^\circ, S_{22}=0.507\angle-117^\circ$.
  - Kiểm chuẩn chính xác: $|\Delta| = 0.3362, K = 0.3826 < 1$ (Potentially Unstable), $\mu = 0.6780 < 1$, $C_L = 1.59\angle 132^\circ, R_L = 0.915, C_S = 1.09\angle 162^\circ, R_S = 0.205$.
- [x] **Hiệu chỉnh Ví dụ 12.3 (GaAs MESFET 3, 4, 5 GHz):**
  - Cập nhật file `data/pozar_ex12_3.s2p` đủ 3 tần số. Kiểm chuẩn $K_{3\text{GHz}}=0.77 < 1, K_{4\text{GHz}}=1.19 > 1, K_{5\text{GHz}}=1.53 > 1$, phối hợp liên hợp 4 GHz đạt $G_{T,\max}=16.7\text{ dB}$, dây chêm $d_1=0.120\lambda, l_1=0.206\lambda, d_2=0.206\lambda, l_2=0.206\lambda$.
- [x] **Khớp nối Ví dụ 12.4 & 12.5:**
  - Ví dụ 12.4 (Unilateral 3-5 GHz, $G=11\text{ dB}$), Ví dụ 12.5 (LNA Noise Circles $F=2.0\text{ dB}, G_S=1.7\text{ dB}, G_T=8.37\text{ dB}$).
- [x] **Khắc phục lỗi Inotify Queue Overflow:**
  - Tạo cấu hình `Project/.streamlit/config.toml` (`fileWatcherType = "poll"`, `runOnSave = false`) triệt tiêu đệ quy inotify watchdog.
  - Cập nhật `.vscode/settings.json` loại trừ `Project/.refs/**`.
- [x] Toàn bộ **27/27 Unit Tests PASS 100%** trong $0.38\text{s}$.

### [2026-11-22] Nâng Cấp Toàn Diện Thành Bộ Công Cụ CAD Vi Ba Vạn Năng (Universal CAD Studio)
Bám sát yêu cầu mở rộng của người dùng: **Không giới hạn trong 4 ví dụ Pozar cụ thể mà xây dựng bộ công cụ linh hoạt cho bất kỳ bài toán/linh kiện nào**:

- [x] **Task 1 - Module Linh Kiện Vạn Năng (`src/core/device.py`):**
  - Tạo lớp đối tượng `RFDevice` cho phép: Tải file `.s2p` HOẶC người dùng gõ tay trực tiếp mọi thông số từ đề bài/datasheet (hỗ trợ mọi định dạng MA, DB, RI, chuẩn trở kháng $Z_0$ bất kỳ $50\,\Omega, 75\,\Omega, \dots$).
  - Tích hợp bộ nội suy tham số $S(f)$ và tạp âm Noise parameters tự do theo dải tần.
  - Kiểm thử: [tests/test_device_model.py](file:///home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/tests/test_device_model.py) (3 tests passed).

- [x] **Task 2 - Bộ Ổn Định Hóa Điện Trở Chủ Động (`src/core/stabilization.py`):**
  - Giải quyết bài toán linh kiện thực tế chỉ ổn định có điều kiện ($K < 1$, ví dụ BFP420 tại $2.4\text{ GHz}$ có $K = 0.942$).
  - Thuật toán tự động tính toán điện trở thuần $R$ theo 4 cấu hình (Series in, Shunt in, Series out, Shunt out) để đưa $K \ge K_{\text{target}}$ (1.05 - 1.20) với mức suy hao độ lợi $\Delta G$ nhỏ nhất.
  - Tự động chuyển đổi qua lại giữa ma trận $S \leftrightarrow Z \leftrightarrow Y$.
  - Kiểm thử: [tests/test_stabilization.py](file:///home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/tests/test_stabilization.py) (2 tests passed).

- [x] **Task 3 - Vòng Tròn Đẳng Độ Lợi Song Hướng Bilateral Circles (`src/core/circles.py`):**
  - Bổ sung công thức giải tích chuẩn xác khi có hồi tiếp ngược $S_{12} \neq 0$:
    - Vòng tròn độ lợi vận hành $G_p = \text{const}$ trên mặt phẳng tải $\Gamma_L$.
    - Vòng tròn độ lợi khả dụng $G_a = \text{const}$ trên mặt phẳng nguồn $\Gamma_S$.
  - Kiểm thử: [tests/test_bilateral_circles.py](file:///home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/tests/test_bilateral_circles.py) (2 tests passed, sai số $< 0.05\text{ dB}$).

- [x] **Task 4 - Bộ Tính Toán Kích Thước Hình Học Đường Vi Dải Milimet (`src/core/microstrip.py`):**
  - Chuyển đổi chiều dài điện $d/\lambda, l/\lambda$ thành kích thước gia công thực tế trên bo mạch.
  - Hỗ trợ các phiến điện môi tiêu chuẩn: FR-4 ($\varepsilon_r=4.4, h=1.6\text{ mm}$), Rogers RO4003C ($\varepsilon_r=3.55, h=0.813\text{ mm}$), Rogers RO4350B, hoặc nhập tùy biến.
  - Áp dụng phương trình Wheeler / Hammerstad tính chính xác bề rộng đường truyền $W$ (mm), hằng số điện môi hiệu dụng $\varepsilon_{\text{eff}}$, bước sóng dẫn truyền $\lambda_g$ (mm), và chiều dài $d, l$ (mm).
  - Kiểm thử: [tests/test_microstrip.py](file:///home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/tests/test_microstrip.py) (2 tests passed).

- [x] **Task 5 - Ghép Tầng Tổng Quát $N$ Transistor (`src/core/multistage.py`):**
  - Mở rộng kiến trúc cho $N$ tầng tùy ý ($N \ge 2$: LNA $\to$ Driver $\to$ Power Amplifier).
  - Tính toán hệ số tạp âm Friis $N$ tầng và phân tích % ngân sách tạp âm (Noise budget) của từng tầng.
  - Tự động tổng hợp $N-1$ mạng phối hợp liên tầng L-C.
  - Kiểm thử: [tests/test_n_stage_cascade.py](file:///home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/tests/test_n_stage_cascade.py) (2 tests passed).

- [x] **Task 6 - Nâng Cấp Web App Streamlit Studio 6 Không Gian Làm Việc (`app.py`):**
  - Giao diện CAD tương tác thời gian thực:
    - *Workspace 1 - Tham số S & SFG Mason:* Hỗ trợ tải file .s2p hoặc nhập tay trực tiếp từ datasheet.
    - *Workspace 2 - Phân tích Ổn định & Ổn định hóa Điện trở:* Đồng hồ đo $K, \mu$ và thanh trượt tối ưu hóa $R$ khi $K < 1$.
    - *Workspace 3 - Smith Chart Gain/Noise Studio:* Tương tác chọn $(\Gamma_S, \Gamma_L)$ với live metrics $G_T, G_A, G, F, \text{VSWR}$.
    - *Workspace 4 - Mạch Phối Hợp & Vi Dải mm:* Xuất bảng kích thước hình học $W, L$ (mm) gia công mạch in.
    - *Workspace 5 - Ghép Tầng Đa Transistor:* Ghép $N$ tầng với biểu đồ ngân sách tạp âm.
    - *Workspace 6 - Xuất Báo Cáo & Netlist:* Bảng thông số kỹ thuật tóm tắt và nút tải file báo cáo.

---

### [2026-11-16] Khởi động Dự án & Kiểm Chuẩn Số Học Cơ Bản
- [x] Hoàn thành phân lập không gian thư mục: `Bai_giang/`, `BT/`, `Project/`.
- [x] Viết bộ parser Touchstone `s2p_parser.py`, lõi Mason `sfg_mason.py`, `power_gains.py`, `stability.py`, `circles.py`, `matching.py`, `multistage.py`.
- [x] Vượt qua 16 testcase ban đầu đối chuẩn sách Pozar Ví dụ 12.2, 12.3, 12.4, 12.5 và transistor BFP420.
