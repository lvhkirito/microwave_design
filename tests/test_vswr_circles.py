"""
TDD Tests for Constant VSWR Circles and Input/Output Mismatch VSWR.
Reference: Guillermo Gonzalez, Microwave Transistor Amplifiers (2nd Ed.), Section 3.8 (pp. 262-268).
"""

import numpy as np
import pytest


def test_vswr_from_gamma_and_conjugate_match():
    """Verify exact VSWR = 1.0 at conjugate match and analytical mismatch value."""
    from src.core.circles import calculate_vswr_from_gamma, calculate_input_output_vswr

    # 1. Scalar reflection mismatch
    assert np.isclose(calculate_vswr_from_gamma(0.0), 1.0, atol=1e-9)
    assert np.isclose(calculate_vswr_from_gamma(1.0 / 3.0), 2.0, atol=1e-9)

    # 2. Bilateral 2-port at conjugate match -> VSWR_in = 1.0, VSWR_out = 1.0
    S = np.array([
        [0.75 * np.exp(-1j * np.radians(120)), 0.04 * np.exp(1j * np.radians(50))],
        [2.50 * np.exp(1j * np.radians(80)), 0.60 * np.exp(-1j * np.radians(100))]
    ], dtype=complex)

    from src.core.matching import calculate_conjugate_match
    cm = calculate_conjugate_match(S)
    vswr_in, vswr_out = calculate_input_output_vswr(S, cm.gamma_s_opt, cm.gamma_l_opt)
    assert np.isclose(vswr_in, 1.0, atol=1e-4)
    assert np.isclose(vswr_out, 1.0, atol=1e-4)


def test_constant_vswr_circle_on_contour_invariance():
    """Every point on a Constant VSWR circle must yield the exact target VSWR."""
    from src.core.circles import calculate_vswr_circle, calculate_input_output_vswr

    S = np.array([
        [0.60 * np.exp(-1j * np.radians(60)), 0.05 * np.exp(1j * np.radians(26))],
        [1.90 * np.exp(1j * np.radians(100)), 0.50 * np.exp(-1j * np.radians(60))]
    ], dtype=complex)

    gamma_l_fixed = 0.45 * np.exp(1j * np.radians(65))
    target_vswr_in = 1.5
    circ_in = calculate_vswr_circle(S, target_vswr=target_vswr_in, plane="source", fixed_gamma=gamma_l_fixed)

    # Sample 12 points around the circle
    for angle in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        gs = circ_in.center + circ_in.radius * np.exp(1j * angle)
        v_in, _ = calculate_input_output_vswr(S, gs, gamma_l_fixed)
        assert np.isclose(v_in, target_vswr_in, atol=1e-3)

    # Test load plane symmetry
    gamma_s_fixed = 0.50 * np.exp(1j * np.radians(110))
    target_vswr_out = 1.8
    circ_out = calculate_vswr_circle(S, target_vswr=target_vswr_out, plane="load", fixed_gamma=gamma_s_fixed)

    for angle in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        gl = circ_out.center + circ_out.radius * np.exp(1j * angle)
        _, v_out = calculate_input_output_vswr(S, gamma_s_fixed, gl)
        assert np.isclose(v_out, target_vswr_out, atol=1e-3)


def test_constant_vswr_circle_unilateral_limit():
    """When S12 = 0, input VSWR circle reduces to S11* center limit at VSWR=1."""
    from src.core.circles import calculate_vswr_circle

    S_uni = np.array([
        [0.6 * np.exp(-1j * np.radians(160)), 0.0],
        [2.5 * np.exp(1j * np.radians(30)), 0.5 * np.exp(-1j * np.radians(90))]
    ], dtype=complex)

    circ_1 = calculate_vswr_circle(S_uni, target_vswr=1.0, plane="source", fixed_gamma=0.0j)
    assert np.isclose(circ_1.center, np.conj(S_uni[0, 0]), atol=1e-6)
    assert np.isclose(circ_1.radius, 0.0, atol=1e-6)
