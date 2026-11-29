"""
Streamlit Web Application: Universal RF & Microwave Amplifier CAD Workbench.
ĐỀ TÀI 9: BỘ CÔNG CỤ THIẾT KẾ KHUẾCH ĐẠI VI BA TRÊN ĐỒ THỊ SMITH
Môn học: Kỹ thuật Siêu cao tần
Lead RF Engineer: Antigravity & User Solo Collaboration
Pure Python & NumPy & Matplotlib implementation.
"""

import os
import sys
from typing import Dict, Any, List, Optional

# Đảm bảo đường dẫn import chuẩn tắc
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

from src.io.s2p_parser import TouchstoneParser, TouchstoneData, NoiseParameter
from src.core.device import RFDevice
from src.core.sfg_mason import solve_amplifier_sfg
from src.core.stability import calculate_stability, StabilityResult
from src.core.stabilization import stabilize_device, StabilizationResult
from src.core.power_gains import (
    calculate_transducer_gain,
    calculate_available_gain,
    calculate_operating_gain,
    calculate_unilateral_gains,
    calculate_unilateral_figure_of_merit
)
from src.core.circles import (
    calculate_unilateral_gain_circles,
    calculate_operating_gain_circle,
    calculate_available_gain_circle,
    calculate_noise_circle,
    Circle,
    NoiseCircle
)
from src.core.matching import calculate_conjugate_match, synthesize_single_stub, synthesize_l_section
from src.core.microstrip import synthesize_microstrip
from src.core.multistage import (
    CascadedAmplifier,
    GeneralCascadedAmplifier,
    synthesize_interstage_matching,
    calculate_friis_noise,
    calculate_friis_noise_n_stages
)
from src.viz.plotters import create_dual_smith_chart_figure, create_frequency_response_figure

# Cấu hình giao diện Streamlit
st.set_page_config(
    page_title="Universal RF Amplifier CAD Workbench - Đề tài 9",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Thư mục dữ liệu chuẩn
DATA_DIR = os.path.join(current_dir, "data")
PRESET_FILES = {
    "Infineon BFP420 (SiGe HBT 2.4 GHz + Noise)": os.path.join(DATA_DIR, "bfp420.s2p"),
    "Pozar Ví dụ 12.2 (Triquint GaN HEMT 1.9 GHz K < 1)": os.path.join(DATA_DIR, "pozar_ex12_2.s2p"),
    "Pozar Ví dụ 12.3 (GaAs MESFET 3-5 GHz Độ lợi Cực đại)": os.path.join(DATA_DIR, "pozar_ex12_3.s2p"),
    "Pozar Ví dụ 12.4 (FET 3-5 GHz Đơn hướng S12=0)": os.path.join(DATA_DIR, "pozar_ex12_4.s2p"),
    "Pozar Ví dụ 12.5 (GaAs MESFET 4 GHz LNA Tạp âm thấp)": os.path.join(DATA_DIR, "pozar_ex12_5.s2p"),
}

# Tiêu đề ứng dụng
st.title("📡 Universal RF Amplifier CAD Workbench on Smith Chart")
st.markdown(r"""
**BÀI TẬP LỚN KỸ THUẬT SIÊU CAO TẦN (2026) — ĐỀ TÀI SỐ 9**  
*Bộ công cụ CAD vi ba vạn năng: Tự do nhập mọi bài toán/linh kiện, ổn định hóa điện trở, vòng tròn song hướng $G_p/G_a$, tổng hợp vi dải milimet và ghép tầng $N$ transistor.*
""")

# ==============================================================================
# SIDEBAR: BỘ NẠP DỮ LIỆU ĐA NĂNG
# ==============================================================================
st.sidebar.header("📁 Nguồn Dữ Liệu Linh Kiện")
input_mode = st.sidebar.radio(
    "Phương thức nhập dữ liệu:",
    ["1. Tải file Touchstone (.s2p)", "2. Nhập tay thông số (Manual Entry)", "3. Presets Giáo trình Pozar"]
)

device: Optional[RFDevice] = None

if input_mode == "1. Tải file Touchstone (.s2p)":
    uploaded_file = st.sidebar.file_uploader("Tải lên file .s2p tùy ý:", type=["s2p", "txt"])
    if uploaded_file is not None:
        temp_path = os.path.join("/tmp", uploaded_file.name)
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        ts_data = TouchstoneParser(temp_path).parse()
        device = RFDevice.from_touchstone_data(ts_data, name=uploaded_file.name)
        st.sidebar.success(f"Đã nạp file: {uploaded_file.name}")
    else:
        st.sidebar.info("Vui lòng tải lên file Touchstone .s2p hoặc chọn phương thức khác.")

elif input_mode == "2. Nhập tay thông số (Manual Entry)":
    st.sidebar.subheader("Nhập thông số tùy biến")
    dev_name = st.sidebar.text_input("Tên linh kiện / Bài toán:", value="Custom Transistor")
    freq_input_ghz = st.sidebar.number_input("Tần số f (GHz):", value=2.40, min_value=0.01, max_value=100.0, step=0.1)
    z0_input = st.sidebar.number_input("Trở kháng chuẩn Z0 (Ω):", value=50.0, min_value=1.0, max_value=1000.0, step=5.0)
    fmt_choice = st.sidebar.selectbox("Định dạng ma trận S:", ["MA (Biên độ, Góc độ)", "DB (dB, Góc độ)", "RI (Thực, Ảo)"])
    fmt_key = "MA" if "MA" in fmt_choice else ("DB" if "DB" in fmt_choice else "RI")

    col_s1, col_s2 = st.sidebar.columns(2)
    with col_s1:
        s11_a = st.number_input("S11 (Part 1):", value=0.60)
        s21_a = st.number_input("S21 (Part 1):", value=2.50)
    with col_s2:
        s11_b = st.number_input("S11 (Part 2):", value=-160.0)
        s21_b = st.number_input("S21 (Part 2):", value=30.0)

    col_s3, col_s4 = st.sidebar.columns(2)
    with col_s3:
        s12_a = st.number_input("S12 (Part 1):", value=0.045)
        s22_a = st.number_input("S22 (Part 1):", value=0.50)
    with col_s4:
        s12_b = st.number_input("S12 (Part 2):", value=16.0)
        s22_b = st.number_input("S22 (Part 2):", value=-90.0)

    has_noise_input = st.sidebar.checkbox("Bổ sung tham số tạp âm (Noise)?", value=True)
    if has_noise_input:
        col_n1, col_n2 = st.sidebar.columns(2)
        with col_n1:
            fmin_in = st.number_input("Fmin (dB):", value=1.5, step=0.1)
            g_opt_mag = st.number_input("|Γ_opt|:", value=0.50, step=0.05)
        with col_n2:
            rn_in = st.number_input("rn (Rn/Z0):", value=0.25, step=0.05)
            g_opt_ang = st.number_input("∠Γ_opt (°):", value=110.0, step=5.0)
    else:
        fmin_in, g_opt_mag, g_opt_ang, rn_in = None, None, None, None

    device = RFDevice.from_manual(
        frequency=freq_input_ghz * 1e9,
        z0=z0_input,
        s11_val=(s11_a, s11_b),
        s21_val=(s21_a, s21_b),
        s12_val=(s12_a, s12_b),
        s22_val=(s22_a, s22_b),
        format_type=fmt_key,
        fmin_db=fmin_in,
        gamma_opt_val=(g_opt_mag, g_opt_ang) if has_noise_input else None,
        rn=rn_in,
        name=dev_name
    )
    st.sidebar.success(f"Đã cập nhật linh kiện: {dev_name}")

else:  # Presets
    preset_choice = st.sidebar.selectbox("Chọn bộ dữ liệu mẫu:", list(PRESET_FILES.keys()))
    file_path = PRESET_FILES[preset_choice]
    ts_data = TouchstoneParser(file_path).parse()
    device = RFDevice.from_touchstone_data(ts_data, name=preset_choice)
    st.sidebar.success(f"Đã nạp preset: {os.path.basename(file_path)}")

if device is None:
    st.info("Vui lòng tải lên file .s2p hoặc chọn phương thức nhập liệu để bắt đầu.")
    st.stop()

# Xử lý chọn tần số (nếu linh kiện quét dải rộng nhiều tần số)
frequencies_ghz = device.frequencies / 1e9
if len(frequencies_ghz) > 1:
    freq_choice = st.sidebar.select_slider(
        "Tần số thiết kế f (GHz):",
        options=[round(float(f), 3) for f in frequencies_ghz],
        value=round(float(frequencies_ghz[min(5, len(frequencies_ghz)-1)]), 3)
    )
    f_current = freq_choice * 1e9
else:
    f_current = float(device.frequencies[0])
    st.sidebar.info(f"Tần số cố định: {f_current / 1e9:.3f} GHz")

# Trích xuất ma trận S và Noise tại tần số hiện tại
S_raw, noise_pt = device.get_parameters_at_frequency(f_current)
z0_current = device.z0

# Đánh giá độ ổn định ban đầu
stab_raw = calculate_stability(S_raw)

# ==============================================================================
# QUẢN LÝ TRẠNG THÁI ỔN ĐỊNH HÓA (STABILIZATION STATE)
# ==============================================================================
use_stabilized = False
S_active = S_raw.copy()
stab_active = stab_raw
stabilization_info: Optional[StabilizationResult] = None

# TẠO CÁC WORKSPACE CHÍNH
tabs = st.tabs([
    "📊 1. Tham số S & SFG Mason",
    "🛡️ 2. Phân tích Ổn định & Ổn định hóa Điện trở",
    "🎯 3. Thiết kế Đơn tầng (Gain/Noise)",
    "📐 4. Mạch Phối hợp & Kích thước Vi dải (mm)",
    "⚡ 5. Ghép tầng Đa Transistor (Extension A)",
    "📑 6. Xuất Báo cáo & CAD Netlist"
])

# ==============================================================================
# TAB 1: THAM SỐ S & ĐỒ THỊ SFG MASON
# ==============================================================================
with tabs[0]:
    st.header(f"Ma trận Tán xạ S ({device.name}) tại f = {f_current / 1e9:.3f} GHz (Z0 = {z0_current} Ω)")
    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Bảng tham số tán xạ 2 cổng")
        s_table = {
            "Tham số": ["S11 (Vào)", "S21 (Thuận)", "S12 (Nghịch)", "S22 (Ra)"],
            "Biên độ |S|": [abs(S_raw[0, 0]), abs(S_raw[1, 0]), abs(S_raw[0, 1]), abs(S_raw[1, 1])],
            "Góc pha (°)": [
                np.angle(S_raw[0, 0], deg=True),
                np.angle(S_raw[1, 0], deg=True),
                np.angle(S_raw[0, 1], deg=True),
                np.angle(S_raw[1, 1], deg=True)
            ],
            "Độ lớn (dB)": [
                20 * np.log10(max(1e-6, abs(S_raw[0, 0]))),
                20 * np.log10(max(1e-6, abs(S_raw[1, 0]))),
                20 * np.log10(max(1e-6, abs(S_raw[0, 1]))),
                20 * np.log10(max(1e-6, abs(S_raw[1, 1])))
            ]
        }
        st.dataframe(s_table, use_container_width=True)

    with col2:
        st.subheader("Rút gọn Đồ thị SFG bằng Quy tắc Mason")
        st.markdown(r"""
        Định thức đồ thị vi ba toàn phần:
        $$\Delta_{\text{SFG}} = (1 - S_{11}\Gamma_S)(1 - S_{22}\Gamma_L) - S_{12}S_{21}\Gamma_S\Gamma_L$$
        """)
        c_s_mag = st.slider("Hệ số phản xạ nguồn |ΓS|:", 0.0, 0.95, 0.0, 0.05)
        c_s_ang = st.slider("Góc pha nguồn ∠ΓS (°):", -180.0, 180.0, 0.0, 5.0)
        c_l_mag = st.slider("Hệ số phản xạ tải |ΓL|:", 0.0, 0.95, 0.0, 0.05)
        c_l_ang = st.slider("Góc pha tải ∠ΓL (°):", -180.0, 180.0, 0.0, 5.0)

        gamma_s_test = c_s_mag * np.exp(1j * np.deg2rad(c_s_ang))
        gamma_l_test = c_l_mag * np.exp(1j * np.deg2rad(c_l_ang))

        sfg_res = solve_amplifier_sfg(S_raw, gamma_s_test, gamma_l_test)

        st.metric("Hệ số phản xạ ngõ vào Γ_in", f"{abs(sfg_res.gamma_in):.3f} ∠ {np.angle(sfg_res.gamma_in, deg=True):.1f}°")
        st.metric("Hệ số phản xạ ngõ ra Γ_out", f"{abs(sfg_res.gamma_out):.3f} ∠ {np.angle(sfg_res.gamma_out, deg=True):.1f}°")
        st.metric("Hàm truyền sóng ngõ ra b2 / bs", f"{abs(sfg_res.transfer_b2_bs):.3f} ∠ {np.angle(sfg_res.transfer_b2_bs, deg=True):.1f}°")

    if len(device.frequencies) > 1:
        st.subheader("Đáp ứng dải tần rộng")
        # Sử dụng dummy touchstone data để vẽ đáp ứng tần số
        fig_freq = create_frequency_response_figure(TouchstoneData(
            frequencies=device.frequencies,
            s_matrices=device.s_matrices,
            z0=device.z0
        ))
        st.pyplot(fig_freq)

# ==============================================================================
# TAB 2: PHÂN TÍCH ỔN ĐỊNH & ỔN ĐỊNH HÓA ĐIỆN TRỞ
# ==============================================================================
with tabs[1]:
    st.header("Khảo sát Ổn định & Ổn định hóa Điện trở Chủ động")

    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    with col_k1:
        st.metric("Hệ số Rollett K", f"{stab_raw.K:.4f}")
    with col_k2:
        st.metric("Định thức |Δ|", f"{abs(stab_raw.delta):.4f}", f"{np.angle(stab_raw.delta, deg=True):.1f}°")
    with col_k3:
        st.metric("Tiêu chuẩn μ (ngõ vào)", f"{stab_raw.mu:.4f}")
    with col_k4:
        st.metric("Tiêu chuẩn μ' (ngõ ra)", f"{stab_raw.mu_prime:.4f}")

    if stab_raw.is_unconditionally_stable:
        st.success("✅ **Trạng thái: Ổn định vô điều kiện (Unconditionally Stable)** tại tần số này. Mọi trở kháng thụ động đều an toàn.")
    else:
        st.warning(f"⚠️ **Trạng thái: Ổn định có điều kiện (K = {stab_raw.K:.3f} < 1)**. Transistor có nguy cơ dao động tự kích!")
        st.write("---")
        st.subheader("🛠️ Bộ Ổn định hóa Điện trở Chủ động (Resistive Stabilization)")
        st.markdown(r"""
        Thêm một điện trở thuần $R$ để triệt tiêu năng lượng hồi tiếp, ép $K \ge K_{\text{target}}$:
        - **Series/Shunt ở ngõ vào:** Ít ảnh hưởng công suất ngõ ra nhưng có thể tăng nhẹ hệ số nhiễu.
        - **Series/Shunt ở ngõ ra:** Bảo toàn hệ số nhiễu ngõ vào cực tốt, suy giảm nhẹ độ lợi.
        """)

        col_st1, col_st2 = st.columns(2)
        with col_st1:
            target_k_user = st.slider("Mục tiêu Rollett K mong muốn:", 1.01, 1.30, 1.10, 0.01)
            topo_user = st.selectbox(
                "Cấu hình điện trở ổn định hóa:",
                ["auto (Tự động chọn tối ưu Gain)", "series_in", "shunt_in", "series_out", "shunt_out"]
            )
            topo_key = "auto" if "auto" in topo_user else topo_user

        stab_res = stabilize_device(S_raw, z0=z0_current, target_k=target_k_user, topology=topo_key)

        with col_st2:
            st.write(f"• **Cấu hình đề xuất:** `{stab_res.topology}`")
            st.write(f"• **Giá trị điện trở R:** `{stab_res.resistor_value:.2f} Ω`")
            st.write(f"• **Hệ số K sau ổn định:** `{stab_res.k_stabilized:.3f}`")
            st.write(f"• **Suy giảm độ lợi ΔG:** `-{stab_res.gain_penalty_db:.2f} dB`")

        apply_stab = st.checkbox("✅ Kích hoạt ma trận S đã ổn định hóa cho các bước thiết kế tiếp theo", value=True)
        if apply_stab:
            use_stabilized = True
            S_active = stab_res.s_stabilized
            stab_active = calculate_stability(S_active)
            stabilization_info = stab_res
            st.info("Đã cập nhật mạng 2 cổng đã ổn định hóa vào Workspace thiết kế.")

    fig_stab = create_dual_smith_chart_figure(stab_active)
    st.pyplot(fig_stab)

# ==============================================================================
# TAB 3: THIẾT KẾ ĐƠN TẦNG (GAIN / NOISE & SMITH CHART STUDIO)
# ==============================================================================
with tabs[2]:
    st.header("Thiết kế Bộ Khuếch đại Đơn tầng (Đơn hướng & Song hướng)")

    design_mode = st.radio(
        "Chế độ thiết kế:",
        ["1. Phối hợp Liên hợp Đồng thời (Maximum Gain)",
         "2. Vòng tròn Đẳng độ lợi Đơn hướng (Unilateral GS, GL)",
         "3. Vòng tròn Đẳng độ lợi Song hướng (Bilateral Gp, Ga)",
         "4. Khuếch đại Nhiễu thấp LNA (Noise Figure vs Gain Trade-off)"]
    )

    chosen_gs = None
    chosen_gl = None

    if "1. Phối hợp Liên hợp Đồng thời" in design_mode:
        st.subheader("Phối hợp Liên hợp Đồng thời (Simultaneous Conjugate Match)")
        if not stab_active.is_unconditionally_stable:
            st.error("Linh kiện chưa đạt ổn định vô điều kiện! Vui lòng kích hoạt Ổn định hóa điện trở ở Tab 2.")
        else:
            match_res = calculate_conjugate_match(S_active)
            gt_max = calculate_transducer_gain(S_active, match_res.gamma_s_opt, match_res.gamma_l_opt)

            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.metric("Γ_S,opt", f"{abs(match_res.gamma_s_opt):.3f} ∠ {np.angle(match_res.gamma_s_opt, deg=True):.1f}°")
            with col_m2:
                st.metric("Γ_L,opt", f"{abs(match_res.gamma_l_opt):.3f} ∠ {np.angle(match_res.gamma_l_opt, deg=True):.1f}°")
            with col_m3:
                st.metric("Độ lợi cực đại GT,max", f"{gt_max:.2f} dB")

            chosen_gs = match_res.gamma_s_opt
            chosen_gl = match_res.gamma_l_opt

            fig_match = create_dual_smith_chart_figure(stab_active, gamma_s_chosen=chosen_gs, gamma_l_chosen=chosen_gl)
            st.pyplot(fig_match)

    elif "2. Vòng tròn Đẳng độ lợi Đơn hướng" in design_mode:
        st.subheader("Thiết kế Độ lợi Đơn hướng (Unilateral Specified Gain)")
        u_gains = calculate_unilateral_gains(S_active)
        u_fom = calculate_unilateral_figure_of_merit(S_active)

        col_u1, col_u2, col_u3, col_u4 = st.columns(4)
        with col_u1:
            st.metric("G0 = |S21|^2", f"{u_gains.G0_db:.2f} dB")
        with col_u2:
            st.metric("GS,max", f"{u_gains.GS_max_db:.2f} dB")
        with col_u3:
            st.metric("GL,max", f"{u_gains.GL_max_db:.2f} dB")
        with col_u4:
            st.metric("GTU,max", f"{u_gains.GTU_max_db:.2f} dB")

        st.info(f"Hệ số phẩm chất U = {u_fom.U:.4f}. Dải sai lệch cho phép: [{u_fom.lower_bound_db:.2f} dB, +{u_fom.upper_bound_db:.2f} dB]")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            gs_val = st.slider("Độ lợi GS (dB):", 0.0, float(u_gains.GS_max_db), float(u_gains.GS_max_db * 0.8), 0.1)
            ang_s = st.slider("Góc chọn trên vòng tròn GS (°):", -180.0, 180.0, 120.0, 5.0)
        with col_g2:
            gl_val = st.slider("Độ lợi GL (dB):", 0.0, float(u_gains.GL_max_db), float(u_gains.GL_max_db * 0.8), 0.1)
            ang_l = st.slider("Góc chọn trên vòng tròn GL (°):", -180.0, 180.0, 70.0, 5.0)

        c_s = calculate_unilateral_gain_circles(S_active[0, 0], gs_val, u_gains.GS_max_db)
        c_l = calculate_unilateral_gain_circles(S_active[1, 1], gl_val, u_gains.GL_max_db)

        chosen_gs = c_s.center + c_s.radius * np.exp(1j * np.deg2rad(ang_s))
        chosen_gl = c_l.center + c_l.radius * np.exp(1j * np.deg2rad(ang_l))
        gt_act = calculate_transducer_gain(S_active, chosen_gs, chosen_gl)

        st.success(f"Độ lợi biến năng thực tế: **GT = {gt_act:.2f} dB**")

        fig_u = create_dual_smith_chart_figure(
            stab_active,
            source_gain_circles=[(c_s, f"GS = {gs_val:.1f} dB")],
            load_gain_circles=[(c_l, f"GL = {gl_val:.1f} dB")],
            gamma_s_chosen=chosen_gs,
            gamma_l_chosen=chosen_gl
        )
        st.pyplot(fig_u)

    elif "3. Vòng tròn Đẳng độ lợi Song hướng" in design_mode:
        st.subheader("Thiết kế Độ lợi Song hướng (Bilateral Operating Gp & Available Ga)")
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            gp_target = st.slider("Độ lợi vận hành Gp (dB) trên mặt phẳng Tải:", 5.0, 20.0, 12.0, 0.5)
            ang_gp = st.slider("Góc chọn trên vòng tròn Gp (°):", -180.0, 180.0, 60.0, 5.0)
            circ_gp = calculate_operating_gain_circle(S_active, gp_target)
            if circ_gp.radius > 0:
                chosen_gl = circ_gp.center + circ_gp.radius * np.exp(1j * np.deg2rad(ang_gp))
                # Phối hợp liên hợp ở cổng vào Gamma_S = Gamma_in*
                denom_in = 1.0 - S_active[1, 1] * chosen_gl
                gamma_in = S_active[0, 0] + (S_active[0, 1] * S_active[1, 0] * chosen_gl) / denom_in
                chosen_gs = np.conj(gamma_in)

        with col_b2:
            st.write(f"• **Bán kính vòng tròn Gp:** `{circ_gp.radius:.3f}`")
            st.write(f"• **Tâm vòng tròn Gp:** `{abs(circ_gp.center):.3f} ∠ {np.angle(circ_gp.center, deg=True):.1f}°`")
            if chosen_gs is not None and chosen_gl is not None:
                gt_bilateral = calculate_transducer_gain(S_active, chosen_gs, chosen_gl)
                st.metric("Độ lợi biến năng toàn phần GT", f"{gt_bilateral:.2f} dB")

        if circ_gp.radius > 0:
            fig_bi = create_dual_smith_chart_figure(
                stab_active,
                load_gain_circles=[(circ_gp, f"Gp = {gp_target:.1f} dB")],
                gamma_s_chosen=chosen_gs,
                gamma_l_chosen=chosen_gl
            )
            st.pyplot(fig_bi)
        else:
            st.error("Mục tiêu Gp vượt quá độ lợi cực đại khả dụng của transistor!")

    else:
        st.subheader("Thiết kế Bộ Khuếch đại Nhiễu Thấp LNA")
        if not device.has_noise or noise_pt is None:
            st.error("Linh kiện hiện tại không có tham số tạp âm!")
        else:
            col_n1, col_n2, col_n3, col_n4 = st.columns(4)
            with col_n1:
                st.metric("Fmin", f"{noise_pt.fmin_db:.2f} dB")
            with col_n2:
                st.metric("|Γ_opt|", f"{abs(noise_pt.gamma_opt):.3f}")
            with col_n3:
                st.metric("∠Γ_opt", f"{np.angle(noise_pt.gamma_opt, deg=True):.1f}°")
            with col_n4:
                st.metric("rn", f"{noise_pt.rn:.3f}")

            f_target = st.slider("Hệ số nhiễu mục tiêu F_target (dB):", float(noise_pt.fmin_db), float(noise_pt.fmin_db + 2.0), float(noise_pt.fmin_db + 0.3), 0.05)
            n_circ = calculate_noise_circle(f_target, noise_pt.fmin_db, noise_pt.gamma_opt, noise_pt.rn)

            u_gains = calculate_unilateral_gains(S_active)
            gs_val = st.slider("Độ lợi ngõ vào GS (dB):", 0.0, float(u_gains.GS_max_db), float(u_gains.GS_max_db * 0.7), 0.1)
            gs_circ = calculate_unilateral_gain_circles(S_active[0, 0], gs_val, u_gains.GS_max_db)

            ang_noise = st.slider("Góc điểm chọn trên vòng tròn nhiễu (°):", -180.0, 180.0, float(np.angle(noise_pt.gamma_opt, deg=True)), 5.0)
            chosen_gs = n_circ.center + n_circ.radius * np.exp(1j * np.deg2rad(ang_noise))

            denom_out = 1.0 - S_active[0, 0] * chosen_gs
            gamma_out = S_active[1, 1] + (S_active[0, 1] * S_active[1, 0] * chosen_gs) / denom_out
            chosen_gl = np.conj(gamma_out)

            gt_lna = calculate_transducer_gain(S_active, chosen_gs, chosen_gl)
            st.success(f"Kết quả LNA: **F = {f_target:.2f} dB**, **GT = {gt_lna:.2f} dB**")

            fig_lna = create_dual_smith_chart_figure(
                stab_active,
                source_gain_circles=[(gs_circ, f"GS = {gs_val:.1f} dB")],
                noise_circles=[(n_circ, f"F = {f_target:.2f} dB")],
                gamma_s_chosen=chosen_gs,
                gamma_l_chosen=chosen_gl
            )
            st.pyplot(fig_lna)

# ==============================================================================
# TAB 4: MẠCH PHỐI HỢP & KÍCH THƯỚC VI DẢI (MM)
# ==============================================================================
with tabs[3]:
    st.header("📐 Tổng Hợp Mạch Phối Hợp & Xuất Kích Thước Vi Dải (Milimet)")
    st.markdown(r"""
    Chuyển đổi các giá trị trở kháng tối ưu $\Gamma_S, \Gamma_L$ thành sơ đồ nguyên lý mạch thực tế:
    - **Phương pháp 1:** Mạch dây chêm vi dải (Single-stub tuners).
    - **Phương pháp 2:** Mạch phần tử tập trung L-section ($L$ tính bằng nH, $C$ tính bằng pF).
    - **Phương pháp 3:** Tính toán kích thước hình học $W, L$ (mm) trên phiến điện môi vi dải.
    """)

    target_gs_match = chosen_gs if chosen_gs is not None else 0.7 * np.exp(1j * np.deg2rad(120.0))
    target_gl_match = chosen_gl if chosen_gl is not None else 0.7 * np.exp(1j * np.deg2rad(60.0))

    col_topo1, col_topo2 = st.columns(2)
    with col_topo1:
        st.subheader("1. Mạch Dây Chêm Đơn Vi Dải (Single-stub)")
        stub_type_choice = st.selectbox("Loại dây chêm:", ["open (Hở mạch)", "short (Ngắn mạch)"])
        st_type = "open" if "open" in stub_type_choice else "short"

        stub_in = synthesize_single_stub(target_gs_match, z0_current, st_type)
        stub_out = synthesize_single_stub(target_gl_match, z0_current, st_type)

        st.write("**Ngõ vào (Input Match):**")
        st.write(f"• Chiều dài đường truyền d1: `{stub_in.d_wavelength:.4f} λ`")
        st.write(f"• Chiều dài dây chêm l1: `{stub_in.l_wavelength:.4f} λ`")
        st.write(f"• Điện dẫn bù b: `{stub_in.b_susceptance:.2f}`")

        st.write("**Ngõ ra (Output Match):**")
        st.write(f"• Chiều dài đường truyền d2: `{stub_out.d_wavelength:.4f} λ`")
        st.write(f"• Chiều dài dây chêm l2: `{stub_out.l_wavelength:.4f} λ`")
        st.write(f"• Điện dẫn bù b: `{stub_out.b_susceptance:.2f}`")

    with col_topo2:
        st.subheader("2. Mạch Phần Tử Tập Trung L-Section (LC)")
        denom_s = 1.0 - target_gs_match
        zs_val = z0_current * (1.0 + target_gs_match) / denom_s if abs(denom_s) > 1e-12 else complex(50.0, 0.0)
        l_sec = synthesize_l_section(zs_val, z0=z0_current, freq_hz=f_current)

        if l_sec:
            best_l = l_sec[0]
            st.write(f"• Cấu hình đề xuất: `{best_l.topology}`")
            val1_str = f"{best_l.comp1_value*1e9:.2f} nH" if best_l.comp1_type == 'L' else f"{best_l.comp1_value*1e12:.2f} pF"
            val2_str = f"{best_l.comp2_value*1e9:.2f} nH" if best_l.comp2_type == 'L' else f"{best_l.comp2_value*1e12:.2f} pF"
            st.write(f"• Phần tử 1 ({best_l.comp1_type}): `{val1_str}`")
            st.write(f"• Phần tử 2 ({best_l.comp2_type}): `{val2_str}`")
        else:
            st.info("Trở kháng thực gần bằng Z0, không cần bù nhiều phần tử.")

    st.write("---")
    st.subheader("3. Máy Tính Kích Thước Hình Học Đường Vi Dải (Milimet)")

    col_sub1, col_sub2 = st.columns(2)
    with col_sub1:
        sub_preset = st.selectbox(
            "Chọn phiến mạch điện môi:",
            ["FR-4 (er = 4.4, h = 1.6 mm)", "Rogers RO4003C (er = 3.55, h = 0.813 mm)", "Rogers RO4350B (er = 3.66, h = 0.508 mm)", "Tùy chỉnh"]
        )
        if "FR-4" in sub_preset:
            er_val, h_val = 4.4, 1.6
        elif "RO4003C" in sub_preset:
            er_val, h_val = 3.55, 0.813
        elif "RO4350B" in sub_preset:
            er_val, h_val = 3.66, 0.508
        else:
            er_val = st.number_input("Hằng số điện môi er:", value=4.4, step=0.1)
            h_val = st.number_input("Độ dày phiến h (mm):", value=1.6, step=0.1)

    m_in_d = synthesize_microstrip(z0_current, f_current, er_val, h_val, stub_in.d_wavelength)
    m_in_l = synthesize_microstrip(z0_current, f_current, er_val, h_val, stub_in.l_wavelength)
    m_out_d = synthesize_microstrip(z0_current, f_current, er_val, h_val, stub_out.d_wavelength)
    m_out_l = synthesize_microstrip(z0_current, f_current, er_val, h_val, stub_out.l_wavelength)

    with col_sub2:
        st.write(f"• **Bề rộng đường 50 Ω (W):** `{m_in_d.w_mm:.2f} mm`")
        st.write(f"• **Hằng số điện môi hiệu dụng (ε_eff):** `{m_in_d.er_eff:.2f}`")
        st.write(f"• **Bước sóng dẫn truyền (λ_g):** `{m_in_d.lambda_g_mm:.2f} mm`")

    st.write("**Bảng kích thước gia công mạch vi dải (Physical Dimensions):**")
    microstrip_table = {
        "Phần tử mạch": [
            "Đoạn nối tiếp vào (d1)",
            "Dây chêm vào (l1)",
            "Đoạn nối tiếp ra (d2)",
            "Dây chêm ra (l2)"
        ],
        "Chiều dài điện": [
            f"{stub_in.d_wavelength:.4f} λ",
            f"{stub_in.l_wavelength:.4f} λ",
            f"{stub_out.d_wavelength:.4f} λ",
            f"{stub_out.l_wavelength:.4f} λ"
        ],
        "Bề rộng W (mm)": [m_in_d.w_mm, m_in_l.w_mm, m_out_d.w_mm, m_out_l.w_mm],
        "Chiều dài thực tế L (mm)": [m_in_d.length_mm, m_in_l.length_mm, m_out_d.length_mm, m_out_l.length_mm]
    }
    st.table(microstrip_table)

# ==============================================================================
# TAB 5: GHÉP TẦNG ĐA TRANSISTOR (EXTENSION A)
# ==============================================================================
with tabs[4]:
    st.header("⚡ Hướng Mở Rộng Sáng Tạo A: Bộ Khuếch Đại Ghép Tầng Tổng Quát")
    st.markdown(r"""
    **Mô hình hóa chuỗi ghép tầng $N$ Transistor (LNA $\to$ Driver $\to$ Power Amplifier):**
    - Hệ thức tạp âm Friis tổng quát:
      $$F_{\text{total}} = F_1 + \frac{F_2 - 1}{G_1} + \frac{F_3 - 1}{G_1 G_2} + \dots$$
    - Mạng phối hợp liên tầng (Interstage Network) biến đổi $Z_{\text{out}, k} \to Z_{S, k+1}^*$.
    """)

    n_stages_choice = st.slider("Số lượng tầng khuếch đại (N):", 2, 4, 2)

    col_c1, col_c2, col_c3 = st.columns(3)
    noises_input = []
    gains_input = []

    for idx in range(n_stages_choice):
        col_target = col_c1 if idx == 0 else (col_c2 if idx == 1 else col_c3)
        with col_target:
            st.subheader(f"Tầng {idx + 1}")
            f_stage = st.number_input(f"Hệ số nhiễu F{idx+1} (dB):", value=1.25 if idx == 0 else (2.5 + idx*1.0), step=0.1)
            g_stage = st.number_input(f"Độ lợi Gain G{idx+1} (dB):", value=14.0 if idx == 0 else 12.0, step=0.5)
            noises_input.append(f_stage)
            gains_input.append(g_stage)

    f_cascade_tot, contribs = calculate_friis_noise_n_stages(noises_input, gains_input[:-1])
    gain_cascade_tot = sum(gains_input)

    st.write("---")
    st.subheader("Kết Quả Hiệu Năng Chuỗi Ghép Tầng")
    res_c1, res_c2, res_c3 = st.columns(3)
    with res_c1:
        st.metric("Độ lợi tổng GA,total", f"{gain_cascade_tot:.2f} dB")
    with res_c2:
        st.metric("Hệ số nhiễu tổng F_total", f"{f_cascade_tot:.2f} dB")
    with res_c3:
        st.metric("Đóng góp nhiễu Tầng 1", f"{contribs[0]:.1f}%")

    st.write("**Biểu đồ phân bổ ngân sách tạp âm (Noise Budget Breakdown):**")
    chart_data = {f"Tầng {i+1}": contribs[i] for i in range(len(contribs))}
    st.bar_chart(chart_data)

# ==============================================================================
# TAB 6: XUẤT BÁO CÁO & CAD NETLIST
# ==============================================================================
with tabs[5]:
    st.header("📑 Xuất Báo Cáo Kỹ Thuật & Nghiệm Thu Đề Tài")
    st.markdown(f"""
    **Tóm tắt Nghiệm thu Bộ Công cụ Thiết kế Khuếch đại Vi ba (Đề tài 9):**
    - **Thiết bị:** `{device.name}` tại tần số `{f_current / 1e9:.3f} GHz` ($Z_0 = {z0_current}$ Ohm).
    - **Trạng thái ổn định:** {'Ổn định vô điều kiện' if stab_active.is_unconditionally_stable else 'Ổn định có điều kiện'} ($K = {stab_active.K:.4f}$).
    - **Ổn định hóa điện trở:** {'Đã áp dụng' if use_stabilized else 'Không cần / Chưa áp dụng'}.
    """)

    summary_text = f"""==================================================================
RF AMPLIFIER CAD TOOLBOX - TECHNICAL DESIGN REPORT (DE TAI 9)
==================================================================
Device: {device.name}
Frequency: {f_current / 1e9:.3f} GHz
System Impedance Z0: {z0_current} Ohm

1. S-PARAMETERS:
   S11 = {abs(S_active[0,0]):.3f} < {np.angle(S_active[0,0], deg=True):.1f} deg
   S21 = {abs(S_active[1,0]):.3f} < {np.angle(S_active[1,0], deg=True):.1f} deg
   S12 = {abs(S_active[0,1]):.3f} < {np.angle(S_active[0,1], deg=True):.1f} deg
   S22 = {abs(S_active[1,1]):.3f} < {np.angle(S_active[1,1], deg=True):.1f} deg

2. STABILITY ANALYSIS:
   Rollett K = {stab_active.K:.4f}
   Delta = {abs(stab_active.delta):.4f} < {np.angle(stab_active.delta, deg=True):.1f} deg
   Edwards-Sinsky Mu = {stab_active.mu:.4f}
   Status = {'Unconditionally Stable' if stab_active.is_unconditionally_stable else 'Conditionally Stable'}
   Load Stability Circle: CL = {abs(stab_active.CL):.3f} < {np.angle(stab_active.CL, deg=True):.1f} deg, RL = {stab_active.RL:.3f}
   Source Stability Circle: CS = {abs(stab_active.CS):.3f} < {np.angle(stab_active.CS, deg=True):.1f} deg, RS = {stab_active.RS:.3f}

3. MATCHING NETWORK (MICROSTRIP ON SUBSTRATE):
   Substrate: {sub_preset}
   Line 50 Ohm Width W = {m_in_d.w_mm:.2f} mm
   Effective Epsilon = {m_in_d.er_eff:.2f}
   Guided Wavelength lambda_g = {m_in_d.lambda_g_mm:.2f} mm
   Input Line d1 = {stub_in.d_wavelength:.4f} lambda ({m_in_d.length_mm:.2f} mm)
   Input Stub l1 = {stub_in.l_wavelength:.4f} lambda ({m_in_l.length_mm:.2f} mm)
   Output Line d2 = {stub_out.d_wavelength:.4f} lambda ({m_out_d.length_mm:.2f} mm)
   Output Stub l2 = {stub_out.l_wavelength:.4f} lambda ({m_out_l.length_mm:.2f} mm)
==================================================================
"""
    st.text_area("Bản thảo báo cáo kỹ thuật tóm tắt:", value=summary_text, height=300)

    st.download_button(
        label="📥 Tải xuống Báo cáo Kỹ thuật (.txt)",
        data=summary_text,
        file_name="rf_amplifier_cad_design_report.txt",
        mime="text/plain"
    )
