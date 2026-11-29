"""
Independent Audit & Acceptance Test Suite for Đề Tài 9 (Project/, dev branch).
Verifies every criterion in the approved plan:
  1. Zero scikit-rf (skrf) imports in Project/src/ and Project/app.py (AST check).
  2. Cross-verification of Pozar Ex 12.5 (4 GHz, trade-off) & Ex 12.3 (4 GHz, conjugate) across
     DAG, Python ABCD Co-Sim, scikit-rf cascade, and Qucs-S (qucsator_rf).
  3. Manual RFDevice input (MA, DB, RI formats) with Z0 = 75 Ohm through DAG & qucsator_rf.
  4. L-Section math across all impedance regimes (R_L > Z0, R_L < Z0, R_L == Z0)
     + exact ABCD Co-Sim & Qucs-S verification on conjugate & non-conjugate points.
  5. Mode A Pareto range proposals (`suggest_tradeoff_candidates`), K<1, infeasible bounds,
     and Unilateral <-> Bilateral toggle.
  6. Qucs-S CLI schematic converter (`qucs-s -n`) + `qucsator_rf` for BOTH Single-Stub
     (open/short) AND L-Section (LC).
  7. TouchstoneParser `freq_unit`, standard Touchstone 1.1 comment-free noise block,
     and Co-Sim `.s2p` true phase export.
  8. Dual Smith chart circle annotations, stability shading (`PathPatch`), and
     matching schematic figure generation (Single-Stub & L-Section).
  9. Streamlit 4-tab headless UI workflow testing via `AppTest`.
"""

import ast
import os
import shutil
import subprocess
import tempfile
import numpy as np
import pytest
import skrf as rf

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(PROJECT_DIR, "data")


def test_zero_skrf_imports_in_src_and_app():
    """Strict constraint: zero skrf/scikit-rf imports allowed in src/ or app.py."""
    target_files = [os.path.join(PROJECT_DIR, "app.py")]
    src_root = os.path.join(PROJECT_DIR, "src")
    for root, _, files in os.walk(src_root):
        for fname in files:
            if fname.endswith(".py"):
                target_files.append(os.path.join(root, fname))

    violations = []
    for path in target_files:
        with open(path, "r", encoding="utf-8") as fp:
            tree = ast.parse(fp.read(), filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if "skrf" in alias.name or "scikit" in alias.name:
                        violations.append(f"{path}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if "skrf" in mod or "scikit" in mod:
                    violations.append(f"{path}: from {mod} import ...")

    assert violations == [], f"Forbidden skrf imports found: {violations}"


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
@pytest.mark.parametrize(
    "s2p_file,f0_hz,mode,stub_type",
    [
        ("pozar_ex12_5.s2p", 4.0e9, "tradeoff", "open"),
        ("pozar_ex12_5.s2p", 4.0e9, "tradeoff", "short"),
        ("pozar_ex12_3.s2p", 4.0e9, "conjugate", "open"),
        ("pozar_ex12_3.s2p", 4.0e9, "conjugate", "short"),
    ],
)
def test_pozar_cross_verification_cosim_qucs_skrf(s2p_file, f0_hz, mode, stub_type):
    """Cross-verify DAG, ABCD Co-Sim, scikit-rf cascade, and Qucs-S (qucsator_rf) on the Pozar Ex 12.3 / 12.5 transistors."""
    from src.io.s2p_parser import TouchstoneParser
    from src.pipeline.dag_engine import execute_core_dag
    from src.core.cosim import generate_qucss_single_stub_netlist, run_qucss_simulation

    s2p_path = os.path.join(DATA_DIR, s2p_file)
    state = execute_core_dag(
        s2p_path=s2p_path,
        target_freq_hz=f0_hz,
        design_mode=mode,
        max_nf_db=2.2,
        max_vswr_in=3.5,
        max_vswr_out=2.0,
        matching_type="single_stub",
        stub_type=stub_type,
        run_cosim=True,
        cosim_points=21,
    )
    cosim = state.co_simulation
    idx_f0 = int(np.argmin(np.abs(cosim.frequencies - f0_hz)))

    # 1. ABCD Co-Sim vs DAG analytical prediction at f0
    assert np.isclose(cosim.s21_db[idx_f0], state.achieved_gt_db, atol=0.05)
    assert np.isclose(cosim.vswr_in[idx_f0], state.vswr_in, atol=0.02)
    assert np.isclose(cosim.vswr_out[idx_f0], state.vswr_out, atol=0.02)

    # 2. ABCD Co-Sim vs Qucsator RF
    netlist = generate_qucss_single_stub_netlist(
        s2p_filename=s2p_file,
        f0_hz=f0_hz,
        in_d_lambda=state.input_matching.stub_result.d_wavelength,
        in_l_lambda=state.input_matching.stub_result.l_wavelength,
        out_d_lambda=state.output_matching.stub_result.d_wavelength,
        out_l_lambda=state.output_matching.stub_result.l_wavelength,
        stub_type=stub_type,
        f_start_hz=f0_hz * 0.75,
        f_stop_hz=f0_hz * 1.25,
        n_points=21,
        z0=state.z0,
    )
    qucs_res = run_qucss_simulation(netlist, working_dir=DATA_DIR)
    idx_q = int(np.argmin(np.abs(qucs_res.frequencies - f0_hz)))
    assert np.isclose(qucs_res.s21_db[idx_q], cosim.s21_db[idx_f0], atol=0.05)
    assert np.isclose(qucs_res.s11_db[idx_q], cosim.s11_db[idx_f0], atol=0.05)
    assert np.isclose(qucs_res.s22_db[idx_q], cosim.s22_db[idx_f0], atol=0.05)

    # 3. ABCD Co-Sim vs independent scikit-rf cascade at f0
    ts = TouchstoneParser(s2p_path).parse()
    s_dev = state.s_data.get_at_freq(f0_hz)
    c0 = 299792458.0
    freq_obj = rf.Frequency.from_f([f0_hz], unit="Hz")
    media = rf.media.DefinedGammaZ0(freq_obj, z0=state.z0, gamma=1j * 2.0 * np.pi * f0_hz / c0)
    lam0 = c0 / f0_hz
    t_in_d = media.line(state.input_matching.stub_result.d_wavelength * lam0, unit="m")
    t_out_d = media.line(state.output_matching.stub_result.d_wavelength * lam0, unit="m")
    if stub_type == "open":
        stub_in = media.shunt_delay_open(state.input_matching.stub_result.l_wavelength * lam0, unit="m")
        stub_out = media.shunt_delay_open(state.output_matching.stub_result.l_wavelength * lam0, unit="m")
    else:
        stub_in = media.shunt_delay_short(state.input_matching.stub_result.l_wavelength * lam0, unit="m")
        stub_out = media.shunt_delay_short(state.output_matching.stub_result.l_wavelength * lam0, unit="m")
    dev_f0 = rf.Network(f=[f0_hz], s=s_dev[None, :, :], z0=ts.z0, f_unit="Hz")
    s_skrf = (stub_in ** t_in_d ** dev_f0 ** t_out_d ** stub_out).s[0]

    assert np.isclose(20.0 * np.log10(abs(s_skrf[1, 0])), cosim.s21_db[idx_f0], atol=1e-4)
    assert np.isclose(20.0 * np.log10(max(1e-6, abs(s_skrf[0, 0]))), cosim.s11_db[idx_f0], atol=1e-4)
    assert np.isclose(20.0 * np.log10(max(1e-6, abs(s_skrf[1, 1]))), cosim.s22_db[idx_f0], atol=1e-4)


@pytest.mark.skipif(shutil.which("qucsator_rf") is None, reason="qucsator_rf not installed")
@pytest.mark.parametrize("fmt", ["MA", "DB", "RI"])
def test_manual_rfdevice_z0_75_all_formats_dag_and_qucs(fmt):
    """Manual RFDevice (MA/DB/RI) with Z0=75 Ohm flows identically through DAG and matches qucsator_rf."""
    from src.core.device import RFDevice
    from src.pipeline.dag_engine import execute_core_dag
    from src.core.cosim import generate_qucss_single_stub_netlist, run_qucss_simulation

    s_ma = ((0.60, -60.0), (1.90, 81.0), (0.05, 26.0), (0.50, -60.0))
    if fmt == "MA":
        vals = s_ma
    elif fmt == "DB":
        vals = tuple((20.0 * np.log10(m), ang) for m, ang in s_ma)
    else:
        vals = tuple((m * np.cos(np.radians(ang)), m * np.sin(np.radians(ang))) for m, ang in s_ma)

    dev = RFDevice.from_manual(
        frequency=4.0e9,
        z0=75.0,
        s11_val=vals[0],
        s21_val=vals[1],
        s12_val=vals[2],
        s22_val=vals[3],
        format_type=fmt,
        fmin_db=1.6,
        gamma_opt_val=(0.62, 100.0),
        rn=0.40,
        name=f"Manual75_{fmt}",
    )
    state = execute_core_dag(
        device=dev,
        target_freq_hz=4.0e9,
        design_mode="conjugate",
        matching_type="single_stub",
        stub_type="open",
        run_cosim=True,
        cosim_points=11,
    )
    assert state.z0 == 75.0
    assert np.isclose(state.achieved_gt_db, 8.498, atol=0.02)
    assert state.achieved_nf_db is not None

    with tempfile.TemporaryDirectory() as td:
        with open(os.path.join(td, "manual75.s2p"), "w", encoding="utf-8") as fp:
            fp.write("# GHZ S MA R 75.0\n4.0 0.60 -60.0 1.90 81.0 0.05 26.0 0.50 -60.0\n")
        net = generate_qucss_single_stub_netlist(
            s2p_filename="manual75.s2p",
            f0_hz=4.0e9,
            in_d_lambda=state.input_matching.stub_result.d_wavelength,
            in_l_lambda=state.input_matching.stub_result.l_wavelength,
            out_d_lambda=state.output_matching.stub_result.d_wavelength,
            out_l_lambda=state.output_matching.stub_result.l_wavelength,
            stub_type="open",
            f_start_hz=3.0e9,
            f_stop_hz=5.0e9,
            n_points=11,
            z0=75.0,
        )
        qres = run_qucss_simulation(net, working_dir=td)
        idx_q = int(np.argmin(np.abs(qres.frequencies - 4.0e9)))
        idx_p = int(np.argmin(np.abs(state.co_simulation.frequencies - 4.0e9)))
        assert np.isclose(qres.s21_db[idx_q], state.co_simulation.s21_db[idx_p], atol=0.05)
        assert qres.s11_db[idx_q] < -25.0
        assert qres.s22_db[idx_q] < -25.0


def test_l_section_math_and_cosim_exact_all_regimes():
    """Verify L-section yields strictly positive passive L/C, exact Zin=Z0, and exact ABCD/Qucs-S match."""
    from src.core.matching import synthesize_l_section
    from src.core.cosim import (
        l_section_abcd,
        generate_qucss_l_section_netlist,
        run_qucss_simulation,
    )
    from src.pipeline.dag_engine import execute_core_dag

    z0 = 50.0
    f0 = 2.4e9
    for zl in [100.0 + 50.0j, 200.0 - 80.0j, 20.0 + 30.0j, 15.0 - 40.0j, 50.0 + 25.0j, 50.0 + 0.0j]:
        sols = synthesize_l_section(zl, z0=z0, freq_hz=f0)
        assert len(sols) >= 1
        for sol in sols:
            assert sol.comp1_value >= 0.0
            assert sol.comp2_value >= 0.0
            m = l_section_abcd(sol, f0, reverse=True)
            z_in = (m[0, 0] * zl + m[0, 1]) / (m[1, 0] * zl + m[1, 1])
            assert np.isclose(z_in, z0 + 0.0j, atol=1e-8)

    # Non-conjugate manual operating point spanning Re(Z_S)>50 (shunt_then_series) and Re(Z_L)<50 (series_then_shunt)
    st = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_5.s2p"),
        target_freq_hz=4.0e9,
        design_mode="manual",
        manual_gamma_s=0.5 + 0.2j,
        manual_gamma_l=-0.5 + 0.3j,
        matching_type="l_section",
        run_cosim=True,
        cosim_points=21,
    )
    idx_f0 = int(np.argmin(np.abs(st.co_simulation.frequencies - 4.0e9)))
    assert np.isclose(st.co_simulation.s21_db[idx_f0], st.achieved_gt_db, atol=1e-4)
    assert np.isclose(st.co_simulation.vswr_in[idx_f0], st.vswr_in, atol=1e-4)
    assert np.isclose(st.co_simulation.vswr_out[idx_f0], st.vswr_out, atol=1e-4)

    if shutil.which("qucsator_rf") is not None:
        net = generate_qucss_l_section_netlist(
            s2p_filename="pozar_ex12_5.s2p",
            f0_hz=4.0e9,
            in_lsec=st.input_matching.l_section_result,
            out_lsec=st.output_matching.l_section_result,
            f_start_hz=3.0e9,
            f_stop_hz=5.0e9,
            n_points=21,
            z0=50.0,
        )
        qres = run_qucss_simulation(net, working_dir=DATA_DIR)
        idx_q = int(np.argmin(np.abs(qres.frequencies - 4.0e9)))
        assert np.isclose(qres.s21_db[idx_q], st.co_simulation.s21_db[idx_f0], atol=0.05)
        assert np.isclose(qres.s11_db[idx_q], st.co_simulation.s11_db[idx_f0], atol=0.05)
        assert np.isclose(qres.s22_db[idx_q], st.co_simulation.s22_db[idx_f0], atol=0.05)


def test_tradeoff_candidates_and_boundary_cases():
    """Verify Pareto range proposals, K<1 safety, infeasible bounds, and Unilateral <-> Bilateral toggle."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import suggest_tradeoff_candidates
    from src.pipeline.dag_engine import execute_core_dag

    # 1. Pareto range on Pozar Ex 12.5 @ 4 GHz
    ts_lna = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse()
    S_lna = ts_lna.s_matrices[0]
    n_lna = ts_lna.noise_data[0]
    cands = suggest_tradeoff_candidates(
        S=S_lna,
        f_min_db=n_lna.fmin_db,
        gamma_opt=n_lna.gamma_opt,
        rn=n_lna.rn,
        max_nf_db=2.2,
        max_vswr_in=3.0,
        max_vswr_out=2.0,
        bilateral=True,
    )
    assert len(cands) >= 3
    for c in cands:
        assert c.feasible is True
        assert c.nf_db <= 2.2 + 1e-3
        assert c.vswr_in <= 3.0 + 1e-3
        assert c.vswr_out <= 2.0 + 1e-3
        assert c.label != ""

    # 2. K < 1 (Pozar Ex 12.2) conjugate mode falls back inside stable region
    st_122 = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_2.s2p"),
        design_mode="conjugate",
        run_cosim=True,
    )
    assert st_122.stability.K < 1.0
    assert st_122.stability.is_source_stable(st_122.chosen_gamma_s) is True
    assert st_122.stability.is_load_stable(st_122.chosen_gamma_l) is True

    # 3. Infeasible F_max < F_min on Pozar Ex 12.5
    ts_125 = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse()
    n_125 = ts_125.noise_data[0]
    infeas = suggest_tradeoff_candidates(
        ts_125.s_matrices[0],
        f_min_db=n_125.fmin_db,
        gamma_opt=n_125.gamma_opt,
        rn=n_125.rn,
        max_nf_db=1.0,  # < Fmin = 1.6 dB
        max_vswr_in=2.0,
        max_vswr_out=2.0,
    )
    assert len(infeas) >= 1
    assert all(not c.feasible for c in infeas)

    # 4. Unilateral <-> Bilateral toggle
    st_bi = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_5.s2p"),
        target_freq_hz=4.0e9,
        design_mode="tradeoff",
        bilateral=True,
        max_nf_db=2.2,
        max_vswr_in=3.5,
        max_vswr_out=1.5,
    )
    st_uni = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_5.s2p"),
        target_freq_hz=4.0e9,
        design_mode="tradeoff",
        bilateral=False,
        max_nf_db=2.2,
        max_vswr_in=3.5,
        max_vswr_out=1.5,
    )
    assert st_bi.stability.K > 1.0
    assert np.isinf(st_uni.stability.K)
    assert st_bi.achieved_gt_db != st_uni.achieved_gt_db


@pytest.mark.skipif(
    shutil.which("qucs-s") is None or shutil.which("qucsator_rf") is None,
    reason="qucs-s or qucsator_rf not installed",
)
@pytest.mark.parametrize("mode_kind", ["stub_open", "stub_short", "l_section"])
def test_qucss_schematic_cli_netlist_and_simulation(mode_kind):
    """Exported .sch for BOTH Single-Stub (open/short) and L-Section must convert via `qucs-s -n` and match ABCD."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.matching import calculate_conjugate_match, synthesize_single_stub, synthesize_l_section
    from src.core.cosim import (
        generate_qucss_single_stub_schematic,
        generate_qucss_l_section_schematic,
        run_single_stub_cosim,
        run_l_section_cosim,
        run_qucss_simulation,
    )

    s2p_src = os.path.join(DATA_DIR, "pozar_ex12_3.s2p")
    ts = TouchstoneParser(s2p_src).parse()
    cm = calculate_conjugate_match(ts.s_matrices[1])

    if mode_kind.startswith("stub_"):
        stub_type = mode_kind.split("_")[1]
        stub_in = synthesize_single_stub(cm.gamma_s_opt, z0=50.0, stub_type=stub_type)
        stub_out = synthesize_single_stub(cm.gamma_l_opt, z0=50.0, stub_type=stub_type)
        cosim = run_single_stub_cosim(
            frequencies=ts.frequencies, s_matrices=ts.s_matrices, f0_hz=4.0e9,
            in_d_lambda=stub_in.d_wavelength, in_l_lambda=stub_in.l_wavelength,
            out_d_lambda=stub_out.d_wavelength, out_l_lambda=stub_out.l_wavelength,
            stub_type=stub_type, f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=21, z0=50.0,
        )
        sch_txt = generate_qucss_single_stub_schematic(
            s2p_filename="pozar_ex12_3.s2p", f0_hz=4.0e9,
            in_d_lambda=stub_in.d_wavelength, in_l_lambda=stub_in.l_wavelength,
            out_d_lambda=stub_out.d_wavelength, out_l_lambda=stub_out.l_wavelength,
            stub_type=stub_type, f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=21, z0=50.0,
        )
    else:
        z_s = 50.0 * (1.0 + cm.gamma_s_opt) / (1.0 - cm.gamma_s_opt)
        z_l = 50.0 * (1.0 + cm.gamma_l_opt) / (1.0 - cm.gamma_l_opt)
        l_in = synthesize_l_section(np.conj(z_s), z0=50.0, freq_hz=4.0e9)[0]
        l_out = synthesize_l_section(np.conj(z_l), z0=50.0, freq_hz=4.0e9)[0]
        cosim = run_l_section_cosim(
            frequencies=ts.frequencies, s_matrices=ts.s_matrices, f0_hz=4.0e9,
            in_lsec=l_in, out_lsec=l_out, f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=21, z0=50.0,
        )
        sch_txt = generate_qucss_l_section_schematic(
            s2p_filename="pozar_ex12_3.s2p", f0_hz=4.0e9,
            in_lsec=l_in, out_lsec=l_out, f_start_hz=3.0e9, f_stop_hz=5.0e9, n_points=21, z0=50.0,
        )

    with tempfile.TemporaryDirectory() as td:
        shutil.copy(s2p_src, os.path.join(td, "pozar_ex12_3.s2p"))
        sch_path = os.path.join(td, f"amp_{mode_kind}.sch")
        net_path = os.path.join(td, f"amp_{mode_kind}.net")
        with open(sch_path, "w", encoding="utf-8") as fp:
            fp.write(sch_txt)

        env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
        proc = subprocess.run(
            ["qucs-s", "-n", "-i", sch_path, "-o", net_path],
            capture_output=True, text=True, env=env, timeout=15,
        )
        assert proc.returncode == 0, f"qucs-s -n failed ({mode_kind}): {proc.stderr}"
        with open(net_path, "r", encoding="utf-8") as fp:
            net_txt = fp.read()

        assert 'duringDC="open"' in net_txt
        if mode_kind.startswith("stub_"):
            assert 'Alpha="0 dB"' in net_txt

        qres = run_qucss_simulation(net_txt, working_dir=td)
        idx_4g = int(np.argmin(np.abs(qres.frequencies - 4.0e9)))
        assert np.isclose(qres.s21_db[idx_4g], cosim.s21_db[idx_4g], atol=0.05)
        assert qres.s11_db[idx_4g] < -25.0
        assert qres.s22_db[idx_4g] < -25.0


def test_s2p_parser_and_phase_export():
    """Verify TouchstoneParser freq_unit, comment-free noise block auto-detection, and phase export."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.cosim import export_cosim_s2p_string
    from src.pipeline.dag_engine import execute_core_dag

    ts = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_3.s2p")).parse()
    assert ts.freq_unit == "GHZ"

    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "no_comment_noise.s2p")
        with open(p, "w", encoding="utf-8") as fp:
            fp.write(
                "# GHZ S MA R 50\n"
                "2.0 0.6 -100 3.0 80 0.04 30 0.5 -70\n"
                "3.0 0.5 -120 2.5 70 0.05 25 0.4 -80\n"
                "2.0 1.4 0.45 95.0 0.25\n"
                "3.0 1.7 0.40 110.0 0.22\n"
            )
        parsed = TouchstoneParser(p).parse()
        assert len(parsed.frequencies) == 2
        assert parsed.has_noise is True
        assert len(parsed.noise_data) == 2
        assert np.isclose(parsed.noise_data[1].fmin_db, 1.7)

    st = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_3.s2p"),
        target_freq_hz=4.0e9,
        design_mode="conjugate",
        run_cosim=True,
        cosim_points=5,
    )
    exported = export_cosim_s2p_string(st.co_simulation, z0=50.0)
    with tempfile.TemporaryDirectory() as td:
        ep = os.path.join(td, "out.s2p")
        with open(ep, "w", encoding="utf-8") as fp:
            fp.write(exported)
        re_ts = TouchstoneParser(ep).parse()
        assert np.any(np.abs(np.angle(re_ts.s_matrices[:, 1, 0], deg=True)) > 1.0)


def test_smith_annotations_shading_and_matching_schematic():
    """Verify Smith chart on-circle labels, stability shading, and schematic plots (Stub & L-Section)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.circles import calculate_unilateral_gain_circles, calculate_noise_circle, calculate_vswr_circle
    from src.core.power_gains import calculate_unilateral_gains
    from src.pipeline.dag_engine import execute_core_dag
    from src.viz.plotters import create_dual_smith_chart_figure, create_matching_schematic_figure

    # 1. Stability shading: (a) Pozar Ex 12.2 (stable region outside the circle) and
    #    (b) a synthetic S-matrix (not from a datasheet) whose load circle encloses the origin (inside-stable).
    ts_122 = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_2.s2p")).parse()
    stab_122 = calculate_stability(ts_122.s_matrices[0])
    assert stab_122.is_load_stable(0j) is True
    assert stab_122.is_load_stable(stab_122.CL) is False
    S_syn = np.array([
        [0.16635236365788647 - 0.4396270094352216j, -0.2576914859201553 - 0.21402344426308653j],
        [0.554778285303789 + 2.744796892545531j, -0.37588897605249194 - 0.19210940878830052j],
    ], dtype=complex)
    stab_syn = calculate_stability(S_syn)
    assert abs(stab_syn.CL) < stab_syn.RL
    assert stab_syn.is_load_stable(stab_syn.CL) is True

    # 2. Direct circle annotations on Pozar Ex 12.5
    ts_125 = TouchstoneParser(os.path.join(DATA_DIR, "pozar_ex12_5.s2p")).parse()
    S = ts_125.s_matrices[0]
    n = ts_125.noise_data[0]
    ug = calculate_unilateral_gains(S)
    fig_s = create_dual_smith_chart_figure(
        stab=calculate_stability(S),
        source_gain_circles=[(calculate_unilateral_gain_circles(S[0, 0], 1.7, ug.GS_max_db), "GS=1.7 dB")],
        load_gain_circles=[(calculate_unilateral_gain_circles(S[1, 1], 1.0, ug.GL_max_db), "GL=1.0 dB")],
        noise_circles=[(calculate_noise_circle(2.0, n.fmin_db, n.gamma_opt, n.rn), "F=2.00 dB")],
        source_vswr_circles=[(calculate_vswr_circle(S, 1.5, plane="source", fixed_gamma=0.0j), "VSWR_in=1.50")],
        gamma_opt=n.gamma_opt,
    )
    all_texts = [t.get_text() for ax in fig_s.axes for t in ax.texts]
    assert any("GS=1.7 dB" in txt for txt in all_texts)
    assert any("GL=1.0 dB" in txt for txt in all_texts)
    assert any("F=2.00 dB" in txt for txt in all_texts)
    plt.close(fig_s)

    # 3. Matching schematic figures for Single-Stub & L-Section
    st_stub = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_3.s2p"),
        target_freq_hz=4.0e9,
        design_mode="conjugate",
        matching_type="single_stub",
        stub_type="open",
        run_cosim=False,
    )
    fig_m1 = create_matching_schematic_figure(st_stub.input_matching, st_stub.output_matching, z0=50.0, f0_hz=4.0e9)
    plt.close(fig_m1)

    st_lsec = execute_core_dag(
        s2p_path=os.path.join(DATA_DIR, "pozar_ex12_3.s2p"),
        target_freq_hz=4.0e9,
        design_mode="conjugate",
        matching_type="l_section",
        run_cosim=False,
    )
    fig_m2 = create_matching_schematic_figure(st_lsec.input_matching, st_lsec.output_matching, z0=50.0, f0_hz=4.0e9)
    plt.close(fig_m2)


def test_streamlit_app_headless_all_workflows():
    """Verify redesigned 4-tab Streamlit app runs cleanly across all presets, modes, matching types, and manual input."""
    from streamlit.testing.v1 import AppTest

    app_path = os.path.join(PROJECT_DIR, "app.py")

    def _find_widget(widgets, label_substr: str):
        for w in widgets:
            if label_substr in w.label:
                return w
        raise AssertionError(f"Widget containing '{label_substr}' not found")

    # 1. Default load (first preset, Mode A Pareto proposals, Single-Stub Open)
    at = AppTest.from_file(app_path, default_timeout=35)
    at.run()
    assert not at.exception, f"Default load exception: {at.exception}"

    # Math must be well-formed for KaTeX: no inline code/backticks inside $...$, no whitespace before closing $
    import re as _re
    for el in list(at.markdown) + list(at.caption) + list(at.success) + list(at.warning) + list(at.info) + list(at.error):
        txt = el.value
        for m in _re.finditer(r"(?<!\\)\$([^$\n]+?)(?<!\\)\$", txt):
            inner = m.group(1)
            assert "`" not in inner, f"Backtick inside math: {txt!r}"
            assert not inner.endswith(" "), f"Whitespace before closing $: {txt!r}"
    assert not any(r"\Gamma_{\text{in}} = $" in m.value for m in at.markdown)
    assert any(r"\angle" in m.value and "P_1" in m.value for m in at.markdown), "SFG step 2 must render polar values as KaTeX"

    # Verify Tab 1 no longer displays "Step A" / "Steps A"
    all_md = " ".join(m.value for m in at.markdown)
    assert "Steps A" not in all_md and "Bước A–D" not in all_md

    # 2. Switch model to Unilateral (Tab 1), strategy to Manual (Tab 2), and matching to Short Stub (Tab 3)
    _find_widget(at.radio, "Chọn mô hình phân tích").set_value("Đơn hướng (Unilateral: S12 = 0)").run()
    assert not at.exception, f"Unilateral switch exception: {at.exception}"
    _find_widget(at.radio, "Chiến lược chọn điểm").set_value("Chọn tay tương tác (Manual ΓS, ΓL)").run()
    assert not at.exception, f"Manual strategy exception: {at.exception}"
    _find_widget(at.selectbox, "Kiểu mạch phối hợp").set_value("Single-Stub Dây Chêm Ngắn (Short)").run()
    assert not at.exception, f"Short stub switch exception: {at.exception}"

    # 3. Switch to L-Section (LC) with Qucs-S live verification
    _find_widget(at.selectbox, "Kiểu mạch phối hợp").set_value("L-Section (L-C tập trung)").run()
    assert not at.exception, f"L-Section switch exception: {at.exception}"

    # 4. Switch back to Bilateral + Conjugate on Pozar 12.2 (K < 1)
    _find_widget(at.radio, "Chọn mô hình phân tích").set_value("Song hướng (Bilateral: S12 ≠ 0)").run()
    _find_widget(at.radio, "Chiến lược chọn điểm").set_value("Phối hợp liên hợp cực đại (Conjugate Match)").run()
    _find_widget(at.sidebar.selectbox, "Chọn bộ dữ liệu").set_value("Pozar Ví dụ 12.2 (GaN HEMT 1.9 GHz, K < 1)").run()
    assert not at.exception, f"Pozar 12.2 exception: {at.exception}"

    # 4b. Test Pozar Ex 12.4 Specified Gain + Single Pozar Smith Chart + Zoom
    _find_widget(at.sidebar.selectbox, "Chọn bộ dữ liệu").set_value("Pozar Ví dụ 12.4 (FET 3-5 GHz, Unilateral S12=0)").run()
    _find_widget(at.radio, "Chiến lược chọn điểm").set_value("Thiết kế theo Độ lợi chỉ định (Specified Gain)").run()
    _find_widget(at.radio, "Chế độ hiển thị Đồ thị Smith").set_value("Gộp chung 1 Đồ thị Smith").run()
    _find_widget(at.slider, "Zoom In / Zoom Out").set_value(1.5).run()
    assert not at.exception, f"Pozar 12.4 Specified Gain + Single Smith Zoom exception: {at.exception}"

    # 5. Switch to Manual [S] input (single-freq & multi-freq table) with Z0 = 75 Ohm and Noise enabled
    _find_widget(at.sidebar.radio, "Phương thức nhập").set_value("Nhập tay thông số [S]").run()
    _find_widget(at.sidebar.number_input, "Z0").set_value(75.0).run()
    _find_widget(at.sidebar.checkbox, "Noise").set_value(True).run()
    assert not at.exception, f"Manual [S] Z0=75 + Noise exception: {at.exception}"
    _find_widget(at.sidebar.radio, "Số điểm tần số nhập").set_value("Bảng đa tần (nhiều tần số)").run()
    assert not at.exception, f"Manual [S] multi-freq table exception: {at.exception}"


