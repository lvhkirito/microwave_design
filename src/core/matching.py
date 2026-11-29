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
            # l_open = arctan(|b|) / (2*pi)
            l = (np.arctan(abs(b)) % np.pi) / (2.0 * np.pi)
        else:  # 'short'
            l = (np.arctan(1.0 / max(1e-12, abs(b))) % np.pi) / (2.0 * np.pi)

        solutions.append((d, l, b))

    # Ưu tiên nghiệm có b > 0 (nhánh Pozar Example 12.3 với stub admittance dương)
    best = [s for s in solutions if s[2] > 0]
    if not best:
        best = solutions
    best_d, best_l, best_b = best[0]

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
