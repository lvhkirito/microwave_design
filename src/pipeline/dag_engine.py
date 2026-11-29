"""
Core Dataflow DAG Engine for Đề tài 9 (Pure Python & NumPy).
Orchestrates:
  1. Ingestion (.s2p file or RFDevice / manual entry)
  2. Stability Analysis (K, Delta, Mu, Circles)
  3. SFG Mason Reduction (Steps A -> D & 4 Power Gains)
  4. Design Point Selection ('conjugate' | 'tradeoff' Mode A | 'manual')
     with Unilateral / Bilateral model toggle
  5. Matching Network Synthesis (Single-Stub open/short + L-Section LC + Microstrip mm)
  6. Closed-Loop Circuit Co-Simulation (ABCD Cascade)
"""

import os
from typing import Optional
import numpy as np

from src.io.s2p_parser import TouchstoneParser
from src.core.device import RFDevice
from src.core.stability import calculate_stability
from src.core.sfg_mason import get_sfg_mason_breakdown
from src.core.circles import calculate_input_output_vswr
from src.core.matching import (
    calculate_conjugate_match,
    optimize_gain_noise_vswr_tradeoff,
    design_for_specified_gain,
    synthesize_single_stub,
    synthesize_l_section,
    _compute_noise_figure_db,
)
from src.core.microstrip import synthesize_microstrip
from src.core.cosim import run_single_stub_cosim, run_l_section_cosim
from src.pipeline.state import (
    DesignState,
    SParameterData,
    NoiseParameters,
    MatchingNetworkResult,
)
from src.pipeline.watchdog import watchdog_guard


def state_from_rf_device(
    device: RFDevice,
    target_freq_hz: Optional[float] = None,
    bilateral: bool = True,
    s2p_filename: Optional[str] = None,
) -> DesignState:
    """Khởi tạo DesignState bất biến từ đối tượng RFDevice (hỗ trợ cả file .s2p và nhập tay)."""
    s_data = SParameterData(
        frequencies=np.array(device.frequencies, dtype=float),
        s_matrices=np.array(device.s_matrices, dtype=complex),
        z0=float(device.z0),
    )

    noise_data: Optional[NoiseParameters] = None
    if device.has_noise and device.noise_data:
        noise_data = NoiseParameters(
            frequencies=np.array([n.frequency for n in device.noise_data], dtype=float),
            f_min_db=np.array([n.fmin_db for n in device.noise_data], dtype=float),
            gamma_opt=np.array([n.gamma_opt for n in device.noise_data], dtype=complex),
            r_n=np.array([n.rn for n in device.noise_data], dtype=float),
        )

    f0 = float(target_freq_hz) if target_freq_hz is not None else float(s_data.frequencies[0])
    return DesignState(
        device_name=device.name,
        s2p_filename=s2p_filename,
        s_data=s_data,
        noise_data=noise_data,
        target_frequency=f0,
        z0=float(device.z0),
        bilateral=bilateral,
        execution_trace=(f"INIT_STATE: {device.name} @ {f0/1e9:.3f} GHz (Z0={device.z0}Ω)",),
    )


@watchdog_guard(max_seconds=5.0)
def execute_core_dag(
    s2p_path: Optional[str] = None,
    device: Optional[RFDevice] = None,
    target_freq_hz: Optional[float] = None,
    design_mode: str = "conjugate",  # 'conjugate', 'tradeoff', 'specified_gain', 'manual'
    bilateral: bool = True,
    target_gain_db: Optional[float] = None,
    max_nf_db: Optional[float] = None,
    max_vswr_in: float = 2.0,
    max_vswr_out: float = 2.0,
    manual_gamma_s: Optional[complex] = None,
    manual_gamma_l: Optional[complex] = None,
    matching_type: str = "single_stub",  # 'single_stub' or 'l_section'
    stub_type: str = "open",             # 'open' or 'short'
    l_in_idx: int = 0,
    l_out_idx: int = 0,
    er: float = 3.55,
    h_mm: float = 0.813,
    run_cosim: bool = True,
    cosim_span_ratio: float = 0.25,
    cosim_points: int = 101,
) -> DesignState:
    """Chạy toàn bộ luồng cốt lõi Đề tài 9 qua Dataflow DAG."""
    s2p_name: Optional[str] = os.path.basename(s2p_path) if s2p_path else None
    if device is None:
        if not s2p_path:
            raise ValueError("Phải cung cấp s2p_path hoặc đối tượng RFDevice.")
        ts = TouchstoneParser(s2p_path).parse()
        device = RFDevice.from_touchstone_data(ts, name=s2p_name or "RF Device")

    state = state_from_rf_device(
        device,
        target_freq_hz=target_freq_hz,
        bilateral=bilateral,
        s2p_filename=s2p_name,
    )
    f0 = state.target_frequency
    z0 = state.z0

    # 1. Ma trận S tại f0 (áp dụng cờ đơn hướng nếu bilateral=False)
    s_raw = state.s_data.get_at_freq(f0)
    s_eff = np.array(s_raw, dtype=complex).copy()
    if not bilateral:
        s_eff[0, 1] = 0.0 + 0.0j

    # 2. Khảo sát ổn định
    stab = calculate_stability(s_eff)
    state = state.with_update(
        stability=stab,
        execution_trace=state.execution_trace + (
            f"STABILITY: K={stab.K:.4f}, |Δ|={abs(stab.delta):.4f}, μ={stab.mu:.4f}, "
            f"Unconditional={stab.is_unconditionally_stable}",
        ),
    )

    # 3. Chọn điểm làm việc (Gamma_S, Gamma_L)
    fmin_val: Optional[float] = None
    g_opt_val: Optional[complex] = None
    rn_val: Optional[float] = None
    if state.noise_data is not None:
        fmin_val, g_opt_val, rn_val = state.noise_data.get_at_freq(f0)

    gamma_ms: Optional[complex] = None
    gamma_ml: Optional[complex] = None
    mag_db: Optional[float] = None
    if stab.is_unconditionally_stable:
        if abs(s_eff[0, 1]) > 1e-12:
            cm = calculate_conjugate_match(s_eff)
            gamma_ms, gamma_ml = cm.gamma_s_opt, cm.gamma_l_opt
        else:
            gamma_ms = np.conj(s_eff[0, 0])
            gamma_ml = np.conj(s_eff[1, 1])

    feasible: Optional[bool] = None
    warnings = list(state.warnings)

    if design_mode == "conjugate":
        if not stab.is_unconditionally_stable:
            warnings.append("K < 1 hoặc |Δ| >= 1: không tồn tại phối hợp liên hợp đồng thời vô điều kiện; chuyển về Mode A an toàn.")
            tr = optimize_gain_noise_vswr_tradeoff(
                S=s_raw,
                f_min_db=fmin_val,
                gamma_opt=g_opt_val,
                rn=rn_val,
                max_nf_db=max_nf_db,
                max_vswr_in=max_vswr_in,
                max_vswr_out=max_vswr_out,
                bilateral=bilateral,
            )
            chosen_gs, chosen_gl, feasible = tr.gamma_s, tr.gamma_l, tr.feasible
        else:
            chosen_gs, chosen_gl, feasible = gamma_ms, gamma_ml, True
    elif design_mode == "tradeoff":
        tr = optimize_gain_noise_vswr_tradeoff(
            S=s_raw,
            f_min_db=fmin_val,
            gamma_opt=g_opt_val,
            rn=rn_val,
            max_nf_db=max_nf_db,
            max_vswr_in=max_vswr_in,
            max_vswr_out=max_vswr_out,
            bilateral=bilateral,
        )
        chosen_gs, chosen_gl, feasible = tr.gamma_s, tr.gamma_l, tr.feasible
        if not tr.feasible:
            warnings.append(tr.note)
    elif design_mode == "specified_gain":
        if target_gain_db is None:
            raise ValueError("Chế độ specified_gain yêu cầu truyền target_gain_db.")
        sg_cands = design_for_specified_gain(s_raw, target_gain_db=float(target_gain_db), bilateral=bilateral)
        if not sg_cands:
            raise ValueError("Không thể tổng hợp nghiệm cho độ lợi chỉ định.")
        picked_sg = sg_cands[0]
        chosen_gs, chosen_gl, feasible = picked_sg.gamma_s, picked_sg.gamma_l, picked_sg.feasible
        if not feasible:
            warnings.append(picked_sg.note)
    elif design_mode == "manual":
        if manual_gamma_s is None or manual_gamma_l is None:
            raise ValueError("Chế độ manual yêu cầu truyền cả manual_gamma_s và manual_gamma_l.")
        chosen_gs = complex(manual_gamma_s)
        chosen_gl = complex(manual_gamma_l)
        feasible = stab.is_source_stable(chosen_gs) and stab.is_load_stable(chosen_gl)
        if not feasible:
            warnings.append("Điểm chọn tay nằm ngoài miền ổn định!")
    else:
        raise ValueError(f"Chế độ thiết kế không hợp lệ: {design_mode}")

    # 4. Rút gọn SFG Mason & đánh giá 4 độ lợi, U và VSWR trên LINH KIỆN THẬT (s_raw, giữ S12 != 0 nếu có)
    # để phản ánh đúng độ lợi thực tế GT và biên sai số đơn hướng U (Pozar Ex. 12.5).
    sfg_bd = get_sfg_mason_breakdown(s_raw, chosen_gs, chosen_gl)
    v_in, v_out = calculate_input_output_vswr(s_raw, chosen_gs, chosen_gl, bilateral=True)
    achieved_gt_db = float(sfg_bd["gains"]["gt_db"])
    if gamma_ms is not None and gamma_ml is not None:
        mag_bd = get_sfg_mason_breakdown(s_raw, gamma_ms, gamma_ml)
        mag_db = float(mag_bd["gains"]["gt_db"])

    achieved_nf_db: Optional[float] = None
    if fmin_val is not None and g_opt_val is not None and rn_val is not None:
        achieved_nf_db = _compute_noise_figure_db(chosen_gs, fmin_val, g_opt_val, rn_val)

    state = state.with_update(
        sfg_breakdown=sfg_bd,
        gamma_ms=gamma_ms,
        gamma_ml=gamma_ml,
        mag_db=mag_db,
        chosen_gamma_s=chosen_gs,
        chosen_gamma_l=chosen_gl,
        achieved_gt_db=achieved_gt_db,
        achieved_nf_db=achieved_nf_db,
        vswr_in=v_in,
        vswr_out=v_out,
        tradeoff_feasible=feasible,
        warnings=tuple(warnings),
        execution_trace=state.execution_trace + (
            f"DESIGN[{design_mode}, {'Bilateral' if bilateral else 'Unilateral'}]: "
            f"ΓS={abs(chosen_gs):.3f}∠{np.degrees(np.angle(chosen_gs)):.1f}°, "
            f"ΓL={abs(chosen_gl):.3f}∠{np.degrees(np.angle(chosen_gl)):.1f}°, "
            f"GT={achieved_gt_db:.2f} dB, VSWR_in={v_in:.2f}, VSWR_out={v_out:.2f}",
        ),
    )

    # 5. Tổng hợp mạng phối hợp trở kháng + Kích thước vi dải
    z_s = z0 * (1.0 + chosen_gs) / (1.0 - chosen_gs) if abs(1.0 - chosen_gs) > 1e-12 else complex(1e6, 0.0)
    z_l = z0 * (1.0 + chosen_gl) / (1.0 - chosen_gl) if abs(1.0 - chosen_gl) > 1e-12 else complex(1e6, 0.0)

    if matching_type == "single_stub":
        stub_in = synthesize_single_stub(chosen_gs, z0=z0, stub_type=stub_type)
        stub_out = synthesize_single_stub(chosen_gl, z0=z0, stub_type=stub_type)

        ms_in_d = synthesize_microstrip(z0, f0, er, h_mm, stub_in.d_wavelength)
        ms_in_l = synthesize_microstrip(z0, f0, er, h_mm, stub_in.l_wavelength)
        ms_out_d = synthesize_microstrip(z0, f0, er, h_mm, stub_out.d_wavelength)
        ms_out_l = synthesize_microstrip(z0, f0, er, h_mm, stub_out.l_wavelength)

        in_net = MatchingNetworkResult(
            type="single_stub",
            gamma_target=chosen_gs,
            z_target=z_s,
            topology=f"shunt_{stub_type}_stub",
            stub_result=stub_in,
            physical_dimensions={
                "w_mm": ms_in_d.w_mm,
                "d_mm": ms_in_d.length_mm,
                "l_mm": ms_in_l.length_mm,
                "lambda_g_mm": ms_in_d.lambda_g_mm,
                "er_eff": ms_in_d.er_eff,
            },
        )
        out_net = MatchingNetworkResult(
            type="single_stub",
            gamma_target=chosen_gl,
            z_target=z_l,
            topology=f"shunt_{stub_type}_stub",
            stub_result=stub_out,
            physical_dimensions={
                "w_mm": ms_out_d.w_mm,
                "d_mm": ms_out_d.length_mm,
                "l_mm": ms_out_l.length_mm,
                "lambda_g_mm": ms_out_d.lambda_g_mm,
                "er_eff": ms_out_d.er_eff,
            },
        )
        trace_match = (
            f"MATCHING[single_stub_{stub_type}]: "
            f"In(d={stub_in.d_wavelength:.4f}λ, l={stub_in.l_wavelength:.4f}λ), "
            f"Out(d={stub_out.d_wavelength:.4f}λ, l={stub_out.l_wavelength:.4f}λ)"
        )
    elif matching_type == "l_section":
        # Lưu ý: synthesize_l_section(Z_load) biến Z_load -> Z0, nên truyền conj(Z_target)
        # để khi nhìn từ transistor ra Z0 qua mạch sẽ thấy đúng Z_target!
        l_in_list = synthesize_l_section(np.conj(z_s), z0=z0, freq_hz=f0)
        l_out_list = synthesize_l_section(np.conj(z_l), z0=z0, freq_hz=f0)
        in_idx_safe = min(max(0, int(l_in_idx)), len(l_in_list) - 1) if l_in_list else 0
        out_idx_safe = min(max(0, int(l_out_idx)), len(l_out_list) - 1) if l_out_list else 0
        l_in = l_in_list[in_idx_safe] if l_in_list else None
        l_out = l_out_list[out_idx_safe] if l_out_list else None
        in_net = MatchingNetworkResult(
            type="l_section",
            gamma_target=chosen_gs,
            z_target=z_s,
            topology=l_in.topology if l_in else "none",
            l_section_result=l_in,
            l_section_options=tuple(l_in_list),
        )
        out_net = MatchingNetworkResult(
            type="l_section",
            gamma_target=chosen_gl,
            z_target=z_l,
            topology=l_out.topology if l_out else "none",
            l_section_result=l_out,
            l_section_options=tuple(l_out_list),
        )
        trace_match = f"MATCHING[l_section]: In={in_net.topology}#{in_idx_safe+1}, Out={out_net.topology}#{out_idx_safe+1}"
    else:
        raise ValueError(f"Loại mạch phối hợp không hợp lệ: {matching_type}")

    state = state.with_update(
        input_matching=in_net,
        output_matching=out_net,
        execution_trace=state.execution_trace + (trace_match,),
    )

    # 6. Co-Simulation mạch khép kín (ABCD) — luôn mô phỏng trên ma trận [S] THẬT của linh kiện
    if run_cosim:
        f_start = max(1e6, f0 * (1.0 - cosim_span_ratio))
        f_stop = f0 * (1.0 + cosim_span_ratio)
        s_mats = state.s_data.s_matrices.copy()

        cosim_res = None
        if matching_type == "single_stub":
            cosim_res = run_single_stub_cosim(
                frequencies=state.s_data.frequencies,
                s_matrices=s_mats,
                f0_hz=f0,
                in_d_lambda=in_net.stub_result.d_wavelength,
                in_l_lambda=in_net.stub_result.l_wavelength,
                out_d_lambda=out_net.stub_result.d_wavelength,
                out_l_lambda=out_net.stub_result.l_wavelength,
                stub_type=stub_type,
                f_start_hz=f_start,
                f_stop_hz=f_stop,
                n_points=cosim_points,
                z0=z0,
            )
        elif matching_type == "l_section" and in_net.l_section_result and out_net.l_section_result:
            cosim_res = run_l_section_cosim(
                frequencies=state.s_data.frequencies,
                s_matrices=s_mats,
                f0_hz=f0,
                in_lsec=in_net.l_section_result,
                out_lsec=out_net.l_section_result,
                f_start_hz=f_start,
                f_stop_hz=f_stop,
                n_points=cosim_points,
                z0=z0,
            )

        if cosim_res is not None:
            idx_f0 = int(np.argmin(np.abs(cosim_res.frequencies - f0)))
            state = state.with_update(
                co_simulation=cosim_res,
                execution_trace=state.execution_trace + (
                    f"COSIM[{cosim_res.simulator}]: @f0 S21={cosim_res.s21_db[idx_f0]:.2f} dB, "
                    f"S11={cosim_res.s11_db[idx_f0]:.1f} dB, S22={cosim_res.s22_db[idx_f0]:.1f} dB",
                ),
            )

    return state
