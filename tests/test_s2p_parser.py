"""
Unit tests for Touchstone .s2p Parser (IO Module).
Strict TDD: Written before implementation.
Verifies pure Python parser against scikit-rf as ground truth.
"""

import os
import numpy as np
import pytest
import skrf as rf

# Thư mục chứa dữ liệu kiểm thử
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_parser_exists():
    """Kiểm tra module parser tồn tại và có thể import."""
    from src.io.s2p_parser import TouchstoneParser
    assert TouchstoneParser is not None


def test_parse_pozar_ex12_2():
    """Kiểm tra đọc file pozar_ex12_2.s2p và so khớp với skrf."""
    from src.io.s2p_parser import TouchstoneParser

    file_path = os.path.join(DATA_DIR, "pozar_ex12_2.s2p")
    parser = TouchstoneParser(file_path)
    data = parser.parse()

    # 1. Kiểm tra tần số và trở kháng chuẩn (Triquint GaN HEMT tại 1.9 GHz)
    assert len(data.frequencies) == 1
    assert np.isclose(data.frequencies[0], 1.9e9)
    assert np.isclose(data.z0, 50.0)

    # 2. Đối chiếu ma trận S với skrf
    ntwk = rf.Network(file_path)
    s_skrf = ntwk.s[0]
    s_parsed = data.s_matrices[0]

    np.testing.assert_allclose(s_parsed, s_skrf, rtol=1e-4, atol=1e-5)

    # 3. Kiểm tra cụ thể từng phần tử theo Pozar (MA format)
    # S11 = 0.869 ∠ -159°
    assert np.isclose(np.abs(s_parsed[0, 0]), 0.869, atol=1e-3)
    assert np.isclose(np.angle(s_parsed[0, 0], deg=True), -159.0, atol=1e-2)
    # S21 = 4.250 ∠ 61°
    assert np.isclose(np.abs(s_parsed[1, 0]), 4.250, atol=1e-3)
    assert np.isclose(np.angle(s_parsed[1, 0], deg=True), 61.0, atol=1e-2)
    # S12 = 0.031 ∠ -9°
    assert np.isclose(np.abs(s_parsed[0, 1]), 0.031, atol=1e-3)
    assert np.isclose(np.angle(s_parsed[0, 1], deg=True), -9.0, atol=1e-2)
    # S22 = 0.507 ∠ -117°
    assert np.isclose(np.abs(s_parsed[1, 1]), 0.507, atol=1e-3)
    assert np.isclose(np.angle(s_parsed[1, 1], deg=True), -117.0, atol=1e-2)


def test_parse_noise_block_pozar_ex12_5():
    """Kiểm tra bóc tách khối NOISE PARAMETERS trong pozar_ex12_5.s2p."""
    from src.io.s2p_parser import TouchstoneParser

    file_path = os.path.join(DATA_DIR, "pozar_ex12_5.s2p")
    parser = TouchstoneParser(file_path)
    data = parser.parse()

    # Kiểm tra có dữ liệu noise
    assert data.has_noise is True
    assert len(data.noise_data) >= 1

    noise = data.noise_data[0]
    # Fmin = 1.6 dB, |Gamma_opt| = 0.62, ang = 100 deg, rn = 0.40
    assert np.isclose(noise.fmin_db, 1.6, atol=1e-2)
    assert np.isclose(np.abs(noise.gamma_opt), 0.62, atol=1e-2)
    assert np.isclose(np.angle(noise.gamma_opt, deg=True), 100.0, atol=1e-1)
    assert np.isclose(noise.rn, 0.40, atol=1e-2)


def test_parse_broadband_bfp420():
    """Kiểm tra đọc file quét dải rộng nhiều tần số bfp420.s2p."""
    from src.io.s2p_parser import TouchstoneParser

    file_path = os.path.join(DATA_DIR, "bfp420.s2p")
    parser = TouchstoneParser(file_path)
    data = parser.parse()

    # 10 điểm tần số từ 0.5 GHz đến 6.0 GHz
    assert len(data.frequencies) == 10
    assert np.isclose(data.frequencies[0], 0.5e9)
    assert np.isclose(data.frequencies[-1], 6.0e9)

    # Đối chiếu toàn bộ mảng ma trận S với skrf
    ntwk = rf.Network(file_path)
    np.testing.assert_allclose(data.s_matrices, ntwk.s, rtol=1e-4, atol=1e-5)

    # Kiểm tra noise parameters có 7 điểm tần số
    assert data.has_noise is True
    assert len(data.noise_data) == 7

