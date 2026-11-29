"""
Unit tests for Pozar Example 12.4 (Unilateral Specified-Gain Circles).
Reference: David M. Pozar, Microwave Engineering (4th Ed.), p. 576-578.
Strict TDD: Written before implementation.
"""

import os
import numpy as np
import pytest
import skrf as rf

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_gain_circles_pozar_12_4():
    """
    Ví dụ 12.4 Pozar:
    FET tại 4.0 GHz, S12 = 0:
    S11 = 0.75 ∠ -120°
    S21 = 2.50 ∠ 80°
    S12 = 0
    S22 = 0.60 ∠ -70°
    """
    from src.core.circles import calculate_unilateral_gain_circles
    from src.core.power_gains import calculate_unilateral_gains

    file_path = os.path.join(DATA_DIR, "pozar_ex12_4.s2p")
    ntwk = rf.Network(file_path)
    # Lấy điểm tần số 4.0 GHz (index 1)
    S = ntwk.s[1]

    # 1. Các độ lợi tối đa
    gains = calculate_unilateral_gains(S)
    # G0 = |S21|^2 = 6.25 = 7.96 dB ≈ 8.0 dB
    assert np.isclose(gains.G0_db, 7.96, atol=0.05)
    # GS_max = 1 / (1 - |S11|^2) = 2.286 = 3.59 dB ≈ 3.6 dB
    assert np.isclose(gains.GS_max_db, 3.59, atol=0.05)
    # GL_max = 1 / (1 - |S22|^2) = 1.5625 = 1.94 dB ≈ 1.9 dB
    assert np.isclose(gains.GL_max_db, 1.94, atol=0.05)
    # GTU_max = 13.5 dB
    assert np.isclose(gains.GTU_max_db, 13.49, atol=0.1)

    # 2. Vòng tròn GS = 3 dB và GS = 2 dB
    # GS = 3 dB -> gS = 0.875, CS = 0.706 ∠ 120°, RS = 0.166
    c_s3 = calculate_unilateral_gain_circles(S[0, 0], gain_db=3.0, gain_max_db=gains.GS_max_db)
    assert np.isclose(c_s3.g, 0.875, atol=0.005)
    assert np.isclose(np.abs(c_s3.center), 0.706, atol=0.01)
    assert np.isclose(np.angle(c_s3.center, deg=True), 120.0, atol=1.0)
    assert np.isclose(c_s3.radius, 0.166, atol=0.01)

    # GS = 2 dB -> gS = 0.691, CS = 0.627 ∠ 120°, RS = 0.294
    c_s2 = calculate_unilateral_gain_circles(S[0, 0], gain_db=2.0, gain_max_db=gains.GS_max_db)
    assert np.isclose(c_s2.g, 0.691, atol=0.005)
    assert np.isclose(np.abs(c_s2.center), 0.627, atol=0.01)
    assert np.isclose(np.angle(c_s2.center, deg=True), 120.0, atol=1.0)
    assert np.isclose(c_s2.radius, 0.294, atol=0.01)

    # 3. Vòng tròn GL = 1 dB và GL = 0 dB
    # GL = 1 dB -> gL = 0.806, CL = 0.520 ∠ 70°, RL = 0.303
    c_l1 = calculate_unilateral_gain_circles(S[1, 1], gain_db=1.0, gain_max_db=gains.GL_max_db)
    assert np.isclose(c_l1.g, 0.806, atol=0.005)
    assert np.isclose(np.abs(c_l1.center), 0.520, atol=0.01)
    assert np.isclose(np.angle(c_l1.center, deg=True), 70.0, atol=1.0)
    assert np.isclose(c_l1.radius, 0.303, atol=0.01)

    # GL = 0 dB -> gL = 0.640, CL = 0.440 ∠ 70°, RL = 0.440
    c_l0 = calculate_unilateral_gain_circles(S[1, 1], gain_db=0.0, gain_max_db=gains.GL_max_db)
    assert np.isclose(c_l0.g, 0.640, atol=0.005)
    assert np.isclose(np.abs(c_l0.center), 0.440, atol=0.01)
    assert np.isclose(np.angle(c_l0.center, deg=True), 70.0, atol=1.0)
    assert np.isclose(c_l0.radius, 0.440, atol=0.01)

