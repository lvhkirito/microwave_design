"""
Unit tests for Pozar Example 12.5 (Low-Noise Amplifier Design & Noise Circles).
Reference: David M. Pozar, Microwave Engineering (4th Ed.), p. 581-583.
Strict TDD: Written before implementation.
"""

import os
import numpy as np
import pytest
import skrf as rf

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_lna_noise_pozar_12_5():
    """
    Ví dụ 12.5 Pozar:
    GaAs MESFET tại 4 GHz, Z0 = 50 Ohm:
    S11 = 0.60 ∠ -60°, S21 = 1.90 ∠ 81°, S12 = 0.05 ∠ 26°, S22 = 0.50 ∠ -60°
    Fmin = 1.6 dB, Gamma_opt = 0.62 ∠ 100°, Rn = 20 Ohm (rn = 0.40)
    """
    from src.core.stability import calculate_stability
    from src.core.power_gains import calculate_unilateral_figure_of_merit, calculate_transducer_gain
    from src.core.circles import calculate_noise_circle, calculate_unilateral_gain_circles

    from src.io.s2p_parser import TouchstoneParser

    file_path = os.path.join(DATA_DIR, "pozar_ex12_5.s2p")
    data = TouchstoneParser(file_path).parse()
    S = data.s_matrices[0]

    # 1. Ổn định vô điều kiện: K = 2.78, |Delta| = 0.37
    stab = calculate_stability(S)
    assert np.isclose(stab.K, 2.78, atol=0.05)
    assert np.isclose(np.abs(stab.delta), 0.37, atol=0.02)
    assert stab.is_unconditionally_stable is True

    # 2. Hệ số phẩm chất đơn hướng U = 0.059 và giới hạn sai số
    u_metric = calculate_unilateral_figure_of_merit(S)
    assert np.isclose(u_metric.U, 0.059, atol=0.005)
    assert np.isclose(u_metric.lower_bound_db, -0.50, atol=0.05)
    assert np.isclose(u_metric.upper_bound_db, 0.53, atol=0.05)

    # 3. Vòng tròn đẳng hệ số nhiễu cho F = 2.0 dB
    # Fmin = 1.6 dB, Gamma_opt = 0.62 ∠ 100°, rn = 0.40
    gamma_opt = 0.62 * np.exp(1j * np.deg2rad(100.0))
    rn = 0.40
    fmin_db = 1.6
    f_target_db = 2.0

    noise_circ = calculate_noise_circle(f_target_db, fmin_db, gamma_opt, rn)
    # Theo Pozar: N = 0.0986, CF = 0.56 ∠ 100°, RF = 0.24
    assert np.isclose(noise_circ.N, 0.0986, atol=0.005)
    assert np.isclose(np.abs(noise_circ.center), 0.56, atol=0.02)
    assert np.isclose(np.angle(noise_circ.center, deg=True), 100.0, atol=1.0)
    assert np.isclose(noise_circ.radius, 0.24, atol=0.02)

    # 4. Các vòng tròn đẳng độ lợi ngõ vào GS (dB)
    GS_max_db = 10 * np.log10(1.0 / (1.0 - np.abs(S[0, 0])**2)) # 1.94 dB
    # GS = 1.0 dB: gS = 0.805, CS = 0.52 ∠ 60°, RS = 0.300
    gs_10 = calculate_unilateral_gain_circles(S[0, 0], 1.0, GS_max_db)
    assert np.isclose(gs_10.g, 0.805, atol=0.01)
    assert np.isclose(np.abs(gs_10.center), 0.52, atol=0.02)
    assert np.isclose(np.angle(gs_10.center, deg=True), 60.0, atol=1.0)
    assert np.isclose(gs_10.radius, 0.300, atol=0.02)

    # GS = 1.7 dB: gS = 0.946, CS = 0.58 ∠ 60°, RS = 0.150
    gs_17 = calculate_unilateral_gain_circles(S[0, 0], 1.7, GS_max_db)
    assert np.isclose(gs_17.g, 0.946, atol=0.01)
    assert np.isclose(np.abs(gs_17.center), 0.58, atol=0.02)
    assert np.isclose(np.angle(gs_17.center, deg=True), 60.0, atol=1.0)
    assert np.isclose(gs_17.radius, 0.150, atol=0.02)

    # 5. Điểm chọn thiết kế đánh đổi: Gamma_S = 0.53 ∠ 75°, Gamma_L = S22* = 0.50 ∠ 60°
    gamma_s_chosen = 0.53 * np.exp(1j * np.deg2rad(75.0))
    gamma_l_chosen = np.conj(S[1, 1])

    gt_actual_db = calculate_transducer_gain(S, gamma_s_chosen, gamma_l_chosen)
    # Theo Pozar: độ lợi thực tế có tính S12 đạt ~8.3 dB (8.37 dB)
    assert np.isclose(gt_actual_db, 8.37, atol=0.1)
