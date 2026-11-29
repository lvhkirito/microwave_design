"""
TDD Tests for ABCD Closed-Loop Circuit Co-Simulation (Single-Stub Open/Short & L-Section)
and Real Qucs-S (qucsator_rf) Single-Stub Cross-Verification.
Ground Truth: Pozar Example 12.3, scikit-rf, and Qucsator RF simulator.
"""

import os
import shutil
import numpy as np
import pytest
import skrf as rf

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_abcd_s_conversion_roundtrip_and_skrf_match():
    """Pure ABCD <-> S conversion must match scikit-rf to < 1e-12."""
    from src.core.cosim import s_to_abcd, abcd_to_s

    ntwk = rf.Network(os.path.join(DATA_DIR, "pozar_ex12_3.s2p"))
    S = ntwk.s[1]

    abcd_pure = s_to_abcd(S, z0=50.0)
    s_back = abcd_to_s(abcd_pure, z0=50.0)
    assert np.allclose(s_back, S, atol=1e-12)

    # Compare against scikit-rf A-matrix
    assert np.allclose(abcd_pure, ntwk.a[1], atol=1e-10)


@pytest.mark.parametrize("stub_type", ["open", "short"])
def test_cosim_single_stub_open_and_short_pozar_12_3(stub_type):
    """Both open and short single-stub networks must achieve GT=16.7 dB & RL < -25 dB at 4 GHz."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import calculate_conjugate_match, synthesize_single_stub
    from src.core.cosim import run_single_stub_cosim

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_3.s2p")).parse()
    S_4 = ts.s_matrices[1]  # 4.0 GHz

    cm = calculate_conjugate_match(S_4)
    stub_in = synthesize_single_stub(cm.gamma_s_opt, z0=50.0, stub_type=stub_type)
    stub_out = synthesize_single_stub(cm.gamma_l_opt, z0=50.0, stub_type=stub_type)

    cosim = run_single_stub_cosim(
        frequencies=ts.frequencies,
        s_matrices=ts.s_matrices,
        f0_hz=4.0e9,
        in_d_lambda=stub_in.d_wavelength,
        in_l_lambda=stub_in.l_wavelength,
        out_d_lambda=stub_out.d_wavelength,
        out_l_lambda=stub_out.l_wavelength,
        stub_type=stub_type,
        f_start_hz=3.0e9,
        f_stop_hz=5.0e9,
        n_points=101,
        z0=50.0,
    )

    idx_4g = int(np.argmin(np.abs(cosim.frequencies - 4.0e9)))
    assert np.isclose(cosim.s21_db[idx_4g], 16.71, atol=0.15)
    assert cosim.s11_db[idx_4g] < -25.0
    assert cosim.s22_db[idx_4g] < -25.0
    assert cosim.vswr_in[idx_4g] < 1.15
    assert cosim.vswr_out[idx_4g] < 1.15


def test_cosim_l_section_pozar_12_3():
    """L-section LC matching co-simulation must achieve matched GT=16.7 dB at 4 GHz."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import calculate_conjugate_match, synthesize_l_section
    from src.core.cosim import run_l_section_cosim

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_3.s2p")).parse()
    S_4 = ts.s_matrices[1]
    cm = calculate_conjugate_match(S_4)

    z_s = 50.0 * (1.0 + cm.gamma_s_opt) / (1.0 - cm.gamma_s_opt)
    z_l = 50.0 * (1.0 + cm.gamma_l_opt) / (1.0 - cm.gamma_l_opt)
    # synthesize_l_section(z_load) biến z_load -> z0, nên truyền conj(z_target) để 50 Ohm -> z_target
    l_in = synthesize_l_section(np.conj(z_s), z0=50.0, freq_hz=4.0e9)[0]
    l_out = synthesize_l_section(np.conj(z_l), z0=50.0, freq_hz=4.0e9)[0]

    cosim = run_l_section_cosim(
        frequencies=ts.frequencies,
        s_matrices=ts.s_matrices,
        f0_hz=4.0e9,
        in_lsec=l_in,
        out_lsec=l_out,
        f_start_hz=3.5e9,
        f_stop_hz=4.5e9,
        n_points=51,
        z0=50.0,
    )
    idx_4g = int(np.argmin(np.abs(cosim.frequencies - 4.0e9)))
    assert np.isclose(cosim.s21_db[idx_4g], 16.71, atol=0.15)
    assert cosim.s11_db[idx_4g] < -25.0
    assert cosim.s22_db[idx_4g] < -25.0


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
@pytest.mark.parametrize("stub_type", ["open", "short"])
def test_qucss_single_stub_cross_verification(stub_type):
    """Real Qucs-S (qucsator_rf) simulation must match Python ABCD Co-Sim within < 0.05 dB at f0."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import calculate_conjugate_match, synthesize_single_stub
    from src.core.cosim import (
        run_single_stub_cosim,
        generate_qucss_single_stub_netlist,
        generate_qucss_single_stub_schematic,
        run_qucss_simulation,
    )

    s2p_path = os.path.join(DATA_DIR, "pozar_ex12_3.s2p")
    ts = TouchstoneParser(s2p_path).parse()
    S_4 = ts.s_matrices[1]
    cm = calculate_conjugate_match(S_4)

    stub_in = synthesize_single_stub(cm.gamma_s_opt, z0=50.0, stub_type=stub_type)
    stub_out = synthesize_single_stub(cm.gamma_l_opt, z0=50.0, stub_type=stub_type)

    cosim = run_single_stub_cosim(
        frequencies=ts.frequencies,
        s_matrices=ts.s_matrices,
        f0_hz=4.0e9,
        in_d_lambda=stub_in.d_wavelength,
        in_l_lambda=stub_in.l_wavelength,
        out_d_lambda=stub_out.d_wavelength,
        out_l_lambda=stub_out.l_wavelength,
        stub_type=stub_type,
        f_start_hz=3.0e9,
        f_stop_hz=5.0e9,
        n_points=21,
        z0=50.0,
    )

    netlist = generate_qucss_single_stub_netlist(
        s2p_filename="pozar_ex12_3.s2p",
        f0_hz=4.0e9,
        in_d_lambda=stub_in.d_wavelength,
        in_l_lambda=stub_in.l_wavelength,
        out_d_lambda=stub_out.d_wavelength,
        out_l_lambda=stub_out.l_wavelength,
        stub_type=stub_type,
        f_start_hz=3.0e9,
        f_stop_hz=5.0e9,
        n_points=21,
        z0=50.0,
    )

    sch_text = generate_qucss_single_stub_schematic(
        s2p_filename="pozar_ex12_3.s2p",
        f0_hz=4.0e9,
        in_d_lambda=stub_in.d_wavelength,
        in_l_lambda=stub_in.l_wavelength,
        out_d_lambda=stub_out.d_wavelength,
        out_l_lambda=stub_out.l_wavelength,
        stub_type=stub_type,
        f_start_hz=3.0e9,
        f_stop_hz=5.0e9,
        n_points=21,
        z0=50.0,
    )
    assert "<Qucs Schematic" in sch_text

    qucs_res = run_qucss_simulation(netlist, working_dir=DATA_DIR)
    idx_4g = int(np.argmin(np.abs(qucs_res.frequencies - 4.0e9)))
    assert np.isclose(qucs_res.s21_db[idx_4g], cosim.s21_db[idx_4g], atol=0.05)
    assert qucs_res.s11_db[idx_4g] < -25.0
    assert qucs_res.s22_db[idx_4g] < -25.0
