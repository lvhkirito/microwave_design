"""
Microwave Stability Analysis Module (Pure Python & NumPy).
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 12, pp. 565-568.
- M. L. Edwards and J. H. Sinsky, 'A new criterion for microwave transistor stability',
  IEEE Trans. Microwave Theory Tech., 1992.
"""

from dataclasses import dataclass
from typing import Union
import numpy as np


@dataclass
class StabilityResult:
    """Kết quả phân tích độ ổn định của mạng 2 cổng."""
    K: float                  # Hệ số ổn định Rollett
    delta: complex            # Định thức ma trận tán xạ Delta = S11*S22 - S12*S21
    mu: float                 # Tiêu chuẩn Edwards-Sinsky mu (ngõ vào)
    mu_prime: float           # Tiêu chuẩn Edwards-Sinsky mu' (ngõ ra)
    is_unconditionally_stable: bool  # Ổn định vô điều kiện khi K > 1 và |Delta| < 1
    
    # Tọa độ vòng tròn ổn định tải (Load Stability Circle)
    CL: complex               # Tâm vòng tròn CL
    RL: float                 # Bán kính vòng tròn RL
    
    # Tọa độ vòng tròn ổn định nguồn (Source Stability Circle)
    CS: complex               # Tâm vòng tròn CS
    RS: float                 # Bán kính vòng tròn RS
    
    s11: complex
    s22: complex
    s12: complex = 0.0j
    s21: complex = 0.0j

    def is_source_stable(self, gamma_s: complex) -> bool:
        """
        Kiểm tra giá trị Gamma_S có nằm trong miền ổn định hay không.
        Nếu |S22| < 1, gốc tọa độ Gamma_S = 0 là ổn định.
        """
        if not np.isfinite(self.RS) or not np.isfinite(self.CS):
            denom = 1.0 - self.s11 * complex(gamma_s)
            if abs(denom) < 1e-15:
                return False
            gamma_out = self.s22 + (self.s12 * self.s21 * complex(gamma_s)) / denom
            return bool(abs(gamma_out) < 1.0)

        dist = abs(gamma_s - self.CS)
        origin_inside = abs(self.CS) < self.RS
        point_inside = dist < self.RS

        if abs(self.s22) < 1.0:
            # Gốc tọa độ thuộc miền ổn định
            return bool(point_inside if origin_inside else (not point_inside))
        else:
            # Gốc tọa độ thuộc miền bất ổn định
            return bool((not point_inside) if origin_inside else point_inside)

    def is_load_stable(self, gamma_l: complex) -> bool:
        """
        Kiểm tra giá trị Gamma_L có nằm trong miền ổn định hay không.
        Nếu |S11| < 1, gốc tọa độ Gamma_L = 0 là ổn định.
        """
        if not np.isfinite(self.RL) or not np.isfinite(self.CL):
            denom = 1.0 - self.s22 * complex(gamma_l)
            if abs(denom) < 1e-15:
                return False
            gamma_in = self.s11 + (self.s12 * self.s21 * complex(gamma_l)) / denom
            return bool(abs(gamma_in) < 1.0)

        dist = abs(gamma_l - self.CL)
        origin_inside = abs(self.CL) < self.RL
        point_inside = dist < self.RL

        if abs(self.s11) < 1.0:
            # Gốc tọa độ thuộc miền ổn định
            return bool(point_inside if origin_inside else (not point_inside))
        else:
            # Gốc tọa độ thuộc miền bất ổn định
            return bool((not point_inside) if origin_inside else point_inside)


def calculate_stability(S: np.ndarray) -> StabilityResult:
    """
    Tính toán toàn diện độ ổn định của transistor vi ba:
    - Định thức ma trận Delta = S11*S22 - S12*S21
    - Hệ số Rollett K
    - Hệ số Edwards-Sinsky mu và mu'
    - Tâm và bán kính vòng tròn ổn định nguồn (CS, RS) và tải (CL, RL)
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])

    # 1. Delta
    delta = s11 * s22 - s12 * s21
    delta_mag2 = abs(delta) ** 2

    # 2. Hệ số Rollett K (Pozar Eq. 12.25)
    s12_s21_mag = abs(s12 * s21)
    if s12_s21_mag < 1e-15:
        # Trường hợp đơn hướng hoàn toàn (Unilateral: S12 = 0)
        K = np.inf if (abs(s11) < 1.0 and abs(s22) < 1.0) else 0.0
    else:
        K = (1.0 - abs(s11)**2 - abs(s22)**2 + delta_mag2) / (2.0 * s12_s21_mag)

    # Điều kiện ổn định vô điều kiện
    is_unconditionally_stable = bool((K > 1.0) and (abs(delta) < 1.0))

    # 3. Tiêu chuẩn Edwards-Sinsky mu (Pozar Eq. 12.30)
    denom_mu = abs(s22 - delta * np.conj(s11)) + s12_s21_mag
    mu = (1.0 - abs(s11)**2) / denom_mu if denom_mu > 1e-15 else 0.0

    denom_mu_prime = abs(s11 - delta * np.conj(s22)) + s12_s21_mag
    mu_prime = (1.0 - abs(s22)**2) / denom_mu_prime if denom_mu_prime > 1e-15 else 0.0

    # 4. Vòng tròn ổn định tải CL, RL (Pozar Eq. 12.18)
    denom_l = abs(s22)**2 - delta_mag2
    if abs(denom_l) < 1e-15:
        CL = complex(np.inf, np.inf)
        RL = np.inf
    else:
        CL = np.conj(s22 - delta * np.conj(s11)) / denom_l
        RL = abs(s12 * s21 / denom_l)

    # 5. Vòng tròn ổn định nguồn CS, RS (Pozar Eq. 12.21)
    denom_s = abs(s11)**2 - delta_mag2
    if abs(denom_s) < 1e-15:
        CS = complex(np.inf, np.inf)
        RS = np.inf
    else:
        CS = np.conj(s11 - delta * np.conj(s22)) / denom_s
        RS = abs(s12 * s21 / denom_s)

    return StabilityResult(
        K=float(K),
        delta=delta,
        mu=float(mu),
        mu_prime=float(mu_prime),
        is_unconditionally_stable=is_unconditionally_stable,
        CL=CL,
        RL=float(RL),
        CS=CS,
        RS=float(RS),
        s11=s11,
        s22=s22,
        s12=s12,
        s21=s21,
    )

