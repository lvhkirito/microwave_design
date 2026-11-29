"""
TDD Tests for Mode A Constrained Gain-Noise-VSWR Trade-off Optimization.
Supports both Unilateral and Bilateral models, plus manual (Gamma_S, Gamma_L) evaluation.
"""

import os
import numpy as np
import pytest

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_tradeoff_mode_a_constrained_lna_pozar_12_5():
    """Mode A optimizer must satisfy NF <= F_max and VSWR_in/out <= VSWR_max while maximizing GT."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import optimize_gain_noise_vswr_tradeoff

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse()
    S = ts.s_matrices[0]
    noise = ts.noise_data[0]

    res = optimize_gain_noise_vswr_tradeoff(
        S=S,
        f_min_db=noise.fmin_db,
        gamma_opt=noise.gamma_opt,
        rn=noise.rn,
        max_nf_db=2.0,
        max_vswr_in=2.0,
        max_vswr_out=1.5,
        bilateral=True,
    )

    assert res.feasible is True
    assert res.nf_db <= 2.0 + 1e-3
    assert res.vswr_in <= 2.0 + 1e-3
    assert res.vswr_out <= 1.5 + 1e-3
    assert res.gt_db > 7.5
    assert abs(res.gamma_s) < 1.0
    assert abs(res.gamma_l) < 1.0


def test_tradeoff_mode_a_unilateral_vs_bilateral_mode():
    """Optimizer supports switching between unilateral (S12=0) and bilateral models."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import optimize_gain_noise_vswr_tradeoff

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse()
    idx = int(np.argmin(np.abs(ts.frequencies - 4.0e9)))
    S = ts.s_matrices[idx]
    noise = ts.noise_data[0]  # 4 GHz noise block (Pozar Ex 12.5)

    res_bi = optimize_gain_noise_vswr_tradeoff(
        S=S,
        f_min_db=noise.fmin_db,
        gamma_opt=noise.gamma_opt,
        rn=noise.rn,
        max_nf_db=2.2,
        max_vswr_in=3.5,
        max_vswr_out=1.5,
        bilateral=True,
    )
    res_uni = optimize_gain_noise_vswr_tradeoff(
        S=S,
        f_min_db=noise.fmin_db,
        gamma_opt=noise.gamma_opt,
        rn=noise.rn,
        max_nf_db=2.2,
        max_vswr_in=3.5,
        max_vswr_out=1.5,
        bilateral=False,
    )

    assert res_bi.feasible and res_uni.feasible
    assert res_bi.nf_db <= 2.2 + 1e-3
    assert res_uni.nf_db <= 2.2 + 1e-3
    assert res_bi.vswr_in <= 3.5 + 1e-3
    assert res_bi.gt_db > 8.0
    assert res_uni.gt_db > 8.0

    # Impossible constraint (F <= 1.7 AND VSWR_in <= 1.2) must honestly report feasible=False
    res_infeasible = optimize_gain_noise_vswr_tradeoff(
        S=S,
        f_min_db=noise.fmin_db,
        gamma_opt=noise.gamma_opt,
        rn=noise.rn,
        max_nf_db=1.7,
        max_vswr_in=1.2,
        max_vswr_out=1.2,
        bilateral=True,
    )
    assert res_infeasible.feasible is False


def test_tradeoff_mode_a_conditionally_stable_k_lt_1():
    """
    For K < 1, selected Gamma_S & Gamma_L must remain strictly in stable regions.
    S-parameters: Pozar Ex 12.2 (K = 0.383). Noise parameters are borrowed from Pozar Ex 12.5 purely to
    exercise the stable-region logic of the optimizer (Ex 12.2 provides no noise data).
    """
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.matching import optimize_gain_noise_vswr_tradeoff

    S = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_2.s2p")).parse().s_matrices[0]
    noise = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse().noise_data[0]

    stab = calculate_stability(S)
    assert not stab.is_unconditionally_stable  # K = 0.383 < 1

    res = optimize_gain_noise_vswr_tradeoff(
        S=S,
        f_min_db=noise.fmin_db,
        gamma_opt=noise.gamma_opt,
        rn=noise.rn,
        max_nf_db=3.0,
        max_vswr_in=5.0,
        max_vswr_out=5.0,
        bilateral=True,
    )

    assert res.feasible is True
    assert stab.is_source_stable(res.gamma_s)
    assert stab.is_load_stable(res.gamma_l)
