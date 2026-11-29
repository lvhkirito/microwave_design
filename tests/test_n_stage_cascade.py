"""
Unit tests for Arbitrary N-Stage Cascaded Amplifier Architecture (Task 5).
Strict TDD: Written before implementation.
Verifies:
1. Generalized Friis noise formula for N stages (N >= 2, e.g. 3 stages: LNA + Driver + PA).
2. Total cascaded gain accumulation across N stages.
3. Individual noise contribution breakdown per stage.
4. N-1 Interstage matching network syntheses.
"""

import numpy as np
import pytest


def test_n_stage_friis_noise_formula():
    """Kiểm tra công thức Friis mở rộng cho 3 tầng khuếch đại (LNA -> Driver -> PA)."""
    from src.core.multistage import calculate_friis_noise_n_stages

    # 3 tầng:
    # Tầng 1: LNA F1 = 1.2 dB, G1 = 15.0 dB (tỉ số F1 = 1.318, G1 = 31.62)
    # Tầng 2: Driver F2 = 2.5 dB, G2 = 12.0 dB (tỉ số F2 = 1.778, G2 = 15.85)
    # Tầng 3: PA F3 = 5.0 dB (tỉ số F3 = 3.162)
    stage_noises_db = [1.2, 2.5, 5.0]
    stage_gains_db = [15.0, 12.0]  # G1, G2

    f_total_db, contributions = calculate_friis_noise_n_stages(stage_noises_db, stage_gains_db)

    # Tính tay:
    F1 = 10**(1.2 / 10.0)
    G1 = 10**(15.0 / 10.0)
    F2 = 10**(2.5 / 10.0)
    G2 = 10**(12.0 / 10.0)
    F3 = 10**(5.0 / 10.0)

    term2 = (F2 - 1.0) / G1
    term3 = (F3 - 1.0) / (G1 * G2)
    F_tot_expected = F1 + term2 + term3
    f_tot_expected_db = 10.0 * np.log10(F_tot_expected)

    assert np.isclose(f_total_db, f_tot_expected_db, atol=1e-3)
    # Tầng 1 áp đảo chiếm hơn 90% ngân sách nhiễu
    assert contributions[0] > 90.0
    assert contributions[1] < 8.0
    assert contributions[2] < 1.0


def test_n_stage_cascaded_amplifier_class():
    """Kiểm tra lớp đối tượng GeneralCascadedAmplifier với 3 tầng."""
    from src.core.multistage import GeneralCascadedAmplifier

    # Tạo 3 ma trận S giả lập
    S1 = np.array([[0.5, 0.02], [3.0, 0.4]], dtype=complex)
    S2 = np.array([[0.4, 0.03], [2.5, 0.3]], dtype=complex)
    S3 = np.array([[0.3, 0.05], [2.0, 0.2]], dtype=complex)

    cascade = GeneralCascadedAmplifier(
        stages_s=[S1, S2, S3],
        stages_fmin_db=[1.2, 2.5, 5.0],
        z0=50.0,
        freq_hz=2.4e9
    )

    assert cascade.n_stages == 3
    summary = cascade.analyze_simple()
    assert len(summary["interstage_networks"]) == 2
    assert summary["total_gain_db"] > 20.0

