"""
Impedance Matching Module: Simultaneous Conjugate Match & Stub Tuners.
Pure Python & NumPy implementation.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 5 (pp. 228-237) & Chapter 12 (pp. 570-574).
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
import numpy as np


@dataclass
class ConjugateMatchResult:
    """Kết quả phối hợp liên hợp đồng thời cực đại hóa độ lợi."""
    gamma_s_opt: complex  # Hệ số phản xạ nguồn tối ưu
    gamma_l_opt: complex  # Hệ số phản xạ tải tối ưu
    B1: float
    B2: float
    C1: complex
    C2: complex


@dataclass
class SingleStubResult:
    """Kết quả thiết kế dây chêm đơn (Single-stub matching network)."""
    d_wavelength: float   # Khoảng cách từ tải đến stub (theo bước sóng lambda)
    l_wavelength: float   # Chiều dài của stub (theo bước sóng lambda)
    b_susceptance: float  # Điện dẫn chuẩn hóa của stub
    stub_type: str        # 'open' (hở mạch) hoặc 'short' (ngắn mạch)


@dataclass
class LSectionResult:
    """Kết quả thiết kế phối hợp L-section (L-C lumped components)."""
    topology: str         # 'shunt_C_series_L', 'series_L_shunt_C', etc.
    comp1_type: str       # 'L' hoặc 'C'
    comp1_value: float    # Giá trị H hoặc F
    comp2_type: str       # 'L' hoặc 'C'
    comp2_value: float    # Giá trị H hoặc F
    freq_hz: float        # Tần số thiết kế


def calculate_conjugate_match(S: np.ndarray) -> ConjugateMatchResult:
    """
    Tính hệ số phản xạ nguồn và tải tối ưu cho phối hợp liên hợp đồng thời
    để đạt độ lợi cực đại (Simultaneous Conjugate Match).
    Pozar Eqs. 12.37 - 12.40.
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])

    delta = s11 * s22 - s12 * s21
    delta_mag2 = abs(delta)**2

    B1 = 1.0 + abs(s11)**2 - abs(s22)**2 - delta_mag2
    B2 = 1.0 + abs(s22)**2 - abs(s11)**2 - delta_mag2

    C1 = s11 - delta * np.conj(s22)
    C2 = s22 - delta * np.conj(s11)

    c1_mag = abs(C1)
    c2_mag = abs(C2)

    # Chọn dấu âm nếu B > 0 để |Gamma| < 1
    term1 = B1**2 - 4.0 * (c1_mag**2)
    sqrt_term1 = np.sqrt(max(0.0, term1))
    sign1 = -1.0 if B1 >= 0 else 1.0
    gamma_s_opt = (B1 + sign1 * sqrt_term1) / (2.0 * C1)

    term2 = B2**2 - 4.0 * (c2_mag**2)
    sqrt_term2 = np.sqrt(max(0.0, term2))
    sign2 = -1.0 if B2 >= 0 else 1.0
    gamma_l_opt = (B2 + sign2 * sqrt_term2) / (2.0 * C2)

    return ConjugateMatchResult(
        gamma_s_opt=gamma_s_opt,
        gamma_l_opt=gamma_l_opt,
        B1=float(B1),
        B2=float(B2),
        C1=C1,
        C2=C2
    )


def synthesize_single_stub(
    gamma_target: complex,
    z0: float = 50.0,
    stub_type: str = "open"
) -> SingleStubResult:
    """
    Tổng hợp mạch phối hợp dây chêm song song (Shunt single-stub tuner).
    Biến đổi trở kháng chuẩn Z0 sang gamma_target (hoặc ngược lại).
    Pozar Section 5.2 (pp. 228-234) & Example 12.3 (pp. 572-573).
    
    Phương trình giải tích:
      theta + 2*beta*d = ± arccos(-|Gamma|)
      Re(y_d) = 1.0 => Stub bù phần ảo Im(y_d).
    """
    g = complex(gamma_target)
    mag = abs(g)
    theta = np.angle(g)

    if mag >= 1.0:
        raise ValueError("Gamma phải có độ lớn nhỏ hơn 1 để có thể phối hợp thụ động.")

    phi = np.arccos(-mag)

    # Chọn nghiệm chuẩn tương ứng với cấu hình Pozar (sign = -1.0 cho nhánh dương của điện dẫn y_d)
    solutions: List[Tuple[float, float, float]] = []

    for sign in [-1.0, 1.0]:
        two_beta_d = (-theta + sign * phi) % (2.0 * np.pi)
        d = two_beta_d / (4.0 * np.pi)

        g_d = g * np.exp(1j * two_beta_d)
        denom_y = 1.0 + g_d
        if abs(denom_y) < 1e-12:
            continue
        y_d = (1.0 - g_d) / denom_y
        b = float(y_d.imag)

        if stub_type == "open":
            # Y_open = +j * Y0 * tan(beta * l) = -j * b * Y0?
            # Looking into matching network from 50 Ohm: y = 1 + j*b_stub = y_d => b_stub = b
            # tan(beta * l) = b => if b >= 0: beta*l = arctan(b); else beta*l = pi + arctan(b)
            beta_l = np.arctan(b) if b >= 0.0 else (np.pi + np.arctan(b))
            l = beta_l / (2.0 * np.pi)
        else:  # 'short'
            # Y_short = -j * Y0 * cot(beta * l) => -cot(beta * l) = b => tan(beta * l) = -1/b
            if abs(b) < 1e-12:
                beta_l = np.pi / 2.0
            elif b < 0.0:
                beta_l = np.arctan(-1.0 / b)
            else:
                beta_l = np.pi + np.arctan(-1.0 / b)
            l = beta_l / (2.0 * np.pi)

        solutions.append((d, l, b))

    # Chọn nghiệm có chiều dài stub ngắn nhất (l nhỏ nhất trong (0, 0.25*lambda)),
    # đảm bảo open stub ưu tiên b > 0 (Pozar Ex. 12.3) và short stub ưu tiên b < 0 (l < 0.25*lambda).
    best_d, best_l, best_b = min(solutions, key=lambda item: item[1])

    return SingleStubResult(
        d_wavelength=round(float(best_d), 4),
        l_wavelength=round(float(best_l), 4),
        b_susceptance=round(float(best_b), 4),
        stub_type=stub_type
    )


def _reactance_to_component(x_val: float, omega: float) -> Tuple[str, float]:
    """Quy đổi điện kháng nối tiếp X (Ohm) thành phần tử thụ động L (H) hoặc C (F) dương."""
    if abs(x_val) < 1e-12:
        return ("L", 0.0)
    if x_val > 0.0:
        return ("L", float(x_val / omega))
    return ("C", float(1.0 / (abs(x_val) * omega)))


def _susceptance_to_component(b_val: float, omega: float) -> Tuple[str, float]:
    """Quy đổi điện dẫn song song B (S) thành phần tử thụ động C (F) hoặc L (H) dương."""
    if abs(b_val) < 1e-12:
        return ("C", 0.0)
    if b_val > 0.0:
        return ("C", float(b_val / omega))
    return ("L", float(1.0 / (abs(b_val) * omega)))


def synthesize_l_section(
    z_load: complex,
    z0: float = 50.0,
    freq_hz: float = 2.4e9
) -> List[LSectionResult]:
    """
    Tổng hợp mạch phối hợp trở kháng L-section (2 phần tử L và C tập trung).
    Pozar Section 5.1 (pp. 222-228, Eqs. 5.3a-b, 5.6a-b).

    Phân loại dựa trên phần thực R_L:
    - Nếu R_L == Z_0: chỉ cần phần tử nối tiếp X = -X_L (shunt hở mạch C = 0).
    - Nếu R_L > Z_0: Mạch gồm Shunt B nối song song ở phía tải, sau đó Series X nối tiếp.
    - Nếu R_L < Z_0: Mạch gồm Series X nối tiếp ở phía tải, sau đó Shunt B nối song song.
    """
    omega = 2.0 * np.pi * freq_hz
    R_L = float(np.real(z_load))
    X_L = float(np.imag(z_load))

    if R_L <= 0.0:
        raise ValueError("Phần thực trở kháng tải R_L phải dương để phối hợp thụ động.")

    results: List[LSectionResult] = []

    if abs(R_L - z0) <= 1e-9:
        comp_series = _reactance_to_component(-X_L, omega)
        results.append(LSectionResult(
            topology="series_then_shunt",
            comp1_type=comp_series[0],
            comp1_value=float(comp_series[1]),
            comp2_type="C",
            comp2_value=0.0,
            freq_hz=freq_hz,
        ))
        return results

    if R_L > z0:
        # Pozar Eqs. 5.3a & 5.3b: Shunt B ở tải, Series X ở nguồn
        denom_z = R_L**2 + X_L**2
        disc = max(0.0, (R_L / z0) * denom_z - R_L**2)
        sqrt_disc = float(np.sqrt(disc))
        for sign_B in [1.0, -1.0]:
            B = (X_L + sign_B * sqrt_disc) / denom_z
            if abs(B) < 1e-15:
                continue
            X = (1.0 / B) + (X_L * z0) / R_L - z0 / (B * R_L)

            comp_shunt = _susceptance_to_component(B, omega)
            comp_series = _reactance_to_component(X, omega)

            results.append(LSectionResult(
                topology="shunt_then_series",
                comp1_type=comp_shunt[0],
                comp1_value=float(comp_shunt[1]),
                comp2_type=comp_series[0],
                comp2_value=float(comp_series[1]),
                freq_hz=freq_hz
            ))
    else:
        # Pozar Eqs. 5.6a & 5.6b: R_L < Z0 -> Series X ở tải, Shunt B ở nguồn
        term = (z0 - R_L) * R_L
        if term >= 0.0:
            for sign_X in [1.0, -1.0]:
                X = sign_X * np.sqrt(term) - X_L
                B = sign_X * np.sqrt((z0 - R_L) / R_L) / z0

                comp_series = _reactance_to_component(X, omega)
                comp_shunt = _susceptance_to_component(B, omega)

                results.append(LSectionResult(
                    topology="series_then_shunt",
                    comp1_type=comp_series[0],
                    comp1_value=float(comp_series[1]),
                    comp2_type=comp_shunt[0],
                    comp2_value=float(comp_shunt[1]),
                    freq_hz=freq_hz
                ))

    return results


@dataclass
class TradeoffResult:
    """Kết quả đề xuất điểm (Gamma_S, Gamma_L) theo đánh đổi Mode A (Gain - Noise - VSWR)."""
    gamma_s: complex
    gamma_l: complex
    gt_db: float
    ga_db: float
    gp_db: float
    gtu_db: float
    nf_db: Optional[float]
    vswr_in: float
    vswr_out: float
    feasible: bool
    bilateral: bool
    note: str = ""
    label: str = ""


def _compute_noise_figure_db(
    gamma_s: complex,
    f_min_db: float,
    gamma_opt: complex,
    rn: float
) -> float:
    """Tính hệ số nhiễu F (dB) tại điểm nguồn Gamma_S (Pozar Eq. 12.50)."""
    f_min_lin = 10.0 ** (f_min_db / 10.0)
    denom = (1.0 - abs(gamma_s) ** 2) * (abs(1.0 + gamma_opt) ** 2)
    if denom <= 1e-12:
        return float("inf")
    f_lin = f_min_lin + (4.0 * rn * (abs(gamma_s - gamma_opt) ** 2)) / denom
    return float(10.0 * np.log10(max(1.0, f_lin)))


def _evaluate_tradeoff_pools(
    S: np.ndarray,
    f_min_db: Optional[float] = None,
    gamma_opt: Optional[complex] = None,
    rn: Optional[float] = None,
    max_nf_db: Optional[float] = None,
    max_vswr_in: float = 2.0,
    max_vswr_out: float = 2.0,
    bilateral: bool = True,
    n_angles: int = 36,
) -> Tuple[List[TradeoffResult], List[Tuple[float, TradeoffResult]]]:
    """Khảo sát lưới ứng viên ổn định, phân tách tập khả thi và tập fallback theo độ vi phạm."""
    from src.core.stability import calculate_stability
    from src.core.circles import calculate_noise_circle, calculate_input_output_vswr
    from src.core.power_gains import (
        calculate_transducer_gain,
        calculate_available_gain,
        calculate_operating_gain,
        calculate_unilateral_transducer_gain,
    )

    S_model = np.array(S, dtype=complex).copy()
    if not bilateral:
        S_model[0, 1] = 0.0 + 0.0j

    stab = calculate_stability(S_model)
    has_noise = (f_min_db is not None) and (gamma_opt is not None) and (rn is not None)

    candidates_gs: List[complex] = [0.0 + 0.0j]

    if stab.is_unconditionally_stable and abs(S_model[0, 1]) > 1e-12:
        try:
            cm = calculate_conjugate_match(S_model)
            if abs(cm.gamma_s_opt) < 0.98:
                candidates_gs.append(cm.gamma_s_opt)
        except Exception:
            pass
    elif abs(S_model[0, 0]) < 0.98:
        candidates_gs.append(np.conj(S_model[0, 0]))

    angles = np.linspace(0.0, 2.0 * np.pi, n_angles, endpoint=False)

    if has_noise:
        g_opt = complex(gamma_opt)
        candidates_gs.append(g_opt)
        target_nf = max_nf_db if max_nf_db is not None else (f_min_db + 0.5)
        nc = calculate_noise_circle(target_nf, f_min_db, g_opt, float(rn))
        if nc.radius > 0:
            for frac in (0.2, 0.4, 0.6, 0.8, 0.95, 1.0):
                for ang in angles:
                    gs = nc.center + (frac * nc.radius) * np.exp(1j * ang)
                    if abs(gs) < 0.97:
                        candidates_gs.append(gs)

    for r in (0.15, 0.30, 0.45, 0.60, 0.75, 0.88):
        for ang in angles[::2]:
            candidates_gs.append(r * np.exp(1j * ang))

    valid_gs: List[complex] = []
    for gs in candidates_gs:
        if abs(gs) >= 0.98:
            continue
        if not stab.is_unconditionally_stable:
            if not stab.is_source_stable(gs):
                continue
            if np.isfinite(stab.RS) and abs(abs(gs - stab.CS) - stab.RS) < 0.02:
                continue
        if has_noise and max_nf_db is not None:
            nf_val = _compute_noise_figure_db(gs, f_min_db, gamma_opt, float(rn))
            if nf_val > max_nf_db + 1e-4:
                continue
        valid_gs.append(gs)

    if not valid_gs:
        valid_gs = [g for g in candidates_gs if abs(g) < 0.95 and stab.is_source_stable(g)] or [0.0 + 0.0j]

    feasible_pool: List[TradeoffResult] = []
    fallback_pool: List[Tuple[float, TradeoffResult]] = []

    s11, s12, s21, s22 = S_model[0, 0], S_model[0, 1], S_model[1, 0], S_model[1, 1]

    for gs in valid_gs:
        denom_out = 1.0 - s11 * gs
        if abs(denom_out) < 1e-12:
            continue
        gamma_out = s22 + (s12 * s21 * gs) / denom_out
        if abs(gamma_out) >= 0.99:
            continue

        gl_opt_out = np.conj(gamma_out)
        gl_candidates = [gl_opt_out]

        if not stab.is_load_stable(gl_opt_out) or abs(s12) > 1e-6:
            for rad in (0.15, 0.30, 0.50):
                for ang in angles[::3]:
                    gl_try = gl_opt_out + rad * np.exp(1j * ang)
                    if abs(gl_try) < 0.97:
                        gl_candidates.append(gl_try)
            if not stab.is_load_stable(gl_opt_out):
                gl_candidates.append(0.0 + 0.0j)

        for gl in gl_candidates:
            if abs(gl) >= 0.98 or not stab.is_load_stable(gl):
                continue
            if not stab.is_unconditionally_stable and np.isfinite(stab.RL) and abs(abs(gl - stab.CL) - stab.RL) < 0.02:
                continue

            v_in, v_out = calculate_input_output_vswr(S_model, gs, gl, bilateral=True)
            if not (np.isfinite(v_in) and np.isfinite(v_out)):
                continue

            nf_cur = _compute_noise_figure_db(gs, f_min_db, gamma_opt, float(rn)) if has_noise else None
            gt_db = calculate_transducer_gain(S_model, gs, gl)
            ga_db = calculate_available_gain(S_model, gs)
            gp_db = calculate_operating_gain(S_model, gl)
            gtu_db = calculate_unilateral_transducer_gain(S_model, gs, gl)

            nf_ok = (not has_noise) or (max_nf_db is None) or (nf_cur <= max_nf_db + 1e-4)
            vswr_ok = (v_in <= max_vswr_in + 1e-4) and (v_out <= max_vswr_out + 1e-4)
            is_ok = nf_ok and vswr_ok

            if is_ok:
                note = "Đạt toàn bộ ràng buộc Mode A"
            else:
                viol = []
                if has_noise and max_nf_db is not None and nf_cur is not None and nf_cur > max_nf_db + 1e-4:
                    viol.append(f"F vượt {nf_cur - max_nf_db:+.2f} dB")
                if v_in > max_vswr_in + 1e-4:
                    viol.append(f"VSWR_in vượt {v_in - max_vswr_in:+.2f}")
                if v_out > max_vswr_out + 1e-4:
                    viol.append(f"VSWR_out vượt {v_out - max_vswr_out:+.2f}")
                note = "Chưa đạt ngưỡng (" + ", ".join(viol) + ")" if viol else "Không tồn tại điểm thỏa đồng thời mọi ngưỡng"

            candidate_res = TradeoffResult(
                gamma_s=complex(gs),
                gamma_l=complex(gl),
                gt_db=float(gt_db),
                ga_db=float(ga_db),
                gp_db=float(gp_db),
                gtu_db=float(gtu_db),
                nf_db=nf_cur,
                vswr_in=float(v_in),
                vswr_out=float(v_out),
                feasible=is_ok,
                bilateral=bilateral,
                note=note,
            )

            if is_ok:
                feasible_pool.append(candidate_res)
            else:
                penalty = max(0.0, v_in - max_vswr_in) + max(0.0, v_out - max_vswr_out)
                if has_noise and max_nf_db is not None and nf_cur is not None:
                    penalty += 2.0 * max(0.0, nf_cur - max_nf_db)
                fallback_pool.append((penalty, candidate_res))

    return feasible_pool, fallback_pool


def optimize_gain_noise_vswr_tradeoff(
    S: np.ndarray,
    f_min_db: Optional[float] = None,
    gamma_opt: Optional[complex] = None,
    rn: Optional[float] = None,
    max_nf_db: Optional[float] = None,
    max_vswr_in: float = 2.0,
    max_vswr_out: float = 2.0,
    bilateral: bool = True,
    n_angles: int = 36
) -> TradeoffResult:
    """
    Bộ giải đề xuất (Gamma_S, Gamma_L) theo Cách A (Ràng buộc ngưỡng):
    - Ràng buộc 1: Ổn định nguồn & tải (nếu K < 1 hoặc |Delta| >= 1, giữ khoảng an toàn).
    - Ràng buộc 2: Hệ số nhiễu F <= max_nf_db (nếu có dữ liệu nhiễu).
    - Ràng buộc 3: Tỷ số sóng đứng VSWR_in <= max_vswr_in và VSWR_out <= max_vswr_out.
    - Mục tiêu: Cực đại hóa độ lợi chuyển đổi GT trong miền giao hợp lệ.
    """
    from src.core.circles import calculate_input_output_vswr
    from src.core.power_gains import (
        calculate_transducer_gain,
        calculate_available_gain,
        calculate_operating_gain,
        calculate_unilateral_transducer_gain,
    )

    feasible_pool, fallback_pool = _evaluate_tradeoff_pools(
        S=S,
        f_min_db=f_min_db,
        gamma_opt=gamma_opt,
        rn=rn,
        max_nf_db=max_nf_db,
        max_vswr_in=max_vswr_in,
        max_vswr_out=max_vswr_out,
        bilateral=bilateral,
        n_angles=n_angles,
    )

    if feasible_pool:
        best = max(feasible_pool, key=lambda c: c.gt_db)
        best.label = "Tối đa Độ lợi (Max GT)"
        return best
    if fallback_pool:
        best_fb = min(fallback_pool, key=lambda item: item[0])[1]
        best_fb.label = "Gần đạt ngưỡng nhất"
        return best_fb

    S_model = np.array(S, dtype=complex).copy()
    if not bilateral:
        S_model[0, 1] = 0.0 + 0.0j
    has_noise = (f_min_db is not None) and (gamma_opt is not None) and (rn is not None)
    v_in, v_out = calculate_input_output_vswr(S_model, 0.0j, 0.0j, bilateral=True)
    nf_cur = _compute_noise_figure_db(0.0j, f_min_db, gamma_opt, float(rn)) if has_noise else None
    return TradeoffResult(
        gamma_s=0.0j,
        gamma_l=0.0j,
        gt_db=float(calculate_transducer_gain(S_model, 0.0j, 0.0j)),
        ga_db=float(calculate_available_gain(S_model, 0.0j)),
        gp_db=float(calculate_operating_gain(S_model, 0.0j)),
        gtu_db=float(calculate_unilateral_transducer_gain(S_model, 0.0j, 0.0j)),
        nf_db=nf_cur,
        vswr_in=float(v_in),
        vswr_out=float(v_out),
        feasible=False,
        bilateral=bilateral,
        note="Fallback tại điểm gốc 50 Ohm",
        label="Fallback 50 Ohm",
    )


def suggest_tradeoff_candidates(
    S: np.ndarray,
    f_min_db: Optional[float] = None,
    gamma_opt: Optional[complex] = None,
    rn: Optional[float] = None,
    max_nf_db: Optional[float] = None,
    max_vswr_in: float = 2.0,
    max_vswr_out: float = 2.0,
    bilateral: bool = True,
    n_angles: int = 36,
    max_candidates: int = 7,
) -> List[TradeoffResult]:
    """
    Đề xuất một dải phương án đánh đổi khả thi trên biên Pareto (Gain - Noise - VSWR)
    để người dùng xem bảng so sánh và tự chọn phương án phù hợp trước bước tổng hợp mạch.
    Nếu ngưỡng quá chặt (feasible_pool rỗng), trả về top các điểm gần đạt ngưỡng nhất.
    """
    feasible_pool, fallback_pool = _evaluate_tradeoff_pools(
        S=S,
        f_min_db=f_min_db,
        gamma_opt=gamma_opt,
        rn=rn,
        max_nf_db=max_nf_db,
        max_vswr_in=max_vswr_in,
        max_vswr_out=max_vswr_out,
        bilateral=bilateral,
        n_angles=n_angles,
    )

    def _is_distinct(cand: TradeoffResult, chosen: List[TradeoffResult], min_dist: float = 0.045) -> bool:
        for ex in chosen:
            if (abs(cand.gamma_s - ex.gamma_s) + abs(cand.gamma_l - ex.gamma_l)) < min_dist:
                return False
        return True

    def _clone_with_label(c: TradeoffResult, label: str) -> TradeoffResult:
        return TradeoffResult(
            gamma_s=c.gamma_s,
            gamma_l=c.gamma_l,
            gt_db=c.gt_db,
            ga_db=c.ga_db,
            gp_db=c.gp_db,
            gtu_db=c.gtu_db,
            nf_db=c.nf_db,
            vswr_in=c.vswr_in,
            vswr_out=c.vswr_out,
            feasible=c.feasible,
            bilateral=c.bilateral,
            note=c.note,
            label=label,
        )

    if feasible_pool:
        has_noise = feasible_pool[0].nf_db is not None
        gt_vals = np.array([c.gt_db for c in feasible_pool], dtype=float)
        vswr_vals = np.array([max(c.vswr_in, c.vswr_out) for c in feasible_pool], dtype=float)
        gt_min, gt_max = float(np.min(gt_vals)), float(np.max(gt_vals))
        v_min, v_max = float(np.min(vswr_vals)), float(np.max(vswr_vals))

        if has_noise:
            nf_vals = np.array([c.nf_db for c in feasible_pool], dtype=float)
            nf_min, nf_max = float(np.min(nf_vals)), float(np.max(nf_vals))
        else:
            nf_min, nf_max = 0.0, 0.0

        def _balanced_score(c: TradeoffResult) -> float:
            s_gt = (c.gt_db - gt_min) / max(1e-6, gt_max - gt_min)
            s_v = 1.0 - (max(c.vswr_in, c.vswr_out) - v_min) / max(1e-6, v_max - v_min)
            if has_noise and c.nf_db is not None:
                s_nf = 1.0 - (c.nf_db - nf_min) / max(1e-6, nf_max - nf_min)
                return 0.40 * s_gt + 0.35 * s_nf + 0.25 * s_v
            return 0.55 * s_gt + 0.45 * s_v

        selected: List[TradeoffResult] = []

        # 1. Cân bằng (đặt lên đầu làm đề xuất mặc định thân thiện)
        best_bal = max(feasible_pool, key=_balanced_score)
        selected.append(_clone_with_label(best_bal, "Cân bằng (Gain - Noise - VSWR)"))

        # 2. Tối đa độ lợi GT
        best_gt = max(feasible_pool, key=lambda c: c.gt_db)
        if _is_distinct(best_gt, selected):
            selected.append(_clone_with_label(best_gt, "Ưu tiên Độ lợi cao nhất (Max GT)"))

        # 3. Ưu tiên nhiễu thấp nhất (nếu có Noise)
        if has_noise:
            best_nf = min(feasible_pool, key=lambda c: (c.nf_db if c.nf_db is not None else 999.0, -c.gt_db))
            if _is_distinct(best_nf, selected):
                selected.append(_clone_with_label(best_nf, "Ưu tiên Nhiễu thấp nhất (Min F)"))

        # 4. Ưu tiên phối hợp VSWR tốt nhất
        best_vswr = min(feasible_pool, key=lambda c: (max(c.vswr_in, c.vswr_out), c.vswr_in + c.vswr_out, -c.gt_db))
        if _is_distinct(best_vswr, selected):
            selected.append(_clone_with_label(best_vswr, "Ưu tiên Phối hợp tốt nhất (Min VSWR)"))

        # 5. Bổ sung các điểm đánh đổi trung gian trải đều theo dải GT
        sorted_by_gt = sorted(feasible_pool, key=lambda c: c.gt_db, reverse=True)
        extra_idx = 1
        for cand in sorted_by_gt:
            if len(selected) >= max_candidates:
                break
            if _is_distinct(cand, selected, min_dist=0.07):
                selected.append(_clone_with_label(cand, f"Đánh đổi trung gian #{extra_idx}"))
                extra_idx += 1

        return selected

    # Không có điểm thỏa đồng thời mọi ngưỡng -> trả về top điểm gần đạt nhất
    if fallback_pool:
        fallback_sorted = sorted(fallback_pool, key=lambda item: (item[0], -item[1].gt_db))
        selected_fb: List[TradeoffResult] = []
        for idx, (_, cand) in enumerate(fallback_sorted):
            if len(selected_fb) >= min(5, max_candidates):
                break
            if _is_distinct(cand, selected_fb, min_dist=0.05):
                tag = "Gần đạt ngưỡng nhất" if not selected_fb else f"Phương án gần đạt #{len(selected_fb) + 1}"
                selected_fb.append(_clone_with_label(cand, tag))
        if selected_fb:
            return selected_fb

    return [optimize_gain_noise_vswr_tradeoff(
        S=S, f_min_db=f_min_db, gamma_opt=gamma_opt, rn=rn,
        max_nf_db=max_nf_db, max_vswr_in=max_vswr_in, max_vswr_out=max_vswr_out,
        bilateral=bilateral, n_angles=n_angles,
    )]


@dataclass
class SpecifiedGainCandidate:
    """Phương án phân bổ độ lợi (GS, GL) cho bài toán Độ lợi chỉ định (Pozar Ex. 12.4)."""
    gs_db: float
    gl_db: float
    gamma_s: complex
    gamma_l: complex
    gtu_db: float
    gt_db: float
    vswr_in: float
    vswr_out: float
    rl_in_db: float
    feasible: bool
    label: str = ""
    note: str = ""


def design_for_specified_gain(
    S: np.ndarray,
    target_gain_db: float,
    bilateral: bool = False,
) -> List[SpecifiedGainCandidate]:
    """
    Tổng hợp dải phương án cho bài toán Thiết kế theo Độ lợi chỉ định (Pozar Sec. 12.3, Ex. 12.4):
      - Tính G0 = |S21|^2, GS,max, GL,max, GTU,max.
      - Phân bổ (GS, GL) sao cho GS + G0 + GL = G_target (với 0 <= GS < GS,max, 0 <= GL < GL,max).
      - Trên mỗi vòng tròn đẳng độ lợi, chọn điểm gần tâm đồ thị Smith nhất (|C| - R)
        để tối thiểu phản xạ và tối đa băng thông (Pozar tr. 577-579).
    """
    from src.core.stability import calculate_stability
    from src.core.circles import calculate_unilateral_gain_circles, calculate_input_output_vswr
    from src.core.power_gains import (
        calculate_unilateral_gains,
        calculate_transducer_gain,
        calculate_unilateral_transducer_gain,
    )

    S_phys = np.array(S, dtype=complex)
    S_des = S_phys.copy()
    if not bilateral:
        S_des[0, 1] = 0.0 + 0.0j

    stab = calculate_stability(S_des)
    ug = calculate_unilateral_gains(S_des)
    g0_db = ug.G0_db
    gs_max = ug.GS_max_db
    gl_max = ug.GL_max_db
    gtu_max = ug.GTU_max_db

    if not (np.isfinite(gs_max) and np.isfinite(gl_max)):
        return []

    req_match_db = float(target_gain_db) - g0_db
    gs_low = max(0.0, req_match_db - gl_max + 0.02)
    gs_high = min(gs_max - 0.02, req_match_db)

    if float(target_gain_db) > gtu_max - 1e-3 or gs_low > gs_high + 1e-6:
        # Không khả thi: trả về cấu hình tiệm cận cực đại
        gs_pt = np.conj(S_des[0, 0]) if abs(S_des[0, 0]) < 0.98 else 0.0j
        gl_pt = np.conj(S_des[1, 1]) if abs(S_des[1, 1]) < 0.98 else 0.0j
        v_in, v_out = calculate_input_output_vswr(S_phys, gs_pt, gl_pt, bilateral=True)
        gtu_val = calculate_unilateral_transducer_gain(S_phys, gs_pt, gl_pt)
        gt_val = calculate_transducer_gain(S_phys, gs_pt, gl_pt)
        rl_in = 20.0 * np.log10((v_in + 1.0) / max(1e-6, v_in - 1.0)) if v_in > 1.0001 else 80.0
        return [SpecifiedGainCandidate(
            gs_db=gs_max, gl_db=gl_max, gamma_s=gs_pt, gamma_l=gl_pt,
            gtu_db=gtu_val, gt_db=gt_val, vswr_in=v_in, vswr_out=v_out, rl_in_db=rl_in,
            feasible=False, label="Vượt G_TU,max",
            note=f"G_target ({target_gain_db:.2f} dB) vượt quá G_TU,max ({gtu_max:.2f} dB)",
        )]

    # Sinh tập ứng viên GS: ưu tiên các mức chẵn 0.5 dB (như GS=2 dB, GL=1 dB trong Pozar Ex 12.4)
    # trước, sau đó bổ sung phân bổ tỷ lệ cân bằng nếu khoảng giữa các mức thưa.
    gs_candidates: List[Tuple[float, str]] = []
    # 1. Các mức GS chẵn (0.0, 0.5, 1.0, 1.5, 2.0, ...)
    for step_g in np.arange(0.0, gs_max, 0.5):
        if gs_low - 1e-6 <= step_g <= gs_high + 1e-6:
            gs_candidates.append((float(np.clip(step_g, gs_low, gs_high)), f"GS={step_g:.1f} dB"))
    # 2. Các mức GL chẵn (0.0, 0.5, 1.0, ...) -> suy ra GS
    for step_l in np.arange(0.0, gl_max, 0.5):
        gs_from_l = req_match_db - step_l
        if gs_low - 1e-6 <= gs_from_l <= gs_high + 1e-6:
            gs_candidates.append((float(np.clip(gs_from_l, gs_low, gs_high)), f"GL={step_l:.1f} dB"))
    # 3. Phân bổ tỷ lệ cân bằng theo GS,max / GL,max (làm phương án bổ sung nếu dải hẹp)
    gs_prop = float(np.clip(req_match_db * (gs_max / max(1e-6, gs_max + gl_max)), gs_low, gs_high))
    gs_candidates.append((gs_prop, "Phân bổ cân bằng"))

    results: List[SpecifiedGainCandidate] = []
    seen_gs: List[float] = []

    for gs_val, tag in gs_candidates:
        if any(abs(gs_val - prev) < 0.15 for prev in seen_gs) and results:
            continue
        gl_val = req_match_db - gs_val
        if gl_val < -1e-6 or gl_val >= gl_max:
            continue
        gl_val = max(0.0, gl_val)

        cs = calculate_unilateral_gain_circles(S_des[0, 0], gs_val, gs_max)
        cl = calculate_unilateral_gain_circles(S_des[1, 1], gl_val, gl_max)

        # Điểm gần tâm Smith nhất trên vòng tròn (|C| - R) theo cùng góc C
        mag_s = max(0.0, abs(cs.center) - cs.radius)
        mag_l = max(0.0, abs(cl.center) - cl.radius)
        gamma_s = mag_s * np.exp(1j * np.angle(cs.center)) if abs(cs.center) > 1e-12 else 0.0j
        gamma_l = mag_l * np.exp(1j * np.angle(cl.center)) if abs(cl.center) > 1e-12 else 0.0j

        if abs(gamma_s) >= 0.98 or abs(gamma_l) >= 0.98:
            continue
        if not (stab.is_source_stable(gamma_s) and stab.is_load_stable(gamma_l)):
            continue

        v_in, v_out = calculate_input_output_vswr(S_phys, gamma_s, gamma_l, bilateral=True)
        gtu_val = calculate_unilateral_transducer_gain(S_phys, gamma_s, gamma_l)
        gt_val = calculate_transducer_gain(S_phys, gamma_s, gamma_l)
        rl_in = 20.0 * np.log10((v_in + 1.0) / max(1e-6, v_in - 1.0)) if v_in > 1.0001 else 80.0

        seen_gs.append(gs_val)
        results.append(SpecifiedGainCandidate(
            gs_db=float(gs_val),
            gl_db=float(gl_val),
            gamma_s=complex(gamma_s),
            gamma_l=complex(gamma_l),
            gtu_db=float(gtu_val),
            gt_db=float(gt_val),
            vswr_in=float(v_in),
            vswr_out=float(v_out),
            rl_in_db=float(rl_in),
            feasible=True,
            label=f"GS={gs_val:.2f} dB, GL={gl_val:.2f} dB ({tag})" if "dB" not in tag else f"GS={gs_val:.2f} dB, GL={gl_val:.2f} dB",
            note="Đạt độ lợi chỉ định (tối thiểu phản xạ trên vòng tròn)",
        ))

    # Sắp xếp ưu tiên các điểm có |Gamma| nhỏ nhất (băng thông rộng nhất)
    results.sort(key=lambda r: max(abs(r.gamma_s), abs(r.gamma_l)))
    return results

