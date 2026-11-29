"""
Matplotlib Plotters for RF Amplifier Design Tool.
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


def _plot_smith_plane_layers(
    smith: SmithChart,
    stab: StabilityResult,
    include_source: bool,
    include_load: bool,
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
    show_stability: bool = True,
    candidate_points_s: Optional[List[Tuple[complex, str]]] = None,
    candidate_points_l: Optional[List[Tuple[complex, str]]] = None,
    clip_stability: bool = True,
) -> None:
    """Vẽ các lớp vòng tròn & điểm thiết kế lên một mặt phẳng SmithChart (dùng chung cho chế độ Gộp 1 & Tách 2)."""
    prefix_s = "S: " if (include_source and include_load) else ""
    prefix_l = "L: " if (include_source and include_load) else ""

    # Đăng ký trước toàn bộ điểm mốc để nhãn vòng tròn không đè lên ngôi sao hay điểm ứng viên
    for flag, pt in (
        (include_source, gamma_opt),
        (include_source, gamma_ms),
        (include_load, gamma_ml),
        (include_source, gamma_s_chosen),
        (include_load, gamma_l_chosen),
    ):
        if flag and pt is not None:
            smith.reserve_point(pt)
    if include_source and candidate_points_s:
        for g_pt, _ in candidate_points_s:
            if abs(g_pt) < 1.0:
                smith.reserve_point(g_pt)
    if include_load and candidate_points_l:
        for g_pt, _ in candidate_points_l:
            if abs(g_pt) < 1.0:
                smith.reserve_point(g_pt)

    # Ưu tiên đặt đường kẻ dẫn cho điểm chọn chính (ΓS, ΓL) và mốc đặc biệt trước để dây dẫn ngắn và rõ nhất
    if include_source and gamma_s_chosen is not None:
        smith.plot_point(
            gamma_s_chosen,
            label=f"$\\Gamma_S$ ({abs(gamma_s_chosen):.2f}∠{np.angle(gamma_s_chosen, deg=True):.0f}°)",
            color='#b45309', marker='*', markersize=13,
            label_offset=(-0.05, -0.05),
        )
    if include_load and gamma_l_chosen is not None:
        smith.plot_point(
            gamma_l_chosen,
            label=f"$\\Gamma_L$ ({abs(gamma_l_chosen):.2f}∠{np.angle(gamma_l_chosen, deg=True):.0f}°)",
            color='#dc2626', marker='*', markersize=13,
            label_offset=(0.05, -0.04 if not include_source else 0.05),
        )
    if include_source and gamma_opt is not None:
        smith.plot_point(
            gamma_opt,
            label="$\\Gamma_{opt}$",
            color='#059669', marker='^', markersize=8,
            label_offset=(-0.08, 0.05),
        )
    if include_source and gamma_ms is not None:
        smith.plot_point(
            gamma_ms,
            label="$\\Gamma_{MS}$",
            color='#1d4ed8', marker='D', markersize=7,
            label_offset=(-0.06, 0.06),
        )
    if include_load and gamma_ml is not None:
        smith.plot_point(
            gamma_ml,
            label="$\\Gamma_{ML}$",
            color='#7c3aed', marker='D', markersize=7,
            label_offset=(0.06, 0.06),
        )

    if include_source and show_stability and not np.isinf(stab.RS) and 0 < stab.RS < 20.0:
        smith.plot_circle(
            stab.CS, stab.RS, color='#ef4444', linewidth=2.0,
            label=f"Ổn định Nguồn (CS={abs(stab.CS):.2f}, RS={stab.RS:.2f})",
            annotate_text=f"{prefix_s}Ổn định S",
            annotate_angle_deg=220.0,
            clip_to_unit_disk=clip_stability,
        )
        smith.fill_stability_region(stab.CS, stab.RS, is_inside_stable=stab.is_source_stable(stab.CS))

    if include_load and show_stability and not np.isinf(stab.RL) and 0 < stab.RL < 20.0:
        stab_l_color = '#b91c1c' if include_source else '#ef4444'
        stab_l_ls = '--' if include_source else '-'
        smith.plot_circle(
            stab.CL, stab.RL, color=stab_l_color, linestyle=stab_l_ls, linewidth=2.0,
            label=f"Ổn định Tải (CL={abs(stab.CL):.2f}, RL={stab.RL:.2f})",
            annotate_text=f"{prefix_l}Ổn định L",
            annotate_angle_deg=140.0 if include_source else 220.0,
            clip_to_unit_disk=clip_stability,
        )
        smith.fill_stability_region(stab.CL, stab.RL, is_inside_stable=stab.is_load_stable(stab.CL))

    if include_source and source_gain_circles:
        colors_gs = ['#2563eb', '#0284c7', '#0369a1', '#1d4ed8']
        gs_angles = [135.0, 210.0, 45.0, -145.0]
        for idx, (circ, lbl) in enumerate(source_gain_circles):
            if 0 < circ.radius < 10.0:
                smith.plot_circle(
                    circ.center, circ.radius,
                    color=colors_gs[idx % len(colors_gs)], linestyle='--',
                    linewidth=1.5, label=lbl,
                    annotate_text=lbl,
                    annotate_angle_deg=gs_angles[idx % len(gs_angles)],
                )

    if include_load and load_gain_circles:
        colors_gl = ['#8b5cf6', '#7c3aed', '#6d28d9', '#5b21b6']
        gl_angles = [-45.0 if include_source else 35.0, 20.0 if include_source else -35.0, -110.0, 115.0]
        for idx, (circ, lbl) in enumerate(load_gain_circles):
            if 0 < circ.radius < 10.0:
                smith.plot_circle(
                    circ.center, circ.radius,
                    color=colors_gl[idx % len(colors_gl)], linestyle='--' if not include_source else '-.',
                    linewidth=1.5, label=lbl,
                    annotate_text=lbl,
                    annotate_angle_deg=gl_angles[idx % len(gl_angles)],
                )

    if include_source and noise_circles:
        colors_nf = ['#10b981', '#059669', '#047857', '#065f46']
        nf_angles = [125.0, 200.0, 65.0, 260.0]
        for idx, (n_circ, lbl) in enumerate(noise_circles):
            if 0 < n_circ.radius < 10.0:
                smith.plot_circle(
                    n_circ.center, n_circ.radius,
                    color=colors_nf[idx % len(colors_nf)], linestyle='-.',
                    linewidth=1.5, label=lbl,
                    annotate_text=lbl,
                    annotate_angle_deg=nf_angles[idx % len(nf_angles)],
                )
        first_valid_nc = next((nc for nc, _ in noise_circles if 0 < nc.radius < 10.0), None)
        if first_valid_nc is not None and abs(first_valid_nc.center) < 0.98:
            smith.plot_point(
                first_valid_nc.center,
                label="$C_F$",
                color='#047857', marker='+', markersize=7,
                label_offset=(-0.09, -0.07),
            )

    if include_source and source_vswr_circles:
        colors_vs = ['#d97706', '#f59e0b', '#b45309']
        vs_angles = [165.0, -135.0, 95.0]
        for idx, (v_circ, lbl) in enumerate(source_vswr_circles):
            if 0 < v_circ.radius < 10.0:
                smith.plot_circle(
                    v_circ.center, v_circ.radius,
                    color=colors_vs[idx % len(colors_vs)], linestyle=':',
                    linewidth=1.8, label=lbl,
                    annotate_text=lbl,
                    annotate_angle_deg=vs_angles[idx % len(vs_angles)],
                )

    if include_load and load_vswr_circles:
        # Phân biệt màu VSWR_out (xanh ngọc) với VSWR_in (cam) khi gộp chung 1 mặt phẳng
        colors_vl = ['#0d9488', '#0f766e', '#115e59'] if include_source else ['#d97706', '#f59e0b', '#b45309']
        vl_angles = [-75.0, 15.0, -145.0]
        for idx, (v_circ, lbl) in enumerate(load_vswr_circles):
            if 0 < v_circ.radius < 10.0:
                smith.plot_circle(
                    v_circ.center, v_circ.radius,
                    color=colors_vl[idx % len(colors_vl)], linestyle=':',
                    linewidth=1.8, label=lbl,
                    annotate_text=lbl,
                    annotate_angle_deg=vl_angles[idx % len(vl_angles)],
                )

    if include_source and candidate_points_s:
        for idx, (g_pt, tag) in enumerate(candidate_points_s):
            if abs(g_pt) < 1.0:
                is_same_chosen = (gamma_s_chosen is not None and abs(g_pt - gamma_s_chosen) < 0.008)
                smith.plot_point(
                    g_pt,
                    label=None if is_same_chosen else f"{prefix_s}{tag}",
                    color='#6366f1', marker='o', markersize=5.0,
                    label_offset=(-0.05 if idx % 2 else 0.04, -0.05 if idx % 2 else 0.04),
                )

    if include_load and candidate_points_l:
        for idx, (g_pt, tag) in enumerate(candidate_points_l):
            if abs(g_pt) < 1.0:
                is_same_chosen = (gamma_l_chosen is not None and abs(g_pt - gamma_l_chosen) < 0.008)
                smith.plot_point(
                    g_pt,
                    label=None if is_same_chosen else f"{prefix_l}{tag}",
                    color='#8b5cf6' if include_source else '#6366f1',
                    marker='s' if include_source else 'o', markersize=5.0,
                    label_offset=(0.05 if idx % 2 else -0.05, -0.05),
                )


def create_single_smith_chart_figure(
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
    show_stability: bool = True,
    candidate_points_s: Optional[List[Tuple[complex, str]]] = None,
    candidate_points_l: Optional[List[Tuple[complex, str]]] = None,
    zoom_level: float = 1.0,
    zoom_center: complex = 0.0j,
) -> plt.Figure:
    """
    Tạo 1 đồ thị Smith gộp chung (chuẩn sách Pozar: Fig. 12.6, 12.8a, 12.9a)
    hiển thị cả vòng tròn phía Nguồn (ΓS) và phía Tải (ΓL) trên cùng mặt phẳng,
    có hỗ trợ Zoom In / Zoom Out quanh tâm bất kỳ.
    """
    fig, ax = plt.subplots(figsize=(9.2, 9.4), subplot_kw={'aspect': 'equal'})
    fig.subplots_adjust(left=0.05, right=0.95, top=0.92, bottom=0.21)
    title_zoom = f" (Zoom {zoom_level:.1f}×)" if abs(zoom_level - 1.0) > 1e-3 else ""
    smith = SmithChart(
        ax=ax,
        title=f"Đồ Thị Smith Tổng Hợp (Nguồn $\\Gamma_S$ & Tải $\\Gamma_L$ — Chuẩn Pozar){title_zoom}",
        zoom_level=zoom_level,
        zoom_center=zoom_center,
    )
    _plot_smith_plane_layers(
        smith=smith,
        stab=stab,
        include_source=True,
        include_load=True,
        source_gain_circles=source_gain_circles,
        load_gain_circles=load_gain_circles,
        noise_circles=noise_circles,
        source_vswr_circles=source_vswr_circles,
        load_vswr_circles=load_vswr_circles,
        gamma_s_chosen=gamma_s_chosen,
        gamma_l_chosen=gamma_l_chosen,
        gamma_ms=gamma_ms,
        gamma_ml=gamma_ml,
        gamma_opt=gamma_opt,
        show_stability=show_stability,
        candidate_points_s=candidate_points_s,
        candidate_points_l=candidate_points_l,
        clip_stability=(zoom_level >= 0.99),
    )
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.04), fontsize=8, ncol=3, frameon=True)
    return fig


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
    show_stability: bool = True,
    candidate_points_s: Optional[List[Tuple[complex, str]]] = None,
    candidate_points_l: Optional[List[Tuple[complex, str]]] = None,
    zoom_level: float = 1.0,
    zoom_center_s: complex = 0.0j,
    zoom_center_l: complex = 0.0j,
) -> plt.Figure:
    """
    Tạo hình ảnh 2 đồ thị Smith cạnh nhau (Nguồn ΓS | Tải ΓL) kèm chú thích trực tiếp
    và hỗ trợ Zoom In / Zoom Out độc lập quanh tâm từng mặt phẳng.
    """
    fig, (ax_s, ax_l) = plt.subplots(1, 2, figsize=(15, 8.2), subplot_kw={'aspect': 'equal'})
    fig.subplots_adjust(left=0.04, right=0.96, top=0.90, bottom=0.22, wspace=0.14)
    title_zoom = f" [Zoom {zoom_level:.1f}×]" if abs(zoom_level - 1.0) > 1e-3 else ""

    smith_s = SmithChart(
        ax=ax_s,
        title=f"Mặt phẳng Nguồn (Source Plane: $\\Gamma_S$){title_zoom}",
        zoom_level=zoom_level,
        zoom_center=zoom_center_s,
    )
    _plot_smith_plane_layers(
        smith=smith_s,
        stab=stab,
        include_source=True,
        include_load=False,
        source_gain_circles=source_gain_circles,
        noise_circles=noise_circles,
        source_vswr_circles=source_vswr_circles,
        gamma_s_chosen=gamma_s_chosen,
        gamma_ms=gamma_ms,
        gamma_opt=gamma_opt,
        show_stability=show_stability,
        candidate_points_s=candidate_points_s,
        clip_stability=(zoom_level >= 0.99),
    )
    ax_s.legend(loc='upper center', bbox_to_anchor=(0.5, -0.05), fontsize=8, ncol=2, frameon=True)

    smith_l = SmithChart(
        ax=ax_l,
        title=f"Mặt phẳng Tải (Load Plane: $\\Gamma_L$){title_zoom}",
        zoom_level=zoom_level,
        zoom_center=zoom_center_l,
    )
    _plot_smith_plane_layers(
        smith=smith_l,
        stab=stab,
        include_source=False,
        include_load=True,
        load_gain_circles=load_gain_circles,
        load_vswr_circles=load_vswr_circles,
        gamma_l_chosen=gamma_l_chosen,
        gamma_ml=gamma_ml,
        show_stability=show_stability,
        candidate_points_l=candidate_points_l,
        clip_stability=(zoom_level >= 0.99),
    )
    ax_l.legend(loc='upper center', bbox_to_anchor=(0.5, -0.05), fontsize=8, ncol=2, frameon=True)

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


def create_matching_schematic_figure(
    in_net,
    out_net,
    z0: float = 50.0,
    f0_hz: float = 2.4e9,
    device_name: str = "Transistor",
) -> plt.Figure:
    """
    Vẽ sơ đồ mạch khuếch đại phối hợp đã tổng hợp (giống Pozar Fig. 12.22b)
    bằng Matplotlib thuần: hỗ trợ cả Single-Stub (Open/Short) và L-Section (LC).
    """
    from matplotlib.patches import Rectangle, Circle as MplCircle

    fig, ax = plt.subplots(figsize=(11.5, 4.0))
    ax.set_xlim(0.0, 12.0)
    ax.set_ylim(0.0, 4.2)
    ax.axis("off")

    y_main = 2.6
    y_gnd = 0.55

    def _draw_ground(gx: float, gy: float):
        ax.plot([gx, gx], [gy, gy - 0.18], color="#0f172a", lw=1.6)
        ax.plot([gx - 0.18, gx + 0.18], [gy - 0.18, gy - 0.18], color="#0f172a", lw=1.8)
        ax.plot([gx - 0.12, gx + 0.12], [gy - 0.26, gy - 0.26], color="#0f172a", lw=1.4)
        ax.plot([gx - 0.05, gx + 0.05], [gy - 0.34, gy - 0.34], color="#0f172a", lw=1.1)

    def _draw_port_source():
        # AC source circle + Z0 resistor box
        src_c = MplCircle((0.7, 1.5), 0.30, fill=False, edgecolor="#0f172a", lw=1.6)
        ax.add_patch(src_c)
        sx = np.linspace(0.52, 0.88, 30)
        sy = 1.5 + 0.10 * np.sin(2.0 * np.pi * (sx - 0.52) / 0.36)
        ax.plot(sx, sy, color="#0f172a", lw=1.3)
        ax.plot([0.7, 0.7], [1.80, y_main], color="#0f172a", lw=1.6)
        ax.plot([0.7, 1.15], [y_main, y_main], color="#0f172a", lw=1.6)
        ax.plot([0.7, 0.7], [1.20, y_gnd + 0.18], color="#0f172a", lw=1.6)
        _draw_ground(0.7, y_gnd + 0.18)
        # Series Z0 resistor
        ax.add_patch(Rectangle((1.15, y_main - 0.16), 0.75, 0.32, facecolor="#f8fafc", edgecolor="#0f172a", lw=1.5))
        ax.text(1.525, y_main, f"{z0:g} Ω", ha="center", va="center", fontsize=8.5, weight="bold")
        ax.text(0.7, 0.08, "Port 1\n(Nguồn)", ha="center", va="bottom", fontsize=8, color="#334155")

    def _draw_port_load():
        ax.plot([10.35, 11.15], [y_main, y_main], color="#0f172a", lw=1.6)
        ax.plot([11.15, 11.15], [y_main, 2.05], color="#0f172a", lw=1.6)
        ax.add_patch(Rectangle((10.97, 1.25), 0.36, 0.80, facecolor="#f8fafc", edgecolor="#0f172a", lw=1.5))
        ax.text(11.15, 1.65, f"{z0:g}\nΩ", ha="center", va="center", fontsize=8, weight="bold")
        ax.plot([11.15, 11.15], [1.25, y_gnd + 0.18], color="#0f172a", lw=1.6)
        _draw_ground(11.15, y_gnd + 0.18)
        ax.text(11.15, 0.08, "Port 2\n(Tải)", ha="center", va="bottom", fontsize=8, color="#334155")

    def _draw_transistor():
        ax.add_patch(Rectangle((5.25, 1.90), 1.50, 1.25, facecolor="#eff6ff", edgecolor="#1d4ed8", lw=2.0, zorder=3))
        short_name = device_name if len(device_name) <= 18 else device_name[:17] + "…"
        ax.text(6.0, 2.68, "Transistor", ha="center", va="center", fontsize=9.5, weight="bold", color="#1e3a8a", zorder=4)
        ax.text(6.0, 2.25, short_name, ha="center", va="center", fontsize=7.5, color="#334155", zorder=4)
        ax.plot([6.0, 6.0], [1.90, y_gnd + 0.18], color="#0f172a", lw=1.6)
        _draw_ground(6.0, y_gnd + 0.18)

    def _fmt_lc(ctype: str, val: float) -> str:
        if val <= 1e-18:
            return "Nối thẳng" if ctype == "L" else "Hở mạch"
        return f"L = {val*1e9:.2f} nH" if ctype == "L" else f"C = {val*1e12:.2f} pF"

    _draw_port_source()
    _draw_transistor()
    _draw_port_load()

    if in_net.type == "single_stub" and in_net.stub_result and out_net.stub_result:
        sr_in, pd_in = in_net.stub_result, in_net.physical_dimensions or {}
        sr_out, pd_out = out_net.stub_result, out_net.physical_dimensions or {}
        is_short = sr_in.stub_type == "short"

        # Input junction at x=2.55 -> series line d1 [3.15..4.75] -> Transistor (5.25)
        ax.plot([1.90, 3.15], [y_main, y_main], color="#0f172a", lw=1.6)
        ax.plot(2.55, y_main, "ko", markersize=4.5, zorder=5)
        # Input Stub vertical
        ax.plot([2.55, 2.55], [y_main, 2.15], color="#0f172a", lw=1.6)
        ax.add_patch(Rectangle((2.32, 1.05), 0.46, 1.10, facecolor="#fef3c7", edgecolor="#b45309", lw=1.6))
        ax.text(2.55, 1.60, f"{z0:g} Ω", ha="center", va="center", fontsize=8, weight="bold", color="#92400e", rotation=90)
        lbl_l1 = f"l₁ = {sr_in.l_wavelength:.4f} λ" + (f"\n({pd_in['l_mm']:.2f} mm)" if 'l_mm' in pd_in else "")
        ax.text(2.18, 1.60, lbl_l1, ha="right", va="center", fontsize=8, color="#92400e", weight="bold")
        if is_short:
            ax.plot([2.55, 2.55], [1.05, y_gnd + 0.18], color="#0f172a", lw=1.6)
            _draw_ground(2.55, y_gnd + 0.18)
            ax.text(2.55, 0.08, "Short Stub", ha="center", va="bottom", fontsize=7.5, color="#b45309")
        else:
            ax.text(2.55, 0.85, "Open (Hở)", ha="center", va="top", fontsize=7.5, color="#b45309")

        # Input Line d1 horizontal
        ax.add_patch(Rectangle((3.15, y_main - 0.22), 1.60, 0.44, facecolor="#dbeafe", edgecolor="#1d4ed8", lw=1.6))
        ax.text(3.95, y_main, f"{z0:g} Ω", ha="center", va="center", fontsize=8.5, weight="bold", color="#1e3a8a")
        lbl_d1 = f"d₁ = {sr_in.d_wavelength:.4f} λ" + (f" ({pd_in['d_mm']:.2f} mm)" if 'd_mm' in pd_in else "")
        ax.text(3.95, y_main + 0.42, lbl_d1, ha="center", va="bottom", fontsize=8.5, color="#1d4ed8", weight="bold")
        ax.plot([4.75, 5.25], [y_main, y_main], color="#0f172a", lw=1.6)

        # Output Line d2 horizontal [7.25..8.85] -> Output junction x=9.55 -> Load
        ax.plot([6.75, 7.25], [y_main, y_main], color="#0f172a", lw=1.6)
        ax.add_patch(Rectangle((7.25, y_main - 0.22), 1.60, 0.44, facecolor="#dbeafe", edgecolor="#1d4ed8", lw=1.6))
        ax.text(8.05, y_main, f"{z0:g} Ω", ha="center", va="center", fontsize=8.5, weight="bold", color="#1e3a8a")
        lbl_d2 = f"d₂ = {sr_out.d_wavelength:.4f} λ" + (f" ({pd_out['d_mm']:.2f} mm)" if 'd_mm' in pd_out else "")
        ax.text(8.05, y_main + 0.42, lbl_d2, ha="center", va="bottom", fontsize=8.5, color="#1d4ed8", weight="bold")
        ax.plot([8.85, 10.35], [y_main, y_main], color="#0f172a", lw=1.6)
        ax.plot(9.55, y_main, "ko", markersize=4.5, zorder=5)

        # Output Stub vertical
        ax.plot([9.55, 9.55], [y_main, 2.15], color="#0f172a", lw=1.6)
        ax.add_patch(Rectangle((9.32, 1.05), 0.46, 1.10, facecolor="#fef3c7", edgecolor="#b45309", lw=1.6))
        ax.text(9.55, 1.60, f"{z0:g} Ω", ha="center", va="center", fontsize=8, weight="bold", color="#92400e", rotation=90)
        lbl_l2 = f"l₂ = {sr_out.l_wavelength:.4f} λ" + (f"\n({pd_out['l_mm']:.2f} mm)" if 'l_mm' in pd_out else "")
        ax.text(9.92, 1.60, lbl_l2, ha="left", va="center", fontsize=8, color="#92400e", weight="bold")
        if is_short:
            ax.plot([9.55, 9.55], [1.05, y_gnd + 0.18], color="#0f172a", lw=1.6)
            _draw_ground(9.55, y_gnd + 0.18)
            ax.text(9.55, 0.08, "Short Stub", ha="center", va="bottom", fontsize=7.5, color="#b45309")
        else:
            ax.text(9.55, 0.85, "Open (Hở)", ha="center", va="top", fontsize=7.5, color="#b45309")

        w_info = f" | Vi dải W = {pd_in['w_mm']:.2f} mm, εeff = {pd_in['er_eff']:.3f}" if 'w_mm' in pd_in else ""
        ax.set_title(
            f"Sơ Đồ Mạch Phối Hợp Single-Stub ({'Ngắn mạch' if is_short else 'Hở mạch'}) @ f₀ = {f0_hz/1e9:.3f} GHz, Z₀ = {z0:g} Ω{w_info}",
            fontsize=10.5, weight="bold", pad=8,
        )
    elif in_net.l_section_result and out_net.l_section_result:
        ls_in, ls_out = in_net.l_section_result, out_net.l_section_result

        def _draw_lsec_side(ls, x_start: float, x_end: float, is_input: bool):
            # Xác định vị trí shunt (trái hay phải) và series (giữa)
            if is_input:
                # Port1(x_start) -> comp2 -> comp1 -> Gate(x_end)
                if ls.topology == "series_then_shunt":
                    ser_t, ser_v = ls.comp1_type, ls.comp1_value
                    sh_t, sh_v = ls.comp2_type, ls.comp2_value
                    sh_x = x_start + 0.65
                else:
                    ser_t, ser_v = ls.comp2_type, ls.comp2_value
                    sh_t, sh_v = ls.comp1_type, ls.comp1_value
                    sh_x = x_end - 0.55
            else:
                # Drain(x_start) -> comp1 -> comp2 -> Port2(x_end)
                if ls.topology == "series_then_shunt":
                    ser_t, ser_v = ls.comp1_type, ls.comp1_value
                    sh_t, sh_v = ls.comp2_type, ls.comp2_value
                    sh_x = x_end - 0.65
                else:
                    ser_t, ser_v = ls.comp2_type, ls.comp2_value
                    sh_t, sh_v = ls.comp1_type, ls.comp1_value
                    sh_x = x_start + 0.55

            xm = 0.5 * (x_start + x_end)
            ax.plot([x_start, xm - 0.65], [y_main, y_main], color="#0f172a", lw=1.6)
            ax.plot([xm + 0.65, x_end], [y_main, y_main], color="#0f172a", lw=1.6)
            # Series box
            fc_s = "#dcfce7" if ser_t == "L" else "#fae8ff"
            ec_s = "#15803d" if ser_t == "L" else "#9333ea"
            ax.add_patch(Rectangle((xm - 0.65, y_main - 0.24), 1.30, 0.48, facecolor=fc_s, edgecolor=ec_s, lw=1.6))
            ax.text(xm, y_main, _fmt_lc(ser_t, ser_v), ha="center", va="center", fontsize=8.2, weight="bold", color=ec_s)
            ax.text(xm, y_main + 0.36, "Nối tiếp", ha="center", va="bottom", fontsize=7.5, color="#475569")

            # Shunt box
            if sh_v > 1e-18:
                ax.plot(sh_x, y_main, "ko", markersize=4.5, zorder=5)
                ax.plot([sh_x, sh_x], [y_main, 2.05], color="#0f172a", lw=1.6)
                fc_p = "#dcfce7" if sh_t == "L" else "#fae8ff"
                ec_p = "#15803d" if sh_t == "L" else "#9333ea"
                ax.add_patch(Rectangle((sh_x - 0.45, 1.15), 0.90, 0.90, facecolor=fc_p, edgecolor=ec_p, lw=1.6))
                ax.text(sh_x, 1.60, _fmt_lc(sh_t, sh_v).replace(" = ", "\n"), ha="center", va="center", fontsize=7.8, weight="bold", color=ec_p)
                ax.plot([sh_x, sh_x], [1.15, y_gnd + 0.18], color="#0f172a", lw=1.6)
                _draw_ground(sh_x, y_gnd + 0.18)

        _draw_lsec_side(ls_in, 1.90, 5.25, is_input=True)
        _draw_lsec_side(ls_out, 6.75, 10.35, is_input=False)
        ax.set_title(
            f"Sơ Đồ Mạch Phối Hợp L-Section (L-C Tập Trung) @ f₀ = {f0_hz/1e9:.3f} GHz, Z₀ = {z0:g} Ω",
            fontsize=10.5, weight="bold", pad=8,
        )

    plt.tight_layout()
    return fig
