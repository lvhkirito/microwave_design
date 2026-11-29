"""
Microwave Gain and Noise Circles Module (Pure Python & NumPy).
Supports both Unilateral and Bilateral (Operating Gp & Available Ga) gain circles.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 12, pp. 574-583.
- Guillermo Gonzalez, Microwave Transistor Amplifiers (2nd Ed.), Section 3.6, pp. 248-258.
"""

from dataclasses import dataclass
import numpy as np


@dataclass
class Circle:
    """Đặc trưng của một vòng tròn trên mặt phẳng hệ số phản xạ phức."""
    center: complex
    radius: float
    g: float = 0.0  # Tỉ số độ lợi chuẩn hóa g = G / Gmax


@dataclass
class NoiseCircle:
    """Vòng tròn đẳng hệ số nhiễu (Constant Noise Figure Circle)."""
    center: complex
    radius: float
    N: float        # Tham số trung gian N của vòng tròn nhiễu


def calculate_unilateral_gain_circles(
    s_param: complex,
    gain_db: float,
    gain_max_db: float
) -> Circle:
    """
    Tính tâm và bán kính vòng tròn đẳng độ lợi đơn hướng (GS hoặc GL).
    Pozar Eqs. 12.43 - 12.45.
    """
    s = complex(s_param)
    s_mag2 = abs(s)**2

    g = float(10.0 ** ((gain_db - gain_max_db) / 10.0))
    if g > 1.0:
        g = 1.0

    denom = 1.0 - (1.0 - g) * s_mag2
    if abs(denom) < 1e-15:
        return Circle(center=complex(0.0, 0.0), radius=0.0, g=g)

    center = (g * np.conj(s)) / denom
    radius = (np.sqrt(max(0.0, 1.0 - g)) * (1.0 - s_mag2)) / denom

    return Circle(center=center, radius=float(radius), g=g)


def calculate_operating_gain_circle(
    S: np.ndarray,
    gp_db: float
) -> Circle:
    """
    Tính vòng tròn đẳng độ lợi vận hành song hướng Gp = const trên mặt phẳng tải Gamma_L.
    Gonzalez Eq. 3.6.1 - 3.6.4.
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])

    delta = s11 * s22 - s12 * s21
    delta_mag2 = abs(delta)**2
    s12_s21_mag = abs(s12 * s21)

    K = (1.0 - abs(s11)**2 - abs(s22)**2 + delta_mag2) / (2.0 * max(1e-15, s12_s21_mag))

    # gp = Gp / |S21|^2
    gp_linear = 10.0 ** (gp_db / 10.0)
    gp = gp_linear / (abs(s21)**2)

    C2 = s22 - delta * np.conj(s11)
    denom = 1.0 + gp * (abs(s22)**2 - delta_mag2)

    if abs(denom) < 1e-15:
        return Circle(center=complex(0.0, 0.0), radius=0.0, g=gp)

    center = (gp * np.conj(C2)) / denom
    rad_term = 1.0 - 2.0 * K * gp * s12_s21_mag + (gp**2) * (s12_s21_mag**2)
    radius = np.sqrt(max(0.0, rad_term)) / abs(denom)

    return Circle(center=center, radius=float(radius), g=gp)


def calculate_available_gain_circle(
    S: np.ndarray,
    ga_db: float
) -> Circle:
    """
    Tính vòng tròn đẳng độ lợi khả dụng song hướng Ga = const trên mặt phẳng nguồn Gamma_S.
    Gonzalez Eq. 3.6.5 - 3.6.8.
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])

    delta = s11 * s22 - s12 * s21
    delta_mag2 = abs(delta)**2
    s12_s21_mag = abs(s12 * s21)

    K = (1.0 - abs(s11)**2 - abs(s22)**2 + delta_mag2) / (2.0 * max(1e-15, s12_s21_mag))

    # ga = Ga / |S21|^2
    ga_linear = 10.0 ** (ga_db / 10.0)
    ga = ga_linear / (abs(s21)**2)

    C1 = s11 - delta * np.conj(s22)
    denom = 1.0 + ga * (abs(s11)**2 - delta_mag2)

    if abs(denom) < 1e-15:
        return Circle(center=complex(0.0, 0.0), radius=0.0, g=ga)

    center = (ga * np.conj(C1)) / denom
    rad_term = 1.0 - 2.0 * K * ga * s12_s21_mag + (ga**2) * (s12_s21_mag**2)
    radius = np.sqrt(max(0.0, rad_term)) / abs(denom)

    return Circle(center=center, radius=float(radius), g=ga)


def calculate_noise_circle(
    f_target_db: float,
    fmin_db: float,
    gamma_opt: complex,
    rn: float
) -> NoiseCircle:
    """
    Tính tâm CF và bán kính RF của vòng tròn đẳng hệ số nhiễu (Noise Figure Circle).
    Pozar Eqs. 12.52 - 12.54.
    """
    g_opt = complex(gamma_opt)
    g_opt_mag2 = abs(g_opt)**2

    F = 10.0 ** (f_target_db / 10.0)
    Fmin = 10.0 ** (fmin_db / 10.0)

    # Pozar Eq. 12.53
    N = ((F - Fmin) / (4.0 * rn)) * (abs(1.0 + g_opt)**2)
    if N < 0.0:
        N = 0.0

    denom = 1.0 + N
    center = g_opt / denom
    rad_term = N**2 + N * (1.0 - g_opt_mag2)
    radius = np.sqrt(max(0.0, rad_term)) / denom

    return NoiseCircle(
        center=center,
        radius=float(radius),
        N=float(N)
    )


def calculate_vswr_from_gamma(gamma_mag: float) -> float:
    """Tính VSWR từ biên độ hệ số phản xạ không phối hợp |Gamma_m|."""
    mag = float(abs(gamma_mag))
    if mag >= 1.0:
        return float("inf")
    return float((1.0 + mag) / (1.0 - mag))


def calculate_input_output_vswr(
    S: np.ndarray,
    gamma_s: complex,
    gamma_l: complex,
    bilateral: bool = True
) -> tuple[float, float]:
    """
    Tính tỷ số sóng đứng vào/ra (VSWR_in, VSWR_out) tại cặp (Gamma_S, Gamma_L).
    Gonzalez Section 3.8 (Eq. 3.8.1 - 3.8.2):
      |Gamma_a| = |Gamma_in - Gamma_S*| / |1 - Gamma_in * Gamma_S|
      |Gamma_b| = |Gamma_out - Gamma_L*| / |1 - Gamma_out * Gamma_L|
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1]) if bilateral else 0.0j
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])
    gs = complex(gamma_s)
    gl = complex(gamma_l)

    denom_in = 1.0 - s22 * gl
    gamma_in = s11 + (s12 * s21 * gl) / denom_in if abs(denom_in) > 1e-15 else complex(np.inf, 0.0)

    denom_out = 1.0 - s11 * gs
    gamma_out = s22 + (s12 * s21 * gs) / denom_out if abs(denom_out) > 1e-15 else complex(np.inf, 0.0)

    if not np.isfinite(gamma_in) or abs(1.0 - gamma_in * gs) < 1e-15:
        vswr_in = float("inf")
    else:
        mag_a = abs(gamma_in - np.conj(gs)) / abs(1.0 - gamma_in * gs)
        vswr_in = calculate_vswr_from_gamma(mag_a)

    if not np.isfinite(gamma_out) or abs(1.0 - gamma_out * gl) < 1e-15:
        vswr_out = float("inf")
    else:
        mag_b = abs(gamma_out - np.conj(gl)) / abs(1.0 - gamma_out * gl)
        vswr_out = calculate_vswr_from_gamma(mag_b)

    return vswr_in, vswr_out


def calculate_vswr_circle(
    S: np.ndarray,
    target_vswr: float,
    plane: str = "source",
    fixed_gamma: complex = 0.0j,
    bilateral: bool = True
) -> Circle:
    """
    Tính tâm và bán kính vòng tròn đẳng VSWR trên mặt phẳng Nguồn (Gamma_S) hoặc Tải (Gamma_L).
    Gonzalez Section 3.8 (Eq. 3.8.4 - 3.8.5):
      V = ((VSWR - 1) / (VSWR + 1))^2
      C_V = ((1 - V) * Gamma_ref*) / (1 - V * |Gamma_ref|^2)
      R_V = sqrt(V) * (1 - |Gamma_ref|^2) / |1 - V * |Gamma_ref|^2|
    với Gamma_ref = Gamma_in (cho mặt phẳng Gamma_S khi cố định Gamma_L)
    hoặc Gamma_ref = Gamma_out (cho mặt phẳng Gamma_L khi cố định Gamma_S).
    """
    if target_vswr < 1.0:
        raise ValueError("VSWR mục tiêu phải >= 1.0.")

    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1]) if bilateral else 0.0j
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])
    g_fixed = complex(fixed_gamma)

    if plane.lower() in ("source", "s", "in", "input"):
        denom = 1.0 - s22 * g_fixed
        gamma_ref = s11 + (s12 * s21 * g_fixed) / denom if abs(denom) > 1e-15 else complex(0.0, 0.0)
    else:
        denom = 1.0 - s11 * g_fixed
        gamma_ref = s22 + (s12 * s21 * g_fixed) / denom if abs(denom) > 1e-15 else complex(0.0, 0.0)

    gamma_mag_sq = abs(gamma_ref) ** 2
    if gamma_mag_sq >= 1.0:
        return Circle(center=np.conj(gamma_ref), radius=0.0, g=float(target_vswr))

    v_sq = ((target_vswr - 1.0) / (target_vswr + 1.0)) ** 2
    denom_c = 1.0 - v_sq * gamma_mag_sq
    if abs(denom_c) < 1e-15:
        return Circle(center=complex(0.0, 0.0), radius=0.0, g=float(target_vswr))

    center = ((1.0 - v_sq) * np.conj(gamma_ref)) / denom_c
    radius = (np.sqrt(v_sq) * (1.0 - gamma_mag_sq)) / abs(denom_c)

    return Circle(center=center, radius=float(radius), g=float(target_vswr))

