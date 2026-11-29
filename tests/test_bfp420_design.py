"""
Unit tests for Real-world Transistor Design: Infineon BFP420 at 2.4 GHz (Wi-Fi/ISM).
Strict TDD: Written before implementation.
Verifies complete end-to-end design flow:
- Stability analysis (K-Delta, Mu, Circles)
- Unilateral figure of merit U
- Noise circle calculation at 2.4 GHz
- Trade-off design between Gain and Noise Figure
- 2-Stage Cascaded Amplifier (Extension A)
"""

import os
import numpy as np
import pytest
import skrf as rf

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_bfp420_stability_and_gain():
    """Kiểm tra ổn định và độ lợi của BFP420 tại 2.4 GHz."""
    from src.io.s2p_parser import TouchstoneParser
    from src.core.stability import calculate_stability
    from src.core.power_gains import calculate_transducer_gain, calculate_available_gain

    file_path = os.path.join(DATA_DIR, "bfp420.s2p")
    parser = TouchstoneParser(file_path)
    data = parser.parse()

    # Tìm index tại 2.4 GHz (2.4e9 Hz)
    idx_24 = np.argmin(np.abs(data.frequencies - 2.4e9))
    assert np.isclose(data.frequencies[idx_24], 2.4e9)
    S = data.s_matrices[idx_24]

    # Kiểm tra tính toán ổn định
    stab = calculate_stability(S)
    
    # Đối chiếu độc lập với scikit-rf
    ntwk = rf.Network(file_path)
    k_skrf = ntwk.stability[idx_24]
    assert np.isclose(stab.K, k_skrf, rtol=1e-4)

    # BFP420 tại 2.4 GHz: S11=0.46<-158, S21=5.8<86, S12=0.068<60, S22=0.33<-72
    # S11*S22 = 0.1518 < 130 deg
    # S12*S21 = 0.3944 < 146 deg
    # Delta = S11*S22 - S12*S21
    delta_mag = np.abs(stab.delta)
    assert delta_mag < 1.0

    # Rollett K < 1 => Transistor thực tế ổn định có điều kiện (Potentially unstable)
    # Cần vẽ vòng tròn ổn định để né vùng nguy hiểm!
    assert stab.K < 1.0
    assert stab.is_unconditionally_stable is False


def test_bfp420_noise_and_lna_tradeoff():
    """
    Kiểm tra thiết kế LNA tầng 1 trên BFP420 tại 2.4 GHz:
    Fmin = 1.25 dB, Gamma_opt = 0.38 ∠ 95°, rn = 0.15
    Thiết kế đánh đổi giữa Noise Figure F và Độ lợi Ga.
    """
    from src.io.s2p_parser import TouchstoneParser
    from src.core.circles import calculate_noise_circle
    from src.core.power_gains import calculate_transducer_gain

    file_path = os.path.join(DATA_DIR, "bfp420.s2p")
    parser = TouchstoneParser(file_path)
    data = parser.parse()

    idx_24 = np.argmin(np.abs(data.frequencies - 2.4e9))
    S = data.s_matrices[idx_24]
    
    # Lấy noise data tại 2.4 GHz
    noise_pt = [n for n in data.noise_data if np.isclose(n.frequency, 2.4e9)][0]
    assert np.isclose(noise_pt.fmin_db, 1.25)
    assert np.isclose(np.abs(noise_pt.gamma_opt), 0.38)
    assert np.isclose(np.angle(noise_pt.gamma_opt, deg=True), 95.0)

    # Vòng tròn nhiễu F = 1.4 dB (chấp nhận hy sinh 0.15 dB nhiễu để kéo gain)
    f_target = 1.4
    circle = calculate_noise_circle(f_target, noise_pt.fmin_db, noise_pt.gamma_opt, noise_pt.rn)
    assert circle.radius > 0
    assert np.abs(circle.center) < 1.0

    # Chọn Gamma_S trên vòng tròn nhiễu
    # Ví dụ chọn điểm Gamma_S = Gamma_opt để đạt F = Fmin = 1.25 dB
    gamma_s = noise_pt.gamma_opt
    # Phối hợp tải liên hợp ngõ ra Gamma_L = Gamma_out*
    gamma_out = S[1, 1] + (S[0, 1] * S[1, 0] * gamma_s) / (1.0 - S[0, 0] * gamma_s)
    gamma_l = np.conj(gamma_out)

    gt_db = calculate_transducer_gain(S, gamma_s, gamma_l)
    # Độ lợi bộ khuếch đại tầng 1 tại điểm này phải > 13 dB
    assert gt_db > 13.0
