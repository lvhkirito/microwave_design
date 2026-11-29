"""
Touchstone .s2p Parser (Pure Python & NumPy).
Complies with EIA/IBIS Touchstone File Format Specification Rev 1.1 / 2.0.
Strict Constraint: Pure Python only, NO external RF libraries.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import numpy as np


@dataclass
class NoiseParameter:
    """Tham số nhiễu tại một tần số cụ thể."""
    frequency: float  # Tần số (Hz)
    fmin_db: float    # Hệ số nhiễu tối thiểu Fmin (dB)
    gamma_opt: complex  # Hệ số phản xạ nguồn tối ưu Gamma_opt
    rn: float         # Trở kháng nhiễu chuẩn hóa rn = Rn / Z0


@dataclass
class TouchstoneData:
    """Cấu trúc dữ liệu chứa thông tin bóc tách từ file Touchstone .s2p."""
    frequencies: np.ndarray             # Mảng tần số (Hz)
    s_matrices: np.ndarray              # Mảng ma trận S kích thước (N, 2, 2) dạng số phức
    z0: float = 50.0                    # Trở kháng đặc tính chuẩn (Ohm)
    freq_unit: str = "GHZ"              # Đơn vị tần số gốc
    format_type: str = "MA"             # MA, DB, hoặc RI
    has_noise: bool = False             # Có khối tham số nhiễu hay không
    noise_data: List[NoiseParameter] = field(default_factory=list)


class TouchstoneParser:
    """Parser chuẩn cho file định dạng Touchstone 2-cổng (.s2p)."""

    def __init__(self, file_path: str):
        self.file_path = file_path

    def parse(self) -> TouchstoneData:
        """Đọc và bóc tách toàn bộ file .s2p."""
        freq_unit = "GHZ"
        freq_mult = 1e9  # Mặc định GHz nếu không có header
        format_type = "MA"
        z0 = 50.0

        s_data_raw = []
        noise_data_raw = []
        is_noise_section = False
        last_s_freq: Optional[float] = None

        seen_option_line = False
        with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                stripped = line.strip()
                if not stripped:
                    continue

                # Nhận diện dòng comment và kiểm tra block NOISE
                if stripped.startswith("!"):
                    comment_content = stripped[1:].strip().upper()
                    if seen_option_line and comment_content.startswith("NOISE"):
                        is_noise_section = True
                    continue

                # Bỏ qua phần comment inline nếu có
                if "!" in stripped:
                    stripped = stripped.split("!")[0].strip()
                    if not stripped:
                        continue

                # Xử lý dòng Option Line (#)
                if stripped.startswith("#"):
                    seen_option_line = True
                    tokens = stripped[1:].strip().upper().split()
                    i = 0
                    while i < len(tokens):
                        tok = tokens[i]
                        if tok in ("HZ", "KHZ", "MHZ", "GHZ"):
                            freq_unit = tok
                            if tok == "HZ":
                                freq_mult = 1.0
                            elif tok == "KHZ":
                                freq_mult = 1e3
                            elif tok == "MHZ":
                                freq_mult = 1e6
                            elif tok == "GHZ":
                                freq_mult = 1e9
                        elif tok == "S":
                            pass  # Tham số S
                        elif tok in ("MA", "DB", "RI"):
                            format_type = tok
                        elif tok == "R":
                            if i + 1 < len(tokens):
                                z0 = float(tokens[i + 1])
                                i += 1
                        i += 1
                    continue

                # Dòng dữ liệu số
                tokens = stripped.split()
                if not tokens:
                    continue

                try:
                    vals = [float(x) for x in tokens]
                except ValueError:
                    continue

                if is_noise_section:
                    # Khối noise gồm 5 giá trị: freq, Fmin(dB), |Gamma_opt|, ang(Gamma_opt), rn
                    if len(vals) >= 5:
                        noise_data_raw.append(vals[:5])
                else:
                    # Tự động nhận diện khối Noise chuẩn Touchstone 1.1 (không có comment ! NOISE):
                    # khi S-block đã tròn 9 cột/điểm và xuất hiện dòng 5 cột có tần số <= tần số S cuối cùng.
                    if (
                        len(s_data_raw) >= 9
                        and len(s_data_raw) % 9 == 0
                        and len(vals) == 5
                        and last_s_freq is not None
                        and (vals[0] * freq_mult) <= last_s_freq + 1e-9
                    ):
                        is_noise_section = True
                        noise_data_raw.append(vals[:5])
                    else:
                        # Khối S-parameters 2-port gồm 9 giá trị:
                        # freq, S11_1, S11_2, S21_1, S21_2, S12_1, S12_2, S22_1, S22_2
                        s_data_raw.extend(vals)
                        if len(s_data_raw) >= 9 and len(s_data_raw) % 9 == 0:
                            last_s_freq = s_data_raw[-9] * freq_mult

        # Xử lý ma trận S
        # Mỗi điểm tần số chiếm đúng 9 giá trị liên tiếp
        n_points = len(s_data_raw) // 9
        frequencies = np.zeros(n_points, dtype=float)
        s_matrices = np.zeros((n_points, 2, 2), dtype=complex)

        for idx in range(n_points):
            offset = idx * 9
            f_val = s_data_raw[offset] * freq_mult
            frequencies[idx] = f_val

            p11_a, p11_b = s_data_raw[offset + 1], s_data_raw[offset + 2]
            p21_a, p21_b = s_data_raw[offset + 3], s_data_raw[offset + 4]
            p12_a, p12_b = s_data_raw[offset + 5], s_data_raw[offset + 6]
            p22_a, p22_b = s_data_raw[offset + 7], s_data_raw[offset + 8]

            s_matrices[idx, 0, 0] = self._convert_pair(p11_a, p11_b, format_type)
            s_matrices[idx, 1, 0] = self._convert_pair(p21_a, p21_b, format_type)
            s_matrices[idx, 0, 1] = self._convert_pair(p12_a, p12_b, format_type)
            s_matrices[idx, 1, 1] = self._convert_pair(p22_a, p22_b, format_type)

        # Xử lý khối tham số nhiễu nếu có
        noise_list: List[NoiseParameter] = []
        for n_row in noise_data_raw:
            f_noise = n_row[0] * freq_mult
            fmin_db = n_row[1]
            gamma_mag = n_row[2]
            gamma_ang_deg = n_row[3]
            gamma_ang_rad = np.deg2rad(gamma_ang_deg)
            gamma_opt = gamma_mag * np.exp(1j * gamma_ang_rad)
            rn = n_row[4]

            noise_list.append(NoiseParameter(
                frequency=f_noise,
                fmin_db=fmin_db,
                gamma_opt=gamma_opt,
                rn=rn
            ))

        return TouchstoneData(
            frequencies=frequencies,
            s_matrices=s_matrices,
            z0=z0,
            freq_unit=freq_unit,
            format_type=format_type,
            has_noise=len(noise_list) > 0,
            noise_data=noise_list
        )

    @staticmethod
    def _convert_pair(val1: float, val2: float, format_type: str) -> complex:
        """Chuyển đổi cặp giá trị (val1, val2) sang số phức theo định dạng."""
        if format_type == "MA":
            # val1 = Magnitude (|S|), val2 = Angle in degrees
            mag = val1
            ang_rad = np.deg2rad(val2)
            return mag * np.exp(1j * ang_rad)
        elif format_type == "DB":
            # val1 = Magnitude in dB, val2 = Angle in degrees
            mag = 10.0 ** (val1 / 20.0)
            ang_rad = np.deg2rad(val2)
            return mag * np.exp(1j * ang_rad)
        elif format_type == "RI":
            # val1 = Real part, val2 = Imaginary part
            return complex(val1, val2)
        else:
            raise ValueError(f"Định dạng không được hỗ trợ: {format_type}")
