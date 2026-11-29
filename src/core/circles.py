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
