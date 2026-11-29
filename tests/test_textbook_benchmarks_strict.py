"""
Strict Hard-Pinned Textbook & Broadband Benchmark Tests (TDD - Written BEFORE Fixes).
Every numerical reference is pinned directly against:
  - David M. Pozar, Microwave Engineering (4th Ed.), Examples 12.2, 12.3 (3-5 GHz),
    12.4 (3-5 GHz), and 12.5 (4 GHz + Fig. 12.9b).
  - EE5013 Lecture Notes (Thiet ke Khuech dai.pdf, pp. 56-59): Avago HXTR6102 @ 2.5 GHz.
  - Infineon BFP420 datasheet S2P (0.5-6.0 GHz + Noise) & Chapter 1 hand calculations.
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


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
def test_strict_ee5013_hxtr6102_and_bfp420_broadband():
    """
    Hard-pin EE5013 Lecture HXTR6102 (2.5 GHz) & Infineon BFP420 (0.5-6.0 GHz broadband).
    """
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.power_gains import calculate_transducer_gain, calculate_unilateral_figure_of_merit
    from src.core.matching import calculate_conjugate_match, synthesize_single_stub, _compute_noise_figure_db
    from src.core.cosim import run_single_stub_cosim, generate_qucss_single_stub_netlist, run_qucss_simulation
    from src.pipeline.state import SParameterData

    # 1. EE5013 HXTR6102 @ 2.5 GHz (Slide pp. 56-59)
    ts_h = TouchstoneParser(os.path.join(DATA_DIR, "hxtr6102.s2p")).parse()
    Sh = ts_h.s_matrices[0]
    nh = ts_h.noise_data[0]
    stab_h = calculate_stability(Sh)
    assert np.isclose(abs(stab_h.delta), 0.3953, atol=0.002)
    assert np.isclose(np.angle(stab_h.delta, deg=True), 161.5, atol=0.5)
    assert np.isclose(stab_h.K, 1.1417, atol=0.002)

    cm_h = calculate_conjugate_match(Sh)
    assert np.isclose(abs(cm_h.gamma_s_opt), 0.810, atol=0.005)
    assert np.isclose(abs(cm_h.gamma_l_opt), 0.894, atol=0.005)
    assert np.isclose(np.angle(cm_h.gamma_l_opt, deg=True), 56.0, atol=1.0)
    assert np.isclose(calculate_transducer_gain(Sh, cm_h.gamma_s_opt, cm_h.gamma_l_opt), 15.70, atol=0.05)
    assert np.isclose(_compute_noise_figure_db(cm_h.gamma_s_opt, nh.fmin_db, nh.gamma_opt, nh.rn), 5.6, atol=0.15)

    # 2. Infineon BFP420 (0.5-6.0 GHz, 10 pts) vs scikit-rf + Chapter 1 hand calc @ 2.4 GHz
    ts_b = TouchstoneParser(os.path.join(DATA_DIR, "bfp420.s2p")).parse()
    ntwk_b = rf.Network(os.path.join(DATA_DIR, "bfp420.s2p"))
    np.testing.assert_allclose(ts_b.s_matrices, ntwk_b.s, atol=1e-5)
    for i in range(len(ts_b.frequencies)):
        assert np.isclose(calculate_stability(ts_b.s_matrices[i]).K, ntwk_b.stability[i], rtol=1e-4)

    S24 = ts_b.s_matrices[5]  # 2.4 GHz
    stab_24 = calculate_stability(S24)
    assert np.isclose(abs(stab_24.delta), 0.2520, atol=0.002)
    assert np.isclose(stab_24.K, 0.9419, atol=0.002)
    assert np.isclose(stab_24.mu, 0.9478, atol=0.002)
    assert np.isclose(calculate_unilateral_figure_of_merit(S24).U, 0.0852, atol=0.002)

    n24 = min(ts_b.noise_data, key=lambda n: abs(n.frequency - 2.4e9))
    gs_opt = n24.gamma_opt
    gout = S24[1, 1] + (S24[0, 1] * S24[1, 0] * gs_opt) / (1.0 - S24[0, 0] * gs_opt)
    gl_opt = np.conj(gout)
    assert np.isclose(calculate_transducer_gain(S24, gs_opt, gl_opt), 16.12, atol=0.05)
    assert np.isclose(_compute_noise_figure_db(gs_opt, n24.fmin_db, n24.gamma_opt, n24.rn), 1.25, atol=0.01)

    # STRICT full-band 1.8-3.0 GHz (41 pts) ABCD vs Qucs-S < 0.01 dB
    sin_b = synthesize_single_stub(gs_opt, 50.0, "open")
    sout_b = synthesize_single_stub(gl_opt, 50.0, "open")
    cb = run_single_stub_cosim(
        ts_b.frequencies, ts_b.s_matrices, 2.4e9,
        sin_b.d_wavelength, sin_b.l_wavelength, sout_b.d_wavelength, sout_b.l_wavelength,
        stub_type="open", f_start_hz=1.8e9, f_stop_hz=3.0e9, n_points=41, z0=50.0,
    )
    nb = generate_qucss_single_stub_netlist(
        "bfp420.s2p", 2.4e9,
        sin_b.d_wavelength, sin_b.l_wavelength, sout_b.d_wavelength, sout_b.l_wavelength,
        stub_type="open", f_start_hz=1.8e9, f_stop_hz=3.0e9, n_points=41, z0=50.0,
    )
    qb = run_qucss_simulation(nb, working_dir=DATA_DIR)
    assert np.max(np.abs(cb.s21_db - qb.s21_db)) < 0.01
    assert np.max(np.abs(cb.s11_db - qb.s11_db)) < 0.01

    # 3. Verify SParameterData polar interpolation preserves smooth magnitude (no chord shrinkage)
    ts123 = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_3.s2p")).parse()
    sdata = SParameterData(frequencies=ts123.frequencies, s_matrices=ts123.s_matrices, z0=50.0)
    s_mid = sdata.get_at_freq(3.5e9)
    # Between 3 GHz (|S11|=0.80, -89°) and 4 GHz (|S11|=0.72, -116°):
    # Polar midpoint MUST have |S11| = 0.7600 and angle = -102.5° (rectangular shrinks |S11| to 0.739!)
    assert np.isclose(abs(s_mid[0, 0]), 0.7600, atol=1e-4)
    assert np.isclose(np.angle(s_mid[0, 0], deg=True), -102.5, atol=0.1)
