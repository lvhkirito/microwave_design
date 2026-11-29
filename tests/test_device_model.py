"""
Unit tests for Abstract RF Device Model and Manual Parameter Input (Task 1).
Strict TDD: Written before implementation.
Verifies:
1. Construction from manual parameters (MA, DB, RI formats).
2. Non-50 Ohm reference impedance systems (e.g. 75 Ohm CATV).
3. Seamless integration with Touchstone parsed data.
4. Broadband interpolation for S-parameters and Noise parameters.
"""

import os
import numpy as np
import pytest

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_device_manual_input_ma_format():
    """Kiểm tra khởi tạo RFDevice từ thông số nhập tay định dạng MA (Magnitude / Angle)."""
    from src.core.device import RFDevice

    # Transistor nhập tay tại f = 2.4 GHz, Z0 = 50 Ohm
    dev = RFDevice.from_manual(
        frequency=2.4e9,
        z0=50.0,
        s11_val=(0.60, -160.0),
        s21_val=(2.50, 30.0),
        s12_val=(0.045, 16.0),
        s22_val=(0.50, -90.0),
        format_type="MA",
        fmin_db=1.5,
        gamma_opt_val=(0.50, 110.0),
        rn=0.25
    )

    assert dev.frequency == 2.4e9
    assert dev.z0 == 50.0
    assert dev.has_noise is True

    # Kiểm tra S-matrix
    S = dev.s_matrix
    assert S.shape == (2, 2)
    assert np.isclose(np.abs(S[0, 0]), 0.60)
    assert np.isclose(np.angle(S[0, 0], deg=True), -160.0)
    assert np.isclose(np.abs(S[1, 0]), 2.50)
    assert np.isclose(np.angle(S[1, 0], deg=True), 30.0)

    # Kiểm tra Noise
    assert np.isclose(dev.fmin_db, 1.5)
    assert np.isclose(np.abs(dev.gamma_opt), 0.50)
    assert np.isclose(np.angle(dev.gamma_opt, deg=True), 110.0)
    assert np.isclose(dev.rn, 0.25)


def test_device_manual_input_db_and_ri_format():
    """Kiểm tra khởi tạo RFDevice từ định dạng dB/Góc và Thực/Ảo (RI)."""
    from src.core.device import RFDevice

    # Định dạng DB
    dev_db = RFDevice.from_manual(
        frequency=1.0e9,
        z0=75.0,  # Hệ 75 Ohm
        s11_val=(-10.0, 90.0),   # -10 dB = 0.3162
        s21_val=(12.0, 45.0),    # +12 dB = 3.981
        s12_val=(-30.0, -20.0),  # -30 dB = 0.03162
        s22_val=(-15.0, 180.0),  # -15 dB = 0.1778
        format_type="DB"
    )
    assert dev_db.z0 == 75.0
    assert np.isclose(np.abs(dev_db.s_matrix[0, 0]), 10.0**(-10.0/20.0), atol=1e-4)
    assert np.isclose(np.abs(dev_db.s_matrix[1, 0]), 10.0**(12.0/20.0), atol=1e-4)

    # Định dạng RI (Real / Imag)
    dev_ri = RFDevice.from_manual(
        frequency=5.0e9,
        z0=50.0,
        s11_val=(0.3, -0.4),
        s21_val=(1.5, 2.0),
        s12_val=(0.02, 0.01),
        s22_val=(-0.2, 0.5),
        format_type="RI"
    )
    assert np.isclose(dev_ri.s_matrix[0, 0], complex(0.3, -0.4))
    assert np.isclose(dev_ri.s_matrix[1, 0], complex(1.5, 2.0))


def test_device_from_touchstone_and_interpolation():
    """Kiểm tra khởi tạo RFDevice từ TouchstoneData và nội suy tần số tự do (Pozar Ví dụ 12.3, 3-5 GHz)."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.device import RFDevice

    file_path = os.path.join(DATA_DIR, "pozar_ex12_3.s2p")
    ts_data = TouchstoneParser(file_path).parse()

    dev = RFDevice.from_touchstone_data(ts_data)
    assert len(dev.frequencies) == 3
    assert dev.has_noise is False

    # 1. Truy vấn đúng tại điểm tần số có sẵn (4 GHz): S11 = 0.72∠-116°, S21 = 2.60∠76°
    S_4, _ = dev.get_parameters_at_frequency(4.0e9)
    assert np.isclose(np.abs(S_4[0, 0]), 0.72, atol=1e-2)
    assert np.isclose(np.abs(S_4[1, 0]), 2.60, atol=1e-2)

    # 2. Truy vấn tại tần số nằm giữa các điểm lưới (3.5 GHz - nội suy cực)
    S_35, _ = dev.get_parameters_at_frequency(3.5e9)
    # |S21| tại 3 GHz là 2.86, tại 4 GHz là 2.60 => tại 3.5 GHz phải nằm trong khoảng (2.60, 2.86)
    assert 2.60 < np.abs(S_35[1, 0]) < 2.86
