"""
Streamlit Web Application: Microwave Amplifier Design Studio (Đề tài 9 - Core Pipeline).
100% Pure Python, NumPy, SciPy & Matplotlib (Zero scikit-rf imports in src/ or app.py).

Luồng xử lý cốt lõi (Dataflow DAG):
  1. Nạp dữ liệu (.s2p, nhập tay [S]/Noise, hoặc Presets Pozar / BFP420 / HXTR6102)
  2. Rút gọn SFG Mason (Steps A -> D) & 4 Độ lợi công suất (GT, GA, GP, GTU, U)
  3. Phân tích Ổn định (K, Delta, mu, mu', Vòng tròn CS/RS, CL/RL)
  4. Đồ thị Smith tự dựng & Đề xuất (Gamma_S, Gamma_L) theo Cách A (Gain - Noise - VSWR)
     hoặc Phối hợp liên hợp / Chọn tay, hỗ trợ Đơn hướng <-> Song hướng
  5. Tổng hợp Mạch phối hợp (Single-Stub Open/Short & L-Section LC + Kích thước vi dải mm)
  6. Mô phỏng khép kín (ABCD Co-Sim) & Kiểm chứng / Xuất Qucs-S cho Single-Stub
"""

import os
import sys
import shutil
import tempfile
from typing import Optional

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

import streamlit as st
import numpy as np

from src.io.s2p_parser import TouchstoneParser
from src.core.device import RFDevice
from src.core.circles import (
    calculate_unilateral_gain_circles,
    calculate_operating_gain_circle,
    calculate_available_gain_circle,
    calculate_noise_circle,
    calculate_vswr_circle,
)
from src.core.power_gains import calculate_unilateral_gains
from src.core.cosim import (
    generate_qucss_single_stub_netlist,
    generate_qucss_single_stub_schematic,
    run_qucss_simulation,
    export_cosim_s2p_string,
)
from src.pipeline.dag_engine import execute_core_dag
from src.viz.plotters import (
    create_dual_smith_chart_figure,
    create_frequency_response_figure,
    create_cosim_frequency_response_figure,
    create_cosim_vswr_figure,
)


st.set_page_config(
    page_title="Microwave Amplifier Design Studio - Đề tài 9",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = os.path.join(current_dir, "data")
PRESET_FILES = {
    "Infineon BFP420 (SiGe HBT, 2.4 GHz + Noise)": os.path.join(DATA_DIR, "bfp420.s2p"),
    "Avago HXTR6102 (BJT Slide EE5013, 2.5 GHz + Noise)": os.path.join(DATA_DIR, "hxtr6102.s2p"),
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


st.title("📡 Bộ Công Cụ Thiết Kế Khuếch Đại Vi Ba Trên Đồ Thị Smith (Đề Tài 9)")
st.caption("Kiến trúc Dataflow DAG thuần Python/NumPy/Matplotlib | Kiểm chứng Pozar, scikit-rf & Qucs-S")

# ==============================================================================
# SIDEBAR: NGUỒN DỮ LIỆU & CẤU HÌNH LUỒNG CỐT LÕI
# ==============================================================================
st.sidebar.header("1. Nguồn Dữ Liệu Linh Kiện")
input_mode = st.sidebar.radio(
    "Phương thức nhập:",
    ["Presets (Pozar / BFP420 / HXTR6102)", "Tải file Touchstone (.s2p)", "Nhập tay thông số [S]"]
)

device: Optional[RFDevice] = None
s2p_path_active: Optional[str] = None
s2p_filename_active: str = "device.s2p"

if input_mode == "Presets (Pozar / BFP420 / HXTR6102)":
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
    f_ghz_in = st.sidebar.number_input("Tần số f0 (GHz):", value=4.0, min_value=0.01, max_value=100.0, step=0.1)
    z0_in = st.sidebar.number_input("Trở kháng Z0 (Ω):", value=50.0, min_value=1.0, max_value=1000.0, step=5.0)
    fmt_choice = st.sidebar.selectbox("Định dạng S:", ["MA (Biên độ, Góc °)", "DB (dB, Góc °)", "RI (Thực, Ảo)"])
    fmt_key = "MA" if "MA" in fmt_choice else ("DB" if "DB" in fmt_choice else "RI")

    c1, c2 = st.sidebar.columns(2)
    with c1:
        s11_a = st.number_input("S11 (1):", value=0.75, format="%.4f")
        s21_a = st.number_input("S21 (1):", value=2.50, format="%.4f")
        s12_a = st.number_input("S12 (1):", value=0.00, format="%.4f")
        s22_a = st.number_input("S22 (1):", value=0.60, format="%.4f")
    with c2:
        s11_b = st.number_input("S11 (2):", value=-120.0, format="%.2f")
        s21_b = st.number_input("S21 (2):", value=80.0, format="%.2f")
        s12_b = st.number_input("S12 (2):", value=0.0, format="%.2f")
        s22_b = st.number_input("S22 (2):", value=-100.0, format="%.2f")

    has_noise_manual = st.sidebar.checkbox("Nhập tham số nhiễu (Noise)", value=False)
    if has_noise_manual:
        nc1, nc2 = st.sidebar.columns(2)
        with nc1:
            fmin_in = st.number_input("Fmin (dB):", value=1.6, step=0.1)
            gopt_mag_in = st.number_input("|Γ_opt|:", value=0.62, min_value=0.0, max_value=0.99, step=0.05)
        with nc2:
            rn_in = st.number_input("rn (Rn/Z0):", value=0.40, min_value=0.01, step=0.05)
            gopt_ang_in = st.number_input("∠Γ_opt (°):", value=100.0, step=5.0)
    else:
        fmin_in = gopt_mag_in = gopt_ang_in = rn_in = None

    device = RFDevice.from_manual(
        frequency=f_ghz_in * 1e9,
        z0=z0_in,
        s11_val=(s11_a, s11_b),
        s21_val=(s21_a, s21_b),
        s12_val=(s12_a, s12_b),
        s22_val=(s22_a, s22_b),
        format_type=fmt_key,
        fmin_db=fmin_in,
        gamma_opt_val=(gopt_mag_in, gopt_ang_in) if has_noise_manual else None,
        rn=rn_in,
        name=dev_name,
    )
    s2p_filename_active = "manual_device.s2p"

if device is None:
    st.info("Vui lòng chọn hoặc tải lên dữ liệu linh kiện để bắt đầu.")
    st.stop()

# Tần số khảo sát (cho phép chọn điểm có sẵn hoặc nhập tự do trong dải để nội suy)
st.sidebar.header("2. Tần Số & Mô Hình Phân Tích")
freq_list_ghz = [float(f / 1e9) for f in device.frequencies]
if len(freq_list_ghz) > 1:
    use_interp_freq = st.sidebar.checkbox("Nội suy tần số tùy ý", value=False)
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
    st.sidebar.write(f"Tần số đơn điểm: `{f0_ghz:.3f} GHz`")

f0_hz = f0_ghz * 1e9

model_choice = st.sidebar.radio(
    "Chế độ mô hình (Model):",
    ["Song hướng (Bilateral: S12 ≠ 0)", "Đơn hướng (Unilateral: S12 = 0)"],
    index=0,
)
bilateral_mode = "Bilateral" in model_choice

# ==============================================================================
# SIDEBAR: CHẾ ĐỘ ĐỀ XUẤT (ΓS, ΓL) - CÁCH A & CHỌN TAY
# ==============================================================================
st.sidebar.header("3. Đề Xuất (ΓS, ΓL) & Phối Hợp")
design_choice = st.sidebar.radio(
    "Phương pháp chọn điểm làm việc:",
    [
        "Phối hợp liên hợp cực đại (Conjugate Match)",
        "Cách A: Đánh đổi Gain - Noise - VSWR",
        "Chọn tay (Manual ΓS, ΓL -> Simulator)",
    ],
    index=0,
)

max_nf_db: Optional[float] = None
max_vswr_in: float = 2.0
max_vswr_out: float = 1.5
manual_gs: Optional[complex] = None
manual_gl: Optional[complex] = None

if "Conjugate" in design_choice:
    design_mode = "conjugate"
elif "Cách A" in design_choice:
    design_mode = "tradeoff"
    if device.has_noise and device.noise_data:
        fmin_at_f0 = device.get_noise_at_freq(f0_hz).fmin_db
        max_nf_db = st.sidebar.slider(
            "Ngưỡng nhiễu tối đa F_max (dB):",
            min_value=float(round(fmin_at_f0, 2)),
            max_value=float(round(fmin_at_f0 + 3.0, 2)),
            value=float(round(fmin_at_f0 + 0.4, 2)),
            step=0.05,
        )
    else:
        st.sidebar.caption("ℹ️ Linh kiện chưa có khối Noise -> tối ưu theo Gain & VSWR.")
    max_vswr_in = st.sidebar.slider("Ngưỡng VSWR_in tối đa:", 1.05, 5.0, 2.0, step=0.05)
    max_vswr_out = st.sidebar.slider("Ngưỡng VSWR_out tối đa:", 1.05, 5.0, 1.5, step=0.05)
else:
    design_mode = "manual"
    mc1, mc2 = st.sidebar.columns(2)
    with mc1:
        gs_mag = st.slider("|ΓS|", 0.0, 0.95, 0.50, step=0.01)
        gl_mag = st.slider("|ΓL|", 0.0, 0.95, 0.59, step=0.01)
    with mc2:
        gs_ang = st.slider("∠ΓS (°)", -180.0, 180.0, 110.0, step=1.0)
        gl_ang = st.slider("∠ΓL (°)", -180.0, 180.0, 72.0, step=1.0)
    manual_gs = gs_mag * np.exp(1j * np.radians(gs_ang))
    manual_gl = gl_mag * np.exp(1j * np.radians(gl_ang))

matching_choice = st.sidebar.selectbox(
    "Kiểu mạch phối hợp:",
    ["Single-Stub Dây Chêm Hở (Open)", "Single-Stub Dây Chêm Ngắn (Short)", "L-Section (L-C tập trung)"],
)
if "Open" in matching_choice:
    matching_type, stub_type = "single_stub", "open"
elif "Short" in matching_choice:
    matching_type, stub_type = "single_stub", "short"
else:
    matching_type, stub_type = "l_section", "open"

sub_choice = st.sidebar.selectbox(
    "Phiến đế vi dải (Microstrip):",
    ["Rogers RO4003C (εr=3.55, h=0.813mm)", "FR-4 (εr=4.4, h=1.6mm)", "Rogers RO4350B (εr=3.66, h=0.508mm)", "Tùy chỉnh"],
)
if "RO4003C" in sub_choice:
    er_val, h_val = 3.55, 0.813
elif "FR-4" in sub_choice:
    er_val, h_val = 4.4, 1.6
elif "RO4350B" in sub_choice:
    er_val, h_val = 3.66, 0.508
else:
    er_val = st.sidebar.number_input("εr:", value=3.55, min_value=1.0, step=0.05)
    h_val = st.sidebar.number_input("Độ dày h (mm):", value=0.813, min_value=0.05, step=0.05)

# ==============================================================================
# THỰC THI CORE DATAFLOW DAG PIPELINE
# ==============================================================================
state = execute_core_dag(
    device=device,
    target_freq_hz=f0_hz,
    design_mode=design_mode,
    bilateral=bilateral_mode,
    max_nf_db=max_nf_db,
    max_vswr_in=max_vswr_in,
    max_vswr_out=max_vswr_out,
    manual_gamma_s=manual_gs,
    manual_gamma_l=manual_gl,
    matching_type=matching_type,
    stub_type=stub_type,
    er=er_val,
    h_mm=h_val,
    run_cosim=True,
)

for warn_msg in state.warnings:
    st.warning(f"⚠️ {warn_msg}")

# Thanh KPI tổng quan
stab = state.stability
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Rollett K", f"{stab.K:.4f}" if np.isfinite(stab.K) else "∞")
k2.metric("|Δ|", f"{abs(stab.delta):.4f}")
k3.metric("Edwards-Sinsky μ", f"{stab.mu:.4f}")
k4.metric("Độ lợi GT", f"{state.achieved_gt_db:.2f} dB")
k5.metric("VSWR_in / VSWR_out", f"{state.vswr_in:.2f} / {state.vswr_out:.2f}")
k6.metric(
    "Hệ số nhiễu F",
    f"{state.achieved_nf_db:.2f} dB" if state.achieved_nf_db is not None else "N/A",
)

# ==============================================================================
# 4 TABS CỐT LÕI
# ==============================================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "1. 🕸️ SFG Mason & Ổn Định",
    "2. 🎯 Đồ Thị Smith & Đánh Đổi",
    "3. 🔧 Mạch Phối Hợp & Vi Dải",
    "4. 📊 Co-Simulation & Qucs-S",
])

# --- TAB 1: SFG MASON & STABILITY ---
with tab1:
    st.subheader("Rút Gọn Đồ Thị Dòng Tín Hiệu (Mason's Rule Steps A → D) & Độ Ổn Định")
    sfg = state.sfg_breakdown
    c_left, c_right = st.columns(2)

    with c_left:
        st.markdown("**Bước A–D (Pozar 4.5 & 12.1):**")
        sb = sfg["step_b"]
        sc = sfg["step_c"]
        sd = sfg["step_d"]
        st.write(f"- Nút sóng: `{', '.join(sfg['step_a_nodes'])}`")
        st.write(f"- Đường tiến $P_1 = S_{{21}}$: `{abs(sb['p1']):.4f} ∠ {np.degrees(np.angle(sb['p1'])):.1f}°`")
        st.write(f"- Vòng lặp đơn $L_1, L_2, L_3$: `|L1|={abs(sb['l1']):.4f}`, `|L2|={abs(sb['l2']):.4f}`, `|L3|={abs(sb['l3']):.4f}`")
        st.write(f"- Định thức $\\Delta$: `{abs(sc['delta']):.4f} ∠ {np.degrees(np.angle(sc['delta'])):.1f}°`")
        st.write(f"- $\\Gamma_{{\\text{{in}}}}$: `{abs(sd['gamma_in']):.4f} ∠ {np.degrees(np.angle(sd['gamma_in'])):.1f}°`")
        st.write(f"- $\\Gamma_{{\\text{{out}}}}$: `{abs(sd['gamma_out']):.4f} ∠ {np.degrees(np.angle(sd['gamma_out'])):.1f}°`")
        st.write(f"- Hàm truyền $b_2/b_S$: `{abs(sd['b2_bs']):.4f} ∠ {np.degrees(np.angle(sd['b2_bs'])):.1f}°`")

    with c_right:
        st.markdown("**4 Loại Độ Lợi Công Suất & Chỉ số Đơn Hướng $U$:**")
        gains = sfg["gains"]
        uni = sfg["unilateral"]
        st.table({
            "Tham số": ["Transducer Gain (GT)", "Available Gain (GA)", "Operating Gain (GP)", "Unilateral Gain (GTU)", "Unilateral U"],
            "Giá trị": [
                f"{gains['gt_db']:.3f} dB",
                f"{gains['ga_db']:.3f} dB",
                f"{gains['gp_db']:.3f} dB",
                f"{gains['gtu_db']:.3f} dB",
                f"{uni['u']:.4f} (biên lỗi [{uni['u_low_db']:.2f}, {uni['u_high_db']:.2f}] dB)",
            ],
        })
        st.info(
            "🟢 Ổn định vô điều kiện (K > 1 và |Δ| < 1)."
            if stab.is_unconditionally_stable
            else "🔴 Ổn định có điều kiện (K < 1 hoặc |Δ| ≥ 1) — cần chọn (ΓS, ΓL) trong vùng ổn định."
        )

    if len(device.frequencies) > 1:
        ts_raw = TouchstoneData(
            frequencies=device.frequencies,
            s_matrices=device.s_matrices,
            z0=device.z0,
            has_noise=device.has_noise,
            noise_data=device.noise_data,
        )
        st.pyplot(create_frequency_response_figure(ts_raw))

# --- TAB 2: SMITH CHART & GAIN-NOISE-VSWR TRADEOFF ---
with tab2:
    st.subheader("Đồ Thị Smith Tự Dựng: Vòng Tròn Ổn Định, Độ Lợi, Nhiễu & Đẳng VSWR")
    s_eff = state.s_data.get_at_freq(f0_hz).copy()
    if not bilateral_mode:
        s_eff[0, 1] = 0.0j

    src_gain_circs = []
    load_gain_circs = []
    if bilateral_mode and abs(s_eff[0, 1]) > 1e-12:
        ga_cur = sfg["gains"]["ga_db"]
        gp_cur = sfg["gains"]["gp_db"]
        for d in (0.0, 1.0):
            if np.isfinite(ga_cur):
                src_gain_circs.append((calculate_available_gain_circle(s_eff, ga_cur - d), f"Ga={ga_cur-d:.1f} dB"))
            if np.isfinite(gp_cur):
                load_gain_circs.append((calculate_operating_gain_circle(s_eff, gp_cur - d), f"Gp={gp_cur-d:.1f} dB"))
    else:
        ug = calculate_unilateral_gains(s_eff)
        for g_val in (max(0.0, ug.GS_max_db - 1.0), max(0.0, ug.GS_max_db - 2.0)):
            src_gain_circs.append((calculate_unilateral_gain_circles(s_eff[0, 0], g_val, ug.GS_max_db), f"GS={g_val:.1f} dB"))
        for g_val in (max(0.0, ug.GL_max_db - 1.0), max(0.0, ug.GL_max_db - 2.0)):
            load_gain_circs.append((calculate_unilateral_gain_circles(s_eff[1, 1], g_val, ug.GL_max_db), f"GL={g_val:.1f} dB"))

    noise_circs = []
    gamma_opt_plot = None
    if state.noise_data is not None:
        fmin_v, gamma_opt_plot, rn_v = state.noise_data.get_at_freq(f0_hz)
        f_levels = [round(fmin_v + 0.2, 2), round(fmin_v + 0.5, 2)]
        if max_nf_db is not None and max_nf_db not in f_levels:
            f_levels.insert(0, round(max_nf_db, 2))
        for fl in f_levels[:3]:
            noise_circs.append((calculate_noise_circle(fl, fmin_v, gamma_opt_plot, rn_v), f"F={fl:.2f} dB"))

    src_vswr_circs = []
    load_vswr_circs = []
    if state.chosen_gamma_l is not None:
        for tv in sorted(set([round(max(1.1, max_vswr_in), 2), 1.5, 2.0]))[:2]:
            src_vswr_circs.append((
                calculate_vswr_circle(s_eff, tv, plane="source", fixed_gamma=state.chosen_gamma_l, bilateral=bilateral_mode),
                f"VSWR_in={tv:.2f}",
            ))
    if state.chosen_gamma_s is not None:
        for tv in sorted(set([round(max(1.1, max_vswr_out), 2), 1.5]))[:2]:
            load_vswr_circs.append((
                calculate_vswr_circle(s_eff, tv, plane="load", fixed_gamma=state.chosen_gamma_s, bilateral=bilateral_mode),
                f"VSWR_out={tv:.2f}",
            ))

    fig_smith = create_dual_smith_chart_figure(
        stab=stab,
        source_gain_circles=src_gain_circs,
        load_gain_circles=load_gain_circs,
        noise_circles=noise_circs,
        source_vswr_circles=src_vswr_circs,
        load_vswr_circles=load_vswr_circs,
        gamma_s_chosen=state.chosen_gamma_s,
        gamma_l_chosen=state.chosen_gamma_l,
        gamma_ms=state.gamma_ms,
        gamma_ml=state.gamma_ml,
        gamma_opt=gamma_opt_plot,
    )
    st.pyplot(fig_smith)

    st.markdown(
        f"**Điểm thiết kế hiện hành ({'Song hướng' if bilateral_mode else 'Đơn hướng'}):** "
        f"`ΓS = {abs(state.chosen_gamma_s):.4f} ∠ {np.degrees(np.angle(state.chosen_gamma_s)):.2f}°` | "
        f"`ΓL = {abs(state.chosen_gamma_l):.4f} ∠ {np.degrees(np.angle(state.chosen_gamma_l)):.2f}°`"
    )

# --- TAB 3: MATCHING & MICROSTRIP ---
with tab3:
    st.subheader("Tổng Hợp Mạch Phối Hợp Trở Kháng & Kích Thước Vi Dải (mm)")
    col_m1, col_m2 = st.columns(2)
    in_net = state.input_matching
    out_net = state.output_matching

    if matching_type == "single_stub":
        with col_m1:
            st.markdown(f"### Mạch Ngõ Vào (`{in_net.topology}`)")
            sr = in_net.stub_result
            pd = in_net.physical_dimensions
            st.write(f"- $Z_S$ mục tiêu: `{in_net.z_target.real:.2f} {in_net.z_target.imag:+.2f}j Ω`")
            st.write(f"- Đoạn dây nối tiếp $d_1$: `{sr.d_wavelength:.4f} λ` (`{pd['d_mm']:.2f} mm`)")
            st.write(f"- Chiều dài stub $l_1$: `{sr.l_wavelength:.4f} λ` (`{pd['l_mm']:.2f} mm`)")
            st.write(f"- Bề rộng đường $50\\,\\Omega$ ($W$): `{pd['w_mm']:.2f} mm` ($\\varepsilon_{{eff}}={pd['er_eff']:.3f}$)")

        with col_m2:
            st.markdown(f"### Mạch Ngõ Ra (`{out_net.topology}`)")
            sr = out_net.stub_result
            pd = out_net.physical_dimensions
            st.write(f"- $Z_L$ mục tiêu: `{out_net.z_target.real:.2f} {out_net.z_target.imag:+.2f}j Ω`")
            st.write(f"- Đoạn dây nối tiếp $d_2$: `{sr.d_wavelength:.4f} λ` (`{pd['d_mm']:.2f} mm`)")
            st.write(f"- Chiều dài stub $l_2$: `{sr.l_wavelength:.4f} λ` (`{pd['l_mm']:.2f} mm`)")
            st.write(f"- Bề rộng đường $50\\,\\Omega$ ($W$): `{pd['w_mm']:.2f} mm` ($\\lambda_g={pd['lambda_g_mm']:.2f}$ mm)")
    else:
        with col_m1:
            st.markdown("### Mạch L-Section Ngõ Vào (LC)")
            ls = in_net.l_section_result
            if ls:
                u1 = f"{ls.comp1_value*1e9:.3f} nH" if ls.comp1_type == "L" else f"{ls.comp1_value*1e12:.3f} pF"
                u2 = f"{ls.comp2_value*1e9:.3f} nH" if ls.comp2_type == "L" else f"{ls.comp2_value*1e12:.3f} pF"
                st.write(f"- Cấu hình: `{ls.topology}`")
                st.write(f"- Phần tử 1 ({ls.comp1_type}): `{u1}`")
                st.write(f"- Phần tử 2 ({ls.comp2_type}): `{u2}`")
        with col_m2:
            st.markdown("### Mạch L-Section Ngõ Ra (LC)")
            ls = out_net.l_section_result
            if ls:
                u1 = f"{ls.comp1_value*1e9:.3f} nH" if ls.comp1_type == "L" else f"{ls.comp1_value*1e12:.3f} pF"
                u2 = f"{ls.comp2_value*1e9:.3f} nH" if ls.comp2_type == "L" else f"{ls.comp2_value*1e12:.3f} pF"
                st.write(f"- Cấu hình: `{ls.topology}`")
                st.write(f"- Phần tử 1 ({ls.comp1_type}): `{u1}`")
                st.write(f"- Phần tử 2 ({ls.comp2_type}): `{u2}`")

# --- TAB 4: CO-SIMULATION & QUCS-S VERIFICATION ---
with tab4:
    st.subheader("Mô Phỏng Toàn Mạch (ABCD Cascade) & Kiểm Chứng Qucs-S (Single-Stub)")
    cosim = state.co_simulation
    qucs_cosim = None
    qucs_netlist_txt = ""
    qucs_sch_txt = ""

    if matching_type == "single_stub":
        f_start = max(1e6, f0_hz * 0.75)
        f_stop = f0_hz * 1.25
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
            n_points=51,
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
            n_points=51,
            z0=state.z0,
        )

        has_qucsator = shutil.which("qucsator_rf") is not None
        if has_qucsator:
            run_qucs_btn = st.checkbox("Chạy kiểm chứng đối chiếu trực tiếp bằng Qucs-S (qucsator_rf)", value=True)
            if run_qucs_btn:
                try:
                    with tempfile.TemporaryDirectory() as tmpdir:
                        s2p_tmp_path = os.path.join(tmpdir, s2p_filename_active)
                        if s2p_path_active and os.path.exists(s2p_path_active) and bilateral_mode:
                            shutil.copyfile(s2p_path_active, s2p_tmp_path)
                        else:
                            # Hỗ trợ cả nhập tay, upload hoặc chế độ đơn hướng S12=0
                            dev_export = RFDevice(
                                name=device.name,
                                z0=device.z0,
                                frequencies=device.frequencies,
                                s_matrices=device.s_matrices.copy(),
                                has_noise=device.has_noise,
                                noise_data=device.noise_data,
                            )
                            if not bilateral_mode:
                                dev_export.s_matrices[:, 0, 1] = 0.0j
                            with open(s2p_tmp_path, "w", encoding="utf-8") as fp:
                                fp.write(_device_to_s2p_text(dev_export))
                        qucs_cosim = run_qucss_simulation(qucs_netlist_txt, working_dir=tmpdir)

                    idx_q = int(np.argmin(np.abs(qucs_cosim.frequencies - f0_hz)))
                    idx_p = int(np.argmin(np.abs(cosim.frequencies - f0_hz)))
                    diff_gt = abs(qucs_cosim.s21_db[idx_q] - cosim.s21_db[idx_p])
                    st.success(
                        f"✅ Qucs-S (`qucsator_rf`) chạy thành công tại $f_0 = {f0_ghz:.3f}$ GHz: "
                        f"`|S21| = {qucs_cosim.s21_db[idx_q]:.2f} dB` (sai lệch vs ABCD Python: `{diff_gt:.4f} dB`), "
                        f"`|S11| = {qucs_cosim.s11_db[idx_q]:.1f} dB`, `|S22| = {qucs_cosim.s22_db[idx_q]:.1f} dB`."
                    )
                except Exception as exc:
                    st.error(f"Lỗi chạy Qucs-S: {exc}")
        else:
            st.info("ℹ️ Không tìm thấy `qucsator_rf` trên hệ thống; chỉ hiển thị ABCD Co-Sim và cho phép xuất file Qucs-S.")

    if cosim is not None:
        st.pyplot(create_cosim_frequency_response_figure(cosim, target_freq_hz=f0_hz, qucs_cosim=qucs_cosim))
        st.pyplot(create_cosim_vswr_figure(cosim, target_freq_hz=f0_hz, qucs_cosim=qucs_cosim))

        st.markdown("### 📥 Xuất Kết Quả Mô Phỏng & Sơ Đồ Mạch")
        dl1, dl2, dl3 = st.columns(3)
        with dl1:
            if matching_type == "single_stub" and qucs_sch_txt:
                st.download_button(
                    "📐 Tải Sơ Đồ Qucs-S (.sch)",
                    data=qucs_sch_txt,
                    file_name=f"amp_single_stub_{stub_type}.sch",
                    mime="text/plain",
                )
        with dl2:
            if matching_type == "single_stub" and qucs_netlist_txt:
                st.download_button(
                    "📄 Tải Netlist Qucsator (.net)",
                    data=qucs_netlist_txt,
                    file_name=f"amp_single_stub_{stub_type}.net",
                    mime="text/plain",
                )
        with dl3:
            s2p_out_txt = export_cosim_s2p_string(qucs_cosim if qucs_cosim is not None else cosim, z0=state.z0)
            st.download_button(
                "📊 Tải S-Parameters Toàn Mạch (.s2p)",
                data=s2p_out_txt,
                file_name="matched_amplifier_cosim.s2p",
                mime="text/plain",
            )
