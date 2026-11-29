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
    """Kiểm tra khởi tạo RFDevice từ TouchstoneData và nội suy tần số tự do."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.device import RFDevice

    file_path = os.path.join(DATA_DIR, "bfp420.s2p")
    parser = TouchstoneParser(file_path)
    ts_data = parser.parse()

    dev = RFDevice.from_touchstone_data(ts_data)
    assert len(dev.frequencies) == 10
    assert dev.has_noise is True

    # 1. Truy vấn đúng tại điểm tần số có sẵn (2.4 GHz)
    S_24, noise_24 = dev.get_parameters_at_frequency(2.4e9)
    assert np.isclose(np.abs(S_24[0, 0]), 0.46, atol=1e-2)
    assert np.isclose(noise_24.fmin_db, 1.25, atol=1e-2)

    # 2. Truy vấn tại tần số nằm giữa các điểm lưới (ví dụ 2.7 GHz - nội suy)
    S_27, noise_27 = dev.get_parameters_at_frequency(2.7e9)
    # |S21| tại 2.4 GHz là 5.8, tại 3.0 GHz là 4.7 => tại 2.7 GHz phải nằm trong khoảng (4.7, 5.8)
    assert 4.7 < np.abs(S_27[1, 0]) < 5.8
    # Fmin tại 2.4 GHz là 1.25 dB, tại 3.0 GHz là 1.40 dB => tại 2.7 GHz phải nằm trong khoảng (1.25, 1.40)
    assert 1.25 < noise_27.fmin_db < 1.40

