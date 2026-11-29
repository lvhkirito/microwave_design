"""
Matplotlib Plotters for RF Amplifier Design Tool.
Provides side-by-side Smith Charts and Frequency Response Curves.
Pure Python & Matplotlib, NO external RF library dependency.
"""

from typing import List, Optional, Tuple, Dict, Any
import numpy as np
import matplotlib.pyplot as plt

from src.viz.smith_chart import SmithChart
from src.core.stability import StabilityResult
from src.core.circles import Circle, NoiseCircle
from src.io.s2p_parser import TouchstoneData


def create_dual_smith_chart_figure(
    stab: StabilityResult,
    source_gain_circles: Optional[List[Tuple[Circle, str]]] = None,
    load_gain_circles: Optional[List[Tuple[Circle, str]]] = None,
    noise_circles: Optional[List[Tuple[NoiseCircle, str]]] = None,
    gamma_s_chosen: Optional[complex] = None,
    gamma_l_chosen: Optional[complex] = None
) -> plt.Figure:
    """
    Tạo hình ảnh 2 đồ thị Smith cạnh nhau:
    - Bên trái: Mặt phẳng Nguồn (Source Plane - Gamma_S)
    - Bên phải: Mặt phẳng Tải (Load Plane - Gamma_L)
    """
    fig, (ax_s, ax_l) = plt.subplots(1, 2, figsize=(14, 7), subplot_kw={'aspect': 'equal'})

    # 1. Đồ thị Smith bên Nguồn (Source Plane)
    smith_s = SmithChart(ax=ax_s, title="Mặt phẳng Nguồn (Source Plane: $\\Gamma_S$)")
    
    # Vòng tròn ổn định nguồn (Source Stability Circle)
    if not np.isinf(stab.RS) and stab.RS > 0:
        smith_s.plot_circle(
            stab.CS, stab.RS, color='#ef4444', linewidth=2.0,
            label=f"Ổn định Nguồn (CS={abs(stab.CS):.2f}, RS={stab.RS:.2f})"
        )
        origin_stable = stab.is_source_stable(0.0)
        smith_s.fill_stability_region(stab.CS, stab.RS, is_inside_stable=not origin_stable)

    # Các vòng tròn đẳng độ lợi nguồn GS
    if source_gain_circles:
        colors_gs = ['#3b82f6', '#0284c7', '#0369a1']
        for idx, (circ, lbl) in enumerate(source_gain_circles):
            c_color = colors_gs[idx % len(colors_gs)]
            smith_s.plot_circle(circ.center, circ.radius, color=c_color, linestyle='--', label=lbl)

    # Các vòng tròn đẳng hệ số nhiễu F
    if noise_circles:
        colors_nf = ['#10b981', '#059669', '#047857']
        for idx, (n_circ, lbl) in enumerate(noise_circles):
            c_color = colors_nf[idx % len(colors_nf)]
            smith_s.plot_circle(n_circ.center, n_circ.radius, color=c_color, linestyle='-.', label=lbl)

    # Điểm Gamma_S đã chọn
    if gamma_s_chosen is not None:
        smith_s.plot_point(
            gamma_s_chosen,
            label=f"$\\Gamma_S$ ({abs(gamma_s_chosen):.2f}∠{np.angle(gamma_s_chosen, deg=True):.1f}°)",
            color='#d97706', marker='*', markersize=12
        )

    ax_s.legend(loc='lower center', bbox_to_anchor=(0.5, -0.18), fontsize=8, ncol=2)

    # 2. Đồ thị Smith bên Tải (Load Plane)
    smith_l = SmithChart(ax=ax_l, title="Mặt phẳng Tải (Load Plane: $\\Gamma_L$)")

    # Vòng tròn ổn định tải (Load Stability Circle)
    if not np.isinf(stab.RL) and stab.RL > 0:
        smith_l.plot_circle(
            stab.CL, stab.RL, color='#ef4444', linewidth=2.0,
            label=f"Ổn định Tải (CL={abs(stab.CL):.2f}, RL={stab.RL:.2f})"
        )
        origin_stable_l = stab.is_load_stable(0.0)
        smith_l.fill_stability_region(stab.CL, stab.RL, is_inside_stable=not origin_stable_l)

    # Các vòng tròn đẳng độ lợi tải GL
    if load_gain_circles:
        colors_gl = ['#8b5cf6', '#7c3aed', '#6d28d9']
        for idx, (circ, lbl) in enumerate(load_gain_circles):
            c_color = colors_gl[idx % len(colors_gl)]
            smith_l.plot_circle(circ.center, circ.radius, color=c_color, linestyle='--', label=lbl)

    # Điểm Gamma_L đã chọn
    if gamma_l_chosen is not None:
        smith_l.plot_point(
            gamma_l_chosen,
            label=f"$\\Gamma_L$ ({abs(gamma_l_chosen):.2f}∠{np.angle(gamma_l_chosen, deg=True):.1f}°)",
            color='#dc2626', marker='*', markersize=12
        )

    ax_l.legend(loc='lower center', bbox_to_anchor=(0.5, -0.18), fontsize=8, ncol=2)

    plt.tight_layout()
    return fig


def create_frequency_response_figure(data: TouchstoneData) -> plt.Figure:
    """
    Vẽ đáp ứng tần số quét dải rộng:
    - Đáp ứng tham số S: |S21| (Gain), |S11| (Input Return Loss), |S22| (Output Return Loss) theo dB.
    - Hệ số ổn định Rollett K(f) theo tần số.
    """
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

        stab = calculate_stability(S)
        k_factors[i] = stab.K

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

    # Đồ thị tham số S
    ax1.plot(freq_ghz, s21_db, 'b-o', label='|S21| Gain (dB)', linewidth=2.0)
    ax1.plot(freq_ghz, s11_db, 'r--s', label='|S11| Return Loss In (dB)', linewidth=1.5)
    ax1.plot(freq_ghz, s22_db, 'g-.^', label='|S22| Return Loss Out (dB)', linewidth=1.5)
    ax1.set_ylabel("Độ lớn (dB)", fontsize=11)
    ax1.set_title("Đáp ứng tham số tán xạ S(f) theo tần số", fontsize=12, weight='bold')
    ax1.grid(True, linestyle=':', alpha=0.6)
    ax1.legend(loc='best', fontsize=9)

    # Đồ thị hệ số ổn định K(f)
    ax2.plot(freq_ghz, k_factors, 'm-d', label='Hệ số ổn định Rollett K', linewidth=2.0)
    ax2.axhline(1.0, color='red', linestyle='--', linewidth=1.2, label='Ngưỡng K = 1 (Vô điều kiện)')
    ax2.set_xlabel("Tần số (GHz)", fontsize=11)
    ax2.set_ylabel("Hệ số K", fontsize=11)
    ax2.set_title("Hệ số ổn định Rollett K(f) qua dải tần", fontsize=12, weight='bold')
    ax2.grid(True, linestyle=':', alpha=0.6)
    ax2.legend(loc='best', fontsize=9)

    plt.tight_layout()
    return fig

