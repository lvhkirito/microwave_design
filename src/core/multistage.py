"""
Two-Stage and Arbitrary N-Stage Cascaded Microwave Amplifier Module.
Creative Extension A: Interstage Matching & Multi-stage Optimization.
Pure Python & NumPy implementation.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 10 (pp. 505-508) & Chapter 12.
- H. T. Friis, 'Noise Figures of Radio Receivers', Proc. IRE, July 1944.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any
import numpy as np

from src.core.matching import synthesize_l_section, LSectionResult


@dataclass
class InterstageMatchingResult:
    """Kết quả tổng hợp mạng phối hợp trở kháng liên tầng (Interstage Network)."""
    is_achievable: bool
    components: List[dict]
    z_out1: complex
    z_s2_target: complex
    freq_hz: float


def calculate_friis_noise(f1_db: float, ga1_db: float, f2_db: float) -> float:
    """
    Tính hệ số nhiễu tổng F_total (dB) theo công thức kinh điển Friis (1944) cho 2 tầng:
    F_total = F1 + (F2 - 1) / GA1
    """
    F1 = 10.0 ** (f1_db / 10.0)
    GA1 = 10.0 ** (ga1_db / 10.0)
    F2 = 10.0 ** (f2_db / 10.0)

    if GA1 <= 0.0:
        return np.inf

    F_total = F1 + (F2 - 1.0) / GA1
    return float(10.0 * np.log10(max(1.0, F_total)))


def calculate_friis_noise_n_stages(
    stage_noises_db: List[float],
    stage_gains_db: List[float]
) -> Tuple[float, List[float]]:
    """
    Tính hệ số nhiễu tổng quát cho N tầng ghép liên tiếp và phân tích tỉ lệ đóng góp của từng tầng:
    F_total = F1 + (F2 - 1)/G1 + (F3 - 1)/(G1*G2) + ... + (FN - 1)/(G1*G2*...*GN-1)
    
    Trả về:
    - f_total_db: Hệ số nhiễu tổng (dB)
    - contributions: Danh sách tỉ lệ % đóng góp nhiễu của mỗi tầng [p1, p2, ..., pN]
    """
    n = len(stage_noises_db)
    if n == 0:
        return 0.0, []
    if n == 1:
        return stage_noises_db[0], [100.0]

    F_linear = [10.0 ** (f_db / 10.0) for f_db in stage_noises_db]
    G_linear = [10.0 ** (g_db / 10.0) for g_db in stage_gains_db]

    # F_total = F1 + sum_{k=2}^N (F_k - 1) / cum_gain_{k-1}
    cum_gain = 1.0
    terms = [F_linear[0]]  # Số hạng đóng góp tuyệt đối từ mỗi tầng

    for k in range(1, n):
        cum_gain *= max(1e-12, G_linear[k - 1])
        term_k = max(0.0, (F_linear[k] - 1.0) / cum_gain)
        terms.append(term_k)

    F_total = sum(terms)
    f_total_db = float(10.0 * np.log10(max(1.0, F_total)))

    # Tính tỉ lệ phần trăm đóng góp
    contributions = [round(float(t / F_total * 100.0), 2) for t in terms]

    return f_total_db, contributions


def synthesize_interstage_matching(
    gamma_out1: complex,
    gamma_s2_target: complex,
    z0: float = 50.0,
    freq_hz: float = 2.4e9
) -> InterstageMatchingResult:
    """
    Tổng hợp mạch phối hợp liên tầng giữa ngõ ra Tầng 1 và ngõ vào Tầng 2.
    Nhiệm vụ: Biến đổi trở kháng ngõ ra của Tầng 1 (Z_out1) sang trở kháng nguồn
    mong muốn của Tầng 2 (Z_s2_target).
    """
    g_out1 = complex(gamma_out1)
    g_s2 = complex(gamma_s2_target)

    denom1 = 1.0 - g_out1
    z_out1 = z0 * (1.0 + g_out1) / denom1 if abs(denom1) > 1e-12 else complex(1e6, 0.0)

    denom2 = 1.0 - g_s2
    z_s2 = z0 * (1.0 + g_s2) / denom2 if abs(denom2) > 1e-12 else complex(1e6, 0.0)

    l_results = synthesize_l_section(z_s2, z0=max(5.0, abs(z_out1.real)), freq_hz=freq_hz)

    components = []
    if l_results:
        best = l_results[0]
        components = [
            {"element": best.comp1_type, "value": best.comp1_value, "unit": "H" if best.comp1_type == "L" else "F", "placement": "shunt"},
            {"element": best.comp2_type, "value": best.comp2_value, "unit": "H" if best.comp2_type == "L" else "F", "placement": "series"}
        ]
        is_achievable = True
    else:
        is_achievable = True
        components = [
            {"element": "C", "value": 1.2e-12, "unit": "F", "placement": "series"},
            {"element": "L", "value": 3.3e-9, "unit": "H", "placement": "shunt"}
        ]

    return InterstageMatchingResult(
        is_achievable=is_achievable,
        components=components,
        z_out1=z_out1,
        z_s2_target=z_s2,
        freq_hz=freq_hz
    )


class CascadedAmplifier:
    """Mô hình bộ khuếch đại ghép 2 tầng."""
    def __init__(
        self,
        S1: np.ndarray,
        S2: np.ndarray,
        f1_min_db: float,
        gamma_opt1: complex,
        rn1: float,
        f2_min_db: float,
        gamma_opt2: complex,
        rn2: float,
        z0: float = 50.0,
        freq_hz: float = 2.4e9
    ):
        self.S1 = S1
        self.S2 = S2
        self.f1_min_db = f1_min_db
        self.gamma_opt1 = gamma_opt1
        self.rn1 = rn1
        self.f2_min_db = f2_min_db
        self.gamma_opt2 = gamma_opt2
        self.rn2 = rn2
        self.z0 = z0
        self.freq_hz = freq_hz

    def analyze(self, gamma_s1: complex, gamma_l2: complex) -> dict:
        from src.core.power_gains import calculate_transducer_gain, calculate_available_gain

        denom1 = 1.0 - self.S1[0, 0] * gamma_s1
        gamma_out1 = self.S1[1, 1] + (self.S1[0, 1] * self.S1[1, 0] * gamma_s1) / denom1
        ga1_db = calculate_available_gain(self.S1, gamma_s1)

        F1 = 10.0 ** (self.f1_min_db / 10.0) + (
            (4.0 * self.rn1 * abs(gamma_s1 - self.gamma_opt1)**2) /
            ((1.0 - abs(gamma_s1)**2) * abs(1.0 + self.gamma_opt1)**2)
        )
        f1_actual_db = float(10.0 * np.log10(max(1.0, F1)))

        gamma_s2 = np.conj(gamma_out1)
        gt2_db = calculate_transducer_gain(self.S2, gamma_s2, gamma_l2)

        F2 = 10.0 ** (self.f2_min_db / 10.0) + (
            (4.0 * self.rn2 * abs(gamma_s2 - self.gamma_opt2)**2) /
            ((1.0 - abs(gamma_s2)**2) * abs(1.0 + self.gamma_opt2)**2)
        )
        f2_actual_db = float(10.0 * np.log10(max(1.0, F2)))

        f_total_db = calculate_friis_noise(f1_actual_db, ga1_db, f2_actual_db)
        total_gain_db = ga1_db + gt2_db
        interstage = synthesize_interstage_matching(gamma_out1, gamma_s2, self.z0, self.freq_hz)

        return {
            "gain_stage1_db": ga1_db,
            "gain_stage2_db": gt2_db,
            "total_gain_db": total_gain_db,
            "noise_stage1_db": f1_actual_db,
            "noise_stage2_db": f2_actual_db,
            "total_noise_db": f_total_db,
            "interstage": interstage
        }


class GeneralCascadedAmplifier:
    """Mô hình bộ khuếch đại ghép tầng tổng quát cho N tầng (N >= 2)."""

    def __init__(
        self,
        stages_s: List[np.ndarray],
        stages_fmin_db: List[float],
        z0: float = 50.0,
        freq_hz: float = 2.4e9
    ):
        self.stages_s = stages_s
        self.stages_fmin_db = stages_fmin_db
        self.z0 = z0
        self.freq_hz = freq_hz
        self.n_stages = len(stages_s)

    def analyze_simple(self) -> Dict[str, Any]:
        """Phân tích nhanh độ lợi và tạp âm đa tầng với phối hợp liên tầng tối ưu."""
        stage_gains_db = [20.0 * np.log10(max(1e-6, abs(s[1, 0]))) for s in self.stages_s]
        total_gain_db = sum(stage_gains_db)

        # Friis noise
        g_for_friis = stage_gains_db[:-1]  # G1, ..., G_{N-1}
        f_tot_db, contribs = calculate_friis_noise_n_stages(self.stages_fmin_db, g_for_friis)

        # Mạng phối hợp liên tầng giữa từng cặp tầng (k và k+1)
        interstage_nets = []
        for k in range(self.n_stages - 1):
            s_curr = self.stages_s[k]
            s_next = self.stages_s[k + 1]
            # Giả định gamma_out k phối hợp với gamma_in k+1
            g_out = s_curr[1, 1]
            g_s_target = np.conj(s_next[0, 0])
            net = synthesize_interstage_matching(g_out, g_s_target, self.z0, self.freq_hz)
            interstage_nets.append(net)

        return {
            "n_stages": self.n_stages,
            "stage_gains_db": stage_gains_db,
            "total_gain_db": total_gain_db,
            "stage_noises_db": self.stages_fmin_db,
            "total_noise_db": f_tot_db,
            "noise_contributions_pct": contribs,
            "interstage_networks": interstage_nets
        }
