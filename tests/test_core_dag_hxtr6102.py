"""
TDD Tests for Unified Core Dataflow DAG Pipeline & HXTR6102 Benchmark.
Verifies immutable DesignState, frequency interpolation, manual override, and DAG execution.
"""

import os
import numpy as np
import pytest

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_dag_pipeline_hxtr6102_conjugate_and_tradeoff():
    """HXTR6102 at 2.5 GHz must match EE5013 Lecture canonical results across DAG pipeline."""
    from src.pipeline.dag_engine import execute_core_dag

    s2p_path = os.path.join(DATA_DIR, "hxtr6102.s2p")

    # 1. Conjugate Match mode
    state_cm = execute_core_dag(
        s2p_path=s2p_path,
        target_freq_hz=2.5e9,
        design_mode="conjugate",
        matching_type="single_stub",
        stub_type="open",
        run_cosim=True,
    )
    assert state_cm.stability.is_unconditionally_stable is True
    assert np.isclose(state_cm.stability.K, 1.142, atol=0.01)
    assert np.isclose(state_cm.achieved_gt_db, 15.70, atol=0.5)
    assert state_cm.co_simulation is not None

    # 2. Mode A Constrained Trade-off (Gain - Noise - VSWR)
    state_lna = execute_core_dag(
        s2p_path=s2p_path,
        target_freq_hz=2.5e9,
        design_mode="tradeoff",
        max_nf_db=2.2,
        max_vswr_in=3.5,
        max_vswr_out=1.5,
        bilateral=True,
        matching_type="single_stub",
        stub_type="short",
        run_cosim=True,
    )
    assert state_lna.tradeoff_feasible is True
    assert state_lna.achieved_nf_db <= 2.2 + 1e-3
    assert state_lna.vswr_in <= 3.5 + 1e-3
    assert state_lna.vswr_out <= 1.5 + 1e-3
    assert state_lna.input_matching.topology == "shunt_short_stub"
    assert state_lna.co_simulation is not None


def test_dag_pipeline_manual_gamma_override():
    """User manual (Gamma_S, Gamma_L) selection must flow cleanly into Matching and Co-Sim."""
    from src.pipeline.dag_engine import execute_core_dag

    s2p_path = os.path.join(DATA_DIR, "pozar_ex12_5.s2p")
    gs_manual = 0.50 * np.exp(1j * np.radians(110))
    gl_manual = 0.59 * np.exp(1j * np.radians(72))

    state = execute_core_dag(
        s2p_path=s2p_path,
        target_freq_hz=4.0e9,
        design_mode="manual",
        manual_gamma_s=gs_manual,
        manual_gamma_l=gl_manual,
        matching_type="single_stub",
        stub_type="open",
        run_cosim=True,
    )
    assert np.isclose(state.chosen_gamma_s, gs_manual, atol=1e-6)
    assert np.isclose(state.chosen_gamma_l, gl_manual, atol=1e-6)
    assert state.sfg_breakdown is not None
    assert state.input_matching is not None
    assert state.co_simulation is not None


def test_state_frequency_interpolation():
    """SParameterData and NoiseParameters must interpolate smoothly between frequency points."""
    from src.io.s2p_parser import TouchstoneParser
    from src.pipeline.state import SParameterData

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_3.s2p")).parse()
    s_data = SParameterData(frequencies=ts.frequencies, s_matrices=np.array(ts.s_matrices), z0=ts.z0)

    # Interpolate at 3.5 GHz (halfway between 3.0 GHz and 4.0 GHz) using polar RF interpolation
    s_interp = s_data.get_at_freq(3.5e9)
    s_3 = ts.s_matrices[0]
    s_4 = ts.s_matrices[1]
    assert not np.allclose(s_interp, s_3)
    assert not np.allclose(s_interp, s_4)
    # Polar midpoint preserves magnitude & unwrapped phase smoothly
    expected_polar = np.zeros((2, 2), dtype=complex)
    for r in range(2):
        for c in range(2):
            m_mid = 0.5 * (abs(s_3[r, c]) + abs(s_4[r, c]))
            angs = np.unwrap([np.angle(s_3[r, c]), np.angle(s_4[r, c])])
            expected_polar[r, c] = m_mid * np.exp(1j * 0.5 * (angs[0] + angs[1]))
    assert np.allclose(s_interp, expected_polar, atol=1e-12)
