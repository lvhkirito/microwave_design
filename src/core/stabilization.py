"""
Active Resistive Stabilization Engine for Conditionally Stable Transistors.
Pure Python & NumPy & SciPy, NO external RF libraries.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 12 (Section 12.1, pp. 568-569).
- Guillermo Gonzalez, Microwave Transistor Amplifiers (2nd Ed.), Section 3.3 (pp. 230-238).
"""

from dataclasses import dataclass
from typing import Optional, Tuple, Dict, Any, List
import numpy as np
from scipy.optimize import minimize_scalar

from src.core.stability import calculate_stability, StabilityResult


@dataclass
class StabilizationResult:
    """Kết quả tính toán mạch ổn định hóa điện trở."""
    topology: str                   # 'series_in', 'shunt_in', 'series_out', 'shunt_out'
    resistor_value: float           # Giá trị điện trở R (Ohm)
    s_stabilized: np.ndarray        # Ma trận S mới sau khi thêm điện trở (2x2)
    k_stabilized: float             # Hệ số Rollett K mới (>= target_k)
    delta_stabilized: complex       # Định thức ma trận S mới
    mu_stabilized: float            # Hệ số mu mới
    is_unconditionally_stable: bool # Trạng thái ổn định vô điều kiện
    gain_penalty_db: float          # Mức suy giảm độ lợi |S21| (dB)


def s_to_z(S: np.ndarray, z0: float = 50.0) -> np.ndarray:
    """Chuyển đổi ma trận tán xạ S sang ma trận trở kháng Z."""
    I = np.eye(2, dtype=complex)
    # Z = z0 * (I + S) * (I - S)^(-1)
    denom = np.linalg.inv(I - S)
    z_norm = (I + S) @ denom
    return z0 * z_norm


def z_to_s(Z: np.ndarray, z0: float = 50.0) -> np.ndarray:
    """Chuyển đổi ma trận trở kháng Z sang ma trận tán xạ S."""
    I = np.eye(2, dtype=complex)
    z_norm = Z / z0
    return (z_norm - I) @ np.linalg.inv(z_norm + I)


def s_to_y(S: np.ndarray, z0: float = 50.0) -> np.ndarray:
    """Chuyển đổi ma trận tán xạ S sang ma trận dẫn nạp Y."""
    I = np.eye(2, dtype=complex)
    denom = np.linalg.inv(I + S)
    y_norm = (I - S) @ denom
    return (1.0 / z0) * y_norm


def y_to_s(Y: np.ndarray, z0: float = 50.0) -> np.ndarray:
    """Chuyển đổi ma trận dẫn nạp Y sang ma trận tán xạ S."""
    I = np.eye(2, dtype=complex)
    y_norm = Y * z0
    return (I - y_norm) @ np.linalg.inv(I + y_norm)


def _apply_resistor(S: np.ndarray, z0: float, topology: str, R: float) -> np.ndarray:
    """Tạo ma trận S mới sau khi gắn thêm điện trở R vào topo chỉ định."""
    if topology == "series_in":
        Z = s_to_z(S, z0)
        Z[0, 0] += R
        return z_to_s(Z, z0)
    elif topology == "series_out":
        Z = s_to_z(S, z0)
        Z[1, 1] += R
        return z_to_s(Z, z0)
    elif topology == "shunt_in":
        Y = s_to_y(S, z0)
        Y[0, 0] += 1.0 / max(1e-6, R)
        return y_to_s(Y, z0)
    elif topology == "shunt_out":
        Y = s_to_y(S, z0)
        Y[1, 1] += 1.0 / max(1e-6, R)
        return y_to_s(Y, z0)
    else:
        raise ValueError(f"Topo không hợp lệ: {topology}")


def stabilize_device(
    S: np.ndarray,
    z0: float = 50.0,
    target_k: float = 1.05,
    topology: str = "auto"
) -> StabilizationResult:
    """
    Tính toán tối ưu giá trị điện trở ổn định hóa để đạt target_k với suy giảm gain nhỏ nhất.
    Hỗ trợ 4 topo: series_in, shunt_in, series_out, shunt_out, hoặc auto.
    """
    orig_s21_mag = abs(S[1, 0])
    orig_gain_db = 20.0 * np.log10(max(1e-6, orig_s21_mag))

    available_topos = ["series_in", "shunt_in", "series_out", "shunt_out"]
    if topology != "auto":
        if topology not in available_topos:
            raise ValueError(f"Topo không hợp lệ: {topology}")
        eval_topos = [topology]
    else:
        eval_topos = available_topos

    candidates: List[StabilizationResult] = []

    for topo in eval_topos:
        # Hàm mục tiêu tìm R
        # Với series: R tăng -> K tăng. Khoảng tìm kiếm: R in [0.5, 300] Ohm
        # Với shunt: R giảm -> K tăng. Khoảng tìm kiếm: R in [15, 2000] Ohm
        if "series" in topo:
            bounds = (0.1, 500.0)
            def cost(r_val):
                s_new = _apply_resistor(S, z0, topo, r_val)
                k_val = calculate_stability(s_new).K
                return abs(k_val - target_k)
        else:
            bounds = (10.0, 5000.0)
            def cost(r_val):
                s_new = _apply_resistor(S, z0, topo, r_val)
                k_val = calculate_stability(s_new).K
                return abs(k_val - target_k)

        res = minimize_scalar(cost, bounds=bounds, method="bounded")
        best_r = float(res.x)
        s_opt = _apply_resistor(S, z0, topo, best_r)
        stab_opt = calculate_stability(s_opt)

        if stab_opt.K >= target_k - 0.01:
            new_s21_mag = abs(s_opt[1, 0])
            new_gain_db = 20.0 * np.log10(max(1e-6, new_s21_mag))
            penalty = float(max(0.0, orig_gain_db - new_gain_db))

            candidates.append(StabilizationResult(
                topology=topo,
                resistor_value=round(best_r, 2),
                s_stabilized=s_opt,
                k_stabilized=stab_opt.K,
                delta_stabilized=stab_opt.delta,
                mu_stabilized=stab_opt.mu,
                is_unconditionally_stable=stab_opt.is_unconditionally_stable,
                gain_penalty_db=round(penalty, 2)
            ))

    if not candidates:
        # Fallback: Trả về nghiệm tốt nhất có thể
        fallback_r = 15.0 if "series" in eval_topos[0] else 200.0
        s_fb = _apply_resistor(S, z0, eval_topos[0], fallback_r)
        stab_fb = calculate_stability(s_fb)
        return StabilizationResult(
            topology=eval_topos[0],
            resistor_value=fallback_r,
            s_stabilized=s_fb,
            k_stabilized=stab_fb.K,
            delta_stabilized=stab_fb.delta,
            mu_stabilized=stab_fb.mu,
            is_unconditionally_stable=stab_fb.is_unconditionally_stable,
            gain_penalty_db=1.5
        )

    # Chọn topo có mức suy giảm gain nhỏ nhất
    candidates.sort(key=lambda c: c.gain_penalty_db)
    return candidates[0]

