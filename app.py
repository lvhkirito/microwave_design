"""
Streamlit Web Application: Microwave Amplifier Design Studio (Đề tài 9 - Core Pipeline).
100% Pure Python, NumPy, SciPy & Matplotlib (Zero scikit-rf imports in src/ or app.py).

Luồng thiết kế chuẩn 4 bước (nhân quả, tối ưu UX cho kỹ sư vi ba):
  - Sidebar (Bước 0): Nạp linh kiện (.s2p / Presets / Nhập tay [S] + Noise) & chọn tần số f0.
  - Tab 1: Phân tích [S]/Noise, Khảo sát Ổn định (K, |Δ|, μ, μ', CS/RS, CL/RL),
           Hệ số U -> Chọn mô hình Song hướng / Đơn hướng, Rút gọn SFG Mason & 4 độ lợi.
  - Tab 2: Đồ thị Smith kép (đầy đủ họ vòng tròn + nhãn trực tiếp) & Đề xuất dải phương án
           khả thi (Pareto: Gain - Noise - VSWR) / Liên hợp / Chọn tay (ΓS, ΓL).
  - Tab 3: Tổng hợp mạch phối hợp (Single-Stub Open/Short & L-Section LC chọn nghiệm 1/2),
           tính kích thước vi dải (mm) & vẽ sơ đồ mạch trực quan.
  - Tab 4: Mô phỏng khép kín (ABCD Co-Sim), chạy trực tiếp Qucs-S (qucsator_rf) cho cả
           Single-Stub & L-Section, bảng đối chiếu sai số tại f0 và xuất .sch / .net / .s2p.
"""

import os
import sys
import shutil
import tempfile
from typing import List, Optional, Tuple

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

import streamlit as st
import numpy as np

from src.io.s2p_parser import TouchstoneParser, TouchstoneData
from src.core.device import RFDevice
from src.core.stability import calculate_stability
from src.core.power_gains import (
    calculate_unilateral_gains,
    calculate_unilateral_figure_of_merit,
    calculate_available_gain,
    calculate_operating_gain,
)
from src.core.circles import (
    calculate_unilateral_gain_circles,
    calculate_operating_gain_circle,
    calculate_available_gain_circle,
    calculate_noise_circle,
    calculate_vswr_circle,
)
from src.core.matching import (
    calculate_conjugate_match,
    suggest_tradeoff_candidates,
    design_for_specified_gain,
    synthesize_l_section,
)
from src.core.cosim import (
    run_single_stub_cosim,
    run_l_section_cosim,
    generate_qucss_single_stub_netlist,
    generate_qucss_single_stub_schematic,
    generate_qucss_l_section_netlist,
    generate_qucss_l_section_schematic,
    run_qucss_simulation,
    export_cosim_s2p_string,
    verify_broadband_stability,
    calculate_cosim_bandwidth_and_rl,
)
from src.pipeline.dag_engine import execute_core_dag
from src.viz.plotters import (
    create_single_smith_chart_figure,
    create_dual_smith_chart_figure,
    create_frequency_response_figure,
    create_cosim_frequency_response_figure,
    create_cosim_vswr_figure,
    create_matching_schematic_figure,
)


st.set_page_config(
    page_title="Microwave Amplifier Design Studio - Đề tài 9",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = os.path.join(current_dir, "data")
PRESET_FILES = {
    "Pozar Ví dụ 12.2 (GaN HEMT 1.9 GHz, K < 1)": os.path.join(DATA_DIR, "pozar_ex12_2.s2p"),
    "Pozar Ví dụ 12.3 (GaAs MESFET 3-5 GHz, Conjugate)": os.path.join(DATA_DIR, "pozar_ex12_3.s2p"),
    "Pozar Ví dụ 12.4 (FET 3-5 GHz, Unilateral S12=0)": os.path.join(DATA_DIR, "pozar_ex12_4.s2p"),
    "Pozar Ví dụ 12.5 (GaAs FET 4 GHz, LNA + Noise)": os.path.join(DATA_DIR, "pozar_ex12_5.s2p"),
}


def _device_to_s2p_text(dev: RFDevice) -> str:
    """Chuyển RFDevice (kể cả nhập tay) sang chuỗi Touchstone .s2p (MA, GHZ) để chạy Qucs-S."""
    lines = [
        f"! Exported from RF CAD Studio: {dev.name}",
        f"# GHZ S MA R {dev.z0:.1f}",
    ]
    for f, S in zip(dev.frequencies, dev.s_matrices):
        vals = []
        for r, c in ((0, 0), (1, 0), (0, 1), (1, 1)):
            vals.append(f"{abs(S[r, c]):.6f} {np.angle(S[r, c], deg=True):.3f}")
        lines.append(f"{f/1e9:.6f} " + " ".join(vals))
    if dev.has_noise and dev.noise_data:
        lines.append("! NOISE PARAMETERS")
        for n in dev.noise_data:
            lines.append(
                f"{n.frequency/1e9:.6f} {n.fmin_db:.4f} "
                f"{abs(n.gamma_opt):.6f} {np.angle(n.gamma_opt, deg=True):.3f} {n.rn:.6f}"
            )
    return "\n".join(lines) + "\n"


def _fmt_polar(z: complex, mag_digits: int = 4, ang_digits: int = 1) -> str:
    if not np.isfinite(z):
        return "∞"
    return f"{abs(z):.{mag_digits}f} ∠ {np.degrees(np.angle(z)):.{ang_digits}f}°"


def _fmt_polar_tex(z: complex, mag_digits: int = 4, ang_digits: int = 1) -> str:
    """Định dạng số phức dạng cực cho KaTeX (đặt TRONG cặp $...$, không dùng backtick)."""
    if not np.isfinite(z):
        return r"\infty"
    return f"{abs(z):.{mag_digits}f}\\angle {np.degrees(np.angle(z)):.{ang_digits}f}^{{\\circ}}"


def _fmt_lc_label(ctype: str, value: float) -> str:
    if value <= 1e-18:
        return "Nối thẳng (0 H)" if ctype == "L" else "Hở mạch (0 F)"
    return f"{value*1e9:.3f} nH" if ctype == "L" else f"{value*1e12:.3f} pF"


def _init_manual_gamma_state():
    st.session_state.setdefault("manual_gs_mag", 0.50)
    st.session_state.setdefault("manual_gs_ang", 110.0)
    st.session_state.setdefault("manual_gl_mag", 0.59)
    st.session_state.setdefault("manual_gl_ang", 72.0)


_init_manual_gamma_state()

# ==============================================================================
# HEADER & LỘ TRÌNH 4 BƯỚC TRỰC QUAN
# ==============================================================================
st.title("📡 Bộ Công Cụ Thiết Kế Khuếch Đại Vi Ba Trên Đồ Thị Smith")

# Chỗ đặt trước cho thanh KPI tổng quan (cập nhật ngay sau khi có DesignState, không trễ 1 nhịp)
kpi_container = st.container()

# ==============================================================================
# SIDEBAR (GIAI ĐOẠN 0): CHỈ NẠP DỮ LIỆU LINH KIỆN & CHỌN TẦN SỐ f0
# ==============================================================================
st.sidebar.header("Bước 0: Nguồn Linh Kiện & Tần Số")
input_mode = st.sidebar.radio(
    "Phương thức nhập:",
    ["Presets (Pozar Ví dụ 12.2 – 12.5)", "Tải file Touchstone (.s2p)", "Nhập tay thông số [S]"],
    help="Chọn dữ liệu chuẩn trong thư viện, tải file .s2p thực tế, hoặc nhập tay ma trận [S] bất kỳ.",
)

device: Optional[RFDevice] = None
s2p_path_active: Optional[str] = None
s2p_filename_active: str = "device.s2p"

if input_mode == "Presets (Pozar Ví dụ 12.2 – 12.5)":
    preset_choice = st.sidebar.selectbox("Chọn bộ dữ liệu:", list(PRESET_FILES.keys()))
    s2p_path_active = PRESET_FILES[preset_choice]
    s2p_filename_active = os.path.basename(s2p_path_active)
    ts_data = TouchstoneParser(s2p_path_active).parse()
    device = RFDevice.from_touchstone_data(ts_data, name=preset_choice)

elif input_mode == "Tải file Touchstone (.s2p)":
    uploaded_file = st.sidebar.file_uploader("Tải lên file .s2p:", type=["s2p", "txt"])
    if uploaded_file is not None:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".s2p") as tmp:
            tmp.write(uploaded_file.getbuffer())
            tmp_path = tmp.name
        try:
            ts_data = TouchstoneParser(tmp_path).parse()
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        s2p_filename_active = uploaded_file.name
        device = RFDevice.from_touchstone_data(ts_data, name=uploaded_file.name)
        st.sidebar.success(f"Đã nạp: {uploaded_file.name}")

else:
    dev_name = st.sidebar.text_input("Tên linh kiện:", value="Custom Transistor")
    z0_in = st.sidebar.number_input("Trở kháng chuẩn Z0 (Ω):", value=50.0, min_value=1.0, max_value=1000.0, step=5.0)
    fmt_choice = st.sidebar.selectbox("Định dạng S:", ["MA (Biên độ, Góc °)", "DB (dB, Góc °)", "RI (Thực, Ảo)"])
    fmt_key = "MA" if "MA" in fmt_choice else ("DB" if "DB" in fmt_choice else "RI")
    manual_freq_mode = st.sidebar.radio(
        "Số điểm tần số nhập:",
        ["1 tần số", "Bảng đa tần (nhiều tần số)"],
        horizontal=True,
    )

    if manual_freq_mode == "1 tần số":
        f_ghz_in = st.sidebar.number_input("Tần số f0 (GHz):", value=4.0, min_value=0.01, max_value=100.0, step=0.1)
        c1, c2 = st.sidebar.columns(2)
        with c1:
            s11_a = st.number_input("S11 (1):", value=0.60, format="%.4f")
            s21_a = st.number_input("S21 (1):", value=1.90, format="%.4f")
            s12_a = st.number_input("S12 (1):", value=0.05, format="%.4f")
            s22_a = st.number_input("S22 (1):", value=0.50, format="%.4f")
        with c2:
            s11_b = st.number_input("S11 (2):", value=-60.0, format="%.2f")
            s21_b = st.number_input("S21 (2):", value=81.0, format="%.2f")
            s12_b = st.number_input("S12 (2):", value=26.0, format="%.2f")
            s22_b = st.number_input("S22 (2):", value=-60.0, format="%.2f")
        manual_rows = [{
            "freq_ghz": f_ghz_in,
            "s11_a": s11_a, "s11_b": s11_b,
            "s21_a": s21_a, "s21_b": s21_b,
            "s12_a": s12_a, "s12_b": s12_b,
            "s22_a": s22_a, "s22_b": s22_b,
        }]
    else:
        st.sidebar.caption("Nhập bảng [S] nhiều tần số (có thể thêm/xóa dòng):")
        default_multi_rows = [
            {"freq_ghz": 3.0, "s11_a": 0.80, "s11_b": -89.0, "s21_a": 2.86, "s21_b": 99.0, "s12_a": 0.03, "s12_b": 56.0, "s22_a": 0.76, "s22_b": -41.0},
            {"freq_ghz": 4.0, "s11_a": 0.72, "s11_b": -116.0, "s21_a": 2.60, "s21_b": 76.0, "s12_a": 0.03, "s12_b": 57.0, "s22_a": 0.73, "s22_b": -54.0},
            {"freq_ghz": 5.0, "s11_a": 0.66, "s11_b": -142.0, "s21_a": 2.39, "s21_b": 54.0, "s12_a": 0.03, "s12_b": 62.0, "s22_a": 0.72, "s22_b": -68.0},
        ]
        edited_rows = st.sidebar.data_editor(
            default_multi_rows,
            num_rows="dynamic",
            use_container_width=True,
            key="manual_s_table",
        )
        manual_rows = [r for r in edited_rows if r.get("freq_ghz") is not None] or default_multi_rows

    has_noise_manual = st.sidebar.checkbox("Bổ sung tham số nhiễu (Noise)", value=False)
    noise_rows_manual = None
    rn_is_ohms = False
    if has_noise_manual:
        rn_unit = st.sidebar.radio("Đơn vị điện trở nhiễu:", ["rn = RN / Z0 (chuẩn hóa)", "RN (Ω)"], horizontal=True)
        rn_is_ohms = "RN (Ω)" in rn_unit
        nc1, nc2 = st.sidebar.columns(2)
        with nc1:
            fmin_in = st.number_input("Fmin (dB):", value=1.6, step=0.1)
            gopt_mag_in = st.number_input("|Γ_opt|:", value=0.62, min_value=0.0, max_value=0.99, step=0.05)
        with nc2:
            rn_default = 20.0 if rn_is_ohms else 0.40
            rn_label = "RN (Ω):" if rn_is_ohms else "rn (Rn/Z0):"
            rn_in = st.number_input(rn_label, value=rn_default, min_value=0.01, step=0.5 if rn_is_ohms else 0.05)
            gopt_ang_in = st.number_input("∠Γ_opt (°):", value=100.0, step=5.0)
        f_noise_ghz = float(manual_rows[min(1, len(manual_rows) - 1)]["freq_ghz"])
        noise_rows_manual = [{
            "freq_ghz": f_noise_ghz,
            "fmin_db": fmin_in,
            "gopt_mag": gopt_mag_in,
            "gopt_ang": gopt_ang_in,
            "rn_val": rn_in,
        }]

    device = RFDevice.from_manual_table(
        rows=manual_rows,
        z0=z0_in,
        format_type=fmt_key,
        noise_rows=noise_rows_manual,
        rn_is_ohms=rn_is_ohms,
        name=dev_name,
    )
    s2p_filename_active = "manual_device.s2p"

if device is None:
    st.info("Vui lòng chọn preset, tải file `.s2p`, hoặc nhập tay thông số `[S]` ở thanh bên trái để bắt đầu.")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.subheader("Tần Số Công Tác")
freq_list_ghz = [float(f / 1e9) for f in device.frequencies]
if len(freq_list_ghz) > 1:
    use_interp_freq = st.sidebar.checkbox(
        "Nội suy tần số tự do",
        value=False,
        help="Cho phép chọn bất kỳ tần số nào nằm giữa các điểm đo trong file .s2p.",
    )
    if use_interp_freq:
        f0_ghz = st.sidebar.slider(
            "Tần số f0 (GHz):",
            min_value=float(min(freq_list_ghz)),
            max_value=float(max(freq_list_ghz)),
            value=float(freq_list_ghz[min(1, len(freq_list_ghz) - 1)]),
            step=0.05,
        )
    else:
        default_idx = 0
        for idx, fg in enumerate(freq_list_ghz):
            if abs(fg - 2.4) < 0.05 or abs(fg - 4.0) < 0.05 or abs(fg - 2.5) < 0.05:
                default_idx = idx
                break
        f0_ghz = st.sidebar.selectbox("Tần số f0 (GHz):", freq_list_ghz, index=default_idx)
else:
    f0_ghz = freq_list_ghz[0]
    st.sidebar.write(f"Tần số đơn điểm: `{f0_ghz:.3f} GHz` | $Z_0 = {device.z0:g}\\,\\Omega$")

f0_hz = f0_ghz * 1e9

# Chỗ đặt trước cho bảng tóm tắt cấu hình đang chạy ở cuối Sidebar
st.sidebar.markdown("---")
sidebar_summary = st.sidebar.container()

# Dữ liệu thô tại f0 (dùng cho Tab 1 trước khi chọn mô hình)
s_raw_f0, _ = device.get_parameters_at_frequency(f0_hz)
noise_f0 = device.get_noise_at_freq(f0_hz)
stab_raw = calculate_stability(s_raw_f0)
u_raw = calculate_unilateral_figure_of_merit(s_raw_f0)

# ==============================================================================
# 4 TABS THEO ĐÚNG TRÌNH TỰ THIẾT KẾ NHÂN QUẢ
# ==============================================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "1. 🕸️ Linh Kiện, Ổn Định & SFG Mason",
    "2. 🎯 Đồ Thị Smith & Đề Xuất (ΓS, ΓL)",
    "3. 🔧 Tổng Hợp Mạch & Sơ Đồ",
    "4. 📊 Co-Simulation & Qucs-S",
])

# ==============================================================================
# TAB 1: KHẢO SÁT LINH KIỆN, ỔN ĐỊNH, CHỌN MÔ HÌNH & RÚT GỌN SFG MASON
# ==============================================================================
with tab1:
    st.info(
        f"**Bước 1 — Khảo sát đặc tính linh kiện `{device.name}` tại $f_0 = {f0_ghz:.3f}$ GHz, $Z_0 = {device.z0:g}\\,\\Omega$:** "
        "Kiểm tra bảng `[S]` & Noise, đánh giá độ ổn định ($K, |\\Delta|, \\mu$) và hệ số đơn hướng $U$ "
        "để quyết định dùng mô hình **Song hướng** hay **Đơn hướng** trước khi chọn $(\\Gamma_S, \\Gamma_L)$ ở Tab 2."
    )

    col_s, col_stab = st.columns(2)
    with col_s:
        st.markdown("#### Bước 1.1: Tham Số Tán Xạ `[S]` & Nhiễu Đầu Vào")
        st.table({
            "Tham số": ["S11", "S21", "S12", "S22"],
            "Dạng cực (|S| ∠ °)": [
                _fmt_polar(s_raw_f0[0, 0]),
                _fmt_polar(s_raw_f0[1, 0]),
                _fmt_polar(s_raw_f0[0, 1]),
                _fmt_polar(s_raw_f0[1, 1]),
            ],
            "Dạng phức (Re + jIm)": [
                f"{s_raw_f0[0, 0].real:+.4f} {s_raw_f0[0, 0].imag:+.4f}j",
                f"{s_raw_f0[1, 0].real:+.4f} {s_raw_f0[1, 0].imag:+.4f}j",
                f"{s_raw_f0[0, 1].real:+.4f} {s_raw_f0[0, 1].imag:+.4f}j",
                f"{s_raw_f0[1, 1].real:+.4f} {s_raw_f0[1, 1].imag:+.4f}j",
            ],
        })
        if noise_f0 is not None:
            st.markdown("**Tham số tạp âm (Noise Parameters tại $f_0$):**")
            st.table({
                "Thông số": ["Fmin (dB)", "Γopt (|Γ| ∠ °)", "rn = Rn / Z0"],
                "Giá trị": [
                    f"{noise_f0.fmin_db:.3f} dB",
                    _fmt_polar(noise_f0.gamma_opt),
                    f"{noise_f0.rn:.4f} (Rn = {noise_f0.rn * device.z0:.2f} Ω)",
                ],
            })
        else:
            st.caption("ℹ️ Linh kiện hiện tại chưa có khối dữ liệu nhiễu (Noise).")

    with col_stab:
        st.markdown("#### Bước 1.2: Khảo Sát Ổn Định & Chọn Mô Hình Phân Tích")
        cs_str = _fmt_polar(stab_raw.CS, 3, 1) if np.isfinite(stab_raw.RS) else "∞"
        rs_str = f"{stab_raw.RS:.3f}" if np.isfinite(stab_raw.RS) else "∞"
        cl_str = _fmt_polar(stab_raw.CL, 3, 1) if np.isfinite(stab_raw.RL) else "∞"
        rl_str = f"{stab_raw.RL:.3f}" if np.isfinite(stab_raw.RL) else "∞"
        st.table({
            "Chỉ tiêu": [
                "Rollett K",
                "|Δ| = |S11·S22 - S12·S21|",
                "Edwards-Sinsky μ / μ'",
                "Vòng Ổn định Nguồn (CS, RS)",
                "Vòng Ổn định Tải (CL, RL)",
                "Hệ số đơn hướng U (biên sai số)",
            ],
            "Giá trị (Dữ liệu gốc)": [
                f"{stab_raw.K:.4f}" if np.isfinite(stab_raw.K) else "∞",
                f"{abs(stab_raw.delta):.4f}",
                f"{stab_raw.mu:.4f} / {stab_raw.mu_prime:.4f}",
                f"CS = {cs_str}, RS = {rs_str}",
                f"CL = {cl_str}, RL = {rl_str}",
                f"U = {u_raw.U:.4f} ([{u_raw.lower_bound_db:+.2f}, {u_raw.upper_bound_db:+.2f}] dB)",
            ],
        })

        if stab_raw.is_unconditionally_stable:
            st.success("🟢 **Ổn định vô điều kiện** ($K > 1$ và $|\\Delta| < 1$): có thể dùng Phối hợp liên hợp cực đại hoặc đánh đổi Gain–Noise–VSWR.")
        else:
            st.warning("🔴 **Ổn định có điều kiện** ($K < 1$ hoặc $|\\Delta| \\ge 1$): cần chọn $(\\Gamma_S, \\Gamma_L)$ tránh miền bất ổn định (khuyến nghị dùng **Cách A** ở Tab 2).")

        if abs(s_raw_f0[0, 1]) < 1e-9:
            st.caption("💡 Linh kiện có $S_{12} = 0$ (đơn hướng tự nhiên).")
        elif max(abs(u_raw.lower_bound_db), abs(u_raw.upper_bound_db)) > 0.5:
            st.caption("💡 Biên sai số đơn hướng $> 0.5\\text{ dB}$ → **khuyến nghị dùng mô hình Song hướng ($S_{12} \\neq 0$)**.")
        else:
            st.caption("💡 Biên sai số đơn hướng nhỏ ($\\le 0.5\\text{ dB}$) → có thể khảo sát cả **Song hướng** lẫn **Đơn hướng ($S_{12}=0$)**.")

        model_choice = st.radio(
            "Chọn mô hình phân tích (Song hướng / Đơn hướng):",
            ["Song hướng (Bilateral: S12 ≠ 0)", "Đơn hướng (Unilateral: S12 = 0)"],
            index=1 if abs(s_raw_f0[0, 1]) < 1e-9 else 0,
            horizontal=True,
            help="Đặt S12=0 áp dụng cho bước thiết kế vòng tròn & chọn (ΓS, ΓL); chỉ số U, độ lợi thực GT và mô phỏng Co-Sim/Qucs-S vẫn giữ linh kiện thật.",
        )
        bilateral_mode = "Bilateral" in model_choice
        if not bilateral_mode and abs(s_raw_f0[0, 1]) >= 1e-9:
            st.caption(
                "ℹ️ Đang dùng **giả thiết đơn hướng ($S_{12}=0$)** để vẽ vòng tròn & thiết kế $(\\Gamma_S, \\Gamma_L)$ "
                "; giá trị $U$, độ lợi thực $G_T$ và Co-Sim/Qucs-S vẫn tính trên linh kiện thật ($S_{12} \\neq 0$)."
            )

    if len(device.frequencies) > 1:
        st.markdown("**Bảng Khảo sát ổn định toàn dải tần:**")
        stab_rows = []
        for f_pt, s_pt in zip(device.frequencies, device.s_matrices):
            st_pt = calculate_stability(s_pt)
            stab_rows.append({
                "f (GHz)": f"{f_pt/1e9:.3f}",
                "Rollett K": f"{st_pt.K:.4f}" if np.isfinite(st_pt.K) else "∞",
                "|Δ|": f"{abs(st_pt.delta):.4f}",
                "μ": f"{st_pt.mu:.4f}",
                "μ'": f"{st_pt.mu_prime:.4f}",
                "Kết luận": "🟢 Vô điều kiện" if st_pt.is_unconditionally_stable else "🔴 Có điều kiện (cần kiểm tra)",
            })
        st.table(stab_rows)

    st.markdown("---")
    # Khu vực SFG Mason sẽ được điền ngay sau khi Tab 2 xác định (ΓS, ΓL)
    sfg_container = st.container()

    if len(device.frequencies) > 1:
        st.markdown("---")
        st.markdown("#### Bước 1.4: Đáp Ứng Tần Số Của Linh Kiện Thô $S(f)$ & $K(f)$")
        ts_raw = TouchstoneData(
            frequencies=device.frequencies,
            s_matrices=device.s_matrices,
            z0=device.z0,
            has_noise=device.has_noise,
            noise_data=device.noise_data,
        )
        st.pyplot(create_frequency_response_figure(ts_raw))

    st.caption("👉 **Bước tiếp theo:** Chuyển sang **Tab 2 (Đồ Thị Smith & Đề Xuất ΓS, ΓL)** để quan sát các họ vòng tròn và chọn điểm làm việc.")

# Ma trận S hiệu dụng theo mô hình đã chọn ở Tab 1
s_eff = np.array(s_raw_f0, dtype=complex).copy()
if not bilateral_mode:
    s_eff[0, 1] = 0.0 + 0.0j
stab_eff = calculate_stability(s_eff)

gamma_ms_eff: Optional[complex] = None
gamma_ml_eff: Optional[complex] = None
if stab_eff.is_unconditionally_stable:
    if abs(s_eff[0, 1]) > 1e-12:
        cm_eff = calculate_conjugate_match(s_eff)
        gamma_ms_eff, gamma_ml_eff = cm_eff.gamma_s_opt, cm_eff.gamma_l_opt
    else:
        gamma_ms_eff = np.conj(s_eff[0, 0])
        gamma_ml_eff = np.conj(s_eff[1, 1])

# ==============================================================================
# TAB 2: ĐỒ THỊ SMITH & ĐỀ XUẤT DẢI PHƯƠNG ÁN (ΓS, ΓL)
# ==============================================================================
with tab2:
    st.info(
        "**Bước 2 — Chọn điểm làm việc $(\\Gamma_S, \\Gamma_L)$ trên Đồ thị Smith:** "
        "Quan sát đồng thời các họ vòng tròn (Ổn định, Độ lợi, Nhiễu, Đẳng VSWR), "
        "lựa chọn 1 phương án từ **dải đề xuất khả thi** (hoặc Phối hợp liên hợp / Chọn tay) để đưa sang bước Tổng hợp mạch."
    )

    strategy_options = [
        "Đề xuất dải phương án đánh đổi",
        "Thiết kế theo Độ lợi chỉ định (Specified Gain)",
        "Phối hợp liên hợp cực đại (Conjugate Match)",
        "Chọn tay tương tác (Manual ΓS, ΓL)",
    ]
    # Mặc định thông minh theo đặc tính đề bài
    if abs(s_raw_f0[0, 1]) < 1e-9:
        default_strat_idx = 1  # Unilateral specified gain (Pozar Ex. 12.4)
    elif not stab_eff.is_unconditionally_stable or noise_f0 is not None:
        default_strat_idx = 0  # Cách A (Pozar 12.2 / Pozar 12.5)
    else:
        default_strat_idx = 2  # Conjugate match (Pozar 12.3)

    design_choice = st.radio(
        "Chiến lược chọn điểm thiết kế:",
        strategy_options,
        index=default_strat_idx,
        horizontal=True,
    )

    max_nf_db: Optional[float] = None
    max_vswr_in: float = 2.0
    max_vswr_out: float = 1.5
    chosen_gs: complex = 0.0 + 0.0j
    chosen_gl: complex = 0.0 + 0.0j
    active_strategy_note: str = ""
    candidates_list = []
    candidate_pts_s: Optional[List[Tuple[complex, str]]] = None
    candidate_pts_l: Optional[List[Tuple[complex, str]]] = None

    if "Cách A" in design_choice:
        enforce_vswr = st.checkbox(
            "Áp dụng ràng buộc ngưỡng VSWR (tắt nếu muốn tìm độ lợi cực đại chỉ theo F_max như Pozar Ex. 12.5)",
            value=True,
        )
        c_th1, c_th2, c_th3 = st.columns(3)
        with c_th1:
            if noise_f0 is not None:
                fmin_at_f0 = float(noise_f0.fmin_db)
                max_nf_db = st.slider(
                    "Ngưỡng nhiễu tối đa F_max (dB):",
                    min_value=float(round(fmin_at_f0, 2)),
                    max_value=float(round(fmin_at_f0 + 3.0, 2)),
                    value=float(round(fmin_at_f0 + 0.4, 2)),
                    step=0.05,
                    help="Chỉ giữ các điểm nguồn ΓS cho hệ số nhiễu F ≤ F_max.",
                )
            else:
                st.caption("ℹ️ Linh kiện không có dữ liệu nhiễu → tối ưu theo **Độ lợi & VSWR**.")
        with c_th2:
            max_vswr_in = st.slider(
                "Ngưỡng VSWR_in tối đa:",
                min_value=1.05,
                max_value=5.0,
                value=2.0,
                step=0.05,
                disabled=not enforce_vswr,
                help="Giới hạn sóng đứng ngõ vào (khuyến nghị ≤ 2.0 cho hầu hết mạch RF).",
            )
        with c_th3:
            max_vswr_out = st.slider(
                "Ngưỡng VSWR_out tối đa:",
                min_value=1.05,
                max_value=5.0,
                value=1.5,
                step=0.05,
                disabled=not enforce_vswr,
                help="Giới hạn sóng đứng ngõ ra.",
            )

        candidates_list = suggest_tradeoff_candidates(
            S=s_raw_f0,
            f_min_db=noise_f0.fmin_db if noise_f0 is not None else None,
            gamma_opt=noise_f0.gamma_opt if noise_f0 is not None else None,
            rn=noise_f0.rn if noise_f0 is not None else None,
            max_nf_db=max_nf_db,
            max_vswr_in=max_vswr_in if enforce_vswr else 1e6,
            max_vswr_out=max_vswr_out if enforce_vswr else 1e6,
            bilateral=bilateral_mode,
        )

        any_feasible = any(c.feasible for c in candidates_list)
        if any_feasible:
            st.success(f"🟢 Tìm thấy **{len(candidates_list)} phương án đề xuất khả thi** trên biên đánh đổi. Hãy chọn 1 phương án bên dưới:")
        else:
            st.warning(
                "🟡 Không có điểm nào thỏa đồng thời mọi ngưỡng quá chặt hiện tại. "
                "Dưới đây là **các phương án gần đạt nhất** (bạn có thể nới nhẹ F_max hoặc VSWR_max ở thanh trượt trên):"
            )

        table_rows = {
            "Mã": [f"PA #{i+1}" for i in range(len(candidates_list))],
            "Chiến lược đề xuất": [c.label for c in candidates_list],
            "ΓS (|Γ| ∠ °)": [_fmt_polar(c.gamma_s, 3, 1) for c in candidates_list],
            "ΓL (|Γ| ∠ °)": [_fmt_polar(c.gamma_l, 3, 1) for c in candidates_list],
            "GT (dB)": [f"{c.gt_db:.2f}" for c in candidates_list],
            "F (dB)": [f"{c.nf_db:.2f}" if c.nf_db is not None else "N/A" for c in candidates_list],
            "VSWR_in / out": [f"{c.vswr_in:.2f} / {c.vswr_out:.2f}" for c in candidates_list],
            "Đánh giá": ["🟢 Đạt" if c.feasible else f"🟡 {c.note}" for c in candidates_list],
        }
        st.table(table_rows)

        cand_labels = [
            f"PA #{i+1}: {c.label} | GT={c.gt_db:.2f} dB"
            + (f", F={c.nf_db:.2f} dB" if c.nf_db is not None else "")
            + f", VSWR={c.vswr_in:.2f}/{c.vswr_out:.2f}"
            for i, c in enumerate(candidates_list)
        ]
        chosen_cand_str = st.selectbox(
            "Chọn phương án đưa sang Bước 3 (Tổng hợp mạch) & Bước 4 (Mô phỏng):",
            cand_labels,
            index=0,
        )
        chosen_cand_idx = cand_labels.index(chosen_cand_str)
        picked = candidates_list[chosen_cand_idx]
        chosen_gs, chosen_gl = picked.gamma_s, picked.gamma_l
        active_strategy_note = f"Cách A — PA #{chosen_cand_idx+1} ({picked.label})"
        candidate_pts_s = [(c.gamma_s, f"#{i+1}") for i, c in enumerate(candidates_list)]
        candidate_pts_l = [(c.gamma_l, f"#{i+1}") for i, c in enumerate(candidates_list)]

    elif "Specified Gain" in design_choice:
        ug_ref = calculate_unilateral_gains(s_eff)
        g_target_default = 11.0 if (ug_ref.G0_db < 11.0 < ug_ref.GTU_max_db) else float(round(min(ug_ref.GTU_max_db - 0.5, ug_ref.G0_db + 1.5), 1))
        sg_c1, sg_c2 = st.columns([1.4, 2.6])
        with sg_c1:
            target_gain_in = st.number_input(
                "Độ lợi mục tiêu G_target (dB):",
                min_value=float(round(ug_ref.G0_db, 2)),
                max_value=float(round(ug_ref.GTU_max_db + 2.0, 2)) if np.isfinite(ug_ref.GTU_max_db) else 40.0,
                value=g_target_default,
                step=0.25,
            )
        with sg_c2:
            st.caption(
                f"Giới hạn đơn hướng tại $f_0$: $G_0 = {ug_ref.G0_db:.2f}\\text{{ dB}}$, "
                f"$G_{{S,\\max}} = {ug_ref.GS_max_db:.2f}\\text{{ dB}}$, "
                f"$G_{{L,\\max}} = {ug_ref.GL_max_db:.2f}\\text{{ dB}}$ $\\Rightarrow$ "
                f"**$G_{{TU,\\max}} = {ug_ref.GTU_max_db:.2f}\\text{{ dB}}$**."
            )

        sg_list = design_for_specified_gain(s_raw_f0, target_gain_db=target_gain_in, bilateral=bilateral_mode)
        if sg_list:
            if sg_list[0].feasible:
                st.success(f"🟢 Tìm thấy **{len(sg_list)} phương án phân bổ $(G_S, G_L)$** đạt $G_{{\\text{{target}}}} = {target_gain_in:.2f}$ dB (ưu tiên gần tâm Smith để tối đa băng thông):")
            else:
                st.warning(f"🟡 {sg_list[0].note}")
            st.table({
                "Mã": [f"SG #{i+1}" for i in range(len(sg_list))],
                "Phân bổ (GS, GL)": [f"GS={c.gs_db:.2f} dB, GL={c.gl_db:.2f} dB" for c in sg_list],
                "ΓS (gần tâm nhất)": [_fmt_polar(c.gamma_s, 3, 1) for c in sg_list],
                "ΓL (gần tâm nhất)": [_fmt_polar(c.gamma_l, 3, 1) for c in sg_list],
                "GTU / GT thực (dB)": [f"{c.gtu_db:.2f} / {c.gt_db:.2f}" for c in sg_list],
                "RL_in (dB)": [f"{c.rl_in_db:.2f}" for c in sg_list],
            })
            sg_labels = [
                f"SG #{i+1}: GS={c.gs_db:.2f} dB, GL={c.gl_db:.2f} dB | ΓS={abs(c.gamma_s):.3f}, ΓL={abs(c.gamma_l):.3f}, RL_in={c.rl_in_db:.1f} dB"
                for i, c in enumerate(sg_list)
            ]
            sg_sel = st.selectbox("Chọn phương án Độ lợi chỉ định:", sg_labels, index=0)
            sg_picked = sg_list[sg_labels.index(sg_sel)]
            chosen_gs, chosen_gl = sg_picked.gamma_s, sg_picked.gamma_l
            active_strategy_note = f"Độ lợi chỉ định {target_gain_in:.2f} dB ({sg_picked.label})"
            candidate_pts_s = [(c.gamma_s, f"#{i+1}") for i, c in enumerate(sg_list)]
            candidate_pts_l = [(c.gamma_l, f"#{i+1}") for i, c in enumerate(sg_list)]

    elif "Conjugate" in design_choice:
        if stab_eff.is_unconditionally_stable and gamma_ms_eff is not None and gamma_ml_eff is not None:
            chosen_gs, chosen_gl = gamma_ms_eff, gamma_ml_eff
            active_strategy_note = "Phối hợp liên hợp cực đại (ΓMS, ΓML)"
            st.success("🟢 Đang dùng nghiệm phối hợp liên hợp đồng thời $(\\Gamma_{MS}, \\Gamma_{ML})$ cho độ lợi cực đại $G_{T,\\max}$ và $\\text{VSWR}_{\\text{in}} = \\text{VSWR}_{\\text{out}} = 1.0$.")
        else:
            st.warning(
                "🔴 Linh kiện hiện có $K < 1$ hoặc $|\\Delta| \\ge 1$ nên **không tồn tại phối hợp liên hợp đồng thời vô điều kiện**. "
                "Hệ thống tự động chọn phương án an toàn nhất trong miền ổn định (khuyến nghị chuyển sang **Cách A** để chủ động kiểm soát ngưỡng)."
            )
            fb_list = suggest_tradeoff_candidates(
                S=s_raw_f0,
                f_min_db=noise_f0.fmin_db if noise_f0 is not None else None,
                gamma_opt=noise_f0.gamma_opt if noise_f0 is not None else None,
                rn=noise_f0.rn if noise_f0 is not None else None,
                max_nf_db=None,
                max_vswr_in=2.0,
                max_vswr_out=2.0,
                bilateral=bilateral_mode,
            )
            chosen_gs, chosen_gl = fb_list[0].gamma_s, fb_list[0].gamma_l
            active_strategy_note = "Fallback an toàn từ Conjugate (K < 1)"

    else:
        # Chế độ chọn tay tương tác ngay tại Tab 2 + nút chọn nhanh
        qb1, qb2, qb3 = st.columns(3)
        with qb1:
            if noise_f0 is not None and st.button("🎯 Đặt LNA tối ưu nhiễu (ΓS = Γopt, ΓL = Γout*)", use_container_width=True):
                g_opt_v = complex(noise_f0.gamma_opt)
                denom_o = 1.0 - s_eff[0, 0] * g_opt_v
                g_out_v = s_eff[1, 1] + (s_eff[0, 1] * s_eff[1, 0] * g_opt_v) / denom_o if abs(denom_o) > 1e-12 else s_eff[1, 1]
                g_l_v = np.conj(g_out_v) if abs(g_out_v) < 0.95 else 0.0j
                st.session_state["manual_gs_mag"] = float(min(0.95, abs(g_opt_v)))
                st.session_state["manual_gs_ang"] = float(np.degrees(np.angle(g_opt_v)))
                st.session_state["manual_gl_mag"] = float(min(0.95, abs(g_l_v)))
                st.session_state["manual_gl_ang"] = float(np.degrees(np.angle(g_l_v)))
        with qb2:
            if gamma_ms_eff is not None and gamma_ml_eff is not None and st.button("⚡ Đặt Phối hợp liên hợp (ΓMS, ΓML)", use_container_width=True):
                st.session_state["manual_gs_mag"] = float(min(0.95, abs(gamma_ms_eff)))
                st.session_state["manual_gs_ang"] = float(np.degrees(np.angle(gamma_ms_eff)))
                st.session_state["manual_gl_mag"] = float(min(0.95, abs(gamma_ml_eff)))
                st.session_state["manual_gl_ang"] = float(np.degrees(np.angle(gamma_ml_eff)))
        with qb3:
            if st.button("🔄 Đặt về gốc phối hợp chuẩn (0, 0)", use_container_width=True):
                st.session_state["manual_gs_mag"] = 0.0
                st.session_state["manual_gs_ang"] = 0.0
                st.session_state["manual_gl_mag"] = 0.0
                st.session_state["manual_gl_ang"] = 0.0

        mc1, mc2, mc3, mc4 = st.columns(4)
        with mc1:
            gs_mag = st.slider("|ΓS|", 0.0, 0.95, key="manual_gs_mag", step=0.01)
        with mc2:
            gs_ang = st.slider("∠ΓS (°)", -180.0, 180.0, key="manual_gs_ang", step=1.0)
        with mc3:
            gl_mag = st.slider("|ΓL|", 0.0, 0.95, key="manual_gl_mag", step=0.01)
        with mc4:
            gl_ang = st.slider("∠ΓL (°)", -180.0, 180.0, key="manual_gl_ang", step=1.0)

        chosen_gs = gs_mag * np.exp(1j * np.radians(gs_ang))
        chosen_gl = gl_mag * np.exp(1j * np.radians(gl_ang))
        active_strategy_note = "Chọn tay tương tác (Manual)"

    # Điều khiển bố cục đồ thị Smith (1 đồ thị gộp Pozar <-> 2 đồ thị tách) & Zoom In/Out
    sm_c1, sm_c2, sm_c3 = st.columns([2.2, 1.5, 1.5])
    with sm_c1:
        smith_layout_mode = st.radio(
            "Chế độ hiển thị Đồ thị Smith:",
            ["Tách 2 Mặt phẳng (Nguồn ΓS | Tải ΓL)", "Gộp chung 1 Đồ thị Smith"],
            index=1 if (abs(s_raw_f0[0, 1]) < 1e-9 or not stab_eff.is_unconditionally_stable) else 0,
            horizontal=True,
            help="Chế độ gộp chung vẽ cả nguồn & tải trên 1 đồ thị giống sách Pozar; chế độ tách 2 mặt phẳng giúp quan sát rõ khi có nhiều vòng tròn chồng lên nhau.",
        )
    with sm_c2:
        zoom_level = st.slider(
            "Zoom In / Zoom Out:",
            min_value=0.5,
            max_value=5.0,
            value=1.0,
            step=0.25,
            help="< 1.0× thu nhỏ để thấy tâm vòng ổn định ngoài đĩa đơn vị (như Pozar Fig. 12.6); > 1.0× phóng to soi giao điểm vòng tròn.",
        )
    with sm_c3:
        zoom_focus = st.selectbox(
            "Tâm phóng to:",
            ["Tâm gốc (0, 0)", "Quanh ΓS đang chọn", "Quanh ΓL đang chọn", "Quanh Γopt (nhiễu thấp)"],
            index=0,
        )

    # Bộ tùy chọn ẩn/hiện lớp vòng tròn & nhập mức đường đẳng trị tùy chỉnh theo đề bài
    def _parse_float_list(raw_txt: str) -> List[float]:
        out: List[float] = []
        for tok in raw_txt.replace(";", ",").split(","):
            tok_s = tok.strip()
            if tok_s:
                try:
                    out.append(float(tok_s))
                except ValueError:
                    pass
        return out

    default_gs_txt = "2.0, 3.0" if ("12.4" in device.name or abs(s_raw_f0[0, 1]) < 1e-9) else ("1.0, 1.5, 1.7" if "12.5" in device.name else "")
    default_gl_txt = "0.0, 1.0" if ("12.4" in device.name or abs(s_raw_f0[0, 1]) < 1e-9) else ""
    default_nf_txt = "2.0" if "12.5" in device.name else ""

    with st.expander("⚙️ Tùy chọn vòng tròn & Mức đường đẳng trị (dB)", expanded=False):
        lc1, lc2, lc3, lc4, lc5 = st.columns(5)
        show_stab_c = lc1.checkbox("Vòng Ổn định", value=True)
        show_gain_c = lc2.checkbox("Vòng Đẳng Độ lợi", value=True)
        show_noise_c = lc3.checkbox("Vòng Đẳng Nhiễu", value=True)
        default_show_vswr = not ("Specified Gain" in design_choice)
        show_vswr_c = lc4.checkbox("Vòng Đẳng VSWR", value=default_show_vswr)
        show_cands_c = lc5.checkbox("Điểm đề xuất (#)", value=True)
        lv1, lv2, lv3 = st.columns(3)
        custom_gs_txt = lv1.text_input("Mức GS / Ga tùy chọn (dB, cách dấu phẩy):", value=default_gs_txt, placeholder="vd: 2.0, 3.0 (trống = tự động)")
        custom_gl_txt = lv2.text_input("Mức GL / Gp tùy chọn (dB, cách dấu phẩy):", value=default_gl_txt, placeholder="vd: 0.0, 1.0 (trống = tự động)")
        custom_nf_txt = lv3.text_input("Mức Nhiễu F tùy chọn (dB, cách dấu phẩy):", value=default_nf_txt, placeholder="vd: 1.8, 2.0 (trống = tự động)")

    custom_gs_vals = _parse_float_list(custom_gs_txt)
    custom_gl_vals = _parse_float_list(custom_gl_txt)
    custom_nf_vals = _parse_float_list(custom_nf_txt)

    # Xây dựng đầy đủ họ vòng tròn kèm nhãn rõ ràng (vd. GS = 2.0 dB, GS = 3.0 dB, GL = 1.0 dB, F = 2.0 dB)
    src_gain_circs: List[Tuple[object, str]] = []
    load_gain_circs: List[Tuple[object, str]] = []
    if show_gain_c:
        if bilateral_mode and abs(s_eff[0, 1]) > 1e-12:
            ga_cur = calculate_available_gain(s_eff, chosen_gs)
            gp_cur = calculate_operating_gain(s_eff, chosen_gl)
            if custom_gs_vals:
                for g_lvl in custom_gs_vals:
                    src_gain_circs.append((calculate_available_gain_circle(s_eff, g_lvl), f"Ga={g_lvl:.1f} dB"))
            else:
                for delta_g in (0.0, 1.0, 2.0):
                    if np.isfinite(ga_cur):
                        g_lvl = ga_cur - delta_g
                        src_gain_circs.append((calculate_available_gain_circle(s_eff, g_lvl), f"Ga={g_lvl:.1f} dB"))
            if custom_gl_vals:
                for g_lvl in custom_gl_vals:
                    load_gain_circs.append((calculate_operating_gain_circle(s_eff, g_lvl), f"Gp={g_lvl:.1f} dB"))
            else:
                for delta_g in (0.0, 1.0, 2.0):
                    if np.isfinite(gp_cur):
                        g_lvl = gp_cur - delta_g
                        load_gain_circs.append((calculate_operating_gain_circle(s_eff, g_lvl), f"Gp={g_lvl:.1f} dB"))
        else:
            ug = calculate_unilateral_gains(s_eff)
            if np.isfinite(ug.GS_max_db):
                gs_levels = [g for g in custom_gs_vals if g < ug.GS_max_db - 1e-3] if custom_gs_vals else sorted(set(
                    round(max(0.0, ug.GS_max_db - dg), 1) for dg in (0.2, 0.5, 1.0)
                ), reverse=True)
                for g_val in gs_levels:
                    if g_val < ug.GS_max_db - 1e-3:
                        src_gain_circs.append((
                            calculate_unilateral_gain_circles(s_eff[0, 0], g_val, ug.GS_max_db),
                            f"GS={g_val:.1f} dB",
                        ))
            if np.isfinite(ug.GL_max_db):
                gl_levels = [g for g in custom_gl_vals if g < ug.GL_max_db - 1e-3] if custom_gl_vals else sorted(set(
                    round(max(0.0, ug.GL_max_db - dg), 1) for dg in (0.2, 0.9, 1.9)
                ), reverse=True)
                for g_val in gl_levels:
                    if g_val < ug.GL_max_db - 1e-3:
                        load_gain_circs.append((
                            calculate_unilateral_gain_circles(s_eff[1, 1], g_val, ug.GL_max_db),
                            f"GL={g_val:.1f} dB",
                        ))

    noise_circs: List[Tuple[object, str]] = []
    gamma_opt_plot = None
    if show_noise_c and noise_f0 is not None:
        fmin_v = float(noise_f0.fmin_db)
        gamma_opt_plot = complex(noise_f0.gamma_opt)
        rn_v = float(noise_f0.rn)
        if custom_nf_vals:
            f_levels = [fl for fl in custom_nf_vals if fl >= fmin_v - 1e-4]
        else:
            f_levels = [round(fmin_v + 0.2, 2), round(fmin_v + 0.4, 2), round(fmin_v + 0.8, 2)]
            if max_nf_db is not None and round(max_nf_db, 2) > fmin_v + 1e-3 and round(max_nf_db, 2) not in f_levels:
                f_levels.insert(0, round(max_nf_db, 2))
            f_levels = sorted(set(f_levels))[:3]
        for fl in f_levels:
            noise_circs.append((calculate_noise_circle(fl, fmin_v, gamma_opt_plot, rn_v), f"F={fl:.2f} dB"))

    src_vswr_circs: List[Tuple[object, str]] = []
    load_vswr_circs: List[Tuple[object, str]] = []
    if show_vswr_c:
        target_in = round(max(1.05, max_vswr_in), 2)
        levels_in = [target_in] + ([1.5] if abs(target_in - 1.5) > 0.05 else [2.0])
        for tv in levels_in:
            src_vswr_circs.append((
                calculate_vswr_circle(s_eff, tv, plane="source", fixed_gamma=chosen_gl, bilateral=bilateral_mode),
                f"VSWR_in={tv:.2f}",
            ))
        target_out = round(max(1.05, max_vswr_out), 2)
        levels_out = [target_out] + ([1.5] if abs(target_out - 1.5) > 0.05 else [2.0])
        for tv in levels_out:
            load_vswr_circs.append((
                calculate_vswr_circle(s_eff, tv, plane="load", fixed_gamma=chosen_gs, bilateral=bilateral_mode),
                f"VSWR_out={tv:.2f}",
            ))

    if "ΓS" in zoom_focus:
        z_center_s = z_center_single = chosen_gs
        z_center_l = chosen_gl
    elif "ΓL" in zoom_focus:
        z_center_single = chosen_gl
        z_center_s = chosen_gs
        z_center_l = chosen_gl
    elif "Γopt" in zoom_focus and gamma_opt_plot is not None:
        z_center_single = z_center_s = gamma_opt_plot
        z_center_l = chosen_gl
    else:
        z_center_single = z_center_s = z_center_l = 0.0j

    if "Gộp chung 1" in smith_layout_mode:
        fig_smith = create_single_smith_chart_figure(
            stab=stab_eff,
            source_gain_circles=src_gain_circs,
            load_gain_circles=load_gain_circs,
            noise_circles=noise_circs,
            source_vswr_circles=src_vswr_circs,
            load_vswr_circles=load_vswr_circs,
            gamma_s_chosen=chosen_gs,
            gamma_l_chosen=chosen_gl,
            gamma_ms=gamma_ms_eff,
            gamma_ml=gamma_ml_eff,
            gamma_opt=gamma_opt_plot,
            show_stability=show_stab_c,
            candidate_points_s=candidate_pts_s if show_cands_c else None,
            candidate_points_l=candidate_pts_l if show_cands_c else None,
            zoom_level=zoom_level,
            zoom_center=z_center_single,
        )
    else:
        fig_smith = create_dual_smith_chart_figure(
            stab=stab_eff,
            source_gain_circles=src_gain_circs,
            load_gain_circles=load_gain_circs,
            noise_circles=noise_circs,
            source_vswr_circles=src_vswr_circs,
            load_vswr_circles=load_vswr_circs,
            gamma_s_chosen=chosen_gs,
            gamma_l_chosen=chosen_gl,
            gamma_ms=gamma_ms_eff,
            gamma_ml=gamma_ml_eff,
            gamma_opt=gamma_opt_plot,
            show_stability=show_stab_c,
            candidate_points_s=candidate_pts_s if show_cands_c else None,
            candidate_points_l=candidate_pts_l if show_cands_c else None,
            zoom_level=zoom_level,
            zoom_center_s=z_center_s,
            zoom_center_l=z_center_l,
        )
    st.pyplot(fig_smith)

    s_ok = stab_eff.is_source_stable(chosen_gs)
    l_ok = stab_eff.is_load_stable(chosen_gl)
    if not (s_ok and l_ok):
        st.error("⚠️ Điểm $(\\Gamma_S, \\Gamma_L)$ hiện tại nằm **ngoài miền ổn định**! Hãy chọn lại điểm trong vùng an toàn trước khi tổng hợp mạch.")
    st.caption(
        f"**Điểm chốt hiện hành ({active_strategy_note}):** "
        f"`ΓS = {_fmt_polar(chosen_gs)}` ({'🟢 Ổn định' if s_ok else '🔴 Bất ổn định'}) | "
        f"`ΓL = {_fmt_polar(chosen_gl)}` ({'🟢 Ổn định' if l_ok else '🔴 Bất ổn định'})"
    )
    st.caption("👉 **Bước tiếp theo:** Chuyển sang **Tab 3 (Tổng Hợp Mạch & Sơ Đồ)** để tổng hợp mạch phối hợp cho cặp $(\\Gamma_S, \\Gamma_L)$ này.")

# ==============================================================================
# TAB 3: TỔNG HỢP MẠCH PHỐI HỢP TRỞ KHÁNG, VI DẢI & SƠ ĐỒ MẠCH
# ==============================================================================
with tab3:
    z0_cur = float(device.z0)
    z_s_preview = z0_cur * (1.0 + chosen_gs) / (1.0 - chosen_gs) if abs(1.0 - chosen_gs) > 1e-12 else complex(1e6, 0.0)
    z_l_preview = z0_cur * (1.0 + chosen_gl) / (1.0 - chosen_gl) if abs(1.0 - chosen_gl) > 1e-12 else complex(1e6, 0.0)

    st.info(
        f"**Bước 3 — Tổng hợp mạch phối hợp từ kết quả Tab 2:** "
        f"$\\Gamma_S = {_fmt_polar(chosen_gs, 3, 1)} \\Rightarrow Z_S = {z_s_preview.real:.2f} {z_s_preview.imag:+.2f}j\\,\\Omega$ | "
        f"$\\Gamma_L = {_fmt_polar(chosen_gl, 3, 1)} \\Rightarrow Z_L = {z_l_preview.real:.2f} {z_l_preview.imag:+.2f}j\\,\\Omega$."
    )

    col_cfg1, col_cfg2 = st.columns(2)
    with col_cfg1:
        matching_choice = st.selectbox(
            "Kiểu mạch phối hợp:",
            [
                "Single-Stub Dây Chêm Hở (Open)",
                "Single-Stub Dây Chêm Ngắn (Short)",
                "L-Section (L-C tập trung)",
            ],
            help="Single-Stub phù hợp mạch vi dải siêu cao tần (Pozar 12.3/12.5); L-Section phù hợp linh kiện tập trung L-C.",
        )
    if "Open" in matching_choice:
        matching_type, stub_type = "single_stub", "open"
    elif "Short" in matching_choice:
        matching_type, stub_type = "single_stub", "short"
    else:
        matching_type, stub_type = "l_section", "open"

    er_val, h_val = 3.55, 0.813
    l_in_idx, l_out_idx = 0, 0

    with col_cfg2:
        if matching_type == "single_stub":
            sub_choice = st.selectbox(
                "Phiến đế vi dải (Microstrip):",
                [
                    "Rogers RO4003C (εr=3.55, h=0.813mm)",
                    "FR-4 (εr=4.4, h=1.6mm)",
                    "Rogers RO4350B (εr=3.66, h=0.508mm)",
                    "Tùy chỉnh",
                ],
            )
            if "RO4003C" in sub_choice:
                er_val, h_val = 3.55, 0.813
            elif "FR-4" in sub_choice:
                er_val, h_val = 4.4, 1.6
            elif "RO4350B" in sub_choice:
                er_val, h_val = 3.66, 0.508
            else:
                ec1, ec2 = st.columns(2)
                er_val = ec1.number_input("εr:", value=3.55, min_value=1.0, step=0.05)
                h_val = ec2.number_input("Độ dày h (mm):", value=0.813, min_value=0.05, step=0.05)
        else:
            l_in_opts_preview = synthesize_l_section(np.conj(z_s_preview), z0=z0_cur, freq_hz=f0_hz)
            l_out_opts_preview = synthesize_l_section(np.conj(z_l_preview), z0=z0_cur, freq_hz=f0_hz)
            lc_c1, lc_c2 = st.columns(2)
            with lc_c1:
                if len(l_in_opts_preview) > 1:
                    in_opt_labels = [
                        f"Nghiệm {i+1}: {o.comp1_type}({_fmt_lc_label(o.comp1_type, o.comp1_value)}) / {o.comp2_type}({_fmt_lc_label(o.comp2_type, o.comp2_value)})"
                        for i, o in enumerate(l_in_opts_preview)
                    ]
                    in_sel = st.selectbox("Nghiệm L-Section ngõ vào:", in_opt_labels, index=0)
                    l_in_idx = in_opt_labels.index(in_sel)
                else:
                    st.caption("Ngõ vào có 1 nghiệm L-Section duy nhất.")
            with lc_c2:
                if len(l_out_opts_preview) > 1:
                    out_opt_labels = [
                        f"Nghiệm {i+1}: {o.comp1_type}({_fmt_lc_label(o.comp1_type, o.comp1_value)}) / {o.comp2_type}({_fmt_lc_label(o.comp2_type, o.comp2_value)})"
                        for i, o in enumerate(l_out_opts_preview)
                    ]
                    out_sel = st.selectbox("Nghiệm L-Section ngõ ra:", out_opt_labels, index=0)
                    l_out_idx = out_opt_labels.index(out_sel)
                else:
                    st.caption("Ngõ ra có 1 nghiệm L-Section duy nhất.")

    # Thực thi Core DAG cho cặp (chosen_gs, chosen_gl) & mạch phối hợp đã chọn (chưa chạy cosim để Tab 4 chỉnh span tức thì)
    state = execute_core_dag(
        device=device,
        target_freq_hz=f0_hz,
        design_mode="manual",
        bilateral=bilateral_mode,
        manual_gamma_s=chosen_gs,
        manual_gamma_l=chosen_gl,
        matching_type=matching_type,
        stub_type=stub_type,
        l_in_idx=l_in_idx,
        l_out_idx=l_out_idx,
        er=er_val,
        h_mm=h_val,
        run_cosim=False,
    )

    in_net = state.input_matching
    out_net = state.output_matching

    col_m1, col_m2 = st.columns(2)
    if matching_type == "single_stub":
        with col_m1:
            st.markdown(f"#### Mạch Ngõ Vào (`{in_net.topology}`)")
            sr = in_net.stub_result
            pd = in_net.physical_dimensions
            st.table({
                "Thông số": [
                    "Trở kháng mục tiêu ZS",
                    "Đoạn dây nối tiếp d1",
                    "Chiều dài dây chêm l1",
                    f"Bề rộng đường {state.z0:g} Ω (W)",
                    "εeff / λg",
                ],
                "Giá trị": [
                    f"{in_net.z_target.real:.2f} {in_net.z_target.imag:+.2f}j Ω",
                    f"{sr.d_wavelength:.4f} λ ({pd['d_mm']:.2f} mm)",
                    f"{sr.l_wavelength:.4f} λ ({pd['l_mm']:.2f} mm)",
                    f"{pd['w_mm']:.2f} mm",
                    f"{pd['er_eff']:.3f} / {pd['lambda_g_mm']:.2f} mm",
                ],
            })
        with col_m2:
            st.markdown(f"#### Mạch Ngõ Ra (`{out_net.topology}`)")
            sr = out_net.stub_result
            pd = out_net.physical_dimensions
            st.table({
                "Thông số": [
                    "Trở kháng mục tiêu ZL",
                    "Đoạn dây nối tiếp d2",
                    "Chiều dài dây chêm l2",
                    f"Bề rộng đường {state.z0:g} Ω (W)",
                    "εeff / λg",
                ],
                "Giá trị": [
                    f"{out_net.z_target.real:.2f} {out_net.z_target.imag:+.2f}j Ω",
                    f"{sr.d_wavelength:.4f} λ ({pd['d_mm']:.2f} mm)",
                    f"{sr.l_wavelength:.4f} λ ({pd['l_mm']:.2f} mm)",
                    f"{pd['w_mm']:.2f} mm",
                    f"{pd['er_eff']:.3f} / {pd['lambda_g_mm']:.2f} mm",
                ],
            })
    else:
        with col_m1:
            st.markdown("#### Mạch L-Section Ngõ Vào (LC)")
            ls = in_net.l_section_result
            if ls:
                st.table({
                    "Thông số": [
                        "Trở kháng mục tiêu ZS",
                        "Cấu hình đấu nối",
                        f"Phần tử 1 ({ls.comp1_type}, phía Gate)",
                        f"Phần tử 2 ({ls.comp2_type}, phía Port 1)",
                    ],
                    "Giá trị": [
                        f"{in_net.z_target.real:.2f} {in_net.z_target.imag:+.2f}j Ω",
                        f"{ls.topology} (Port 1 → P2 → P1 → Gate)",
                        _fmt_lc_label(ls.comp1_type, ls.comp1_value),
                        _fmt_lc_label(ls.comp2_type, ls.comp2_value),
                    ],
                })
        with col_m2:
            st.markdown("#### Mạch L-Section Ngõ Ra (LC)")
            ls = out_net.l_section_result
            if ls:
                st.table({
                    "Thông số": [
                        "Trở kháng mục tiêu ZL",
                        "Cấu hình đấu nối",
                        f"Phần tử 1 ({ls.comp1_type}, phía Drain)",
                        f"Phần tử 2 ({ls.comp2_type}, phía Port 2)",
                    ],
                    "Giá trị": [
                        f"{out_net.z_target.real:.2f} {out_net.z_target.imag:+.2f}j Ω",
                        f"{ls.topology} (Drain → P1 → P2 → Port 2)",
                        _fmt_lc_label(ls.comp1_type, ls.comp1_value),
                        _fmt_lc_label(ls.comp2_type, ls.comp2_value),
                    ],
                })

    st.markdown("#### Sơ Đồ Mạch Phối Hợp Đã Tổng Hợp")
    st.pyplot(create_matching_schematic_figure(in_net, out_net, z0=state.z0, f0_hz=f0_hz, device_name=device.name))
    st.caption("👉 **Bước tiếp theo:** Chuyển sang **Tab 4 (Co-Simulation & Qucs-S)** để mô phỏng toàn mạch, đối chiếu sai số với Qucs-S và tải sơ đồ `.sch` / `.net` / `.s2p`.")

# ==============================================================================
# ĐIỀN DỮ LIỆU ĐỒNG BỘ VÀO KPI ĐẦU TRANG, SIDEBAR SUMMARY VÀ PHẦN SFG CỦA TAB 1
# ==============================================================================
stab = state.stability
sfg = state.sfg_breakdown

with kpi_container:
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Rollett K", f"{stab.K:.4f}" if np.isfinite(stab.K) else "∞")
    k2.metric("|Δ|", f"{abs(stab.delta):.4f}")
    k3.metric("Edwards-Sinsky μ", f"{stab.mu:.4f}")
    k4.metric("Độ lợi GT", f"{state.achieved_gt_db:.2f} dB" if np.isfinite(state.achieved_gt_db) else "-∞ dB")
    v_in_s = f"{state.vswr_in:.2f}" if np.isfinite(state.vswr_in) else "∞"
    v_out_s = f"{state.vswr_out:.2f}" if np.isfinite(state.vswr_out) else "∞"
    k5.metric("VSWR_in / out", f"{v_in_s} / {v_out_s}")
    k6.metric(
        "Hệ số nhiễu F",
        f"{state.achieved_nf_db:.2f} dB" if state.achieved_nf_db is not None else "N/A",
    )

with sidebar_summary:
    st.subheader("Tóm Tắt Luồng Đang Chạy")
    st.markdown(
        f"- **Mô hình:** `{'Song hướng' if bilateral_mode else 'Đơn hướng (S12=0)'}`\n"
        f"- **Chọn điểm:** `{active_strategy_note}`\n"
        f"- **Mạch phối hợp:** `{matching_choice}`"
    )

with sfg_container:
    st.markdown("#### Bước 1.3: Rút Gọn Đồ Thị Dòng Tín Hiệu SFG Bằng Quy Tắc Mason")
    c_left, c_right = st.columns(2)
    sb = sfg["step_b"]
    sc = sfg["step_c"]
    sd = sfg["step_d"]
    with c_left:
        st.markdown("**Trình tự các bước thực hiện:**")
        st.write(f"1. **Xác định các nút sóng:** `{', '.join(sfg['step_a_nodes'])}`")
        st.markdown(
            f"2. **Đường tiến & vòng lặp đơn:** "
            f"$P_1 = S_{{21}} = {_fmt_polar_tex(sb['p1'])}$; "
            f"$|L_1| = {abs(sb['l1']):.4f}$, $|L_2| = {abs(sb['l2']):.4f}$, $|L_3| = {abs(sb['l3']):.4f}$"
        )
        st.markdown(
            f"3. **Cặp vòng không chạm & Định thức đồ thị:** "
            f"$L_1 L_2 = {_fmt_polar_tex(sc['l1_l2'])}$; "
            f"$\\Delta = {_fmt_polar_tex(sc['delta'])}$"
        )
        st.markdown(
            f"4. **Suy ra hệ số phản xạ & hàm truyền sóng:**\n\n"
            f"   - $\\Gamma_{{\\text{{in}}}} = {_fmt_polar_tex(sd['gamma_in'])}$ ; "
            f"$\\Gamma_{{\\text{{out}}}} = {_fmt_polar_tex(sd['gamma_out'])}$\n"
            f"   - $b_2 / b_S = {_fmt_polar_tex(sd['b2_bs'])}$ ; "
            f"$a_1 / b_S = {_fmt_polar_tex(sd['a1_bs'])}$"
        )
    with c_right:
        st.markdown("**4 Loại Độ Lợi Công Suất & Phẩm Chất Đơn Hướng $U$ (tại điểm đang chọn):**")
        gains = sfg["gains"]
        uni = sfg["unilateral"]
        st.table({
            "Tham số": [
                "Transducer Gain (GT)",
                "Available Gain (GA)",
                "Operating Gain (GP)",
                "Unilateral Gain (GTU)",
                "Unilateral U",
            ],
            "Giá trị": [
                f"{gains['gt_db']:.3f} dB",
                f"{gains['ga_db']:.3f} dB",
                f"{gains['gp_db']:.3f} dB",
                f"{gains['gtu_db']:.3f} dB",
                f"{uni['u']:.4f} (biên lỗi [{uni['u_low_db']:+.2f}, {uni['u_high_db']:+.2f}] dB)",
            ],
        })

# ==============================================================================
# TAB 4: MÔ PHỎNG KHÉP KÍN CO-SIMULATION & KIỂM CHỨNG QUCS-S
# ==============================================================================
with tab4:
    st.info(
        f"**Bước 4 — Mô phỏng mạch khép kín & Kiểm chứng độc lập Qucs-S:** "
        f"Đang mô phỏng mạch `{matching_choice}` tổng hợp từ Tab 3 quanh $f_0 = {f0_ghz:.3f}$ GHz ($Z_0 = {state.z0:g}\\,\\Omega$)."
    )

    cs_c1, cs_c2, cs_c3 = st.columns([2, 1.5, 2.5])
    with cs_c1:
        span_pct = st.slider("Dải quét quanh f0 (±%):", min_value=10, max_value=50, value=25, step=5)
    with cs_c2:
        n_cosim_pts = st.selectbox("Số điểm tần số:", [51, 101, 201], index=1)
    with cs_c3:
        has_qucsator = shutil.which("qucsator_rf") is not None
        if has_qucsator:
            run_qucs_btn = st.checkbox(
                "Chạy trực tiếp Qucs-S (qucsator_rf) ngay trên Web",
                value=True,
                help="Gọi trực tiếp engine qucsator_rf của Qucs-S để mô phỏng và đối chiếu từng điểm với ABCD Python.",
            )
        else:
            run_qucs_btn = False
            st.caption("ℹ️ Máy chưa cài `qucsator_rf` → chạy Python ABCD & xuất chuẩn file `.sch`/`.net` để mở trên Qucs-S.")

    f_start = max(1e6, f0_hz * (1.0 - span_pct / 100.0))
    f_stop = f0_hz * (1.0 + span_pct / 100.0)
    if len(state.s_data.frequencies) > 1:
        f_data_min = float(np.min(state.s_data.frequencies))
        f_data_max = float(np.max(state.s_data.frequencies))
        clamp_to_band = st.checkbox(
            f"Giới hạn dải quét trong dải đo của file .s2p ({f_data_min/1e9:.2f} – {f_data_max/1e9:.2f} GHz)",
            value=True,
            help="Đảm bảo cả Python ABCD và Qucs-S nội suy cùng dải dữ liệu đo thực tế, tránh ngoại suy sai lệch ngoài biên.",
        )
        if clamp_to_band:
            f_start = max(f_start, f_data_min)
            f_stop = min(f_stop, f_data_max)
            if f_stop <= f_start:
                f_start, f_stop = f_data_min, f_data_max
    # Mô phỏng khép kín (ABCD & Qucs-S) luôn chạy trên ma trận [S] THẬT của linh kiện
    s_mats_real = state.s_data.s_matrices.copy()

    cosim = None
    qucs_cosim = None
    qucs_netlist_txt = ""
    qucs_sch_txt = ""
    export_prefix = f"amp_single_stub_{stub_type}" if matching_type == "single_stub" else "amp_l_section"

    if matching_type == "single_stub":
        cosim = run_single_stub_cosim(
            frequencies=state.s_data.frequencies,
            s_matrices=s_mats_real,
            f0_hz=f0_hz,
            in_d_lambda=in_net.stub_result.d_wavelength,
            in_l_lambda=in_net.stub_result.l_wavelength,
            out_d_lambda=out_net.stub_result.d_wavelength,
            out_l_lambda=out_net.stub_result.l_wavelength,
            stub_type=stub_type,
            f_start_hz=f_start,
            f_stop_hz=f_stop,
            n_points=n_cosim_pts,
            z0=state.z0,
        )
        qucs_netlist_txt = generate_qucss_single_stub_netlist(
            s2p_filename=s2p_filename_active,
            f0_hz=f0_hz,
            in_d_lambda=in_net.stub_result.d_wavelength,
            in_l_lambda=in_net.stub_result.l_wavelength,
            out_d_lambda=out_net.stub_result.d_wavelength,
            out_l_lambda=out_net.stub_result.l_wavelength,
            stub_type=stub_type,
            f_start_hz=f_start,
            f_stop_hz=f_stop,
            n_points=min(51, n_cosim_pts),
            z0=state.z0,
        )
        qucs_sch_txt = generate_qucss_single_stub_schematic(
            s2p_filename=s2p_filename_active,
            f0_hz=f0_hz,
            in_d_lambda=in_net.stub_result.d_wavelength,
            in_l_lambda=in_net.stub_result.l_wavelength,
            out_d_lambda=out_net.stub_result.d_wavelength,
            out_l_lambda=out_net.stub_result.l_wavelength,
            stub_type=stub_type,
            f_start_hz=f_start,
            f_stop_hz=f_stop,
            n_points=min(51, n_cosim_pts),
            z0=state.z0,
        )
    elif in_net.l_section_result and out_net.l_section_result:
        cosim = run_l_section_cosim(
            frequencies=state.s_data.frequencies,
            s_matrices=s_mats_real,
            f0_hz=f0_hz,
            in_lsec=in_net.l_section_result,
            out_lsec=out_net.l_section_result,
            f_start_hz=f_start,
            f_stop_hz=f_stop,
            n_points=n_cosim_pts,
            z0=state.z0,
        )
        qucs_netlist_txt = generate_qucss_l_section_netlist(
            s2p_filename=s2p_filename_active,
            f0_hz=f0_hz,
            in_lsec=in_net.l_section_result,
            out_lsec=out_net.l_section_result,
            f_start_hz=f_start,
            f_stop_hz=f_stop,
            n_points=min(51, n_cosim_pts),
            z0=state.z0,
        )
        qucs_sch_txt = generate_qucss_l_section_schematic(
            s2p_filename=s2p_filename_active,
            f0_hz=f0_hz,
            in_lsec=in_net.l_section_result,
            out_lsec=out_net.l_section_result,
            f_start_hz=f_start,
            f_stop_hz=f_stop,
            n_points=min(51, n_cosim_pts),
            z0=state.z0,
        )

    if run_qucs_btn and qucs_netlist_txt:
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                s2p_tmp_path = os.path.join(tmpdir, s2p_filename_active)
                if s2p_path_active and os.path.exists(s2p_path_active):
                    shutil.copyfile(s2p_path_active, s2p_tmp_path)
                else:
                    with open(s2p_tmp_path, "w", encoding="utf-8") as fp:
                        fp.write(_device_to_s2p_text(device))
                qucs_cosim = run_qucss_simulation(qucs_netlist_txt, working_dir=tmpdir)
        except Exception as exc:
            st.error(f"Lỗi khi gọi Qucs-S (`qucsator_rf`): {exc}")

    if cosim is not None:
        idx_p = int(np.argmin(np.abs(cosim.frequencies - f0_hz)))
        idx_q = int(np.argmin(np.abs(qucs_cosim.frequencies - f0_hz))) if qucs_cosim is not None else None
        bw_rl_p = calculate_cosim_bandwidth_and_rl(cosim, f0_hz)
        bw_rl_q = calculate_cosim_bandwidth_and_rl(qucs_cosim, f0_hz) if qucs_cosim is not None else None

        # Kiểm tra ổn định băng rộng sau khi gắn mạch phối hợp (Pozar Ex. 12.3 p. 575)
        bb_stab = verify_broadband_stability(cosim)
        if bb_stab["is_stable"]:
            st.success(
                f"🛡️ **Ổn định băng rộng đạt yêu cầu** trên dải `{f_start/1e9:.2f} – {f_stop/1e9:.2f} GHz`: "
                f"`max|S11| = {bb_stab['max_s11_mag']:.4f} < 1`, `max|S22| = {bb_stab['max_s22_mag']:.4f} < 1`."
            )
        else:
            st.error(
                f"⚠️ **Cảnh báo mất ổn định ngoài tần số thiết kế** trên dải `{f_start/1e9:.2f} – {f_stop/1e9:.2f} GHz`: "
                f"`max|S11| = {bb_stab['max_s11_mag']:.4f}` @ `{bb_stab['worst_freq_s11_hz']/1e9:.2f} GHz`, "
                f"`max|S22| = {bb_stab['max_s22_mag']:.4f}` @ `{bb_stab['worst_freq_s22_hz']/1e9:.2f} GHz`!"
            )

        # Bảng đối chiếu sai số tại f0
        st.markdown(f"#### Bảng Đối Chiếu Kết Quả Tại $f_0 = {f0_ghz:.3f}$ GHz")
        if qucs_cosim is not None and idx_q is not None and bw_rl_q is not None:
            diff_s21 = abs(qucs_cosim.s21_db[idx_q] - cosim.s21_db[idx_p])
            diff_s11 = abs(qucs_cosim.s11_db[idx_q] - cosim.s11_db[idx_p])
            diff_s22 = abs(qucs_cosim.s22_db[idx_q] - cosim.s22_db[idx_p])
            diff_vin = abs(qucs_cosim.vswr_in[idx_q] - cosim.vswr_in[idx_p])
            diff_vout = abs(qucs_cosim.vswr_out[idx_q] - cosim.vswr_out[idx_p])
            diff_bw1 = abs(bw_rl_q["bw_1db_pct"] - bw_rl_p["bw_1db_pct"])
            diff_bwpm1 = abs(bw_rl_q["bw_pm1db_pct"] - bw_rl_p["bw_pm1db_pct"])
            st.success(
                f"✅ Qucs-S (`qucsator_rf`) mô phỏng trực tiếp thành công trên linh kiện thật: "
                f"`|S21| = {qucs_cosim.s21_db[idx_q]:.3f} dB` (sai lệch vs ABCD Python: `{diff_s21:.4f} dB`), "
                f"`RL_in = {bw_rl_q['rl_in_db']:.2f} dB`, `BW (±1 dB) = {bw_rl_q['bw_pm1db_pct']:.1f}%`."
            )
            st.table({
                "Thông số tại f0": [
                    "Độ lợi thực |S21| / GT (dB)",
                    "Input Return Loss (RL_in = -|S11|, dB)",
                    "Output Return Loss (RL_out = -|S22|, dB)",
                    "VSWR ngõ vào",
                    "VSWR ngõ ra",
                    "Băng thông 1-dB từ f0 (%)",
                    "Băng thông dao động ±1 dB (%)",
                ],
                "Lý thuyết SFG / DAG": [
                    f"{state.achieved_gt_db:.3f}" + (f" (GTU={sfg['gains']['gtu_db']:.2f})" if not bilateral_mode else ""),
                    "—",
                    "—",
                    f"{state.vswr_in:.3f}" if np.isfinite(state.vswr_in) else "∞",
                    f"{state.vswr_out:.3f}" if np.isfinite(state.vswr_out) else "∞",
                    "—",
                    "—",
                ],
                "Python ABCD Co-Sim": [
                    f"{cosim.s21_db[idx_p]:.3f}",
                    f"{bw_rl_p['rl_in_db']:.2f}",
                    f"{bw_rl_p['rl_out_db']:.2f}",
                    f"{cosim.vswr_in[idx_p]:.3f}",
                    f"{cosim.vswr_out[idx_p]:.3f}",
                    f"{bw_rl_p['bw_1db_pct']:.2f}%",
                    f"{bw_rl_p['bw_pm1db_pct']:.2f}%",
                ],
                "Qucs-S (qucsator_rf)": [
                    f"{qucs_cosim.s21_db[idx_q]:.3f}",
                    f"{bw_rl_q['rl_in_db']:.2f}",
                    f"{bw_rl_q['rl_out_db']:.2f}",
                    f"{qucs_cosim.vswr_in[idx_q]:.3f}",
                    f"{qucs_cosim.vswr_out[idx_q]:.3f}",
                    f"{bw_rl_q['bw_1db_pct']:.2f}%",
                    f"{bw_rl_q['bw_pm1db_pct']:.2f}%",
                ],
                "Sai lệch |ABCD - Qucs|": [
                    f"{diff_s21:.4f} dB",
                    f"{diff_s11:.4f} dB",
                    f"{diff_s22:.4f} dB",
                    f"{diff_vin:.4f}",
                    f"{diff_vout:.4f}",
                    f"{diff_bw1:.2f}%",
                    f"{diff_bwpm1:.2f}%",
                ],
            })
        else:
            st.table({
                "Thông số tại f0": [
                    "Độ lợi thực |S21| / GT (dB)",
                    "Input Return Loss (RL_in = -|S11|, dB)",
                    "Output Return Loss (RL_out = -|S22|, dB)",
                    "VSWR ngõ vào",
                    "VSWR ngõ ra",
                    "Băng thông 1-dB từ f0 (%)",
                    "Băng thông dao động ±1 dB (%)",
                ],
                "Lý thuyết SFG / DAG": [
                    f"{state.achieved_gt_db:.3f}" + (f" (GTU={sfg['gains']['gtu_db']:.2f})" if not bilateral_mode else ""),
                    "—",
                    "—",
                    f"{state.vswr_in:.3f}" if np.isfinite(state.vswr_in) else "∞",
                    f"{state.vswr_out:.3f}" if np.isfinite(state.vswr_out) else "∞",
                    "—",
                    "—",
                ],
                "Python ABCD Co-Sim": [
                    f"{cosim.s21_db[idx_p]:.3f}",
                    f"{bw_rl_p['rl_in_db']:.2f}",
                    f"{bw_rl_p['rl_out_db']:.2f}",
                    f"{cosim.vswr_in[idx_p]:.3f}",
                    f"{cosim.vswr_out[idx_p]:.3f}",
                    f"{bw_rl_p['bw_1db_pct']:.2f}%",
                    f"{bw_rl_p['bw_pm1db_pct']:.2f}%",
                ],
            })

        st.pyplot(create_cosim_frequency_response_figure(cosim, target_freq_hz=f0_hz, qucs_cosim=qucs_cosim))
        st.pyplot(create_cosim_vswr_figure(cosim, target_freq_hz=f0_hz, qucs_cosim=qucs_cosim))

        st.markdown("#### 📥 Xuất Sơ Đồ Qucs-S & Kết Quả Mô Phỏng")
        dl1, dl2, dl3 = st.columns(3)
        with dl1:
            if qucs_sch_txt:
                st.download_button(
                    "📐 Tải Sơ Đồ Qucs-S (.sch)",
                    data=qucs_sch_txt,
                    file_name=f"{export_prefix}.sch",
                    mime="text/plain",
                    use_container_width=True,
                )
        with dl2:
            if qucs_netlist_txt:
                st.download_button(
                    "📄 Tải Netlist Qucsator (.net)",
                    data=qucs_netlist_txt,
                    file_name=f"{export_prefix}.net",
                    mime="text/plain",
                    use_container_width=True,
                )
        with dl3:
            s2p_out_txt = export_cosim_s2p_string(qucs_cosim if qucs_cosim is not None else cosim, z0=state.z0)
            st.download_button(
                "📊 Tải S-Parameters Toàn Mạch (.s2p)",
                data=s2p_out_txt,
                file_name=f"{export_prefix}_cosim.s2p",
                mime="text/plain",
                use_container_width=True,
            )

        if input_mode != "Presets (Pozar Ví dụ 12.2 – 12.5)":
            st.download_button(
                f"🧩 Tải file linh kiện đi kèm cho Qucs-S ({s2p_filename_active})",
                data=_device_to_s2p_text(device),
                file_name=s2p_filename_active,
                mime="text/plain",
                help="Đặt file .s2p này cùng thư mục với file .sch trước khi mở mô phỏng bằng Qucs-S GUI.",
            )
