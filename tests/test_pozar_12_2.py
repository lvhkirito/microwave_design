"""
Unit tests for Pozar Example 12.2 (Stability Circles & K-Delta Criteria).
Reference: David M. Pozar, Microwave Engineering (4th Ed.), p. 566-570.
Strict TDD: Written before implementation.
"""

import os
import numpy as np
import pytest
import skrf as rf

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_stability_pozar_12_2():
    """
    Ví dụ 12.2 Pozar (4th Ed, p. 566-570):
    Triquint T1G6000528 GaN HEMT tại f = 1.9 GHz, Z0 = 50 Ohm:
    S11 = 0.869 ∠ -159°
    S21 = 4.250 ∠ 61°
    S12 = 0.031 ∠ -9°
    S22 = 0.507 ∠ -117°
    """
    from src.core.stability import calculate_stability

    # Đọc file s2p
    file_path = os.path.join(DATA_DIR, "pozar_ex12_2.s2p")
    ntwk = rf.Network(file_path)
    S = ntwk.s[0]

    # Tính toán độ ổn định bằng module tự viết
    stab = calculate_stability(S)

    # 1. Định thức Delta: |Delta| = 0.336 (Pozar gives 0.336)
    assert np.isclose(np.abs(stab.delta), 0.336, atol=2e-3)

    # 2. Hệ số Rollett K = 0.383 (K < 1 => Potentially unstable / Conditionally stable)
    assert np.isclose(stab.K, 0.383, atol=2e-3)
    assert stab.is_unconditionally_stable is False

    # Đối chiếu K và Delta với scikit-rf độc lập
    assert np.isclose(stab.K, ntwk.stability[0], rtol=1e-3)

    # 3. Tiêu chuẩn Edwards-Sinsky mu-factor: mu = 0.678 (mu < 1 => Potentially unstable)
    assert np.isclose(stab.mu, 0.678, atol=2e-3)

    # 4. Vòng tròn ổn định ngõ ra (Tải - Load Stability Circle):
    # CL = 1.59 ∠ 132°, RL = 0.915
    assert np.isclose(np.abs(stab.CL), 1.59, atol=0.01)
    assert np.isclose(np.angle(stab.CL, deg=True), 132.0, atol=1.0)
    assert np.isclose(stab.RL, 0.915, atol=0.005)

    # 5. Vòng tròn ổn định ngõ vào (Nguồn - Source Stability Circle):
    # CS = 1.09 ∠ 162°, RS = 0.205
    assert np.isclose(np.abs(stab.CS), 1.09, atol=0.01)
    assert np.isclose(np.angle(stab.CS, deg=True), 162.0, atol=1.0)
    assert np.isclose(stab.RS, 0.205, atol=0.005)

    # 6. Kiểm tra miền ổn định chứa gốc tọa độ Gamma = 0 (vì |S11| < 1 và |S22| < 1)
    assert stab.is_source_stable(0.0) is True
    assert stab.is_load_stable(0.0) is True
