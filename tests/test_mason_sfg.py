"""
Unit tests for Signal Flow Graph reduction and Mason's Rule (Core Math Module).
Strict TDD: Written before implementation.
Verifies Mason reduction for 2-port amplifier graph:
- Input reflection coefficient: Gamma_in
- Output reflection coefficient: Gamma_out
- Voltage/Wave transfer function: b2 / bs
"""

import numpy as np
import pytest


def test_sfg_mason_engine_exists():
    """Kiểm tra module SFG Mason tồn tại."""
    from src.core.sfg_mason import SignalFlowGraph, solve_amplifier_sfg
    assert SignalFlowGraph is not None
    assert solve_amplifier_sfg is not None


def test_mason_reduction_formulae():
    """
    Kiểm tra thuật toán Mason giải tích đối chiếu với công thức sách Pozar (mục 4.5 & 12.1):
    Gamma_in = S11 + (S12 * S21 * Gamma_L) / (1 - S22 * Gamma_L)
    Gamma_out = S22 + (S12 * S21 * Gamma_S) / (1 - S11 * Gamma_S)
    b2 / bs = S21 / ((1 - S11 * Gamma_S) * (1 - S22 * Gamma_L) - S12 * S21 * Gamma_S * Gamma_L)
    """
    from src.core.sfg_mason import solve_amplifier_sfg

    # Dữ liệu ma trận S bất kỳ (dạng phức)
    S = np.array([
        [0.60 * np.exp(1j * np.deg2rad(-160)), 0.045 * np.exp(1j * np.deg2rad(16))],
        [2.50 * np.exp(1j * np.deg2rad(30)),   0.50 * np.exp(1j * np.deg2rad(-90))]
    ], dtype=complex)

    Gamma_S = 0.40 * np.exp(1j * np.deg2rad(60))
    Gamma_L = 0.50 * np.exp(1j * np.deg2rad(-45))

    # Công thức giải tích lý thuyết
    gamma_in_expected = S[0, 0] + (S[0, 1] * S[1, 0] * Gamma_L) / (1.0 - S[1, 1] * Gamma_L)
    gamma_out_expected = S[1, 1] + (S[0, 1] * S[1, 0] * Gamma_S) / (1.0 - S[0, 0] * Gamma_S)
    
    delta = (1.0 - S[0, 0] * Gamma_S) * (1.0 - S[1, 1] * Gamma_L) - S[0, 1] * S[1, 0] * Gamma_S * Gamma_L
    transfer_b2_bs_expected = S[1, 0] / delta

    # Kết quả tính từ engine Mason SFG tự động
    res = solve_amplifier_sfg(S, Gamma_S, Gamma_L)

    assert np.isclose(res.gamma_in, gamma_in_expected, atol=1e-6)
    assert np.isclose(res.gamma_out, gamma_out_expected, atol=1e-6)
    assert np.isclose(res.transfer_b2_bs, transfer_b2_bs_expected, atol=1e-6)


def test_mason_unilateral_case():
    """Khi S12 = 0 (unilateral), Gamma_in = S11 và Gamma_out = S22 không phụ thuộc tải/nguồn."""
    from src.core.sfg_mason import solve_amplifier_sfg

    S = np.array([
        [0.5 * np.exp(1j * 0.2), 0.0],
        [3.0 * np.exp(1j * 1.1), 0.4 * np.exp(-1j * 0.5)]
    ], dtype=complex)

    Gamma_S = 0.6 * np.exp(1j * 0.8)
    Gamma_L = 0.7 * np.exp(-1j * 0.3)

    res = solve_amplifier_sfg(S, Gamma_S, Gamma_L)

    assert np.isclose(res.gamma_in, S[0, 0], atol=1e-7)
    assert np.isclose(res.gamma_out, S[1, 1], atol=1e-7)

