"""
Strict Hard-Pinned Textbook & Broadband Benchmark Tests (TDD - Written BEFORE Fixes).
Every numerical reference is pinned directly against:
  - David M. Pozar, Microwave Engineering (4th Ed.), Examples 12.2, 12.3 (3-5 GHz),
    12.4 (3-5 GHz), and 12.5 (4 GHz + Fig. 12.9b).
  - Independent engines: scikit-rf & Qucs-S (qucsator_rf).
"""

import os
import shutil
import numpy as np
import pytest
import skrf as rf

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(PROJECT_DIR, "data")


def test_strict_pozar_ex12_2_all_textbook_numbers():
    """Pozar 4th Ed. Example 12.2 (pp. 569-570): Triquint T1G6000528 GaN HEMT @ 1.9 GHz."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_2.s2p")).parse()
    assert len(ts.frequencies) == 1
    assert np.isclose(ts.frequencies[0], 1.9e9, rtol=1e-9)
    assert np.isclose(ts.z0, 50.0)

    S = ts.s_matrices[0]
    # Exact textbook input S-parameters
    assert np.isclose(abs(S[0, 0]), 0.869, atol=1e-4)
    assert np.isclose(np.angle(S[0, 0], deg=True), -159.0, atol=1e-2)
    assert np.isclose(abs(S[0, 1]), 0.031, atol=1e-4)
    assert np.isclose(np.angle(S[0, 1], deg=True), -9.0, atol=1e-2)
    assert np.isclose(abs(S[1, 0]), 4.250, atol=1e-4)
    assert np.isclose(np.angle(S[1, 0], deg=True), 61.0, atol=1e-2)
    assert np.isclose(abs(S[1, 1]), 0.507, atol=1e-4)
    assert np.isclose(np.angle(S[1, 1], deg=True), -117.0, atol=1e-2)

    # Exact textbook solution values
    stab = calculate_stability(S)
    assert np.isclose(abs(stab.delta), 0.336, atol=1e-3)
    assert np.isclose(stab.K, 0.383, atol=1e-3)
    assert np.isclose(stab.mu, 0.678, atol=1e-3)
    assert stab.is_unconditionally_stable is False
    assert np.isclose(abs(stab.CL), 1.59, atol=0.01)
    assert np.isclose(np.angle(stab.CL, deg=True), 132.0, atol=0.6)
    assert np.isclose(stab.RL, 0.915, atol=0.003)
    assert np.isclose(abs(stab.CS), 1.09, atol=0.01)
    assert np.isclose(np.angle(stab.CS, deg=True), 162.0, atol=0.6)
    assert np.isclose(stab.RS, 0.205, atol=0.003)
    assert stab.is_source_stable(0.0j) is True
    assert stab.is_load_stable(0.0j) is True


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
def test_strict_pozar_ex12_3_broadband_3_to_5ghz_and_stability():
    """
    Pozar 4th Ed. Example 12.3 (pp. 573-575): GaAs MESFET over 3-5 GHz.
    Hard-verifies:
      - Exact 3/4/5 GHz S-params & stability table (K = 0.77, 1.19, 1.53).
      - Exact 4 GHz conjugate match, GS/G0/GL/GTmax = 6.20/8.30/2.22/16.71 dB & stubs.
      - STRICT full-band 3.0-5.0 GHz (41 pts) ABCD Co-Sim vs Qucs-S < 0.01 dB (polar interpolation).
      - 1-dB gain bandwidth ≈ 2.5% and verified broadband stability at 3 GHz (K < 1).
    """
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.power_gains import calculate_transducer_gain
    from src.core.matching import calculate_conjugate_match, synthesize_single_stub
    from src.core.cosim import (
        run_single_stub_cosim,
        generate_qucss_single_stub_netlist,
        run_qucss_simulation,
        verify_broadband_stability,
    )

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_3.s2p")).parse()
    np.testing.assert_allclose(ts.frequencies, [3.0e9, 4.0e9, 5.0e9], rtol=1e-9)

    # Exact stability table at 3, 4, 5 GHz (Pozar p. 573)
    expected_stab = [(0.77, 0.592, False), (1.19, 0.487, True), (1.53, 0.418, True)]
    for idx, (k_ref, d_ref, unc_ref) in enumerate(expected_stab):
        st_f = calculate_stability(ts.s_matrices[idx])
        assert np.isclose(st_f.K, k_ref, atol=0.01)
        assert np.isclose(abs(st_f.delta), d_ref, atol=0.002)
        assert st_f.is_unconditionally_stable is unc_ref

    # Exact 4 GHz conjugate match & gain components
    S_4 = ts.s_matrices[1]
    cm = calculate_conjugate_match(S_4)
    assert np.isclose(abs(cm.gamma_s_opt), 0.872, atol=0.002)
    assert np.isclose(np.angle(cm.gamma_s_opt, deg=True), 123.4, atol=0.5)
    assert np.isclose(abs(cm.gamma_l_opt), 0.876, atol=0.002)
    assert np.isclose(np.angle(cm.gamma_l_opt, deg=True), 61.0, atol=0.5)

    gs_db = 10.0 * np.log10(1.0 / (1.0 - abs(cm.gamma_s_opt) ** 2))
    g0_db = 10.0 * np.log10(abs(S_4[1, 0]) ** 2)
    gl_db = 10.0 * np.log10((1.0 - abs(cm.gamma_l_opt) ** 2) / abs(1.0 - S_4[1, 1] * cm.gamma_l_opt) ** 2)
    gt_max_db = calculate_transducer_gain(S_4, cm.gamma_s_opt, cm.gamma_l_opt)
    assert np.isclose(gs_db, 6.20, atol=0.05)
    assert np.isclose(g0_db, 8.30, atol=0.02)
    assert np.isclose(gl_db, 2.22, atol=0.05)
    assert np.isclose(gt_max_db, 16.71, atol=0.03)

    # Exact stub lengths (Pozar p. 574: d1=0.120λ, l1=0.206λ, d2=0.206λ, l2=0.206λ)
    sin = synthesize_single_stub(cm.gamma_s_opt, z0=50.0, stub_type="open")
    sout = synthesize_single_stub(cm.gamma_l_opt, z0=50.0, stub_type="open")
    assert np.isclose(sin.d_wavelength, 0.120, atol=0.002)
    assert np.isclose(sin.l_wavelength, 0.206, atol=0.002)
    assert np.isclose(sout.d_wavelength, 0.206, atol=0.002)
    assert np.isclose(sout.l_wavelength, 0.206, atol=0.002)

    # STRICT full-band 3-5 GHz (41 pts) ABCD vs Qucs-S match (< 0.01 dB EVERYWHERE!)
    cosim = run_single_stub_cosim(
        ts.frequencies, ts.s_matrices, 4.0e9,
        sin.d_wavelength, sin.l_wavelength, sout.d_wavelength, sout.l_wavelength,
        stub_type="open", f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=41, z0=50.0,
    )
    net = generate_qucss_single_stub_netlist(
        "pozar_ex12_3.s2p", 4.0e9,
        sin.d_wavelength, sin.l_wavelength, sout.d_wavelength, sout.l_wavelength,
        stub_type="open", f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=41, z0=50.0,
    )
    qres = run_qucss_simulation(net, working_dir=DATA_DIR)
    assert np.max(np.abs(cosim.s21_db - qres.s21_db)) < 0.01
    assert np.max(np.abs(cosim.s11_db - qres.s11_db)) < 0.01
    assert np.max(np.abs(cosim.s22_db - qres.s22_db)) < 0.01

    # 1-dB gain bandwidth ≈ 2.5% (Pozar p. 575)
    cosim_fine = run_single_stub_cosim(
        ts.frequencies, ts.s_matrices, 4.0e9,
        sin.d_wavelength, sin.l_wavelength, sout.d_wavelength, sout.l_wavelength,
        stub_type="open", f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=401, z0=50.0,
    )
    idx_4 = 200
    in_1db = cosim_fine.frequencies[cosim_fine.s21_db >= cosim_fine.s21_db[idx_4] - 1.0]
    bw_1db_pct = 100.0 * (in_1db[-1] - in_1db[0]) / 4.0e9
    assert 2.0 <= bw_1db_pct <= 3.0

    # Broadband stability verification (including 3 GHz where K = 0.77 < 1)
    bb_stab = verify_broadband_stability(cosim_fine)
    assert bb_stab["is_stable"] is True
    assert bb_stab["max_s11_mag"] < 1.0
    assert bb_stab["max_s22_mag"] < 1.0


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
def test_strict_pozar_ex12_4_broadband_3_to_5ghz_11db_design():
    """
    Pozar 4th Ed. Example 12.4 (pp. 577-579): Unilateral FET over 3-5 GHz (Specified 11 dB gain).
    Hard-verifies:
      - Exact 3/4/5 GHz unilateral S-matrix.
      - Exact 4 GHz max gains & constant-gain circles (GS=3,2 dB; GL=1,0 dB).
      - Specified 11 dB design point (Gamma_S = 0.333∠120°, Gamma_L = 0.217∠70°):
        Gain ≈ 11 dB, Input RL ≈ 5 dB, ±1 dB BW ≈ 25%.
      - STRICT full-band 3.0-5.0 GHz (41 pts) ABCD Co-Sim vs Qucs-S < 0.01 dB.
    """
    from src.io.s2p_parser import TouchstoneParser
    from src.core.power_gains import calculate_unilateral_gains
    from src.core.circles import calculate_unilateral_gain_circles
    from src.core.matching import synthesize_single_stub
    from src.core.cosim import (
        run_single_stub_cosim,
        generate_qucss_single_stub_netlist,
        run_qucss_simulation,
    )

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_4.s2p")).parse()
    np.testing.assert_allclose(ts.frequencies, [3.0e9, 4.0e9, 5.0e9], rtol=1e-9)
    assert np.allclose(ts.s_matrices[:, 0, 1], 0.0, atol=1e-12)

    S_4 = ts.s_matrices[1]
    ug = calculate_unilateral_gains(S_4)
    assert np.isclose(ug.G0_db, 7.959, atol=0.01)
    assert np.isclose(ug.GS_max_db, 3.590, atol=0.01)
    assert np.isclose(ug.GL_max_db, 1.938, atol=0.01)
    assert np.isclose(ug.GTU_max_db, 13.487, atol=0.01)

    c_s2 = calculate_unilateral_gain_circles(S_4[0, 0], 2.0, ug.GS_max_db)
    c_l1 = calculate_unilateral_gain_circles(S_4[1, 1], 1.0, ug.GL_max_db)
    # Pozar p. 579 minimum-mismatch points along 120° and 70° radial lines
    gs_124 = (abs(c_s2.center) - c_s2.radius) * np.exp(1j * np.angle(c_s2.center))
    gl_124 = (abs(c_l1.center) - c_l1.radius) * np.exp(1j * np.angle(c_l1.center))
    assert np.isclose(abs(gs_124), 0.333, atol=0.005)
    assert np.isclose(abs(gl_124), 0.217, atol=0.005)

    sin = synthesize_single_stub(gs_124, z0=50.0, stub_type="open")
    sout = synthesize_single_stub(gl_124, z0=50.0, stub_type="open")

    cosim = run_single_stub_cosim(
        ts.frequencies, ts.s_matrices, 4.0e9,
        sin.d_wavelength, sin.l_wavelength, sout.d_wavelength, sout.l_wavelength,
        stub_type="open", f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=41, z0=50.0,
    )
    net = generate_qucss_single_stub_netlist(
        "pozar_ex12_4.s2p", 4.0e9,
        sin.d_wavelength, sin.l_wavelength, sout.d_wavelength, sout.l_wavelength,
        stub_type="open", f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=41, z0=50.0,
    )
    qres = run_qucss_simulation(net, working_dir=DATA_DIR)

    # Full-band 3-5 GHz match vs Qucs-S < 0.01 dB
    assert np.max(np.abs(cosim.s21_db - qres.s21_db)) < 0.01
    assert np.max(np.abs(cosim.s11_db - qres.s11_db)) < 0.01

    # Textbook performance at 4 GHz & ±1 dB BW ≈ 25%
    idx_4 = 20
    assert np.isclose(cosim.s21_db[idx_4], 10.96, atol=0.08)
    assert 4.5 <= -cosim.s11_db[idx_4] <= 5.6
    in_pm1 = cosim.frequencies[np.abs(cosim.s21_db - 11.0) <= 1.0]
    bw_pm1_pct = 100.0 * (in_pm1[-1] - in_pm1[0]) / 4.0e9
    assert 20.0 <= bw_pm1_pct <= 30.0


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
def test_strict_pozar_ex12_5_lna_and_fig12_9b_stubs():
    """Pozar 4th Ed. Example 12.5 (pp. 581-583 + Fig. 12.9b): LNA @ 4 GHz."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.power_gains import (
        calculate_transducer_gain,
        calculate_unilateral_transducer_gain,
        calculate_unilateral_figure_of_merit,
    )
    from src.core.circles import calculate_noise_circle
    from src.core.matching import synthesize_single_stub, _compute_noise_figure_db
    from src.core.cosim import (
        run_single_stub_cosim,
        generate_qucss_single_stub_netlist,
        run_qucss_simulation,
    )

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse()
    S = ts.s_matrices[0]
    n = ts.noise_data[0]

    stab = calculate_stability(S)
    assert np.isclose(stab.K, 2.78, atol=0.02)
    assert np.isclose(abs(stab.delta), 0.37, atol=0.01)

    u = calculate_unilateral_figure_of_merit(S)
    assert np.isclose(u.U, 0.059, atol=0.002)
    assert np.isclose(u.lower_bound_db, -0.50, atol=0.02)
    assert np.isclose(u.upper_bound_db, 0.53, atol=0.02)

    nc = calculate_noise_circle(2.0, n.fmin_db, n.gamma_opt, n.rn)
    # Exact analytical N = (10^0.2 - 10^0.16)/(4*0.4)*|1+0.62∠100°|^2 = 0.10189
    # (Pozar p. 582 truncated 10^0.2 = 1.5849 -> 1.58 giving 0.0986)
    assert np.isclose(nc.N, 0.10189, atol=1e-4)
    assert np.isclose(abs(nc.center), 0.5627, atol=0.002)
    assert np.isclose(nc.radius, 0.2454, atol=0.002)
    # Every point on the noise circle must yield exact F = 2.000 dB
    for ang in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        gs_c = nc.center + nc.radius * np.exp(1j * ang)
        assert np.isclose(_compute_noise_figure_db(gs_c, n.fmin_db, n.gamma_opt, n.rn), 2.0, atol=1e-4)

    # Textbook chosen design point (Pozar p. 582)
    gs = 0.53 * np.exp(1j * np.deg2rad(75.0))
    gl = np.conj(S[1, 1])  # 0.50 ∠ 60°
    assert np.isclose(_compute_noise_figure_db(gs, n.fmin_db, n.gamma_opt, n.rn), 2.00, atol=0.03)
    assert np.isclose(calculate_unilateral_transducer_gain(S, gs, gl), 8.53, atol=0.03)
    assert np.isclose(calculate_transducer_gain(S, gs, gl), 8.36, atol=0.03)

    # Exact Fig 12.9b open-stub dimensions: d1=0.226λ, l1=0.144λ, d2=0.250λ, l2=0.136λ
    sin = synthesize_single_stub(gs, z0=50.0, stub_type="open")
    sout = synthesize_single_stub(gl, z0=50.0, stub_type="open")
    assert np.isclose(sin.d_wavelength, 0.226, atol=0.002)
    assert np.isclose(sin.l_wavelength, 0.144, atol=0.002)
    assert np.isclose(sout.d_wavelength, 0.250, atol=0.002)
    assert np.isclose(sout.l_wavelength, 0.136, atol=0.002)

    cosim = run_single_stub_cosim(
        ts.frequencies, ts.s_matrices, 4.0e9,
        sin.d_wavelength, sin.l_wavelength, sout.d_wavelength, sout.l_wavelength,
        stub_type="open", f_start_hz=3.5e9, f_stop_hz=4.5e9, n_points=11, z0=50.0,
    )
    net = generate_qucss_single_stub_netlist(
        "pozar_ex12_5.s2p", 4.0e9,
        sin.d_wavelength, sin.l_wavelength, sout.d_wavelength, sout.l_wavelength,
        stub_type="open", f_start_hz=3.5e9, f_stop_hz=4.5e9, n_points=11, z0=50.0,
    )
    qres = run_qucss_simulation(net, working_dir=DATA_DIR)
    assert np.isclose(cosim.s21_db[5], 8.36, atol=0.03)
    assert np.isclose(qres.s21_db[5], cosim.s21_db[5], atol=0.01)


def test_polar_interpolation_pozar_ex12_3_no_chord_shrinkage():
    """SParameterData polar interpolation preserves smooth magnitude (no chord shrinkage)."""
    from src.io.s2p_parser import TouchstoneParser
    from src.pipeline.state import SParameterData

    ts123 = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_3.s2p")).parse()
    sdata = SParameterData(frequencies=ts123.frequencies, s_matrices=ts123.s_matrices, z0=50.0)
    s_mid = sdata.get_at_freq(3.5e9)
    # Between 3 GHz (|S11|=0.80, -89°) and 4 GHz (|S11|=0.72, -116°):
    # Polar midpoint MUST have |S11| = 0.7600 and angle = -102.5° (rectangular shrinks |S11| to 0.739!)
    assert np.isclose(abs(s_mid[0, 0]), 0.7600, atol=1e-4)
    assert np.isclose(np.angle(s_mid[0, 0], deg=True), -102.5, atol=0.1)


def test_specified_gain_design_pozar_ex12_4():
    """
    Pozar 4th Ed. Example 12.4 (pp. 577-579):
    Specified Gain G_target = 11.0 dB at 4.0 GHz must produce feasible (GS, GL) allocations
    including (GS=2.0 dB, GL=1.0 dB) with minimum-mismatch Gamma_S = 0.333∠120°, Gamma_L = 0.217∠70°,
    Input Return Loss ~ 5 dB, and ±1 dB BW ~ 25%.
    """
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import design_for_specified_gain
    from src.pipeline.dag_engine import execute_core_dag
    from src.core.cosim import calculate_cosim_bandwidth_and_rl

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_4.s2p")).parse()
    S_4 = ts.s_matrices[1]

    cands = design_for_specified_gain(S_4, target_gain_db=11.0, bilateral=False)
    assert len(cands) >= 2
    assert all(c.feasible for c in cands)

    # Must include the textbook (GS=2.0 dB, GL=1.0 dB) allocation
    match_2_1 = [c for c in cands if np.isclose(c.gs_db, 2.0, atol=0.15) and np.isclose(c.gl_db, 1.0, atol=0.15)]
    assert len(match_2_1) >= 1
    p = match_2_1[0]
    assert np.isclose(abs(p.gamma_s), 0.333, atol=0.01)
    assert np.isclose(np.angle(p.gamma_s, deg=True), 120.0, atol=1.0)
    assert np.isclose(abs(p.gamma_l), 0.217, atol=0.01)
    assert np.isclose(np.angle(p.gamma_l, deg=True), 70.0, atol=1.0)
    assert np.isclose(p.gtu_db, 11.0, atol=0.08)

    # Full DAG run in 'specified_gain' mode
    st = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_4.s2p"),
        target_freq_hz=4.0e9,
        design_mode="specified_gain",
        target_gain_db=11.0,
        bilateral=False,
        matching_type="single_stub",
        stub_type="open",
        run_cosim=True,
        cosim_span_ratio=0.25,
        cosim_points=41,
    )
    metrics = calculate_cosim_bandwidth_and_rl(st.co_simulation, 4.0e9)
    assert 4.5 <= metrics["rl_in_db"] <= 5.6
    assert 20.0 <= metrics["bw_pm1db_pct"] <= 30.0


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
def test_unilateral_design_preserves_true_bilateral_simulation_pozar_12_5():
    """
    Pozar 4th Ed. Example 12.5 (pp. 581-583):
    When designing under Unilateral assumption (bilateral=False, S12=0 for circles & matching),
    the physical device still has S12 != 0:
      - U must stay 0.059 (NOT zeroed to 0!)
      - Design gives GTU ~ 8.53 dB at F <= 2.0 dB
      - Real Co-Sim (ABCD & Qucs-S) on actual S-matrix must yield GT ~ 8.36 dB (NOT 8.53 dB!).
    """
    from src.pipeline.dag_engine import execute_core_dag
    from src.core.cosim import generate_qucss_single_stub_netlist, run_qucss_simulation

    st = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_5.s2p"),
        target_freq_hz=4.0e9,
        design_mode="tradeoff",
        bilateral=False,
        max_nf_db=2.0,
        max_vswr_in=5.0,
        max_vswr_out=5.0,
        matching_type="single_stub",
        stub_type="open",
        run_cosim=True,
        cosim_points=11,
    )

    # 1. U metric on physical device must remain 0.059
    assert np.isclose(st.sfg_breakdown["unilateral"]["u"], 0.059, atol=0.002)
    # 2. Design GTU ~ 8.53 dB while physical GT ~ 8.36 dB
    assert np.isclose(st.sfg_breakdown["gains"]["gtu_db"], 8.53, atol=0.08)
    assert np.isclose(st.sfg_breakdown["gains"]["gt_db"], 8.36, atol=0.10)
    assert abs(st.sfg_breakdown["gains"]["gt_db"] - st.sfg_breakdown["gains"]["gtu_db"]) > 0.08

    # 3. Co-Sim ABCD & Qucs-S run on REAL device S-matrix -> ~ 8.36 dB
    idx_4 = int(np.argmin(np.abs(st.co_simulation.frequencies - 4.0e9)))
    assert np.isclose(st.co_simulation.s21_db[idx_4], st.sfg_breakdown["gains"]["gt_db"], atol=0.05)

    net = generate_qucss_single_stub_netlist(
        "pozar_ex12_5.s2p", 4.0e9,
        st.input_matching.stub_result.d_wavelength, st.input_matching.stub_result.l_wavelength,
        st.output_matching.stub_result.d_wavelength, st.output_matching.stub_result.l_wavelength,
        stub_type="open", f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=11, z0=50.0,
    )
    qres = run_qucss_simulation(net, working_dir=DATA_DIR)
    assert np.isclose(qres.s21_db[5], st.co_simulation.s21_db[idx_4], atol=0.02)


def test_broadband_metrics_return_loss_and_bandwidth_pozar_12_3():
    """Verify calculate_cosim_bandwidth_and_rl reports BW_1dB ~ 2.5% on Pozar Ex 12.3."""
    from src.pipeline.dag_engine import execute_core_dag
    from src.core.cosim import calculate_cosim_bandwidth_and_rl

    st = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_3.s2p"),
        target_freq_hz=4.0e9,
        design_mode="conjugate",
        matching_type="single_stub",
        stub_type="open",
        run_cosim=True,
        cosim_span_ratio=0.25,
        cosim_points=401,
    )
    m = calculate_cosim_bandwidth_and_rl(st.co_simulation, 4.0e9)
    assert m["rl_in_db"] > 25.0
    assert m["rl_out_db"] > 25.0
    assert 2.0 <= m["bw_1db_pct"] <= 3.0


def test_rfdevice_from_manual_table_multifreq_and_rn_ohm():
    """Verify RFDevice.from_manual_table supports multi-frequency tables (3, 4, 5 GHz) and RN in Ohms."""
    from src.core.device import RFDevice

    rows = [
        {"freq_ghz": 3.0, "s11_a": 0.80, "s11_b": -89.0, "s21_a": 2.86, "s21_b": 99.0, "s12_a": 0.03, "s12_b": 56.0, "s22_a": 0.76, "s22_b": -41.0},
        {"freq_ghz": 4.0, "s11_a": 0.72, "s11_b": -116.0, "s21_a": 2.60, "s21_b": 76.0, "s12_a": 0.03, "s12_b": 57.0, "s22_a": 0.73, "s22_b": -54.0},
        {"freq_ghz": 5.0, "s11_a": 0.66, "s11_b": -142.0, "s21_a": 2.39, "s21_b": 54.0, "s12_a": 0.03, "s12_b": 62.0, "s22_a": 0.72, "s22_b": -68.0},
    ]
    noise_rows = [
        {"freq_ghz": 4.0, "fmin_db": 1.6, "gopt_mag": 0.62, "gopt_ang": 100.0, "rn_val": 20.0},
    ]
    dev = RFDevice.from_manual_table(
        rows=rows, z0=50.0, format_type="MA",
        noise_rows=noise_rows, rn_is_ohms=True, name="Manual Multi-Freq",
    )
    assert len(dev.frequencies) == 3
    np.testing.assert_allclose(dev.frequencies, [3.0e9, 4.0e9, 5.0e9])
    assert dev.has_noise is True
    assert np.isclose(dev.get_noise_at_freq(4.0e9).rn, 0.40, atol=1e-6)


def test_smith_single_and_dual_modes_with_zoom():
    """Verify both Single (Pozar unified) & Dual Smith plots support Zoom In/Out (0.5x to 5.0x) and focus."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.circles import calculate_unilateral_gain_circles, calculate_noise_circle
    from src.core.power_gains import calculate_unilateral_gains
    from src.viz.plotters import create_single_smith_chart_figure, create_dual_smith_chart_figure

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse()
    S = ts.s_matrices[0]
    n = ts.noise_data[0]
    ug = calculate_unilateral_gains(S)
    stab = calculate_stability(S)

    gs_circs = [(calculate_unilateral_gain_circles(S[0, 0], g, ug.GS_max_db), f"GS={g:.1f} dB") for g in (1.0, 1.5, 1.7)]
    gl_circs = [(calculate_unilateral_gain_circles(S[1, 1], 1.0, ug.GL_max_db), "GL=1.0 dB")]
    nf_circs = [(calculate_noise_circle(2.0, n.fmin_db, n.gamma_opt, n.rn), "F=2.00 dB")]
    gs_pt = 0.53 * np.exp(1j * np.deg2rad(75.0))
    gl_pt = np.conj(S[1, 1])

    # 1. Single unified Pozar-style Smith chart with Zoom Out (0.6x) & Zoom In (3.0x around GS)
    fig_out = create_single_smith_chart_figure(
        stab=stab, source_gain_circles=gs_circs, load_gain_circles=gl_circs,
        noise_circles=nf_circs, gamma_s_chosen=gs_pt, gamma_l_chosen=gl_pt,
        gamma_opt=n.gamma_opt, zoom_level=0.6, zoom_center=0.0j,
    )
    ax_out = fig_out.axes[0]
    assert (ax_out.get_xlim()[1] - ax_out.get_xlim()[0]) > 2.5
    plt.close(fig_out)

    fig_in = create_single_smith_chart_figure(
        stab=stab, source_gain_circles=gs_circs, load_gain_circles=gl_circs,
        noise_circles=nf_circs, gamma_s_chosen=gs_pt, gamma_l_chosen=gl_pt,
        gamma_opt=n.gamma_opt, zoom_level=3.0, zoom_center=gs_pt,
    )
    ax_in = fig_in.axes[0]
    assert (ax_in.get_xlim()[1] - ax_in.get_xlim()[0]) < 1.0
    plt.close(fig_in)

    # 2. Dual Smith chart with Zoom In (2.5x)
    fig_dual = create_dual_smith_chart_figure(
        stab=stab, source_gain_circles=gs_circs, load_gain_circles=gl_circs,
        noise_circles=nf_circs, gamma_s_chosen=gs_pt, gamma_l_chosen=gl_pt,
        gamma_opt=n.gamma_opt, zoom_level=2.5, zoom_center_s=gs_pt, zoom_center_l=gl_pt,
    )
    assert len(fig_dual.axes) == 2
    plt.close(fig_dual)


def test_smith_leader_lines_no_label_overlap():
    """
    TDD Test: Smith chart labels for circles and key points must use leader lines (Annotation + arrow_patch)
    and auto-route to non-overlapping positions so no two callout boxes overlap after canvas draw.
    Covers the exact dense Pozar Ex 12.4 Specified-Gain scenario from the user bug report.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.text import Annotation
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.circles import calculate_unilateral_gain_circles, calculate_vswr_circle
    from src.core.power_gains import calculate_unilateral_gains
    from src.core.matching import design_for_specified_gain
    from src.viz.plotters import create_single_smith_chart_figure, create_dual_smith_chart_figure

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_4.s2p")).parse()
    S = ts.s_matrices[1]  # 4.0 GHz
    ug = calculate_unilateral_gains(S)
    stab = calculate_stability(S)
    sg_list = design_for_specified_gain(S, target_gain_db=11.0, bilateral=False)
    picked = sg_list[0]

    gs_circs = [(calculate_unilateral_gain_circles(S[0, 0], g, ug.GS_max_db), f"GS={g:.1f} dB") for g in (2.0, 3.0)]
    gl_circs = [(calculate_unilateral_gain_circles(S[1, 1], g, ug.GL_max_db), f"GL={g:.1f} dB") for g in (0.0, 1.0)]
    vswr_in = [(calculate_vswr_circle(S, v, plane="source", fixed_gamma=picked.gamma_l, bilateral=False), f"VSWR_in={v:.2f}") for v in (1.5, 2.0)]
    vswr_out = [(calculate_vswr_circle(S, v, plane="load", fixed_gamma=picked.gamma_s, bilateral=False), f"VSWR_out={v:.2f}") for v in (1.5, 2.0)]
    cand_s = [(c.gamma_s, f"#{i+1}") for i, c in enumerate(sg_list)]
    cand_l = [(c.gamma_l, f"#{i+1}") for i, c in enumerate(sg_list)]

    def _assert_clean_callouts(fig):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        for ax in fig.axes:
            annots = [c for c in ax.get_children() if isinstance(c, Annotation) and c.get_visible() and c.get_text().strip()]
            # Must use leader lines via Annotation (at least for circle & point callouts)
            arrow_annots = [a for a in annots if a.arrow_patch is not None]
            assert len(arrow_annots) >= 4, f"Expected leader-line annotations with arrows, got {len(arrow_annots)}"
            bboxes = [
                (a.get_bbox_patch() or a).get_window_extent(renderer=renderer)
                for a in arrow_annots
            ]
            overlaps = []
            for i in range(len(bboxes)):
                for j in range(i + 1, len(bboxes)):
                    bi, bj = bboxes[i], bboxes[j]
                    # Compute pixel intersection area of actual callout text boxes; 1px stroke tolerance
                    ix = max(0.0, min(bi.x1, bj.x1) - max(bi.x0, bj.x0) - 2.0)
                    iy = max(0.0, min(bi.y1, bj.y1) - max(bi.y0, bj.y0) - 2.0)
                    if ix * iy > 4.0:
                        overlaps.append((arrow_annots[i].get_text(), arrow_annots[j].get_text(), ix * iy))
            assert not overlaps, f"Callout boxes overlapped on Smith chart: {overlaps}"

    fig_single = create_single_smith_chart_figure(
        stab=stab,
        source_gain_circles=gs_circs,
        load_gain_circles=gl_circs,
        source_vswr_circles=vswr_in,
        load_vswr_circles=vswr_out,
        gamma_s_chosen=picked.gamma_s,
        gamma_l_chosen=picked.gamma_l,
        gamma_ms=np.conj(S[0, 0]),
        gamma_ml=np.conj(S[1, 1]),
        candidate_points_s=cand_s,
        candidate_points_l=cand_l,
    )
    _assert_clean_callouts(fig_single)
    plt.close(fig_single)

    fig_dual = create_dual_smith_chart_figure(
        stab=stab,
        source_gain_circles=gs_circs,
        load_gain_circles=gl_circs,
        source_vswr_circles=vswr_in,
        load_vswr_circles=vswr_out,
        gamma_s_chosen=picked.gamma_s,
        gamma_l_chosen=picked.gamma_l,
        gamma_ms=np.conj(S[0, 0]),
        gamma_ml=np.conj(S[1, 1]),
        candidate_points_s=cand_s,
        candidate_points_l=cand_l,
    )
    _assert_clean_callouts(fig_dual)
    plt.close(fig_dual)


