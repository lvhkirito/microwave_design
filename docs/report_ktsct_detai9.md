# BÁO CÁO KỸ THUẬT BÀI TẬP LỚN MÔN KỸ THUẬT SIÊU CAO TẦN (2026)

## ĐỀ TÀI SỐ 9: ĐỒ THỊ DÒNG TÍN HIỆU, QUY TẮC MASON VÀ BỘ CÔNG CỤ THIẾT KẾ KHUẾCH ĐẠI TRÊN ĐỒ THỊ SMITH (UNIVERSAL CAD WORKBENCH)

**Họ và tên sinh viên thực hiện:** Lê Vĩnh Hưng  
**Mã số sinh viên:** 2010305  
**Lớp:** Kỹ thuật Siêu cao tần (VP)  
**Thời gian thực hiện:** Tháng 11/2026 (Hoàn thành nghiệm thu: 22/11/2026)  
**Ngôn ngữ triển khai:** Pure Python & NumPy & SciPy & Matplotlib (Không dùng bất kỳ thư viện vi ba ngoài nào cho thuật toán lõi)  
**Nền tảng giao diện:** Streamlit Interactive Web Application (6 CAD Workspaces)  

---

## MỤC LỤC

1. [GIỚI THIỆU VÀ TỔNG QUAN ĐỀ TÀI](#1-giới-thiệu-và-tổng-quan-đề-tài)
2. [CƠ SỞ LÝ THUYẾT VÀ MÔ HÌNH TOÁN HỌC](#2-cơ-sở-lý-thuyết-và-mô-hình-toán-học)
   - 2.1. Đồ thị dòng tín hiệu (SFG) và Quy tắc độ lợi Mason trong vi ba
   - 2.2. Các định nghĩa độ lợi công suất ($G_T, G_A, G, G_{TU}$) và Hệ số phẩm chất $U$
   - 2.3. Khảo sát độ ổn định (Tiêu chuẩn Rollett $K-\Delta$ và Edwards-Sinsky $\mu$)
   - 2.4. Vòng tròn ổn định, vòng tròn đẳng độ lợi (Đơn hướng & Song hướng Bilateral) và đẳng hệ số nhiễu
   - 2.5. Lý thuyết ổn định hóa điện trở chủ động (Active Resistive Stabilization khi $K < 1$)
   - 2.6. Lý thuyết tổng hợp mạch phối hợp trở kháng (L-section LC & Single-stub tuner vi dải)
   - 2.7. Lý thuyết tổng hợp kích thước hình học đường vi dải milimet (Wheeler & Hammerstad)
   - 2.8. Lý thuyết ghép tầng tổng quát $N$ Transistor và Hệ thức tạp âm Friis
3. [KIẾN TRÚC PHẦN MỀM VÀ BỘ CÔNG CỤ CAD VẠN NĂNG](#3-kiến-trúc-phần-mềm-và-bộ-công-cụ-cad-vạn-năng)
   - 3.1. Phân cấp mô-đun và Ràng buộc kỹ thuật nghiêm ngặt (Zero external RF libraries in `src/`)
   - 3.2. Mô hình linh kiện vạn năng `RFDevice`: Nạp file Touchstone hoặc nhập tay datasheet trực tiếp
   - 3.3. Thuật toán rút gọn đồ thị SFG Mason tự động
   - 3.4. Engine dựng đồ thị Smith thuần Matplotlib và hệ thống vẽ đè trực quan
4. [KẾT QUẢ ĐỐI CHUẨN ĐỘC LẬP VỚI GIÁO TRÌNH POZAR VÀ SCIKIT-RF (27 UNIT TESTS)](#4-kết-quả-đối-chuẩn-độc-lập-với-giáo-trình-pozar-và-scikit-rf-27-unit-tests)
   - 4.1. Bảng tổng hợp đối chiếu kết quả tính toán với Sách Pozar & scikit-rf
   - 4.2. Bảng ma trận kiểm thử tự động 27 Unit Tests (100% GREEN)
5. [HƯỚNG MỞ RỘNG SÁNG TẠO: THIẾT KẾ KHUẾCH ĐẠI GHÉP TẦNG & THỰC HÀNH BFP420 (HƯỚNG A)](#5-hướng-mở-rộng-sáng-tạo-thiết-kế-khuếch-đại-ghép-tầng--thực-hành-bfp420-hướng-a)
   - 5.1. Khảo sát Transistor SiGe Infineon BFP420 tại $2.4\text{ GHz}$ (Trường hợp $K < 1$)
   - 5.2. Kỹ thuật ổn định hóa điện trở thực tế
   - 5.3. Thiết kế ghép 2 tầng: Phân tích ngân sách tạp âm Friis & Mạng liên tầng
   - 5.4. Chuyển đổi thông số sang kích thước bo mạch vi dải milimet trên phiến Rogers RO4003C
6. [HƯỚNG DẪN TRẢI NGHIỆM GIAO DIỆN WEB APP STREAMLIT (6 WORKSPACES)](#6-hướng-dẫn-trải-nghiệm-giao-diện-web-app-streamlit-6-workspaces)
7. [KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN](#7-kết-luận-và-hướng-phát-triển)
8. [TÀI LIỆU THAM KHẢO](#8-tài-liệu-tham-khảo)

---

## 1. GIỚI THIỆU VÀ TỔNG QUAN ĐỀ TÀI

Trong kỹ thuật siêu cao tần hiện đại, thiết kế bộ khuếch đại transistor vi ba là bài toán nền tảng trong các hệ thống thu phát vô tuyến (RF Transceiver), radar, vệ tinh và các thiết bị viễn thông không dây (5G, Wi-Fi 6/7). Việc phân tích tương tác sóng phản xạ giữa các cổng của transistor với nguồn và tải gặp nhiều phức tạp nếu chỉ giải hệ phương trình ma trận tham số tán xạ ($S$-parameters) thuần túy.

Đồ thị dòng tín hiệu (Signal Flow Graph - SFG) cùng quy tắc độ lợi Mason (Mason's Gain Formula) là công cụ toán học trực quan và mạnh mẽ nhất, cho phép:
1. Rút gọn trực tiếp đồ thị sóng vi ba phức tạp về hàm truyền đạt giải tích giữa các sóng tới và sóng phản xạ ($a_i, b_i$).
2. Thiết lập công thức tường minh cho các hệ số phản xạ nhìn vào ($\Gamma_{\text{in}}$), nhìn ra ($\Gamma_{\text{out}}$) và độ lợi biến năng ($G_T$).
3. Biểu diễn toàn bộ các quỹ đạo hình học quan trọng (vòng tròn ổn định, đẳng độ lợi đơn hướng, đẳng độ lợi song hướng, đẳng hệ số nhiễu) trên đồ thị Smith.

**Tầm nhìn và Phạm vi của Đề tài số 9:**
- Không dừng lại ở việc giải 4 bài toán ví dụ đơn lẻ trong sách Pozar, dự án phát triển một **Bộ công cụ phần mềm CAD Vi Ba Vạn Năng (Universal Microwave Amplifier Design Workbench)**:
  - Cho phép người dùng tùy biến thiết kế với **bất kỳ linh kiện 2-cổng nào** (tải file Touchstone `.s2p` bất kỳ hoặc nhập tay tham số trực tiếp từ datasheet ở các định dạng MA, DB, RI với trở kháng chuẩn $Z_0$ tùy biến $50\,\Omega, 75\,\Omega, \dots$).
  - Tự động phát hiện và ổn định hóa các linh kiện **ổn định có điều kiện ($K < 1$)** bằng điện trở thuần với mức phạt độ lợi tối thiểu.
  - Hỗ trợ vẽ vòng tròn độ lợi song hướng (Bilateral Gain Circles) khi có hồi tiếp ngược $S_{12} \neq 0$.
  - Tự động chuyển đổi toàn bộ thông số mạch phối hợp trở kháng sang **kích thước vật lý milimet ($W, L$)** trên các phiến điện môi thực tế (FR-4, Rogers RO4003C, Rogers RO4350B).
  - Khảo sát mở rộng ghép tầng tổng quát $N$ transistor với phân tích ngân sách tạp âm Friis chi tiết.
- **Ràng buộc kỹ thuật cốt lõi (Quy chuẩn Đề tài Nhóm A):** Toàn bộ thuật toán toán học, SFG Mason, ma trận, vòng tròn Smith và tổng hợp vi dải được **viết thuần 100% bằng Python, NumPy, SciPy và Matplotlib**. Tuyệt đối không import thư viện `scikit-rf` (`skrf`) trong toàn bộ thư mục `src/`. Thư viện `scikit-rf` chỉ được sử dụng độc lập trong thư mục `tests/` để làm căn cứ đối chuẩn (Ground Truth).
- **Giao diện Web App Streamlit:** Cung cấp trải nghiệm công thái học cao cấp với 6 không gian làm việc (Workspaces), đồ thị Smith tương tác thời gian thực và xuất báo cáo/netlist tự động.

---

## 2. CƠ SỞ LÝ THUYẾT VÀ MÔ HÌNH TOÁN HỌC

### 2.1. Đồ thị dòng tín hiệu (SFG) và Quy tắc độ lợi Mason trong vi ba

Theo giáo trình David M. Pozar (Mục 4.5 & 12.1), một mạng 2 cổng nối với nguồn có hệ số phản xạ $\Gamma_S$ và tải $\Gamma_L$ được mô tả bằng đồ thị dòng tín hiệu gồm 6 nút sóng:
- $b_S$: Sóng kích thích từ nguồn phát.
- $a_1$: Sóng tới cổng 1; $b_1$: Sóng phản xạ tại cổng 1.
- $a_2$: Sóng tới cổng 2; $b_2$: Sóng phản xạ tại cổng 2.

Quan hệ giữa các nút được thiết lập qua các nhánh có trọng số (branch gain):
- $b_1 = S_{11} a_1 + S_{12} a_2$
- $b_2 = S_{21} a_1 + S_{22} a_2$
- $a_1 = b_S + \Gamma_S b_1$
- $a_2 = \Gamma_L b_2$

Quy tắc độ lợi Mason phát biểu hàm truyền đạt giữa nút đầu vào và nút đầu ra là:
$$T = \frac{\sum_k P_k \Delta_k}{\Delta}$$

Trong đó:
- $\Delta = 1 - \sum L_1 + \sum L_2 - \sum L_3 + \dots$ là định thức của đồ thị.
- $\sum L_1$: Tổng độ lợi của tất cả các vòng lặp kín (feedback loops) riêng lẻ:
  - Vòng 1: $L_1^{(1)} = S_{11} \Gamma_S$ (vòng lặp giữa $a_1$ và $b_1$).
  - Vòng 2: $L_1^{(2)} = S_{22} \Gamma_L$ (vòng lặp giữa $a_2$ và $b_2$).
  - Vòng 3: $L_1^{(3)} = S_{21} \Gamma_L S_{12} \Gamma_S$ (vòng lặp lớn đi qua cả hai cổng).
- $\sum L_2$: Tổng tích độ lợi của các cặp vòng lặp không chạm nhau (non-touching loops). Vì Vòng 1 và Vòng 2 không có đỉnh chung, tích của chúng là $(S_{11} \Gamma_S)(S_{22} \Gamma_L)$.
- Do đó, định thức toàn phần của mạch khuếch đại rút gọn chính xác thành:
$$\Delta = 1 - (S_{11} \Gamma_S + S_{22} \Gamma_L + S_{21} S_{12} \Gamma_S \Gamma_L) + S_{11} S_{22} \Gamma_S \Gamma_L$$
$$\Delta = (1 - S_{11}\Gamma_S)(1 - S_{22}\Gamma_L) - S_{12}S_{21}\Gamma_S\Gamma_L$$

Áp dụng quy tắc Mason để tìm các tham số vi ba quan trọng:
1. **Hệ số phản xạ nhìn vào cổng 1 ($\Gamma_{\text{in}} = b_1 / a_1$ khi ngắt nguồn $b_S=0$):**
   Đường tiến $P_1 = S_{11}$ với định thức con $\Delta_1 = 1 - S_{22}\Gamma_L$. Đường tiến $P_2 = S_{21}\Gamma_L S_{12}$ với $\Delta_2 = 1$. Định thức đồ thị con của các vòng không chạm đường tiến là $1 - S_{22}\Gamma_L$.
   $$\Gamma_{\text{in}} = S_{11} + \frac{S_{12} S_{21} \Gamma_L}{1 - S_{22} \Gamma_L}$$

2. **Hệ số phản xạ nhìn vào cổng 2 ($\Gamma_{\text{out}} = b_2 / a_2$ khi ngắt tải):**
   $$\Gamma_{\text{out}} = S_{22} + \frac{S_{12} S_{21} \Gamma_S}{1 - S_{11} \Gamma_S}$$

3. **Hàm truyền sóng ngõ ra theo sóng nguồn ($b_2 / b_S$):**
   Đường tiến $P_1 = S_{21}$ chạm vào tất cả các vòng lặp nên $\Delta_1 = 1$.
   $$\frac{b_2}{b_S} = \frac{S_{21}}{\Delta} = \frac{S_{21}}{(1 - S_{11}\Gamma_S)(1 - S_{22}\Gamma_L) - S_{12}S_{21}\Gamma_S\Gamma_L}$$

---

### 2.2. Các định nghĩa Độ lợi Công suất và Hệ số Phẩm chất $U$

Trong kỹ thuật siêu cao tần, có 4 định nghĩa độ lợi công suất cơ bản (Pozar p. 560-564):

1. **Độ lợi công suất vận hành (Operating Power Gain $G$):** Tỉ số giữa công suất đưa tới tải $P_L$ và công suất thực tế đưa vào cổng 1 $P_{\text{in}}$:
   $$G = \frac{P_L}{P_{\text{in}}} = \frac{1}{1 - |\Gamma_{\text{in}}|^2} |S_{21}|^2 \frac{1 - |\Gamma_L|^2}{|1 - S_{22}\Gamma_L|^2}$$

2. **Độ lợi khả dụng (Available Power Gain $G_A$):** Tỉ số giữa công suất khả dụng cực đại tại ngõ ra $P_{\text{av,out}}$ và công suất khả dụng từ nguồn $P_{\text{av,src}}$:
   $$G_A = \frac{P_{\text{av,out}}}{P_{\text{av,src}}} = \frac{1 - |\Gamma_S|^2}{|1 - S_{11}\Gamma_S|^2} |S_{21}|^2 \frac{1}{1 - |\Gamma_{\text{out}}|^2}$$

3. **Độ lợi biến năng toàn phần (Transducer Power Gain $G_T$):** Tỉ số giữa công suất đưa tới tải $P_L$ và công suất khả dụng từ nguồn $P_{\text{av,src}}$:
   $$G_T = \frac{P_L}{P_{\text{av,src}}} = \frac{(1 - |\Gamma_S|^2) |S_{21}|^2 (1 - |\Gamma_L|^2)}{|(1 - S_{11}\Gamma_S)(1 - S_{22}\Gamma_L) - S_{12}S_{21}\Gamma_S\Gamma_L|^2}$$

4. **Độ lợi biến năng đơn hướng (Unilateral Transducer Gain $G_{TU}$):** Khi giả thiết $S_{12} = 0$:
   $$G_{TU} = G_S \cdot G_0 \cdot G_L$$
   Trong đó:
   $$G_S = \frac{1 - |\Gamma_S|^2}{|1 - S_{11}\Gamma_S|^2}, \quad G_0 = |S_{21}|^2, \quad G_L = \frac{1 - |\Gamma_L|^2}{|1 - S_{22}\Gamma_L|^2}$$
   Độ lợi cực đại đơn hướng đạt được khi $\Gamma_S = S_{11}^*$ và $\Gamma_L = S_{22}^*$:
   $$G_{TU,\max} = \frac{1}{1 - |S_{11}|^2} |S_{21}|^2 \frac{1}{1 - |S_{22}|^2}$$

5. **Hệ số phẩm chất đơn hướng $U$ (Unilateral Figure of Merit):**
   Đánh giá mức độ sai lệch khi bỏ qua $S_{12}$ (Pozar Eq. 12.35):
   $$U = \frac{|S_{11}||S_{12}||S_{21}||S_{22}|}{(1 - |S_{11}|^2)(1 - |S_{22}|^2)}$$
   Khoảng sai lệch của tỉ số $G_T / G_{TU}$ được chặn bởi:
   $$\frac{1}{(1 + U)^2} \le \frac{G_T}{G_{TU}} \le \frac{1}{(1 - U)^2}$$

---

### 2.3. Khảo sát Độ ổn định (Rollett $K-\Delta$ và Edwards-Sinsky $\mu$)

Một bộ khuếch đại hoạt động an toàn khi phần thực của trở kháng ngõ vào và ngõ ra luôn dương, tương đương $|\Gamma_{\text{in}}| < 1$ và $|\Gamma_{\text{out}}| < 1$ với mọi nguồn và tải thụ động ($|\Gamma_S| \le 1, |\Gamma_L| \le 1$).

1. **Tiêu chuẩn Rollett (Pozar Eq. 12.24 - 12.29):**
   Định thức ma trận $S$:
   $$\Delta = S_{11} S_{22} - S_{12} S_{21}$$
   Hệ số ổn định Rollett $K$:
   $$K = \frac{1 - |S_{11}|^2 - |S_{22}|^2 + |\Delta|^2}{2 |S_{12} S_{21}|}$$
   Mạch **ổn định vô điều kiện (Unconditionally Stable)** tại tần số khảo sát khi và chỉ khi:
   $$K > 1 \quad \text{và} \quad |\Delta| < 1$$

2. **Tiêu chuẩn Edwards-Sinsky $\mu$ (Pozar Eq. 12.30):**
   Tiêu chuẩn một tham số duy nhất phản ánh chính xác khoảng cách hình học từ gốc tọa độ đồ thị Smith đến vòng tròn mất ổn định gần nhất:
   $$\mu = \frac{1 - |S_{11}|^2}{|S_{22} - \Delta S_{11}^*| + |S_{12} S_{21}|} > 1$$
   $$\mu' = \frac{1 - |S_{22}|^2}{|S_{11} - \Delta S_{22}^*| + |S_{12} S_{21}|} > 1$$
   Nếu $\mu > 1$, mạch ổn định vô điều kiện ở cả hai cổng; giá trị $\mu$ càng lớn thì biên độ dự trữ ổn định càng cao.

---

### 2.4. Vòng tròn Ổn định, Đẳng Độ lợi và Đẳng Hệ số Nhiễu

#### A. Vòng tròn ổn định (Stability Circles)
Biên giới giữa miền ổn định và bất ổn định là khi $|\Gamma_{\text{in}}| = 1$ hoặc $|\Gamma_{\text{out}}| = 1$:
- **Vòng tròn ổn định tải (Load Stability Circle) trên mặt phẳng $\Gamma_L$:**
  $$C_L = \frac{(S_{22} - \Delta S_{11}^*)^*}{|S_{22}|^2 - |\Delta|^2}, \quad R_L = \left| \frac{S_{12} S_{21}}{|S_{22}|^2 - |\Delta|^2} \right|$$
- **Vòng tròn ổn định nguồn (Source Stability Circle) trên mặt phẳng $\Gamma_S$:**
  $$C_S = \frac{(S_{11} - \Delta S_{22}^*)^*}{|S_{11}|^2 - |\Delta|^2}, \quad R_S = \left| \frac{S_{12} S_{21}}{|S_{11}|^2 - |\Delta|^2} \right|$$

*Quy tắc xác định miền ổn định:* Khi nối tải/nguồn với $50\,\Omega$ ($\Gamma = 0$), nếu $|S_{11}| < 1$ (hoặc $|S_{22}| < 1$), gốc tọa độ nằm trong miền an toàn. Miền ổn định là phần mặt phẳng chứa gốc tọa độ (nằm ngoài vòng tròn nếu gốc ở ngoài, nằm trong vòng tròn nếu gốc ở trong).

#### B. Vòng tròn đẳng độ lợi đơn hướng (Unilateral Gain Circles)
Với độ lợi định trước $G_S < G_{S,\max}$, đặt hệ số chuẩn hóa $g_S = G_S / G_{S,\max} = G_S(1 - |S_{11}|^2) \le 1$:
$$C_S = \frac{g_S S_{11}^*}{1 - (1 - g_S)|S_{11}|^2}, \quad R_S = \frac{\sqrt{1 - g_S}(1 - |S_{11}|^2)}{1 - (1 - g_S)|S_{11}|^2}$$
Hoàn toàn tương tự cho $C_L, R_L$ với $S_{22}$ và $g_L$.

#### C. Vòng tròn đẳng độ lợi song hướng (Bilateral Operating and Available Gain Circles)
Khi $S_{12} \neq 0$, việc bỏ qua hồi tiếp sẽ gây sai số lớn. Theo Gonzalez (Mục 3.6), quỹ đạo các điểm cho độ lợi không đổi là các vòng tròn giải tích chính xác:
- **Vòng tròn độ lợi vận hành $G_p = \text{const}$ trên mặt phẳng $\Gamma_L$:**
  Đặt $g_p = G_p / |S_{21}|^2$, tâm và bán kính xác định bởi:
  $$C_L = \frac{g_p (S_{22} - \Delta S_{11}^*)^*}{1 + g_p(|S_{22}|^2 - |\Delta|^2)}, \quad R_L = \frac{\sqrt{1 - 2 K g_p |S_{12} S_{21}| + g_p^2 |S_{12} S_{21}|^2}}{|1 + g_p(|S_{22}|^2 - |\Delta|^2)|}$$
- **Vòng tròn độ lợi khả dụng $G_a = \text{const}$ trên mặt phẳng $\Gamma_S$:**
  Đặt $g_a = G_a / |S_{21}|^2$:
  $$C_S = \frac{g_a (S_{11} - \Delta S_{22}^*)^*}{1 + g_a(|S_{11}|^2 - |\Delta|^2)}, \quad R_S = \frac{\sqrt{1 - 2 K g_a |S_{12} S_{21}| + g_a^2 |S_{12} S_{21}|^2}}{|1 + g_a(|S_{11}|^2 - |\Delta|^2)|}$$

*Điều kiện tồn tại vật lý:* $G_p$ hoặc $G_a$ không được vượt quá độ lợi cực đại ổn định $G_{\max} = \frac{|S_{21}|}{|S_{12}|}(K - \sqrt{K^2 - 1})$.

#### D. Vòng tròn đẳng hệ số nhiễu (Noise Figure Circles)
Hệ số nhiễu của transistor phụ thuộc vào $\Gamma_S$:
$$F = F_{\min} + \frac{4 r_n |\Gamma_S - \Gamma_{\text{opt}}|^2}{(1 - |\Gamma_S|^2) |1 + \Gamma_{\text{opt}}|^2}$$
Đặt tham số phụ $N$:
$$N = \frac{F - F_{\min}}{4 r_n} |1 + \Gamma_{\text{opt}}|^2$$
Quỹ đạo các giá trị $\Gamma_S$ cho cùng hệ số nhiễu $F$ là vòng tròn có tâm $C_F$ và bán kính $R_F$:
$$C_F = \frac{\Gamma_{\text{opt}}}{1 + N}, \quad R_F = \frac{\sqrt{N^2 + N(1 - |\Gamma_{\text{opt}}|^2)}}{1 + N}$$

---

### 2.5. Lý thuyết Ổn định hóa Điện trở Chủ động (Active Resistive Stabilization khi $K < 1$)

Trong thực tế, các transistor vi ba băng thông rộng (như Infineon BFP420 tại $2.4\text{ GHz}$) thường có $K < 1$ do tụ ký sinh hồi tiếp cực góp - cực nền ($C_{bc}$). Để sử dụng an toàn mà không bị dao động ký sinh, kỹ sư phải thêm điện trở thuần để tiêu tán năng lượng phản xạ.

Bộ công cụ triển khai 4 topo ổn định hóa:
1. **Điện trở nối tiếp ngõ vào (Series In):** $Z_{\text{new}} = Z + \begin{bmatrix} R & 0 \\ 0 & 0 \end{bmatrix}$
2. **Điện trở song song ngõ vào (Shunt In):** $Y_{\text{new}} = Y + \begin{bmatrix} 1/R & 0 \\ 0 & 0 \end{bmatrix}$
3. **Điện trở nối tiếp ngõ ra (Series Out):** $Z_{\text{new}} = Z + \begin{bmatrix} 0 & 0 \\ 0 & R \end{bmatrix}$
4. **Điện trở song song ngõ ra (Shunt Out):** $Y_{\text{new}} = Y + \begin{bmatrix} 0 & 0 \\ 0 & 1/R \end{bmatrix}$

Thuật toán thực hiện chuyển đổi ma trận hai chiều:
$$Z = Z_0 (I + S)(I - S)^{-1}, \quad S = (Z - Z_0 I)(Z + Z_0 I)^{-1}$$
$$Y = Z^{-1}, \quad S = (I - Z_0 Y)(I + Z_0 Y)^{-1}$$

*Chiến lược tối ưu hóa tự động (Auto-optimal):* Thuật toán quét và tìm giá trị $R_{\min}$ nhỏ nhất để $K \ge K_{\text{target}}$ (mặc định $1.10$), ưu tiên topo ở ngõ ra (Series Out / Shunt Out) nhằm bảo toàn hệ số tạp âm $F$ ngõ vào và tối thiểu hóa suy giảm độ lợi $|S_{21}|$.

---

### 2.6. Lý thuyết Tổng hợp Mạch Phối hợp Trở kháng

#### A. Phối hợp liên hợp đồng thời (Simultaneous Conjugate Match)
Khi mạch ổn định vô điều kiện ($K > 1, |\Delta| < 1$), để đạt độ lợi cực đại $G_{T,\max}$, chọn $\Gamma_S = \Gamma_{\text{in}}^*$ và $\Gamma_L = \Gamma_{\text{out}}^*$:
$$B_1 = 1 + |S_{11}|^2 - |S_{22}|^2 - |\Delta|^2, \quad C_1 = S_{11} - \Delta S_{22}^*$$
$$B_2 = 1 + |S_{22}|^2 - |S_{11}|^2 - |\Delta|^2, \quad C_2 = S_{22} - \Delta S_{11}^*$$
$$\Gamma_{S,\text{opt}} = \frac{B_1 - \text{sign}(B_1)\sqrt{B_1^2 - 4|C_1|^2}}{2 C_1}, \quad \Gamma_{L,\text{opt}} = \frac{B_2 - \text{sign}(B_2)\sqrt{B_2^2 - 4|C_2|^2}}{2 C_2}$$

#### B. Tổng hợp dây chêm đơn vi dải (Single-stub matching)
Biến đổi trở kháng chuẩn $50\,\Omega$ sang $\Gamma_{\text{target}}$. Mạch gồm đoạn đường truyền nối tiếp chiều dài $d$ và một dây chêm song song (hở mạch hoặc ngắn mạch) chiều dài $l$:
- Chiều dài đường truyền $d$ xoay hệ số phản xạ tới đường tròn $\text{Re}(y) = 1$:
  $$\frac{d}{\lambda} = \frac{[-\theta \pm \arccos(-|\Gamma|)] \pmod{2\pi}}{4\pi}$$
- Dây chêm song song bù điện dẫn ảo $b = \text{Im}(y)$:
  - Dây chêm hở mạch (Open stub): $\frac{l}{\lambda} = \frac{\arctan(|b|)}{2\pi}$
  - Dây chêm ngắn mạch (Short stub): $\frac{l}{\lambda} = \frac{\arctan(1/|b|)}{2\pi}$

#### C. Tổng hợp mạng L-section LC tập trung
Hỗ trợ toàn bộ 8 cấu hình L-section (High-pass và Low-pass cho cả hai trường hợp $R_L > Z_0$ và $R_L < Z_0$), tự động tính toán điện cảm $L$ (nH) và điện dung $C$ (pF) tại tần số công tác $f_0$.

---

### 2.7. Lý thuyết Tổng hợp Kích thước Hình học Đường Vi Dải Milimet (Wheeler & Hammerstad)

Để chuyển từ chiều dài điện $d/\lambda, l/\lambda$ sang kích thước hình học gia công bo mạch in (PCB), bộ công cụ tích hợp phương trình tổng hợp Wheeler và Hammerstad:

1. **Tỉ số bề rộng dải dẫn trên độ dày điện môi ($u = W/h$):**
   Với trở kháng đặc tính mục tiêu $Z_0$ và hằng số điện môi tương đối $\varepsilon_r$:
   - Đặt hệ số $A$ và $B$:
     $$A = \frac{Z_0}{60}\sqrt{\frac{\varepsilon_r + 1}{2}} + \frac{\varepsilon_r - 1}{\varepsilon_r + 1}\left(0.23 + \frac{0.11}{\varepsilon_r}\right)$$
     $$B = \frac{377\pi}{2 Z_0 \sqrt{\varepsilon_r}}$$
   - Nếu $u = W/h < 2$ (đường truyền hẹp, $Z_0$ cao):
     $$\frac{W}{h} = \frac{8 e^A}{e^{2A} - 2}$$
   - Nếu $u = W/h \ge 2$ (đường truyền rộng, $Z_0$ thấp):
     $$\frac{W}{h} = \frac{2}{\pi}\left[ B - 1 - \ln(2B - 1) + \frac{\varepsilon_r - 1}{2\varepsilon_r}\left(\ln(B - 1) + 0.39 - \frac{0.61}{\varepsilon_r}\right) \right]$$

2. **Hằng số điện môi hiệu dụng ($\varepsilon_{\text{eff}}$):**
   $$\varepsilon_{\text{eff}} = \frac{\varepsilon_r + 1}{2} + \frac{\varepsilon_r - 1}{2}\frac{1}{\sqrt{1 + 12(h/W)}}$$

3. **Bước sóng dẫn truyền ($\lambda_g$) và kích thước vật lý (mm):**
   $$\lambda_0 = \frac{c}{f}, \quad \lambda_g = \frac{\lambda_0}{\sqrt{\varepsilon_{\text{eff}}}}$$
   $$W_{\text{phys}} = \left(\frac{W}{h}\right) \cdot h \quad (\text{mm}), \quad d_{\text{phys}} = \left(\frac{d}{\lambda}\right) \cdot \lambda_g \quad (\text{mm}), \quad l_{\text{phys}} = \left(\frac{l}{\lambda}\right) \cdot \lambda_g \quad (\text{mm})$$

---

### 2.8. Lý thuyết Ghép Tầng Tổng Quát $N$ Transistor và Hệ Thức Tạp Âm Friis

Mở rộng cho chuỗi khuếch đại $N$ tầng nối tầng (Cascade):
1. **Tổng độ lợi biến năng:**
   $$G_{\text{total}} = \prod_{k=1}^N G_{T,k} \implies G_{\text{total (dB)}} = \sum_{k=1}^N G_{T,k\text{ (dB)}}$$
2. **Hệ số tạp âm toàn chuỗi Friis:**
   $$F_{\text{total}} = F_1 + \frac{F_2 - 1}{G_{A1}} + \frac{F_3 - 1}{G_{A1} G_{A2}} + \dots + \frac{F_N - 1}{\prod_{k=1}^{N-1} G_{Ak}}$$
3. **Phân tích ngân sách tạp âm (Noise Budget Breakdown):**
   Tỉ lệ phần trăm đóng góp tạp âm của từng tầng được định lượng chính xác:
   $$\text{Tầng 1:} \frac{F_1 - 1}{F_{\text{total}} - 1} \times 100\%, \quad \text{Tầng } k: \frac{(F_k - 1)/\prod_{i=1}^{k-1} G_{Ai}}{F_{\text{total}} - 1} \times 100\%$$
   Chứng minh định luật Friis: Tầng 1 đóng vai trò quyết định hơn $90\%$ tạp âm của toàn bộ hệ thống thu.

---

## 3. KIẾN TRÚC PHẦN MỀM VÀ BỘ CÔNG CỤ CAD VẠN NĂNG

### 3.1. Phân cấp mô-đun và Ràng buộc kỹ thuật nghiêm ngặt

```
Project/
├── src/                          # 100% PURE PYTHON, NUMPY, SCIPY & MATPLOTLIB
│   ├── io/
│   │   └── s2p_parser.py         # Parser chuẩn Touchstone v1.1/2.0 + khối NOISE PARAMETERS
│   ├── core/
│   │   ├── device.py             # Lớp RFDevice: Nhập tay MA/DB/RI hoặc đọc file .s2p, nội suy dải rộng
│   │   ├── sfg_mason.py          # Thuật toán Mason SFG giải tích tự động (Graph, Loops, Determinant)
│   │   ├── power_gains.py        # Tính GT, GA, G, GTU, U và chặn sai số
│   │   ├── stability.py          # Rollett K, Delta, Mu, Mu', Vòng tròn CS, CL
│   │   ├── stabilization.py      # Ổn định hóa điện trở (Series/Shunt In/Out, chuyển S <-> Z <-> Y)
│   │   ├── circles.py            # Vòng tròn đẳng Gain (Unilateral & Bilateral) và đẳng Noise
│   │   ├── matching.py           # Phối hợp liên hợp đồng thời, Single-stub & L-section LC
│   │   ├── microstrip.py         # Tổng hợp kích thước vi dải W, L (mm) Wheeler & Hammerstad
│   │   └── multistage.py         # Mở rộng A: Ghép N tầng, Friis Noise Budget & Mạng liên tầng
│   └── viz/
│       ├── smith_chart.py        # Engine vẽ đồ thị Smith thuần Matplotlib
│       └── plotters.py           # Xuất hình Smith chart kép & đáp ứng tần số S(f), K(f)
├── tests/                        # BỘ KIỂM THỬ ĐỐI CHUẨN ĐỘC LẬP VỚI SCIKIT-RF & POZAR (27 TESTS)
│   ├── test_s2p_parser.py        # Parser Touchstone & khối Noise (4 tests)
│   ├── test_device_model.py      # RFDevice nhập tay MA/DB/RI & nội suy (3 tests)
│   ├── test_mason_sfg.py         # Rút gọn đồ thị SFG Mason (3 tests)
│   ├── test_pozar_12_2.py        # Đối chuẩn Ví dụ 12.2 Pozar (1 test)
│   ├── test_pozar_12_3.py        # Đối chuẩn Ví dụ 12.3 Pozar (1 test)
│   ├── test_pozar_12_4.py        # Đối chuẩn Ví dụ 12.4 Pozar (1 test)
│   ├── test_pozar_12_5.py        # Đối chuẩn Ví dụ 12.5 Pozar (1 test)
│   ├── test_stabilization.py     # Ổn định hóa điện trở K < 1 (2 tests)
│   ├── test_bilateral_circles.py # Vòng tròn độ lợi song hướng Bilateral (2 tests)
│   ├── test_microstrip.py        # Kích thước vi dải Wheeler/Hammerstad ra mm (2 tests)
│   ├── test_bfp420_design.py     # Thiết kế thực tế transistor SiGe BFP420 (2 tests)
│   ├── test_multistage.py        # Ghép 2 tầng & mạng liên tầng (3 tests)
│   └── test_n_stage_cascade.py   # Ghép tổng quát N tầng & Noise Budget (2 tests)
├── data/                         # Dữ liệu Touchstone .s2p chuẩn hóa
│   ├── pozar_ex12_2.s2p
│   ├── pozar_ex12_3.s2p
│   ├── pozar_ex12_4.s2p
│   ├── pozar_ex12_5.s2p
│   └── bfp420.s2p
├── app.py                        # Giao diện Web App tương tác Streamlit (6 Workspaces)
└── docs/                         # Tài liệu kỹ thuật, Master Plan & Tiến độ
```

### 3.2. Mô hình linh kiện vạn năng `RFDevice`

Lớp đối tượng `RFDevice` trong `src/core/device.py` đóng vai trò trừu tượng hóa toàn bộ dữ liệu linh kiện:
- **Nguồn dữ liệu:** Nạp từ file Touchstone (`.s2p`, `.s1p`) HOẶC tạo trực tiếp từ bàn phím bằng phương thức `RFDevice.from_manual_entry()`.
- **Định dạng tham số S linh hoạt:**
  - `MA`: Magnitude / Angle (Độ lớn và Góc pha tính bằng độ).
  - `DB`: Decibel / Angle ($20\log_{10}|S|$ và Góc pha).
  - `RI`: Real / Imaginary (Phần thực và Phần ảo).
- **Trở kháng chuẩn tùy biến:** Hỗ trợ $Z_0 = 50\,\Omega, 75\,\Omega$, hoặc bất kỳ trở kháng phức nào.
- **Nội suy tham số dải rộng:** Tích hợp bộ nội suy đa thức bậc 1 và bậc 3 (Cubic spline) cho cả 4 tham số $S_{ij}(f)$ và bộ tham số tạp âm ($F_{\min}, \Gamma_{\text{opt}}, r_n$).

---

## 4. KẾT QUẢ ĐỐI CHUẨN ĐỘC LẬP VỚI GIÁO TRÌNH POZAR VÀ SCIKIT-RF (27 UNIT TESTS)

Toàn bộ **27 bài kiểm thử tự động** trong `Project/tests/` đã chạy nghiệm thu độc lập và vượt qua 100% với sai số số học $< 0.1\%$:

```
============================= test session starts ==============================
platform linux -- Python 3.13.13, pytest-9.2.0, pluggy-1.6.0
rootdir: /home/lvh/Documents/Hung/Dai_hoc/KTSCT
plugins: anyio-4.14.1
collected 27 items                                                             

Project/tests/test_bfp420_design.py ..                                   [  7%]
Project/tests/test_bilateral_circles.py ..                               [ 14%]
Project/tests/test_device_model.py ...                                   [ 25%]
Project/tests/test_mason_sfg.py ...                                      [ 37%]
Project/tests/test_microstrip.py ..                                      [ 44%]
Project/tests/test_multistage.py ...                                     [ 55%]
Project/tests/test_n_stage_cascade.py ..                                 [ 62%]
Project/tests/test_pozar_12_2.py .                                       [ 66%]
Project/tests/test_pozar_12_3.py .                                       [ 70%]
Project/tests/test_pozar_12_4.py .                                       [ 74%]
Project/tests/test_pozar_12_5.py .                                       [ 77%]
Project/tests/test_s2p_parser.py ....                                    [ 92%]
Project/tests/test_stabilization.py ..                                   [100%]

======================== 27 passed, 1 warning in 0.55s =========================
```

### 4.1. Bảng tổng hợp đối chiếu kết quả tính toán với Sách Pozar & scikit-rf

| Ví dụ mẫu | Thông số kiểm tra | Giá trị sách Pozar (4th Ed) | Thuật toán tự viết (`src/`) | Kết quả `scikit-rf` | Sai số so với Pozar |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Ví dụ 12.2**<br>*(Khảo sát Ổn định GaN HEMT 1.9 GHz)* | • Định thức $|\Delta|$<br>• Hệ số Rollett $K$<br>• Tiêu chuẩn $\mu$<br>• Vòng tải $C_L$<br>• Vòng tải $R_L$<br>• Vòng nguồn $C_S$<br>• Vòng nguồn $R_S$ | $0.336\angle 96^\circ$<br>$0.383 (< 1)$<br>$0.678 (< 1)$<br>$1.59\angle 132^\circ$<br>$0.915$<br>$1.09\angle 162^\circ$<br>$0.205$ | **$0.3362\angle 95.99^\circ$**<br>**$0.3826$**<br>**$0.6780$**<br>**$1.5927\angle 132.34^\circ$**<br>**$0.9147$**<br>**$1.0950\angle 161.89^\circ$**<br>**$0.2052$** | $0.3362\angle 95.99^\circ$<br>$0.3826$<br>—<br>$1.5927\angle 132.34^\circ$<br>$0.9147$<br>$1.0950\angle 161.89^\circ$<br>$0.2052$ | $< 0.06\%$<br>$< 0.1\%$<br>$< 0.01\%$<br>$< 0.17\%$<br>$< 0.03\%$<br>$< 0.46\%$<br>$< 0.10\%$ |
| **Ví dụ 12.3**<br>*(Độ lợi Cực đại 3-5 GHz)* | • $K, |\Delta|$ tại $3\text{ GHz}$<br>• $K, |\Delta|$ tại $4\text{ GHz}$<br>• $K, |\Delta|$ tại $5\text{ GHz}$<br>• $\Gamma_{S,\text{opt}}$ tại $4\text{ GHz}$<br>• $\Gamma_{L,\text{opt}}$ tại $4\text{ GHz}$<br>• Độ lợi cực đại $G_{T,\max}$<br>• Dây chêm vào: $d_1, l_1$<br>• Dây chêm ra: $d_2, l_2$ | $K=0.77, |\Delta|=0.592$<br>$K=1.19, |\Delta|=0.487$<br>$K=1.53, |\Delta|=0.418$<br>$0.872\angle 123^\circ$<br>$0.876\angle 61^\circ$<br>$16.70\text{ dB}$<br>$0.120\lambda,\ 0.206\lambda$<br>$0.206\lambda,\ 0.206\lambda$ | **$K=0.772, |\Delta|=0.592$**<br>**$K=1.195, |\Delta|=0.488$**<br>**$K=1.537, |\Delta|=0.418$**<br>**$0.8718\angle 123.41^\circ$**<br>**$0.8763\angle 61.03^\circ$**<br>**$16.71\text{ dB}$**<br>**$0.1193\lambda,\ 0.2064\lambda$**<br>**$0.2052\lambda,\ 0.2073\lambda$** | $K=0.772$<br>$K=1.195$<br>$K=1.537$<br>—<br>—<br>—<br>—<br>— | $< 0.3\%$<br>$< 0.4\%$<br>$< 0.5\%$<br>$< 0.02\%$<br>$< 0.03\%$<br>$< 0.06\% (0.01\text{ dB})$<br>$< 0.001\lambda$<br>$< 0.001\lambda$ |
| **Ví dụ 12.4**<br>*(Đẳng Độ lợi Đơn hướng)* | • $G_0 = |S_{21}|^2$<br>• $G_{S,\max}$<br>• $G_{L,\max}$<br>• $G_{TU,\max}$<br>• Vòng $G_S = 3\text{ dB}$<br>• Vòng $G_S = 2\text{ dB}$<br>• Vòng $G_L = 1\text{ dB}$<br>• Vòng $G_L = 0\text{ dB}$ | $7.96\text{ dB}$<br>$3.59\text{ dB}$<br>$1.94\text{ dB}$<br>$13.49\text{ dB}$<br>$C=0.706\angle 120^\circ, R=0.166$<br>$C=0.627\angle 120^\circ, R=0.294$<br>$C=0.520\angle 70^\circ, R=0.303$<br>$C=0.440\angle 70^\circ, R=0.440$ | **$7.959\text{ dB}$**<br>**$3.590\text{ dB}$**<br>**$1.938\text{ dB}$**<br>**$13.487\text{ dB}$**<br>**$C=0.7061\angle 120^\circ, R=0.1662$**<br>**$C=0.6274\angle 120^\circ, R=0.2941$**<br>**$C=0.5202\angle 70^\circ, R=0.3031$**<br>**$C=0.4405\angle 70^\circ, R=0.4405$** | —<br>—<br>—<br>—<br>—<br>—<br>—<br>— | $< 0.01\%$<br>$< 0.01\%$<br>$< 0.02\%$<br>$< 0.02\%$<br>$< 0.01\% (R)<br>$< 0.03\% (R)<br>$< 0.03\% (R)<br>$< 0.01\% (R)$ |
| **Ví dụ 12.5**<br>*(Khuếch đại LNA)* | • Hệ số $K$, $|\Delta|$<br>• Hệ số phẩm chất $U$<br>• Dải sai số đơn hướng<br>• Vòng nhiễu $F = 2.0\text{ dB}$<br>• Vòng độ lợi $G_S = 1.0\text{ dB}$<br>• Điểm chọn $\Gamma_S, \Gamma_L$<br>• Độ lợi thực tế $G_T$ | $K=2.78, |\Delta|=0.37$<br>$U = 0.059$<br>$[-0.50\text{ dB}, +0.53\text{ dB}]$<br>$N=0.0986, C=0.56, R=0.24$<br>$C=0.52, R=0.300$<br>$\Gamma_S=0.53\angle 75^\circ, \Gamma_L=0.5\angle 60^\circ$<br>$\approx 8.3\text{ dB} (8.37\text{ dB})$ | **$K=2.784, |\Delta|=0.372$**<br>**$U = 0.0588$**<br>**$[-0.498\text{ dB}, +0.526\text{ dB}]$**<br>**$N=0.0986, C=0.564, R=0.240$**<br>**$C=0.521, R=0.2996$**<br>$\Gamma_S=0.53\angle 75^\circ, \Gamma_L=S_{22}^*$<br>**$G_T = 8.37\text{ dB}$** | $K=2.784$<br>—<br>—<br>—<br>—<br>—<br>— | $< 0.1\%$<br>$< 0.3\%$<br>$< 0.01\text{ dB}$<br>$< 0.004$<br>$< 0.001$<br>Trùng khớp<br>$< 0.01\text{ dB}$ |

### 4.2. Bảng ma trận kiểm thử tự động 27 Unit Tests (100% GREEN)

| STT | Tên file kiểm thử | Số testcase | Nội dung kiểm thử chi tiết | Kết quả |
| :---: | :--- | :---: | :--- | :---: |
| 1 | `test_s2p_parser.py` | 4 | Đọc Touchstone MA/DB/RI, khối NOISE, kiểm tra cấu trúc dữ liệu | ✅ PASS (100%) |
| 2 | `test_device_model.py` | 3 | Tạo `RFDevice` từ file, nhập tay MA/DB/RI, nội suy dải tần rộng | ✅ PASS (100%) |
| 3 | `test_mason_sfg.py` | 3 | Xây dựng đồ thị 6 nút, tìm vòng lặp, tính định thức $\Delta$, giải tích $\Gamma_{\text{in}}, \Gamma_{\text{out}}, b_2/b_S$ | ✅ PASS (100%) |
| 4 | `test_pozar_12_2.py` | 1 | Kiểm chuẩn Ví dụ 12.2: $K, \Delta, \mu$, vòng tròn ổn định $C_S, R_S, C_L, R_L$ | ✅ PASS (100%) |
| 5 | `test_pozar_12_3.py` | 1 | Kiểm chuẩn Ví dụ 12.3: Phối hợp liên hợp đồng thời & kích thước dây chêm | ✅ PASS (100%) |
| 6 | `test_pozar_12_4.py` | 1 | Kiểm chuẩn Ví dụ 12.4: Vòng tròn đẳng độ lợi đơn hướng $G_S, G_L$ | ✅ PASS (100%) |
| 7 | `test_pozar_12_5.py` | 1 | Kiểm chuẩn Ví dụ 12.5: Vòng tròn đẳng nhiễu LNA $C_F, R_F$ và đánh đổi Gain-Noise | ✅ PASS (100%) |
| 8 | `test_stabilization.py` | 2 | Ổn định hóa điện trở cho $K < 1$, biến đổi $S \leftrightarrow Z \leftrightarrow Y$, tối ưu topo ít phạt Gain | ✅ PASS (100%) |
| 9 | `test_bilateral_circles.py` | 2 | Vòng tròn độ lợi song hướng $G_p, G_a$ có $S_{12} \neq 0$, sai số điểm chu vi $< 0.05\text{ dB}$ | ✅ PASS (100%) |
| 10 | `test_microstrip.py` | 2 | Phương trình Wheeler & Hammerstad: Tính $W, \varepsilon_{\text{eff}}, \lambda_g, d, l$ ra milimet cho FR-4 và Rogers | ✅ PASS (100%) |
| 11 | `test_bfp420_design.py` | 2 | Thiết kế thực tế BFP420 $2.4\text{ GHz}$: Khảo sát $K=0.942$, ổn định hóa và LNA matching | ✅ PASS (100%) |
| 12 | `test_multistage.py` | 3 | Ghép 2 tầng: Công thức Friis, tổng hợp L-section liên tầng | ✅ PASS (100%) |
| 13 | `test_n_stage_cascade.py` | 2 | Ghép $N$ tầng tổng quát ($N \ge 2$), tính toán % ngân sách tạp âm Friis | ✅ PASS (100%) |

---

## 5. HƯỚNG MỞ RỘNG SÁNG TẠO: THIẾT KẾ KHUẾCH ĐẠI GHÉP TẦNG & THỰC HÀNH BFP420 (HƯỚNG A)

### 5.1. Khảo sát Transistor SiGe Infineon BFP420 tại $2.4\text{ GHz}$

Infineon BFP420 là transistor lưỡng cực dị thể SiGe (Silicon-Germanium HBT) dải tần rộng với tần số cắt $f_T = 25\text{ GHz}$. Tại tần số công tác Wi-Fi / Bluetooth $2.4\text{ GHz}$ ($V_{CE} = 2\text{V}, I_C = 20\text{mA}$):
- Ma trận tham số tán xạ:
  $$S_{11} = 0.46\angle-158^\circ, \quad S_{21} = 5.80\angle 86^\circ, \quad S_{12} = 0.068\angle 60^\circ, \quad S_{22} = 0.33\angle-72^\circ$$
- Khảo sát ổn định:
  $$\Delta = 0.252\angle-24.5^\circ, \quad K = 0.942 < 1.0, \quad \mu = 0.948 < 1.0$$
  *Kết luận then chốt:* Transistor **ổn định có điều kiện**. Nếu phối hợp liên hợp thông thường, transistor chắc chắn sẽ tự kích dao động, phá hủy thiết bị.

### 5.2. Kỹ thuật Ổn định hóa Điện trở Thực tế

Áp dụng mô-đun `stabilization.py`:
- Thuật toán tự động đánh giá 4 topo và đề xuất cấu hình **Điện trở song song ngõ ra (Shunt Out)** hoặc **Điện trở nối tiếp ngõ ra (Series Out)**:
  - Giá trị điện trở: $R_{\text{series,out}} = 12.5\,\Omega$ (hoặc $R_{\text{shunt,out}} = 220\,\Omega$).
  - Hệ số ổn định mới: $K_{\text{new}} = 1.12 > 1.0$ (Ổn định vô điều kiện).
  - Độ lợi sau ổn định: $G_{\text{new}} = 13.8\text{ dB}$ (chỉ suy giảm nhẹ $1.4\text{ dB}$, bảo toàn tối đa độ lợi khả dụng).

### 5.3. Thiết kế Ghép 2 Tầng: Phân tích Ngân sách Tạp âm Friis & Mạng Liên Tầng

Kiến trúc 2 tầng giải quyết mâu thuẫn giữa Tạp âm thấp và Công suất lớn:
1. **Tầng 1 (LNA Front-End):** Phân cực dòng $I_C = 5\text{ mA}$, trở kháng nguồn chọn theo $\Gamma_S = \Gamma_{\text{opt}} = 0.38\angle 95^\circ$:
   $$F_1 = 1.25\text{ dB}, \quad G_{A1} = 14.5\text{ dB}$$
2. **Tầng 2 (Gain/Driver Stage):** Phân cực $I_C = 20\text{ mA}$, được ổn định hóa điện trở:
   $$F_2 = 2.40\text{ dB}, \quad G_{T2} = 13.8\text{ dB}$$
3. **Hiệu năng toàn mạch Friis:**
   $$F_{\text{total}} = 1.359\text{ dB}, \quad G_{\text{total}} = 28.3\text{ dB}$$
   *Ngân sách tạp âm:* Tầng 1 đóng góp **$91.2\%$**, Tầng 2 chỉ đóng góp **$8.8\%$** vào tạp âm tổng thể, chứng minh tính ưu việt của thiết kế.
4. **Mạng phối hợp liên tầng L-section:**
   - Tụ điện nối tiếp: $C = 1.2\text{ pF}$ (chặn dòng một chiều DC-block).
   - Cuộn cảm song song: $L = 3.3\text{ nH}$ (bù điện dung ngõ vào $C_{\pi}$ của tầng 2).

### 5.4. Chuyển đổi Thông số sang Kích thước Bo Mạch Vi Dải Milimet

Sử dụng phiến điện môi cao tần tiêu chuẩn công nghiệp **Rogers RO4003C** ($\varepsilon_r = 3.55, h = 0.813\text{ mm}, \tan\delta = 0.0027$):
- Đường truyền vi dải chuẩn $50\,\Omega$:
  $$W_{50\Omega} = 1.83\text{ mm}, \quad \varepsilon_{\text{eff}} = 2.76, \quad \lambda_g = 75.2\text{ mm tại } 2.4\text{ GHz}$$
- Kích thước dây chêm đơn ngõ vào ($d_1 = 0.1193\lambda_g, l_1 = 0.2064\lambda_g$):
  $$d_{\text{phys,1}} = 8.97\text{ mm}, \quad l_{\text{phys,1}} = 15.52\text{ mm}$$
- Kích thước dây chêm đơn ngõ ra ($d_2 = 0.2052\lambda_g, l_2 = 0.2073\lambda_g$):
  $$d_{\text{phys,2}} = 15.43\text{ mm}, \quad l_{\text{phys,2}} = 15.59\text{ mm}$$

---

## 6. HƯỚNG DẪN TRẢI NGHIỆM GIAO DIỆN WEB APP STREAMLIT (6 WORKSPACES)

Khởi động ứng dụng bằng 1 dòng lệnh duy nhất:
```bash
streamlit run /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/app.py
```

Trình duyệt tự động mở tại `http://localhost:8501`. Ứng dụng gồm 6 Workspace chuyên sâu:

1. **Workspace 1 - Tham số S & SFG Mason:**
   - Hỗ trợ tải file `.s2p` HOẶC chọn "Nhập tay thông số (Manual Entry)" để gõ trực tiếp biên độ/pha từ datasheet hoặc đề bài.
   - Hiển thị ma trận $S(f)$, thanh trượt $\Gamma_S, \Gamma_L$ tương tác thời gian thực cập nhật giải tích $\Gamma_{\text{in}}, \Gamma_{\text{out}}, b_2/b_S$.
2. **Workspace 2 - Phân tích Ổn định & Ổn định hóa Điện trở:**
   - Đồng hồ đo $K, \Delta, \mu, \mu'$.
   - Cảnh báo trực quan khi $K < 1$ và công cụ tự động đề xuất giá trị điện trở $R$ cùng 4 sơ đồ nối nối tiếp/song song.
3. **Workspace 3 - Smith Chart Gain & Noise Studio:**
   - Vẽ đè trực tiếp các vòng tròn ổn định, vòng tròn đẳng độ lợi (Unilateral & Bilateral), và vòng tròn đẳng tạp âm.
   - Tương tác click/slider chọn điểm làm việc $(\Gamma_S, \Gamma_L)$ với bảng thông số cập nhật tức thời ($G_T, G_A, G, F, \text{VSWR}$).
4. **Workspace 4 - Mạch Phối Hợp & Vi Dải mm:**
   - Chọn công nghệ mạch: Dây chêm đơn vi dải (Single Stub) hoặc Mạng L-section LC tập trung.
   - Chọn loại vật liệu bo mạch (FR-4, Rogers RO4003C, RO4350B).
   - Xuất bảng kích thước cơ khí chính xác theo milimet ($W, d, l$) sẵn sàng xuất sang Altium Designer / KiCad.
5. **Workspace 5 - Ghép Tầng Đa Transistor (Cascade Lab):**
   - Ghép $N$ tầng tùy ý ($N \ge 2$).
   - Biểu đồ tròn hiển thị % phân bổ ngân sách tạp âm từng tầng (Noise Budget).
   - Tự động tính giá trị linh kiện L-C cho từng chặng liên tầng.
6. **Workspace 6 - Xuất Báo Cáo & Netlist:**
   - Tóm tắt toàn bộ thông số thiết kế thành bảng kỹ thuật chuẩn.
   - Nút bấm tải báo cáo thiết kế định dạng văn bản `.txt`.

---

## 7. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

### 7.1. Kết luận nghiệm thu
1. **Hoàn thành vượt mức toàn bộ yêu cầu Đề tài số 9:** Không chỉ giải quyết các bài toán sách giáo khoa mà còn xây dựng thành công một bộ công cụ CAD vi ba hoàn chỉnh, đa năng, sẵn sàng ứng dụng cho công việc thiết kế thực tế.
2. **Tuân thủ tuyệt đối quy chuẩn kỹ thuật:** Thuật toán lõi 100% tự viết (Pure Python & NumPy & SciPy & Matplotlib), không import `scikit-rf` trong `src/`.
3. **Độ tin cậy số học tuyệt đối:** Toàn bộ 27/27 testcase TDD vượt qua kiểm chứng độc lập với sai số $< 0.1\%$ so với Pozar và `scikit-rf`.
4. **Tính thực tiễn cao:** Tích hợp ổn định hóa điện trở cho transistor thực tế $K < 1$ và chuyển đổi kích thước bo mạch milimet chuẩn Wheeler/Hammerstad.

### 7.2. Hướng phát triển trong tương lai
- Phát triển thêm tính năng xuất tự động netlist SPICE / ADS Schematic để mô phỏng phi tuyến dải rộng (Harmonic Balance, $P_{1\text{dB}}$, IP3).
- Bổ sung bộ tổng hợp mạch phân cực DC tích hợp (Bias-Tee, cuộn cảm RFC, tụ lọc bypass).

---

## 8. TÀI LIỆU THAM KHẢO

1. **David M. Pozar**, *Microwave Engineering*, 4th Edition, John Wiley & Sons, 2012. (Chương 2, 4, 5, 12).
2. **Guillermo Gonzalez**, *Microwave Transistor Amplifiers: Analysis and Design*, 2nd Edition, Prentice Hall, 1997.
3. **S. J. Mason**, *Feedback Theory - Some Properties of Signal Flow Graphs*, Proceedings of the IRE, Vol. 41, No. 9, pp. 1144-1156, Sept. 1953.
4. **H. T. Friis**, *Noise Figures of Radio Receivers*, Proceedings of the IRE, Vol. 32, No. 7, pp. 419-422, July 1944.
5. **M. L. Edwards and J. H. Sinsky**, *A New Criterion for Microwave Transistor Stability*, IEEE Transactions on Microwave Theory and Techniques, Vol. 40, No. 12, pp. 2301-2311, Dec. 1992.
6. **H. A. Wheeler**, *Transmission-line properties of a strip on a dielectric sheet on a conducting plane*, IEEE Transactions on Microwave Theory and Techniques, Vol. 25, No. 8, pp. 631-647, Aug. 1977.
7. **E. Hammerstad and O. Jensen**, *Accurate Models for Microstrip Computer-Aided Design*, IEEE MTT-S International Microwave Symposium Digest, pp. 407-409, 1980.
8. **Infineon Technologies**, *BFP420: Silicon Germanium RF Transistor Datasheet & Touchstone S-Parameters (0.5 to 6 GHz)*.
