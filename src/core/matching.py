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


def synthesize_l_section(
    z_load: complex,
    z0: float = 50.0,
    freq_hz: float = 2.4e9
) -> List[LSectionResult]:
    """
    Tổng hợp mạch phối hợp trở kháng L-section (2 phần tử L và C tập trung).
    Pozar Section 5.1 (pp. 222-228).
    
    Phân loại dựa trên phần thực R_L:
    - Nếu R_L > Z_0: Mạch gồm Shunt B nối song song trước, sau đó Series X nối tiếp.
    - Nếu R_L < Z_0: Mạch gồm Series X nối tiếp trước, sau đó Shunt B nối song song.
    """
    omega = 2.0 * np.pi * freq_hz
    R_L = z_load.real
    X_L = z_load.imag

    results: List[LSectionResult] = []

    if R_L > z0:
        # Tải nằm trong vòng tròn 1 + jx: Shunt B ở tải, Series X ở nguồn
        B_sq = (R_L - z0) / (z0 * (R_L**2 + X_L**2))
        if B_sq >= 0:
            for sign_B in [1.0, -1.0]:
                B = (X_L + sign_B * np.sqrt(R_L * (R_L**2 + X_L**2) / z0 - X_L**2)) / (R_L**2 + X_L**2)
                X = 1.0 / B + (X_L * z0) / R_L - z0 / (B * R_L)

                comp_shunt = ('C', B / omega) if B > 0 else ('L', -1.0 / (B * omega))
                comp_series = ('L', X / omega) if X > 0 else ('C', -1.0 / (X * omega))

                results.append(LSectionResult(
                    topology="shunt_then_series",
                    comp1_type=comp_shunt[0],
                    comp1_value=float(comp_shunt[1]),
                    comp2_type=comp_series[0],
                    comp2_value=float(comp_series[1]),
                    freq_hz=freq_hz
                ))
    else:
        # R_L < Z0: Series X ở tải, Shunt B ở nguồn
        term = (z0 - R_L) * R_L
        if term >= 0:
            for sign_X in [1.0, -1.0]:
                X = sign_X * np.sqrt(term) - X_L
                B = sign_X * np.sqrt((z0 - R_L) / R_L) / z0

                comp_series = ('L', X / omega) if X > 0 else ('C', -1.0 / (max(1e-12, abs(X)) * omega))
                comp_shunt = ('C', B / omega) if B > 0 else ('L', -1.0 / (max(1e-12, abs(B)) * omega))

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
    Hỗ trợ chuyển đổi giữa mô hình song hướng (bilateral=True) và đơn hướng (bilateral=False, S12=0).
    """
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

    # 1. Tạo tập ứng viên Gamma_S trong đĩa đơn vị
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

    # Bổ sung lưới cực toàn miền để không bỏ sót nghiệm khi VSWR hoặc ổn định giới hạn
    for r in (0.15, 0.30, 0.45, 0.60, 0.75, 0.88):
        for ang in angles[::2]:
            candidates_gs.append(r * np.exp(1j * ang))

    # Lọc ứng viên nguồn ổn định
    valid_gs: List[complex] = []
    for gs in candidates_gs:
        if abs(gs) >= 0.98:
            continue
        if not stab.is_unconditionally_stable:
            if not stab.is_source_stable(gs):
                continue
            if abs(gs - stab.CS) - stab.RS < 0.02 and abs(abs(gs - stab.CS) - stab.RS) < 0.02:
                continue
        if has_noise and max_nf_db is not None:
            nf_val = _compute_noise_figure_db(gs, f_min_db, gamma_opt, float(rn))
            if nf_val > max_nf_db + 1e-4:
                continue
        valid_gs.append(gs)

    if not valid_gs:
        # Không có điểm thỏa F <= max_nf_db & ổn định: giữ lại ít nhất một vài ứng viên ổn định để fallback
        valid_gs = [g for g in candidates_gs if abs(g) < 0.95 and stab.is_source_stable(g)] or [0.0 + 0.0j]

    # 2. Với mỗi Gamma_S hợp lệ, xác định các ứng viên Gamma_L tốt nhất
    best_feasible: Optional[TradeoffResult] = None
    best_fallback: Optional[Tuple[float, TradeoffResult]] = None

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

        # Nếu gl_opt_out vi phạm ổn định tải hoặc VSWR_in khi có hồi tiếp S12, mở rộng vòng tìm quanh gl_opt_out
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
                note="Đạt toàn bộ ràng buộc Mode A" if is_ok else "Không tồn tại điểm thỏa đồng thời mọi ngưỡng",
            )

            if is_ok:
                if best_feasible is None or gt_db > best_feasible.gt_db:
                    best_feasible = candidate_res
            else:
                penalty = max(0.0, v_in - max_vswr_in) + max(0.0, v_out - max_vswr_out)
                if has_noise and max_nf_db is not None and nf_cur is not None:
                    penalty += 2.0 * max(0.0, nf_cur - max_nf_db)
                if best_fallback is None or penalty < best_fallback[0]:
                    best_fallback = (penalty, candidate_res)

    if best_feasible is not None:
        return best_feasible
    if best_fallback is not None:
        return best_fallback[1]

    # Fallback an toàn tuyệt đối tại 50 Ohm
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
    )

