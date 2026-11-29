"""
Unit tests for Two-Stage Cascaded Amplifier Design (Extension A).
Strict TDD: Written before implementation.
Verifies Friis formula for noise cascade, total gain calculation,
and interstage matching network synthesis.
"""

import numpy as np
import pytest


def test_multistage_module_exists():
    """Kiểm tra module multistage tồn tại."""
    from src.core.multistage import CascadedAmplifier, synthesize_interstage_matching
    assert CascadedAmplifier is not None
    assert synthesize_interstage_matching is not None


def test_friis_noise_cascade():
    """
    Kiểm tra công thức Friis tính hệ số nhiễu ghép tầng:
    F_total = F1 + (F2 - 1) / GA1
    """
    from src.core.multistage import calculate_friis_noise

    # Tầng 1: LNA có F1 = 1.2 dB (tỷ số 1.318), GA1 = 14 dB (tỷ số 25.12)
    # Tầng 2: Gain stage có F2 = 3.5 dB (tỷ số 2.239)
    f1_db = 1.2
    ga1_db = 14.0
    f2_db = 3.5

    f_total_db = calculate_friis_noise(f1_db, ga1_db, f2_db)

    # Tính tay:
    F1 = 10**(f1_db / 10.0)
    GA1 = 10**(ga1_db / 10.0)
    F2 = 10**(f2_db / 10.0)
    F_total_expected = F1 + (F2 - 1.0) / GA1
    f_total_expected_db = 10.0 * np.log10(F_total_expected)

    assert np.isclose(f_total_db, f_total_expected_db, atol=1e-3)
    # Nhận xét: F_total chỉ nhỉnh hơn F1 một chút (~1.36 dB so với 1.2 dB) do GA1 đè nén nhiễu tầng 2
    assert f_total_db < 1.40


def test_interstage_matching():
    """
    Kiểm tra tổng hợp mạch phối hợp liên tầng:
    Nhiệm vụ biến đổi trở kháng ngõ ra của Tầng 1 (Gamma_out1)
    sang trở kháng ngõ vào mong muốn của Tầng 2 (Gamma_in2*).
    """
    from src.core.multistage import synthesize_interstage_matching

    # Trở kháng nhìn từ ngõ ra tầng 1
    gamma_out1 = 0.45 * np.exp(1j * np.deg2rad(-60.0))
    # Trở kháng mong muốn nhìn vào ngõ vào tầng 2
    gamma_s2_target = 0.50 * np.exp(1j * np.deg2rad(120.0))

    # Tổng hợp mạch liên tầng
    interstage = synthesize_interstage_matching(gamma_out1, gamma_s2_target, z0=50.0, freq_hz=2.4e9)

    assert interstage.is_achievable is True
    assert interstage.components is not None
    assert len(interstage.components) >= 2
