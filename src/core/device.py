"""
Universal Abstract Microwave Device Model (RFDevice).
Pure Python & NumPy, NO external RF libraries.
Supports:
- Direct manual parameter input (MA, DB, RI formats) for arbitrary problems.
- Touchstone .s2p integration.
- Arbitrary reference impedance Z0.
- Broadband frequency interpolation for S-parameters and Noise parameters.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Union
import numpy as np
from scipy.interpolate import interp1d

from src.io.s2p_parser import TouchstoneData, NoiseParameter


@dataclass
class RFDevice:
    """Mô hình linh kiện vi ba tổng quát (Transistor, 2-port network)."""
    name: str = "RF Device"
    z0: float = 50.0
    frequencies: np.ndarray = field(default_factory=lambda: np.array([2.4e9]))
    s_matrices: np.ndarray = field(default_factory=lambda: np.zeros((1, 2, 2), dtype=complex))
    has_noise: bool = False
    noise_data: List[NoiseParameter] = field(default_factory=list)

    @property
    def frequency(self) -> float:
        """Tần số danh định (cho thiết bị đơn tần hoặc tần số đầu tiên)."""
        return float(self.frequencies[0])

    @property
    def s_matrix(self) -> np.ndarray:
        """Ma trận S (2x2) tại tần số danh định."""
        return self.s_matrices[0]

    @property
    def fmin_db(self) -> float:
        """Hệ số nhiễu tối thiểu Fmin (dB) tại tần số danh định."""
        if self.has_noise and self.noise_data:
            return float(self.noise_data[0].fmin_db)
        return 0.0

    @property
    def gamma_opt(self) -> complex:
        """Hệ số phản xạ nguồn tối ưu Gamma_opt tại tần số danh định."""
        if self.has_noise and self.noise_data:
            return complex(self.noise_data[0].gamma_opt)
        return complex(0.0, 0.0)

    @property
    def rn(self) -> float:
        """Điện trở nhiễu chuẩn hóa rn = Rn / Z0 tại tần số danh định."""
        if self.has_noise and self.noise_data:
            return float(self.noise_data[0].rn)
        return 0.0

    @classmethod
    def from_manual(
        cls,
        frequency: float,
        z0: float = 50.0,
        s11_val: Tuple[float, float] = (0.0, 0.0),
        s21_val: Tuple[float, float] = (1.0, 0.0),
        s12_val: Tuple[float, float] = (0.0, 0.0),
        s22_val: Tuple[float, float] = (0.0, 0.0),
        format_type: str = "MA",
        fmin_db: Optional[float] = None,
        gamma_opt_val: Optional[Tuple[float, float]] = None,
        rn: Optional[float] = None,
        name: str = "Custom Transistor"
    ) -> 'RFDevice':
        """Khởi tạo linh kiện từ tham số người dùng nhập tay trực tiếp."""
        s11 = cls._parse_val_pair(s11_val[0], s11_val[1], format_type)
        s21 = cls._parse_val_pair(s21_val[0], s21_val[1], format_type)
        s12 = cls._parse_val_pair(s12_val[0], s12_val[1], format_type)
        s22 = cls._parse_val_pair(s22_val[0], s22_val[1], format_type)

        s_mat = np.array([[s11, s12], [s21, s22]], dtype=complex).reshape(1, 2, 2)
        freq_arr = np.array([float(frequency)])

        noise_list = []
        has_noise = False
        if fmin_db is not None and gamma_opt_val is not None and rn is not None:
            has_noise = True
            # gamma_opt_val luôn ở dạng (magnitude, angle_deg)
            g_opt = gamma_opt_val[0] * np.exp(1j * np.deg2rad(gamma_opt_val[1]))
            noise_list.append(NoiseParameter(
                frequency=frequency,
                fmin_db=float(fmin_db),
                gamma_opt=g_opt,
                rn=float(rn)
            ))

        return cls(
            name=name,
            z0=float(z0),
            frequencies=freq_arr,
            s_matrices=s_mat,
            has_noise=has_noise,
            noise_data=noise_list
        )

    @classmethod
    def from_touchstone_data(cls, ts_data: TouchstoneData, name: Optional[str] = None) -> 'RFDevice':
        """Khởi tạo linh kiện từ dữ liệu parser Touchstone .s2p."""
        return cls(
            name=name or f"Device ({len(ts_data.frequencies)} pts)",
            z0=ts_data.z0,
            frequencies=ts_data.frequencies,
            s_matrices=ts_data.s_matrices,
            has_noise=ts_data.has_noise,
            noise_data=ts_data.noise_data
        )

    def get_parameters_at_frequency(self, freq_hz: float) -> Tuple[np.ndarray, Optional[NoiseParameter]]:
        """
        Nội suy ma trận S và tham số tạp âm tại một tần số bất kỳ freq_hz.
        Nếu thiết bị chỉ có 1 tần số, trả về ma trận S duy nhất đó.
        """
        if len(self.frequencies) == 1 or np.isclose(self.frequencies[0], freq_hz):
            noise_pt = self.noise_data[0] if self.has_noise and self.noise_data else None
            return self.s_matrices[0], noise_pt

        # Nội suy S-parameters theo phần thực và phần ảo
        s_interp = np.zeros((2, 2), dtype=complex)
        for i in range(2):
            for j in range(2):
                re_interp = interp1d(self.frequencies, self.s_matrices[:, i, j].real, fill_value="extrapolate")
                im_interp = interp1d(self.frequencies, self.s_matrices[:, i, j].imag, fill_value="extrapolate")
                s_interp[i, j] = complex(float(re_interp(freq_hz)), float(im_interp(freq_hz)))

        # Nội suy Noise parameters nếu có
        noise_interp = None
        if self.has_noise and len(self.noise_data) >= 2:
            n_freqs = np.array([n.frequency for n in self.noise_data])
            n_fmin = np.array([n.fmin_db for n in self.noise_data])
            n_gmag = np.array([abs(n.gamma_opt) for n in self.noise_data])
            n_gang = np.unwrap(np.array([np.angle(n.gamma_opt) for n in self.noise_data]))
            n_rn = np.array([n.rn for n in self.noise_data])

            fmin_val = float(interp1d(n_freqs, n_fmin, fill_value="extrapolate")(freq_hz))
            gmag_val = float(interp1d(n_freqs, n_gmag, fill_value="extrapolate")(freq_hz))
            gang_val = float(interp1d(n_freqs, n_gang, fill_value="extrapolate")(freq_hz))
            rn_val = float(interp1d(n_freqs, n_rn, fill_value="extrapolate")(freq_hz))

            noise_interp = NoiseParameter(
                frequency=freq_hz,
                fmin_db=fmin_val,
                gamma_opt=gmag_val * np.exp(1j * gang_val),
                rn=rn_val
            )
        elif self.has_noise and len(self.noise_data) == 1:
            noise_interp = self.noise_data[0]

        return s_interp, noise_interp

    @staticmethod
    def _parse_val_pair(val1: float, val2: float, format_type: str) -> complex:
        """Chuyển đổi cặp giá trị sang số phức."""
        fmt = format_type.upper()
        if fmt == "MA":
            return val1 * np.exp(1j * np.deg2rad(val2))
        elif fmt == "DB":
            mag = 10.0 ** (val1 / 20.0)
            return mag * np.exp(1j * np.deg2rad(val2))
        elif fmt == "RI":
            return complex(val1, val2)
        else:
            raise ValueError(f"Định dạng không hợp lệ: {format_type}")

