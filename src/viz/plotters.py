"""
Matplotlib Plotters for RF Amplifier Design Tool (Đề tài 9 Core).
Provides side-by-side Smith Charts (with Stability, Gain, Noise & VSWR circles),
Device Frequency Sweeps, and Closed-Loop Co-Simulation Responses (Python ABCD + Qucs-S).
Pure Python & Matplotlib, NO external RF library dependency.
"""

from typing import List, Optional, Tuple
import numpy as np
import matplotlib.pyplot as plt

from src.viz.smith_chart import SmithChart
from src.core.stability import StabilityResult
from src.core.circles import Circle, NoiseCircle
from src.core.cosim import CoSimulationResult
from src.io.s2p_parser import TouchstoneData


def create_dual_smith_chart_figure(
    stab: StabilityResult,
    source_gain_circles: Optional[List[Tuple[Circle, str]]] = None,
    load_gain_circles: Optional[List[Tuple[Circle, str]]] = None,
    noise_circles: Optional[List[Tuple[NoiseCircle, str]]] = None,
    source_vswr_circles: Optional[List[Tuple[Circle, str]]] = None,
    load_vswr_circles: Optional[List[Tuple[Circle, str]]] = None,
    gamma_s_chosen: Optional[complex] = None,
    gamma_l_chosen: Optional[complex] = None,
    gamma_ms: Optional[complex] = None,
    gamma_ml: Optional[complex] = None,
    gamma_opt: Optional[complex] = None,
) -> plt.Figure:
    """
    Tạo hình ảnh 2 đồ thị Smith cạnh nhau:
    - Bên trái: Mặt phẳng Nguồn (Source Plane - Gamma_S)
    - Bên phải: Mặt phẳng Tải (Load Plane - Gamma_L)
    Hiển thị đồng thời vòng tròn ổn định, đẳng độ lợi, đẳng nhiễu và đẳng VSWR.
    """
    fig, (ax_s, ax_l) = plt.subplots(1, 2, figsize=(14, 7), subplot_kw={'aspect': 'equal'})

    # 1. Mặt phẳng Nguồn (Source Plane)
    smith_s = SmithChart(ax=ax_s, title="Mặt phẳng Nguồn (Source Plane: $\\Gamma_S$)")

    if not np.isinf(stab.RS) and 0 < stab.RS < 20.0:
        smith_s.plot_circle(
            stab.CS, stab.RS, color='#ef4444', linewidth=2.0,
            label=f"Ổn định Nguồn (CS={abs(stab.CS):.2f}, RS={stab.RS:.2f})"
        )
        origin_stable = stab.is_source_stable(0.0)
        smith_s.fill_stability_region(stab.CS, stab.RS, is_inside_stable=not origin_stable)

    if source_gain_circles:
        colors_gs = ['#2563eb', '#0284c7', '#0369a1']
        for idx, (circ, lbl) in enumerate(source_gain_circles):
            if 0 < circ.radius < 10.0:
                smith_s.plot_circle(
                    circ.center, circ.radius,
                    color=colors_gs[idx % len(colors_gs)], linestyle='--', label=lbl
                )

    if noise_circles:
        colors_nf = ['#10b981', '#059669', '#047857']
        for idx, (n_circ, lbl) in enumerate(noise_circles):
            if 0 <= n_circ.radius < 10.0:
                smith_s.plot_circle(
                    n_circ.center, n_circ.radius,
                    color=colors_nf[idx % len(colors_nf)], linestyle='-.', label=lbl
                )

    if source_vswr_circles:
        colors_vs = ['#f59e0b', '#d97706']
        for idx, (v_circ, lbl) in enumerate(source_vswr_circles):
            if 0 < v_circ.radius < 10.0:
                smith_s.plot_circle(
                    v_circ.center, v_circ.radius,
                    color=colors_vs[idx % len(colors_vs)], linestyle=':', linewidth=1.8, label=lbl
                )

    if gamma_opt is not None:
        smith_s.plot_point(
            gamma_opt,
            label=f"$\\Gamma_{{opt}}$ ({abs(gamma_opt):.2f}∠{np.angle(gamma_opt, deg=True):.0f}°)",
            color='#059669', marker='^', markersize=8
        )
    if gamma_ms is not None:
        smith_s.plot_point(
            gamma_ms,
            label=f"$\\Gamma_{{MS}}$ ({abs(gamma_ms):.2f}∠{np.angle(gamma_ms, deg=True):.0f}°)",
            color='#2563eb', marker='D', markersize=7
        )
    if gamma_s_chosen is not None:
        smith_s.plot_point(
            gamma_s_chosen,
            label=f"$\\Gamma_S$ ({abs(gamma_s_chosen):.2f}∠{np.angle(gamma_s_chosen, deg=True):.1f}°)",
            color='#d97706', marker='*', markersize=12
        )

    ax_s.legend(loc='lower center', bbox_to_anchor=(0.5, -0.22), fontsize=8, ncol=2)

    # 2. Mặt phẳng Tải (Load Plane)
    smith_l = SmithChart(ax=ax_l, title="Mặt phẳng Tải (Load Plane: $\\Gamma_L$)")

    if not np.isinf(stab.RL) and 0 < stab.RL < 20.0:
        smith_l.plot_circle(
            stab.CL, stab.RL, color='#ef4444', linewidth=2.0,
            label=f"Ổn định Tải (CL={abs(stab.CL):.2f}, RL={stab.RL:.2f})"
        )
        origin_stable_l = stab.is_load_stable(0.0)
        smith_l.fill_stability_region(stab.CL, stab.RL, is_inside_stable=not origin_stable_l)

    if load_gain_circles:
        colors_gl = ['#8b5cf6', '#7c3aed', '#6d28d9']
        for idx, (circ, lbl) in enumerate(load_gain_circles):
            if 0 < circ.radius < 10.0:
                smith_l.plot_circle(
                    circ.center, circ.radius,
                    color=colors_gl[idx % len(colors_gl)], linestyle='--', label=lbl
                )

    if load_vswr_circles:
        colors_vl = ['#f59e0b', '#d97706']
        for idx, (v_circ, lbl) in enumerate(load_vswr_circles):
            if 0 < v_circ.radius < 10.0:
                smith_l.plot_circle(
                    v_circ.center, v_circ.radius,
                    color=colors_vl[idx % len(colors_vl)], linestyle=':', linewidth=1.8, label=lbl
                )

    if gamma_ml is not None:
        smith_l.plot_point(
            gamma_ml,
            label=f"$\\Gamma_{{ML}}$ ({abs(gamma_ml):.2f}∠{np.angle(gamma_ml, deg=True):.0f}°)",
            color='#7c3aed', marker='D', markersize=7
        )
    if gamma_l_chosen is not None:
        smith_l.plot_point(
            gamma_l_chosen,
            label=f"$\\Gamma_L$ ({abs(gamma_l_chosen):.2f}∠{np.angle(gamma_l_chosen, deg=True):.1f}°)",
            color='#dc2626', marker='*', markersize=12
        )

    ax_l.legend(loc='lower center', bbox_to_anchor=(0.5, -0.22), fontsize=8, ncol=2)

    plt.tight_layout()
    return fig


def create_frequency_response_figure(data: TouchstoneData) -> plt.Figure:
    """Vẽ đáp ứng S(f) và hệ số ổn định Rollett K(f) của linh kiện thô."""
    from src.core.stability import calculate_stability

    freq_ghz = data.frequencies / 1e9
    n_pts = len(freq_ghz)

    s11_db = np.zeros(n_pts)
    s21_db = np.zeros(n_pts)
    s22_db = np.zeros(n_pts)
    k_factors = np.zeros(n_pts)

    for i in range(n_pts):
        S = data.s_matrices[i]
        s11_db[i] = 20.0 * np.log10(max(1e-6, abs(S[0, 0])))
        s21_db[i] = 20.0 * np.log10(max(1e-6, abs(S[1, 0])))
        s22_db[i] = 20.0 * np.log10(max(1e-6, abs(S[1, 1])))
        k_factors[i] = calculate_stability(S).K

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)

    ax1.plot(freq_ghz, s21_db, 'b-o', label='|S21| (dB)', linewidth=2.0)
    ax1.plot(freq_ghz, s11_db, 'r--s', label='|S11| (dB)', linewidth=1.5)
    ax1.plot(freq_ghz, s22_db, 'g-.^', label='|S22| (dB)', linewidth=1.5)
    ax1.set_ylabel("Độ lớn (dB)", fontsize=10)
    ax1.set_title("Đáp ứng tham số tán xạ S(f) của Transistor", fontsize=11, weight='bold')
    ax1.grid(True, linestyle=':', alpha=0.6)
    ax1.legend(loc='best', fontsize=9)

    ax2.plot(freq_ghz, k_factors, 'm-d', label='Rollett K(f)', linewidth=2.0)
    ax2.axhline(1.0, color='red', linestyle='--', linewidth=1.2, label='Ngưỡng K = 1')
    ax2.set_xlabel("Tần số (GHz)", fontsize=10)
    ax2.set_ylabel("Hệ số K", fontsize=10)
    ax2.set_title("Độ ổn định Rollett K(f) qua dải tần", fontsize=11, weight='bold')
    ax2.grid(True, linestyle=':', alpha=0.6)
    ax2.legend(loc='best', fontsize=9)

    plt.tight_layout()
    return fig


def create_cosim_frequency_response_figure(
    cosim: CoSimulationResult,
    target_freq_hz: float,
    qucs_cosim: Optional[CoSimulationResult] = None
) -> plt.Figure:
    """Vẽ đáp ứng S(f) toàn mạch sau phối hợp (Python ABCD và đối chứng Qucs-S nếu có)."""
    fig, ax = plt.subplots(figsize=(10, 4.8))
    f_ghz = cosim.frequencies / 1e9

    ax.plot(f_ghz, cosim.s21_db, color='#2563eb', linewidth=2.2, label='ABCD Python |S21| / GT (dB)')
    ax.plot(f_ghz, cosim.s11_db, color='#dc2626', linewidth=1.6, linestyle='--', label='ABCD Python |S11| (dB)')
    ax.plot(f_ghz, cosim.s22_db, color='#059669', linewidth=1.6, linestyle='-.', label='ABCD Python |S22| (dB)')

    if qucs_cosim is not None:
        qf_ghz = qucs_cosim.frequencies / 1e9
        ax.plot(qf_ghz, qucs_cosim.s21_db, 'o', color='#1d4ed8', markersize=4.5, label='Qucs-S (qucsator_rf) |S21|')
        ax.plot(qf_ghz, qucs_cosim.s11_db, 'x', color='#991b1b', markersize=5.0, label='Qucs-S (qucsator_rf) |S11|')
        ax.plot(qf_ghz, qucs_cosim.s22_db, '+', color='#065f46', markersize=5.5, label='Qucs-S (qucsator_rf) |S22|')

    ax.axvline(target_freq_hz / 1e9, color='#64748b', linestyle=':', linewidth=1.3,
               label=f'f0 = {target_freq_hz/1e9:.3f} GHz')
    ax.axhline(-10.0, color='#f59e0b', linestyle=':', linewidth=1.1, label='Ngưỡng -10 dB')
    ax.set_xlabel("Tần số (GHz)", fontsize=10)
    ax.set_ylabel("Biên độ (dB)", fontsize=10)
    ax.set_title("Mô Phỏng Mạch Khép Kín Sau Phối Hợp Trở Kháng (S-Parameters)", fontsize=11, weight='bold')
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.legend(loc='best', fontsize=8.5, ncol=2)
    plt.tight_layout()
    return fig


def create_cosim_vswr_figure(
    cosim: CoSimulationResult,
    target_freq_hz: float,
    qucs_cosim: Optional[CoSimulationResult] = None
) -> plt.Figure:
    """Vẽ đáp ứng VSWR_in(f) và VSWR_out(f) toàn mạch sau phối hợp."""
    fig, ax = plt.subplots(figsize=(10, 4.2))
    f_ghz = cosim.frequencies / 1e9

    ax.plot(f_ghz, cosim.vswr_in, color='#dc2626', linewidth=2.0, label='ABCD VSWR_in')
    ax.plot(f_ghz, cosim.vswr_out, color='#2563eb', linewidth=2.0, label='ABCD VSWR_out')

    if qucs_cosim is not None:
        qf_ghz = qucs_cosim.frequencies / 1e9
        ax.plot(qf_ghz, qucs_cosim.vswr_in, 'o', color='#991b1b', markersize=4.5, label='Qucs-S VSWR_in')
        ax.plot(qf_ghz, qucs_cosim.vswr_out, 'x', color='#1d4ed8', markersize=5.0, label='Qucs-S VSWR_out')

    ax.axvline(target_freq_hz / 1e9, color='#64748b', linestyle=':', linewidth=1.2)
    ax.axhline(2.0, color='#f59e0b', linestyle='--', linewidth=1.2, label='VSWR = 2.0')
    ax.axhline(1.5, color='#10b981', linestyle=':', linewidth=1.2, label='VSWR = 1.5')
    ax.set_ylim(1.0, min(8.0, max(3.0, float(np.percentile(np.concatenate([cosim.vswr_in, cosim.vswr_out]), 85)))))
    ax.set_xlabel("Tần số (GHz)", fontsize=10)
    ax.set_ylabel("VSWR", fontsize=10)
    ax.set_title("Tỷ Số Sóng Đứng Điện Áp Toàn Mạch (VSWR vs Frequency)", fontsize=11, weight='bold')
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.legend(loc='best', fontsize=8.5, ncol=2)
    plt.tight_layout()
    return fig
