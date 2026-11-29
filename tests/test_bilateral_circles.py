"""
Unit tests for Bilateral Gain Circles (Operating Gain Gp & Available Gain Ga) (Task 3).
Strict TDD: Written before implementation.
Verifies:
1. Operating Gain Circles (Gp on Gamma_L plane) when S12 != 0.
2. Available Gain Circles (Ga on Gamma_S plane) when S12 != 0.
3. Points on the circle numerically evaluated to yield exact target Gp and Ga within 0.05 dB.
"""

import numpy as np
import pytest

from src.core.power_gains import calculate_operating_gain, calculate_available_gain


def test_operating_gain_circles_numerical_accuracy():
    """Kiểm tra độ chính xác của vòng tròn độ lợi vận hành Gp(Gamma_L)."""
    from src.core.circles import calculate_operating_gain_circle

    # Transistor vi ba tổng quát có S12 đáng kể
    S = np.array([
        [0.60 * np.exp(1j * np.deg2rad(-160)), 0.05 * np.exp(1j * np.deg2rad(15))],
        [2.20 * np.exp(1j * np.deg2rad(40)),   0.55 * np.exp(1j * np.deg2rad(-85))]
    ], dtype=complex)

    # Chọn độ lợi mục tiêu Gp = 10.0 dB
    target_gp_db = 10.0
    circle = calculate_operating_gain_circle(S, gp_db=target_gp_db)

    assert circle.radius > 0
    assert abs(circle.center) < 1.5

    # Lấy 8 điểm xung quanh chu vi vòng tròn và tính lại Gp thực tế
    for angle_deg in np.linspace(0, 360, 8, endpoint=False):
        gamma_l = circle.center + circle.radius * np.exp(1j * np.deg2rad(angle_deg))
        if abs(gamma_l) < 0.99:  # Điểm nằm trong Smith chart
            gp_actual = calculate_operating_gain(S, gamma_l)
            assert np.isclose(gp_actual, target_gp_db, atol=0.05)


def test_available_gain_circles_numerical_accuracy():
    """Kiểm tra độ chính xác của vòng tròn độ lợi khả dụng Ga(Gamma_S)."""
    from src.core.circles import calculate_available_gain_circle

    S = np.array([
        [0.55 * np.exp(1j * np.deg2rad(-140)), 0.04 * np.exp(1j * np.deg2rad(20))],
        [2.60 * np.exp(1j * np.deg2rad(50)),   0.45 * np.exp(1j * np.deg2rad(-70))]
    ], dtype=complex)

    # Chọn độ lợi mục tiêu Ga = 9.5 dB (< Gmax = 10.99 dB)
    target_ga_db = 9.5
    circle = calculate_available_gain_circle(S, ga_db=target_ga_db)

    assert circle.radius > 0
    assert abs(circle.center) < 1.5

    # Lấy 8 điểm xung quanh chu vi vòng tròn và tính lại Ga thực tế
    for angle_deg in np.linspace(0, 360, 8, endpoint=False):
        gamma_s = circle.center + circle.radius * np.exp(1j * np.deg2rad(angle_deg))
        if abs(gamma_s) < 0.99:
            ga_actual = calculate_available_gain(S, gamma_s)
            assert np.isclose(ga_actual, target_ga_db, atol=0.05)