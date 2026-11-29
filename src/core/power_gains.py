"""
Microwave Power Gains and Unilateral Metric Module (Pure Python & NumPy).
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 12, pp. 560-564, 574-579.
"""

from dataclasses import dataclass
import numpy as np


@dataclass
class UnilateralGains:
    """Các giá trị độ lợi đơn hướng tối đa (Unilateral Gains)."""
    G0_db: float           # Độ lợi transistor cơ sở |S21|^2 (dB)
    GS_max_db: float       # Độ lợi cực đại từ phối hợp nguồn GS,max (dB)
    GL_max_db: float       # Độ lợi cực đại từ phối hợp tải GL,max (dB)
    GTU_max_db: float      # Độ lợi biến năng đơn hướng cực đại GTU,max (dB)


@dataclass
class UnilateralFigureOfMerit:
    """Hệ số phẩm chất đơn hướng U và giới hạn sai số (dB)."""
    U: float               # Hệ số phẩm chất U
    lower_bound_db: float  # Giới hạn dưới 1 / (1 + U)^2 (dB)
    upper_bound_db: float  # Giới hạn trên 1 / (1 - U)^2 (dB)


def calculate_transducer_gain(
    S: np.ndarray,
    gamma_s: complex,
    gamma_l: complex
) -> float:
    """
    Tính độ lợi biến năng toàn phần GT (dB) theo công thức Pozar (Eq. 12.15).
    
    GT = (|S21|^2 * (1 - |Gamma_S|^2) * (1 - |Gamma_L|^2)) / 
         |(1 - S11*Gamma_S)(1 - S22*Gamma_L) - S12*S21*Gamma_S*Gamma_L|^2
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])
    gs = complex(gamma_s)
    gl = complex(gamma_l)

    num = (abs(s21)**2) * (1.0 - abs(gs)**2) * (1.0 - abs(gl)**2)
    denom = abs((1.0 - s11 * gs) * (1.0 - s22 * gl) - s12 * s21 * gs * gl) ** 2

    if denom < 1e-18 or num <= 0.0:
        return -np.inf

    gt_ratio = num / denom
    return float(10.0 * np.log10(gt_ratio))


def calculate_available_gain(S: np.ndarray, gamma_s: complex) -> float:
    """
    Tính độ lợi khả dụng GA (dB) theo công thức Pozar (Eq. 12.14).
    
    GA = (|S21|^2 * (1 - |Gamma_S|^2)) / (|1 - S11*Gamma_S|^2 * (1 - |Gamma_out|^2))
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])
    gs = complex(gamma_s)

    denom_out = 1.0 - s11 * gs
    if abs(denom_out) < 1e-15:
        return -np.inf
    gamma_out = s22 + (s12 * s21 * gs) / denom_out

    if abs(gamma_out) >= 1.0 or abs(gs) >= 1.0:
        return -np.inf

    num = (abs(s21)**2) * (1.0 - abs(gs)**2)
    denom = (abs(denom_out)**2) * (1.0 - abs(gamma_out)**2)

    if denom <= 0.0 or num <= 0.0:
        return -np.inf

    return float(10.0 * np.log10(num / denom))


def calculate_operating_gain(S: np.ndarray, gamma_l: complex) -> float:
    """
    Tính độ lợi công suất vận hành G (dB) theo công thức Pozar (Eq. 12.13).
    
    G = (|S21|^2 * (1 - |Gamma_L|^2)) / (|1 - S22*Gamma_L|^2 * (1 - |Gamma_in|^2))
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])
    gl = complex(gamma_l)

    denom_in = 1.0 - s22 * gl
    if abs(denom_in) < 1e-15:
        return -np.inf
    gamma_in = s11 + (s12 * s21 * gl) / denom_in

    if abs(gamma_in) >= 1.0 or abs(gl) >= 1.0:
        return -np.inf

    num = (abs(s21)**2) * (1.0 - abs(gl)**2)
    denom = (abs(denom_in)**2) * (1.0 - abs(gamma_in)**2)

    if denom <= 0.0 or num <= 0.0:
        return -np.inf

    return float(10.0 * np.log10(num / denom))


def calculate_unilateral_gains(S: np.ndarray) -> UnilateralGains:
    """
    Tính toán các thành phần độ lợi tối đa theo giả thiết đơn hướng (S12 = 0).
    Pozar pp. 574-575.
    """
    s11_mag = abs(S[0, 0])
    s21_mag = abs(S[1, 0])
    s22_mag = abs(S[1, 1])

    g0 = s21_mag ** 2
    gs_max = 1.0 / (1.0 - s11_mag**2) if s11_mag < 1.0 else np.inf
    gl_max = 1.0 / (1.0 - s22_mag**2) if s22_mag < 1.0 else np.inf
    gtu_max = gs_max * g0 * gl_max

    return UnilateralGains(
        G0_db=float(10.0 * np.log10(g0)),
        GS_max_db=float(10.0 * np.log10(gs_max)),
        GL_max_db=float(10.0 * np.log10(gl_max)),
        GTU_max_db=float(10.0 * np.log10(gtu_max))
    )


def calculate_unilateral_transducer_gain(
    S: np.ndarray,
    gamma_s: complex,
    gamma_l: complex
) -> float:
    """Tính độ lợi chuyển đổi đơn hướng GTU = GS * G0 * GL (dB) khi đặt S12 = 0."""
    S_uni = np.array(S, dtype=complex).copy()
    S_uni[0, 1] = 0.0 + 0.0j
    return calculate_transducer_gain(S_uni, gamma_s, gamma_l)


def calculate_unilateral_figure_of_merit(S: np.ndarray) -> UnilateralFigureOfMerit:
    """
    Tính hệ số phẩm chất đơn hướng U và khoảng sai lệch độ lợi cho phép (dB).
    Pozar Eq. 12.35 & 12.36.
    """
    s11_mag = abs(S[0, 0])
    s12_mag = abs(S[0, 1])
    s21_mag = abs(S[1, 0])
    s22_mag = abs(S[1, 1])

    denom = (1.0 - s11_mag**2) * (1.0 - s22_mag**2)
    U = (s11_mag * s12_mag * s21_mag * s22_mag) / denom if denom > 1e-15 else np.inf

    # Giới hạn sai số: 1 / (1 + U)^2 < GT / GTU < 1 / (1 - U)^2
    lower_db = float(10.0 * np.log10(1.0 / ((1.0 + U)**2)))
    upper_db = float(10.0 * np.log10(1.0 / ((1.0 - U)**2))) if U < 1.0 else np.inf

    return UnilateralFigureOfMerit(
        U=float(U),
        lower_bound_db=lower_db,
        upper_bound_db=upper_db
    )

