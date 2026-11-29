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
    def from_manual_table(
        cls,
        rows: List[dict],
        z0: float = 50.0,
        format_type: str = "MA",
        noise_rows: Optional[List[dict]] = None,
        rn_is_ohms: bool = False,
        name: str = "Custom Multi-Freq Transistor",
    ) -> "RFDevice":
        """
        Khởi tạo linh kiện đa tần từ bảng nhập tay (vd. 3, 4, 5 GHz của Pozar Ex 12.3/12.4).
        Mỗi dòng của `rows` gồm: freq_ghz, s11_a, s11_b, s21_a, s21_b, s12_a, s12_b, s22_a, s22_b.
        Nếu `rn_is_ohms=True`, tự quy đổi rn = RN / Z0.
        """
        if not rows:
            raise ValueError("Bảng thông số [S] không được để trống.")

        sorted_rows = sorted(rows, key=lambda r: float(r["freq_ghz"]))
        n_pts = len(sorted_rows)
        freqs = np.zeros(n_pts, dtype=float)
        s_mats = np.zeros((n_pts, 2, 2), dtype=complex)

        for idx, row in enumerate(sorted_rows):
            freqs[idx] = float(row["freq_ghz"]) * 1e9
            s_mats[idx, 0, 0] = cls._parse_val_pair(float(row["s11_a"]), float(row["s11_b"]), format_type)
            s_mats[idx, 1, 0] = cls._parse_val_pair(float(row["s21_a"]), float(row["s21_b"]), format_type)
            s_mats[idx, 0, 1] = cls._parse_val_pair(float(row["s12_a"]), float(row["s12_b"]), format_type)
            s_mats[idx, 1, 1] = cls._parse_val_pair(float(row["s22_a"]), float(row["s22_b"]), format_type)

        noise_list: List[NoiseParameter] = []
        if noise_rows:
            for nr in sorted(noise_rows, key=lambda r: float(r["freq_ghz"])):
                g_opt = float(nr["gopt_mag"]) * np.exp(1j * np.deg2rad(float(nr["gopt_ang"])))
                rn_raw = float(nr["rn_val"])
                rn_norm = (rn_raw / float(z0)) if rn_is_ohms else rn_raw
                noise_list.append(NoiseParameter(
                    frequency=float(nr["freq_ghz"]) * 1e9,
                    fmin_db=float(nr["fmin_db"]),
                    gamma_opt=g_opt,
                    rn=rn_norm,
                ))

        return cls(
            name=name,
            z0=float(z0),
            frequencies=freqs,
            s_matrices=s_mats,
            has_noise=len(noise_list) > 0,
            noise_data=noise_list,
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

    def get_noise_at_freq(self, freq_hz: float) -> Optional[NoiseParameter]:
        """
        Trả về tham số tạp âm tại freq_hz (nội suy tuyến tính kẹp biên đồng nhất với NoiseParameters).
        Trả về None nếu thiết bị không có dữ liệu tạp âm.
        """
        if not self.has_noise or not self.noise_data:
            return None
        if len(self.noise_data) == 1:
            return self.noise_data[0]

        sorted_noise = sorted(self.noise_data, key=lambda n: n.frequency)
        n_freqs = np.array([n.frequency for n in sorted_noise], dtype=float)
        n_fmin = np.array([n.fmin_db for n in sorted_noise], dtype=float)
        n_gopt = np.array([n.gamma_opt for n in sorted_noise], dtype=complex)
        n_rn = np.array([n.rn for n in sorted_noise], dtype=float)

        f_clamped = float(np.clip(freq_hz, n_freqs[0], n_freqs[-1]))
        fmin_val = float(np.interp(f_clamped, n_freqs, n_fmin))
        gmag_val = float(np.interp(f_clamped, n_freqs, np.abs(n_gopt)))
        gang_val = float(np.interp(f_clamped, n_freqs, np.unwrap(np.angle(n_gopt))))
        rn_val = float(np.interp(f_clamped, n_freqs, n_rn))

        return NoiseParameter(
            frequency=float(freq_hz),
            fmin_db=fmin_val,
            gamma_opt=gmag_val * np.exp(1j * gang_val),
            rn=rn_val,
        )

    def get_parameters_at_frequency(self, freq_hz: float) -> Tuple[np.ndarray, Optional[NoiseParameter]]:
        """
        Nội suy cực (Biên độ |S| và Pha liên tục unwrap) ma trận S và tham số tạp âm tại freq_hz.
        Nếu thiết bị chỉ có 1 tần số, trả về ma trận S duy nhất đó.
        """
        if len(self.frequencies) == 1:
            return self.s_matrices[0], self.get_noise_at_freq(freq_hz)

        order = np.argsort(self.frequencies)
        freqs = self.frequencies[order]
        mats = self.s_matrices[order]

        exact_idx = int(np.argmin(np.abs(freqs - freq_hz)))
        if abs(freqs[exact_idx] - freq_hz) < 1e-3:
            return mats[exact_idx], self.get_noise_at_freq(freq_hz)

        f_clamped = float(np.clip(freq_hz, freqs[0], freqs[-1]))
        s_interp = np.zeros((2, 2), dtype=complex)
        for i in range(2):
            for j in range(2):
                mags = np.abs(mats[:, i, j])
                angs = np.unwrap(np.angle(mats[:, i, j]))
                mag_v = float(np.interp(f_clamped, freqs, mags))
                ang_v = float(np.interp(f_clamped, freqs, angs))
                s_interp[i, j] = mag_v * np.exp(1j * ang_v)

        return s_interp, self.get_noise_at_freq(freq_hz)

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

