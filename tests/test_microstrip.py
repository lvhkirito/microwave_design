"""
Unit tests for Microstrip Physical Dimensions Synthesis (Task 4).
Strict TDD: Written before implementation.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 3, Section 3.8.
- Wheeler and Hammerstad microstrip synthesis formulas.
"""

import numpy as np
import pytest


def test_microstrip_fr4_standard_50_ohm():
    """Kiểm tra tổng hợp đường vi dải 50 Ohm trên vật liệu chuẩn FR-4 (er = 4.4, h = 1.6 mm)."""
    from src.core.microstrip import synthesize_microstrip

    # Chuẩn FR-4: er = 4.4, h = 1.6 mm, t = 0.035 mm tại 2.4 GHz
    res = synthesize_microstrip(
        z0=50.0,
        freq_hz=2.4e9,
        er=4.4,
        h_mm=1.6,
        electrical_length_lambda=0.25  # Đoạn 1/4 bước sóng
    )

    # Theo chuẩn Wheeler/Hammerstad:
    # W/h xấp xỉ 1.9 => W xấp xỉ 3.05 mm
    assert np.isclose(res.w_mm, 3.05, atol=0.15)
    # er_eff xấp xỉ 3.33
    assert np.isclose(res.er_eff, 3.33, atol=0.1)
    # Bước sóng dẫn truyền lambda_g = c / (f * sqrt(er_eff)) = 3e8 / (2.4e9 * sqrt(3.33)) = 68.5 mm
    assert np.isclose(res.lambda_g_mm, 68.5, atol=2.0)
    # Chiều dài vật lý cho 0.25 lambda = 68.5 / 4 = 17.1 mm
    assert np.isclose(res.length_mm, 17.1, atol=0.5)


def test_microstrip_rogers_ro4003c():
    """Kiểm tra tổng hợp đường vi dải trên vật liệu cao tần Rogers RO4003C (er = 3.55, h = 0.813 mm)."""
    from src.core.microstrip import synthesize_microstrip

    res = synthesize_microstrip(
        z0=50.0,
        freq_hz=4.0e9,
        er=3.55,
        h_mm=0.813,
        electrical_length_lambda=0.120  # Pozar 12.3 input line length
    )

    # W/h xấp xỉ 2.2 => W xấp xỉ 1.8 mm
    assert np.isclose(res.w_mm, 1.80, atol=0.15)
    assert np.isclose(res.er_eff, 2.76, atol=0.1)
    # lambda_g tại 4 GHz xấp xỉ 45 mm
    assert np.isclose(res.lambda_g_mm, 45.1, atol=1.5)
    # Chiều dài vật lý d1 = 0.120 * 45.1 = 5.41 mm
    assert np.isclose(res.length_mm, 5.41, atol=0.3)

