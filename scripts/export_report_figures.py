"""
Script xuất trực tiếp 5 hình ảnh kết quả từ phần mềm tự xây dựng (Project/src/viz/plotters.py)
và bộ mô phỏng mạch Qucs-S (qucsator_rf) vào Project/latex/images/ cho báo cáo Đề tài 9.
Đồng thời in ra bảng số liệu đối chiếu đầy đủ cho Phương án 1 (Phối hợp liên hợp cực đại)
và Phương án 2 (Đánh đổi LNA F <= 1.50 dB) trên transistor ATF-34143 tại f0 = 6.0 GHz.
"""

import os
import sys
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.io.s2p_parser import TouchstoneParser
from src.pipeline.dag_engine import execute_core_dag
from src.core.circles import (
    calculate_available_gain_circle,
    calculate_operating_gain_circle,
    calculate_noise_circle,
    calculate_vswr_circle,
)
from src.core.cosim import (
    generate_qucss_single_stub_netlist,
    run_qucss_simulation,
    calculate_cosim_bandwidth_and_rl,
    verify_broadband_stability,
)
from src.viz.plotters import (
    create_frequency_response_figure,
    create_dual_smith_chart_figure,
    create_matching_schematic_figure,
    create_cosim_frequency_response_figure,
)

OUT_DIR = os.path.join(PROJECT_ROOT, "latex", "images")
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
os.makedirs(OUT_DIR, exist_ok=True)


def run_qucs_for_state(state, s2p_filename: str, f_start_hz: float, f_stop_hz: float, n_points: int = 41):
    """Sinh netlist Qucs-S và chạy qucsator_rf trực tiếp trong thư mục data/."""
    sr_in = state.input_matching.stub_result
    sr_out = state.output_matching.stub_result
    netlist = generate_qucss_single_stub_netlist(
        s2p_filename=s2p_filename,
        f0_hz=state.target_frequency,
        in_d_lambda=sr_in.d_wavelength,
        in_l_lambda=sr_in.l_wavelength,
        out_d_lambda=sr_out.d_wavelength,
        out_l_lambda=sr_out.l_wavelength,
        stub_type=sr_in.stub_type,
        f_start_hz=f_start_hz,
        f_stop_hz=f_stop_hz,
        n_points=n_points,
        z0=state.z0,
    )
    return run_qucss_simulation(netlist, working_dir=DATA_DIR)


def print_option_summary(title: str, state, qucs_res):
    f0 = state.target_frequency
    cosim = state.co_simulation
    idx_py = int(np.argmin(np.abs(cosim.frequencies - f0)))
    idx_q = int(np.argmin(np.abs(qucs_res.frequencies - f0)))
    bw_rl = calculate_cosim_bandwidth_and_rl(cosim, f0)
    bb_stab = verify_broadband_stability(cosim)

    gs = state.chosen_gamma_s
    gl = state.chosen_gamma_l
    sr_in, pd_in = state.input_matching.stub_result, state.input_matching.physical_dimensions
    sr_out, pd_out = state.output_matching.stub_result, state.output_matching.physical_dimensions

    print(f"\n================ {title} ================")
    print(f"Feasible: {state.tradeoff_feasible}")
    print(f"Gamma_S = {abs(gs):.4f} ∠ {np.degrees(np.angle(gs)):.2f}°")
    print(f"Gamma_L = {abs(gl):.4f} ∠ {np.degrees(np.angle(gl)):.2f}°")
    print(f"SFG GT  = {state.achieved_gt_db:.4f} dB | NF = {state.achieved_nf_db:.4f} dB")
    print(f"SFG VSWR_in = {state.vswr_in:.4f} | VSWR_out = {state.vswr_out:.4f}")
    print(f"Stub IN : d1 = {sr_in.d_wavelength:.4f}λ ({pd_in['d_mm']:.2f} mm), l1 = {sr_in.l_wavelength:.4f}λ ({pd_in['l_mm']:.2f} mm)")
    print(f"Stub OUT: d2 = {sr_out.d_wavelength:.4f}λ ({pd_out['d_mm']:.2f} mm), l2 = {sr_out.l_wavelength:.4f}λ ({pd_out['l_mm']:.2f} mm)")
    print(f"RO4003C : W = {pd_in['w_mm']:.2f} mm, er_eff = {pd_in['er_eff']:.4f}, lambda_g = {pd_in['lambda_g_mm']:.2f} mm")
    print(f"ABCD @f0: |S21|={cosim.s21_db[idx_py]:.4f} dB, |S11|={cosim.s11_db[idx_py]:.2f} dB, |S22|={cosim.s22_db[idx_py]:.2f} dB, VSWR_in={cosim.vswr_in[idx_py]:.4f}, VSWR_out={cosim.vswr_out[idx_py]:.4f}")
    print(f"QUCS @f0: |S21|={qucs_res.s21_db[idx_q]:.4f} dB, |S11|={qucs_res.s11_db[idx_q]:.2f} dB, |S22|={qucs_res.s22_db[idx_q]:.2f} dB, VSWR_in={qucs_res.vswr_in[idx_q]:.4f}, VSWR_out={qucs_res.vswr_out[idx_q]:.4f}")
    print(f"Diff    : Δ|S21|={abs(cosim.s21_db[idx_py] - qucs_res.s21_db[idx_q]):.5f} dB, Δ|S11|={abs(cosim.s11_db[idx_py] - qucs_res.s11_db[idx_q]):.5f} dB, Δ|S22|={abs(cosim.s22_db[idx_py] - qucs_res.s22_db[idx_q]):.5f} dB")
    print(f"BW & RL : {bw_rl}")
    print(f"BB Stab : {bb_stab}")


def main():
    atf_path = os.path.join(DATA_DIR, "f341433b.s2p")
    p125_path = os.path.join(DATA_DIR, "pozar_ex12_5.s2p")

    # 1. Hình 1: Đáp ứng S(f) & K(f) toàn dải của ATF-34143
    ts_atf = TouchstoneParser(atf_path).parse()
    fig1 = create_frequency_response_figure(ts_atf)
    for ax in fig1.axes:
        ax.axvline(6.0, color="#0f766e", linestyle="--", linewidth=1.3, label="Tần số thiết kế $f_0 = 6.0$ GHz")
        ax.legend(loc="best", fontsize=8.5)
    fig1.axes[1].set_ylim(0.0, 2.2)
    fig1.savefig(os.path.join(OUT_DIR, "atf34143_raw_sf_kf.png"), dpi=200, bbox_inches="tight")
    plt.close(fig1)

    # Chạy thiết kế Phương án 1 (Phối hợp liên hợp cực đại) & Phương án 2 (Đánh đổi LNA F <= 1.50 dB) trên ATF-34143 @ 6.0 GHz
    st_opt1 = execute_core_dag(
        s2p_path=atf_path,
        target_freq_hz=6.0e9,
        design_mode="conjugate",
        bilateral=True,
        matching_type="single_stub",
        stub_type="open",
        er=3.55,
        h_mm=0.813,
        run_cosim=True,
        cosim_span_ratio=0.25,
        cosim_points=101,
    )
    st_opt2 = execute_core_dag(
        s2p_path=atf_path,
        target_freq_hz=6.0e9,
        design_mode="tradeoff",
        bilateral=True,
        max_nf_db=1.50,
        max_vswr_in=2.0,
        max_vswr_out=1.5,
        matching_type="single_stub",
        stub_type="open",
        er=3.55,
        h_mm=0.813,
        run_cosim=True,
        cosim_span_ratio=0.25,
        cosim_points=101,
    )

    # 2. Hình 2: Đồ thị Smith kép ATF-34143 @ 6.0 GHz (hiển thị vòng tròn G, F, VSWR & so sánh PA1 vs PA2)
    S_atf = st_opt1.s_data.get_at_freq(6.0e9)
    fmin, g_opt, rn = st_opt1.noise_data.get_at_freq(6.0e9)
    stab = st_opt1.stability

    ga_circles = [
        (calculate_available_gain_circle(S_atf, 12.5), "$G_A = 12.5$ dB"),
        (calculate_available_gain_circle(S_atf, 11.5), "$G_A = 11.5$ dB"),
    ]
    gp_circles = [
        (calculate_operating_gain_circle(S_atf, 12.5), "$G_P = 12.5$ dB"),
        (calculate_operating_gain_circle(S_atf, 11.5), "$G_P = 11.5$ dB"),
    ]
    nf_circles = [
        (calculate_noise_circle(1.0, fmin, g_opt, rn), "$F = 1.0$ dB"),
        (calculate_noise_circle(1.5, fmin, g_opt, rn), "$F = 1.5$ dB"),
        (calculate_noise_circle(2.0, fmin, g_opt, rn), "$F = 2.0$ dB"),
    ]
    vswr_in_circles = [
        (calculate_vswr_circle(S_atf, 1.5, plane="source", fixed_gamma=st_opt2.chosen_gamma_l, bilateral=True), "VSWRin = 1.5"),
        (calculate_vswr_circle(S_atf, 2.0, plane="source", fixed_gamma=st_opt2.chosen_gamma_l, bilateral=True), "VSWRin = 2.0"),
    ]
    vswr_out_circles = [
        (calculate_vswr_circle(S_atf, 1.5, plane="load", fixed_gamma=st_opt2.chosen_gamma_s, bilateral=True), "VSWRout = 1.5"),
    ]

    fig2 = create_dual_smith_chart_figure(
        stab=stab,
        source_gain_circles=ga_circles,
        load_gain_circles=gp_circles,
        noise_circles=nf_circles,
        source_vswr_circles=vswr_in_circles,
        load_vswr_circles=vswr_out_circles,
        gamma_s_chosen=st_opt2.chosen_gamma_s,
        gamma_l_chosen=st_opt2.chosen_gamma_l,
        gamma_ms=st_opt1.gamma_ms,
        gamma_ml=st_opt1.gamma_ml,
        gamma_opt=g_opt,
        show_stability=False,  # K > 1 ổn định vô điều kiện (vòng tròn nằm ngoài |Γ|=1)
    )
    fig2.savefig(os.path.join(OUT_DIR, "atf34143_6ghz_smith.png"), dpi=200, bbox_inches="tight")
    plt.close(fig2)

    # 3. Hình 3: Sơ đồ mạch phối hợp Single-Stub (Phương án 1 - khớp Bước 5 tính tay)
    fig3 = create_matching_schematic_figure(
        st_opt1.input_matching,
        st_opt1.output_matching,
        z0=50.0,
        f0_hz=6.0e9,
        device_name="ATF-34143",
    )
    fig3.savefig(os.path.join(OUT_DIR, "atf34143_6ghz_matching.png"), dpi=200, bbox_inches="tight")
    plt.close(fig3)

    # 4. Hình 4: Đối chiếu Co-Sim ABCD vs Qucs-S cho ATF-34143 (Phương án 1 & chạy thêm số liệu Phương án 2)
    qucs_opt1 = run_qucs_for_state(st_opt1, "f341433b.s2p", 4.5e9, 7.5e9, n_points=41)
    qucs_opt2 = run_qucs_for_state(st_opt2, "f341433b.s2p", 4.5e9, 7.5e9, n_points=41)
    print_option_summary("ATF-34143 @ 6.0 GHz — PHƯƠNG ÁN 1 (PHỐI HỢP LIÊN HỢP CỰC ĐẠI)", st_opt1, qucs_opt1)
    print_option_summary("ATF-34143 @ 6.0 GHz — PHƯƠNG ÁN 2 (ĐÁNH ĐỔI LNA F <= 1.50 dB)", st_opt2, qucs_opt2)

    fig4 = create_cosim_frequency_response_figure(st_opt1.co_simulation, 6.0e9, qucs_cosim=qucs_opt1)
    fig4.savefig(os.path.join(OUT_DIR, "atf34143_6ghz_cosim_qucs.png"), dpi=200, bbox_inches="tight")
    plt.close(fig4)

    # 5. Hình 5: Đối chiếu Co-Sim ABCD vs Qucs-S cho bài toán chuẩn Pozar Ví dụ 12.5 @ 4.0 GHz
    st_p125 = execute_core_dag(
        s2p_path=p125_path,
        target_freq_hz=4.0e9,
        design_mode="manual",
        bilateral=True,
        manual_gamma_s=0.53 * np.exp(1j * np.radians(75.0)),
        manual_gamma_l=0.50 * np.exp(1j * np.radians(60.0)),
        matching_type="single_stub",
        stub_type="open",
        er=3.55,
        h_mm=0.813,
        run_cosim=True,
        cosim_span_ratio=0.25,
        cosim_points=101,
    )
    qucs_p125 = run_qucs_for_state(st_p125, "pozar_ex12_5.s2p", 3.0e9, 5.0e9, n_points=41)
    print_option_summary("POZAR EX. 12.5 @ 4.0 GHz (LNA BENCHMARK)", st_p125, qucs_p125)

    fig5 = create_cosim_frequency_response_figure(st_p125.co_simulation, 4.0e9, qucs_cosim=qucs_p125)
    fig5.savefig(os.path.join(OUT_DIR, "pozar_12_5_cosim_qucs.png"), dpi=200, bbox_inches="tight")
    plt.close(fig5)

    print("\nĐã xuất thành công 5 hình PNG vào:", OUT_DIR)


if __name__ == "__main__":
    main()
