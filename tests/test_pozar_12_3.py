"""
Unit tests for Pozar Example 12.3 (Simultaneous Conjugate Match & Max Gain).
Reference: David M. Pozar, Microwave Engineering (4th Ed.), p. 573-575.
Strict TDD: Written before implementation.
"""

import os
import numpy as np
import pytest
import skrf as rf

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_conjugate_match_pozar_12_3():
    """
    Ví dụ 12.3 Pozar (4th Ed, p. 573-575):
    GaAs MESFET tại 3, 4, 5 GHz:
    - 3 GHz: K = 0.77 < 1 (conditionally stable), |Delta| = 0.592
    - 4 GHz: K = 1.19 > 1 (unconditionally stable), |Delta| = 0.487
    - 5 GHz: K = 1.53 > 1 (unconditionally stable), |Delta| = 0.418
    Thiết kế phối hợp liên hợp đồng thời tại 4 GHz:
    Gamma_S,opt = 0.872 ∠ 123°, Gamma_L,opt = 0.876 ∠ 61°
    GT_max = 16.7 dB
    """
    from src.core.stability import calculate_stability
    from src.core.power_gains import calculate_transducer_gain
    from src.core.matching import calculate_conjugate_match, synthesize_single_stub

    file_path = os.path.join(DATA_DIR, "pozar_ex12_3.s2p")
    ntwk = rf.Network(file_path)

    # 1. Khảo sát ổn định trên cả 3 tần số (3.0, 4.0, 5.0 GHz)
    # 3.0 GHz: K = 0.77, |Delta| = 0.592 (Conditionally stable)
    stab_3 = calculate_stability(ntwk.s[0])
    assert np.isclose(stab_3.K, 0.77, atol=0.01)
    assert np.isclose(np.abs(stab_3.delta), 0.592, atol=0.005)
    assert stab_3.is_unconditionally_stable is False

    # 4.0 GHz: K = 1.19, |Delta| = 0.487 (Unconditionally stable)
    stab_4 = calculate_stability(ntwk.s[1])
    assert np.isclose(stab_4.K, 1.19, atol=0.01)
    assert np.isclose(np.abs(stab_4.delta), 0.487, atol=0.005)
    assert stab_4.is_unconditionally_stable is True

    # 5.0 GHz: K = 1.53, |Delta| = 0.418 (Unconditionally stable)
    stab_5 = calculate_stability(ntwk.s[2])
    assert np.isclose(stab_5.K, 1.53, atol=0.01)
    assert np.isclose(np.abs(stab_5.delta), 0.418, atol=0.005)
    assert stab_5.is_unconditionally_stable is True

    # 2. Phối hợp liên hợp đồng thời Gamma_S,opt và Gamma_L,opt tại 4 GHz
    S_4 = ntwk.s[1]
    match = calculate_conjugate_match(S_4)

    # Gamma_S_opt = 0.872 ∠ 123°
    assert np.isclose(np.abs(match.gamma_s_opt), 0.872, atol=5e-3)
    assert np.isclose(np.angle(match.gamma_s_opt, deg=True), 123.4, atol=1.0)

    # Gamma_L_opt = 0.876 ∠ 61°
    assert np.isclose(np.abs(match.gamma_l_opt), 0.876, atol=5e-3)
    assert np.isclose(np.angle(match.gamma_l_opt, deg=True), 61.0, atol=1.0)

    # 3. Độ lợi cực đại GT_max = 16.7 dB
    gt_max_db = calculate_transducer_gain(S_4, match.gamma_s_opt, match.gamma_l_opt)
    assert np.isclose(gt_max_db, 16.7, atol=0.1)

    # 4. Tổng hợp mạch vi dải dây chêm đơn (Single-stub matching)
    # Ngõ vào: phối hợp 50 Ohm sang Gamma_S_opt
    stub_in = synthesize_single_stub(match.gamma_s_opt, z0=50.0, stub_type="open")
    # Theo Pozar: d1 = 0.120 lambda, l1 = 0.206 lambda
    assert np.isclose(stub_in.d_wavelength, 0.120, atol=0.01)
    assert np.isclose(stub_in.l_wavelength, 0.206, atol=0.01)

    # Ngõ ra: phối hợp Gamma_L_opt sang 50 Ohm
    stub_out = synthesize_single_stub(match.gamma_l_opt, z0=50.0, stub_type="open")
    # Theo Pozar: d2 = 0.206 lambda, l2 = 0.206 lambda
    assert np.isclose(stub_out.d_wavelength, 0.206, atol=0.01)
    assert np.isclose(stub_out.l_wavelength, 0.206, atol=0.01)
