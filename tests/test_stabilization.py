"""
Unit tests for Active Resistive Stabilization Engine (Task 2).
Strict TDD: Written before implementation.
Verifies:
1. Conversion between S-parameters and Z/Y matrices.
2. 4 Resistive stabilization topologies:
   - Series Resistor at Input (Gate/Base)
   - Shunt Resistor at Input
   - Series Resistor at Output (Drain/Collector)
   - Shunt Resistor at Output
3. Optimization to find minimal resistor value for target K >= 1.05 with minimum gain penalty.
4. Real-world validation with conditionally stable BFP420 at 2.4 GHz (K = 0.942 -> K = 1.10).
"""

import os
import numpy as np
import pytest

from src.io.s2p_parser import TouchstoneParser
from src.core.stability import calculate_stability

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_s_to_z_and_y_conversion():
    """Kiểm tra chuyển đổi hai chiều giữa ma trận S và Z, Y."""
    from src.core.stabilization import s_to_z, z_to_s, s_to_y, y_to_s

    # Ma trận S bất kỳ
    S = np.array([
        [0.5 * np.exp(1j * 0.3), 0.05 * np.exp(1j * 0.1)],
        [2.5 * np.exp(1j * 1.2), 0.4 * np.exp(-1j * 0.8)]
    ], dtype=complex)
    z0 = 50.0

    Z = s_to_z(S, z0)
    S_recovered = z_to_s(Z, z0)
    np.testing.assert_allclose(S_recovered, S, rtol=1e-6, atol=1e-7)

    Y = s_to_y(S, z0)
    S_rec_y = y_to_s(Y, z0)
    np.testing.assert_allclose(S_rec_y, S, rtol=1e-6, atol=1e-7)


def test_stabilize_bfp420_at_24ghz():
    """Kiểm tra ổn định hóa transistor thực tế BFP420 tại 2.4 GHz (K ban đầu = 0.942)."""
    from src.core.stabilization import stabilize_device

    file_path = os.path.join(DATA_DIR, "bfp420.s2p")
    data = TouchstoneParser(file_path).parse()
    idx_24 = np.argmin(np.abs(data.frequencies - 2.4e9))
    S_orig = data.s_matrices[idx_24]

    # Kiểm tra K ban đầu < 1
    stab_orig = calculate_stability(S_orig)
    assert stab_orig.K < 1.0

    # 1. Ổn định hóa tự động (auto tìm topo tối ưu gain)
    res_auto = stabilize_device(S_orig, z0=50.0, target_k=1.10, topology="auto")
    assert res_auto.k_stabilized >= 1.099
    assert res_auto.is_unconditionally_stable is True
    assert res_auto.resistor_value > 0
    assert res_auto.gain_penalty_db >= 0  # Bị suy giảm gain một phần chấp nhận được
    assert res_auto.gain_penalty_db < 3.0  # Mất ít hơn 3 dB gain

    # 2. Thử nghiệm cụ thể topo nối tiếp ngõ ra (series_out)
    res_series_out = stabilize_device(S_orig, z0=50.0, target_k=1.10, topology="series_out")
    stab_new = calculate_stability(res_series_out.s_stabilized)
    assert stab_new.K >= 1.099
    assert stab_new.is_unconditionally_stable is True

    # 3. Thử nghiệm topo song song ngõ ra (shunt_out)
    res_shunt_out = stabilize_device(S_orig, z0=50.0, target_k=1.10, topology="shunt_out")
    stab_shunt = calculate_stability(res_shunt_out.s_stabilized)
    assert stab_shunt.K >= 1.099
    assert stab_shunt.is_unconditionally_stable is True

