# Kế Hoạch Hiệu Chỉnh Dữ Liệu Đối Chuẩn Pozar (Ví dụ 12.2 - 12.5) & Khắc Phục Lỗi Inotify Queue Overflow

> **Dành cho kỹ sư thực thi:** TUÂN THỦ QUY TẮC: Lập trình theo TDD (Đỏ -> Xanh). Nghiêm cấm import `scikit-rf` trong `Project/src/` (chỉ dùng trong `Project/tests/` làm Ground Truth). Sai số số học đối chuẩn bắt buộc $< 0.1\%$.

**Mục tiêu:** Cập nhật chính xác 100% các bộ thông số đề bài từ giáo trình David M. Pozar (Microwave Engineering 4th Edition) cho các ví dụ từ 12.2 đến 12.5, sửa đổi các file dữ liệu `.s2p` và bộ test tương ứng, đồng thời cấu hình triệt tiêu hoàn toàn sự cố tràn hàng đợi inotify của hệ thống.

**Nguyên nhân gốc rễ (Root Cause Analysis):**
1. **Ví dụ 12.2:** File `pozar_ex12_2.s2p` trước đây chứa thông số GaAs FET 4 GHz (bị copy nhầm từ Ví dụ 12.3), trong khi sách Pozar 4th Ed trang 566-570 là **Triquint T1G6000528 GaN HEMT tại 1.9 GHz** ($K = 0.383 < 1$, linh kiện **ổn định có điều kiện**).
2. **Ví dụ 12.3:** File `pozar_ex12_3.s2p` trước đây chỉ có 1 tần số 4.0 GHz, thiếu bảng 3 tần số (3.0, 4.0, 5.0 GHz) để kiểm tra ổn định dải rộng ($K_{3\text{GHz}} = 0.77 < 1, K_{4\text{GHz}} = 1.19 > 1, K_{5\text{GHz}} = 1.53 > 1$).
3. **Ví dụ 12.4:** Cần rà soát và đối khớp chính xác bảng 3 tần số (3.0, 4.0, 5.0 GHz) đơn hướng ($S_{12} = 0$) và các vòng tròn đẳng độ lợi $G_S = 2, 3\text{ dB}$, $G_L = 0, 1\text{ dB}$.
4. **Ví dụ 12.5:** Cần rà soát chính xác tham số GaAs MESFET tại 4 GHz, khối tham số nhiễu ($F_{\min}=1.6\text{ dB}, \Gamma_{\text{opt}}=0.62\angle 100^\circ, r_n=0.40$), vòng nhiễu $F=2.0\text{ dB}$ và vòng độ lợi $G_S = 1.0, 1.5, 1.7\text{ dB}$.
5. **Lỗi Inotify Queue Overflow:** Do thư viện `watchdog` (Streamlit sử dụng khi chạy app) quét đệ quy toàn bộ thư mục `Project/` (bao gồm thư mục lớn `Project/.refs/` chứa mã nguồn mở tham chiếu), dẫn đến vượt quá giới hạn hàng đợi inotify của nhân Linux (`fs.inotify.max_user_watches` và `max_queued_events`).

---

## BẢNG SO SÁNH THÔNG SỐ ĐỀ BÀI CHUẨN POZAR 4TH EDITION

| Ví dụ | Linh kiện & Tần số | Tham số ma trận S chuẩn | Tham số phụ / Nhiễu | Kết quả lý thuyết Pozar cần kiểm chuẩn |
| :--- | :--- | :--- | :--- | :--- |
| **Ví dụ 12.2**<br>*(Stability)* | **Triquint T1G6000528 GaN HEMT**<br>$f = 1.9\text{ GHz}$, $Z_0 = 50\,\Omega$ | $S_{11} = 0.869\angle-159^\circ$<br>$S_{12} = 0.031\angle-9^\circ$<br>$S_{21} = 4.250\angle 61^\circ$<br>$S_{22} = 0.507\angle-117^\circ$ | — | • $\|\Delta\| = 0.336$<br>• $K = 0.383 < 1$ (Potentially Unstable)<br>• $\mu = 0.678 < 1$<br>• Vòng tải: $C_L = 1.59\angle 132^\circ, R_L = 0.915$<br>• Vòng nguồn: $C_S = 1.09\angle 162^\circ, R_S = 0.205$<br>• Gốc tọa độ thuộc miền ổn định. |
| **Ví dụ 12.3**<br>*(Conjugate Match)* | **GaAs MESFET**<br>$f = 3, 4, 5\text{ GHz}$, $Z_0 = 50\,\Omega$ | **3 GHz:** $0.80\angle-89^\circ, 0.03\angle 56^\circ, 2.86\angle 99^\circ, 0.76\angle-41^\circ$<br>**4 GHz:** $0.72\angle-116^\circ, 0.03\angle 57^\circ, 2.60\angle 76^\circ, 0.73\angle-54^\circ$<br>**5 GHz:** $0.66\angle-142^\circ, 0.03\angle 62^\circ, 2.39\angle 54^\circ, 0.72\angle-68^\circ$ | — | • 3 GHz: $K = 0.77, \|\Delta\| = 0.592$ (Unstable)<br>• 4 GHz: $K = 1.19, \|\Delta\| = 0.487$ (Stable)<br>• 5 GHz: $K = 1.53, \|\Delta\| = 0.418$ (Stable)<br>• Tại 4 GHz:<br>  $\Gamma_{S,\text{opt}} = 0.872\angle 123^\circ, \Gamma_{L,\text{opt}} = 0.876\angle 61^\circ$<br>  $G_{T,\max} = 16.7\text{ dB}$ ($G_S=6.20, G_0=8.30, G_L=2.22$)<br>  Dây chêm vào: $d_1=0.120\lambda, l_1=0.206\lambda$<br>  Dây chêm ra: $d_2=0.206\lambda, l_2=0.206\lambda$ |
| **Ví dụ 12.4**<br>*(Specified Gain)* | **Unilateral FET ($S_{12}=0$)**<br>$f = 3, 4, 5\text{ GHz}$, $Z_0 = 50\,\Omega$ | **3 GHz:** $0.80\angle-90^\circ, 0, 2.8\angle 100^\circ, 0.66\angle-50^\circ$<br>**4 GHz:** $0.75\angle-120^\circ, 0, 2.5\angle 80^\circ, 0.60\angle-70^\circ$<br>**5 GHz:** $0.71\angle-140^\circ, 0, 2.3\angle 60^\circ, 0.58\angle-85^\circ$ | Mục tiêu: $G = 11\text{ dB}$ tại 4 GHz | • $G_{S,\max} = 3.6\text{ dB}, G_{L,\max} = 1.9\text{ dB}, G_0 = 8.0\text{ dB}, G_{TU,\max} = 13.5\text{ dB}$<br>• Vòng $G_S = 3\text{ dB}: C_S = 0.706\angle 120^\circ, R_S = 0.166$<br>• Vòng $G_S = 2\text{ dB}: C_S = 0.627\angle 120^\circ, R_S = 0.294$<br>• Vòng $G_L = 1\text{ dB}: C_L = 0.520\angle 70^\circ, R_L = 0.303$<br>• Vòng $G_L = 0\text{ dB}: C_L = 0.440\angle 70^\circ, R_L = 0.440$<br>• Chọn $G_S=2\text{ dB}, G_L=1\text{ dB} \implies \Gamma_S = 0.33\angle 120^\circ, \Gamma_L = 0.22\angle 70^\circ$ |
| **Ví dụ 12.5**<br>*(LNA Design)* | **GaAs MESFET**<br>$f = 4\text{ GHz}$, $Z_0 = 50\,\Omega$ | $S_{11} = 0.6\angle-60^\circ$<br>$S_{12} = 0.05\angle 26^\circ$<br>$S_{21} = 1.9\angle 81^\circ$<br>$S_{22} = 0.5\angle-60^\circ$ | $F_{\min} = 1.6\text{ dB}$<br>$\Gamma_{\text{opt}} = 0.62\angle 100^\circ$<br>$R_N = 20\,\Omega$ ($r_n = 0.40$) | • $K = 2.78, \|\Delta\| = 0.37, U = 0.059$<br>• Dải sai số đơn hướng: $[-0.50\text{ dB}, +0.53\text{ dB}]$<br>• Vòng $F = 2.0\text{ dB}: N = 0.0986, C_F = 0.56\angle 100^\circ, R_F = 0.24$<br>• Vòng $G_S = 1.0\text{ dB}: C_S = 0.52\angle 60^\circ, R_S = 0.300$<br>• Vòng $G_S = 1.5\text{ dB}: C_S = 0.56\angle 60^\circ, R_S = 0.205$<br>• Vòng $G_S = 1.7\text{ dB}: C_S = 0.58\angle 60^\circ, R_S = 0.150$<br>• Chọn $\Gamma_S = 0.53\angle 75^\circ \implies G_S = 1.7\text{ dB}, F = 2.0\text{ dB}$<br>• Chọn $\Gamma_L = S_{22}^* = 0.5\angle 60^\circ \implies G_L = 1.25\text{ dB}$<br>• Độ lợi đơn hướng $G_{TU} = 8.53\text{ dB}$ (CAD $G_T \approx 8.36\text{ dB}$) |

---

## CÁC NHIỆM VỤ THỰC THI CHI TIẾT (TASKS)

### Task 1: Khắc phục triệt để lỗi Inotify Queue Overflow
- **Mục tiêu:** Vô hiệu hóa việc `watchdog` quét đệ quy các thư mục lớn (`.refs`, `.git`, v.v.) gây tràn kernel inotify buffer.
- **Thực hiện:**
  - Tạo file cấu hình Streamlit `Project/.streamlit/config.toml` với:
    ```toml
    [server]
    fileWatcherType = "poll"
    runOnSave = false
    ```
  - Cập nhật `.vscode/settings.json` bổ sung các mẫu loại trừ chi tiết cho `files.watcherExclude`:
    `"**/Project/.refs/**": true`, `"**/.refs/**": true`, `"**/data/**": false`.
  - Cung cấp câu lệnh shell để người dùng tăng dung lượng hàng đợi hệ thống nếu cần (`sudo sysctl fs.inotify.max_user_watches=524288`).

### Task 2: Cập nhật dữ liệu chuẩn và kiểm thử Ví dụ 12.2 (Triquint GaN HEMT 1.9 GHz)
- **Tệp sửa đổi:**
  - `Project/data/pozar_ex12_2.s2p`: Thay toàn bộ nội dung bằng tham số GaN HEMT tại 1.9 GHz:
    ```
    # GHz S MA R 50
    1.9  0.869 -159.0  4.250 61.0  0.031 -9.0  0.507 -117.0
    ```
  - `Project/tests/test_pozar_12_2.py`:
    - Kiểm thử $|\Delta| = 0.336 \pm 0.002$.
    - Kiểm thử $K = 0.383 \pm 0.002$ ($K < 1 \implies$ `is_unconditionally_stable is False`).
    - Kiểm thử $\mu = 0.678 \pm 0.002$.
    - Kiểm thử vòng tròn ổn định tải: $C_L = 1.59\angle 132^\circ, R_L = 0.915$.
    - Kiểm thử vòng tròn ổn định nguồn: $C_S = 1.09\angle 162^\circ, R_S = 0.205$.
    - Đối chuẩn độc lập với `scikit-rf`.

### Task 3: Cập nhật dữ liệu chuẩn và kiểm thử Ví dụ 12.3 (GaAs MESFET 3, 4, 5 GHz)
- **Tệp sửa đổi:**
  - `Project/data/pozar_ex12_3.s2p`: Bổ sung đầy đủ 3 điểm tần số (3.0, 4.0, 5.0 GHz).
  - `Project/tests/test_pozar_12_3.py`:
    - Kiểm thử hệ số ổn định $K(f)$ và $|\Delta(f)|$ tại cả 3 tần số (khẳng định tại 3 GHz là $K = 0.77 < 1$, tại 4 và 5 GHz là $K > 1$).
    - Kiểm thử điểm liên hợp tối ưu tại 4 GHz: $\Gamma_{S,\text{opt}} = 0.872\angle 123^\circ, \Gamma_{L,\text{opt}} = 0.876\angle 61^\circ$.
    - Kiểm thử độ lợi $G_{T,\max} = 16.7\text{ dB}$.
    - Kiểm thử kích thước dây chêm $d_1 = 0.120\lambda, l_1 = 0.206\lambda$ và $d_2 = 0.206\lambda, l_2 = 0.206\lambda$.

### Task 4: Đồng bộ dữ liệu và kiểm thử Ví dụ 12.4 & 12.5
- **Tệp sửa đổi:**
  - `Project/data/pozar_ex12_4.s2p` & `Project/tests/test_pozar_12_4.py`:
    - Rà soát khớp nối chính xác 3 tần số, các vòng tròn $G_S = 2, 3\text{ dB}$, $G_L = 0, 1\text{ dB}$, và điểm chọn $\Gamma_S = 0.33\angle 120^\circ, \Gamma_L = 0.22\angle 70^\circ$.
  - `Project/data/pozar_ex12_5.s2p` & `Project/tests/test_pozar_12_5.py`:
    - Kiểm thử vòng nhiễu $F = 2.0\text{ dB}$ ($C_F = 0.56\angle 100^\circ, R_F = 0.24$).
    - Kiểm thử các vòng độ lợi $G_S = 1.0, 1.5, 1.7\text{ dB}$ ($C_S, R_S$).
    - Kiểm thử điểm tối ưu $\Gamma_S = 0.53\angle 75^\circ \implies G_S = 1.7\text{ dB}, F = 2.0\text{ dB}$.
    - Kiểm thử độ lợi tổng $G_{TU} = 8.53\text{ dB}$ và thực tế $G_T = 8.36\text{ dB}$.

### Task 5: Chạy lại toàn bộ 27 Unit Tests & Cập nhật Báo cáo kỹ thuật
- **Kiểm tra tự động:** Chạy `pytest Project/tests` đảm bảo 100% 27 tests PASS với sai số $< 0.1\%$.
- **Cập nhật tài liệu:**
  - Cập nhật bảng đối chuẩn trong `Project/docs/report_ktsct_detai9.md` phản ánh chính xác thông số Triquint GaN HEMT 1.9 GHz của Ví dụ 12.2 và bảng 3 tần số của Ví dụ 12.3 & 12.4.
  - Cập nhật nhật ký `Project/docs/PROGRESS.md`.

