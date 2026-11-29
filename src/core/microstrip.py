"""
Microstrip Line Physical Dimensions Synthesis Module.
Pure Python & NumPy, NO external RF libraries.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 3, Section 3.8 (pp. 147-151).
- H. A. Wheeler, 'Transmission-line properties of a strip on a dielectric sheet on a plane', 1977.
- E. Hammerstad and O. Jensen, 'Accurate models for microstrip computer-aided design', 1980.
"""

from dataclasses import dataclass
import numpy as np

C_LIGHT = 2.99792458e8  # Vận tốc ánh sáng trong chân không (m/s)


@dataclass
class MicrostripResult:
    """Kết quả tổng hợp kích thước vật lý của đường vi dải (Microstrip)."""
    w_mm: float              # Bề rộng đường vi dải W (mm)
    w_over_h: float          # Tỉ số W / h
    er_eff: float            # Hằng số điện môi hiệu dụng epsilon_eff
    lambda_g_mm: float       # Bước sóng dẫn truyền lambda_g (mm)
    length_mm: float         # Chiều dài vật lý của đoạn đường truyền (mm)
    z0: float                # Trở kháng đặc tính thiết kế Z0 (Ohm)
    freq_hz: float           # Tần số hoạt động (Hz)


def synthesize_microstrip(
    z0: float = 50.0,
    freq_hz: float = 2.4e9,
    er: float = 4.4,
    h_mm: float = 1.6,
    electrical_length_lambda: float = 0.25
) -> MicrostripResult:
    """
    Tổng hợp bề rộng W (mm) và chiều dài vật lý (mm) của đường truyền vi dải
    từ trở kháng đặc tính Z0 và chiều dài điện theo bước sóng lambda_g.
    Pozar Eqs. 3.195 - 3.197.
    """
    # 1. Tính toán tỉ số W/h theo Wheeler / Hammerstad
    # Thử nghiệm với giả thiết W/h <= 2 (Eq. 3.197a)
    A = (z0 / 60.0) * np.sqrt((er + 1.0) / 2.0) + ((er - 1.0) / (er + 1.0)) * (0.23 + 0.11 / er)
    w_over_h = (8.0 * np.exp(A)) / (np.exp(2.0 * A) - 2.0)

    # Nếu W/h > 2, chuyển sang phương trình cho đường rộng (Eq. 3.197b)
    if w_over_h > 2.0:
        B = (377.0 * np.pi) / (2.0 * z0 * np.sqrt(er))
        term_b = B - 1.0 - np.log(2.0 * B - 1.0)
        term_er = ((er - 1.0) / (2.0 * er)) * (np.log(B - 1.0) + 0.39 - 0.61 / er)
        w_over_h = (2.0 / np.pi) * (term_b + term_er)

    w_mm = w_over_h * h_mm

    # 2. Hằng số điện môi hiệu dụng er_eff (Eq. 3.195)
    er_eff = ((er + 1.0) / 2.0) + ((er - 1.0) / 2.0) * (1.0 / np.sqrt(1.0 + 12.0 / w_over_h))

    # 3. Bước sóng dẫn truyền lambda_g
    lambda_0_m = C_LIGHT / freq_hz
    lambda_g_m = lambda_0_m / np.sqrt(er_eff)
    lambda_g_mm = lambda_g_m * 1000.0

    # 4. Chiều dài vật lý tương ứng với chiều dài điện (tính theo lambda_g)
    length_mm = electrical_length_lambda * lambda_g_mm

    return MicrostripResult(
        w_mm=round(float(w_mm), 3),
        w_over_h=round(float(w_over_h), 4),
        er_eff=round(float(er_eff), 4),
        lambda_g_mm=round(float(lambda_g_mm), 2),
        length_mm=round(float(length_mm), 3),
        z0=float(z0),
        freq_hz=float(freq_hz)
    )

