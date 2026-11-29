"""
Immutable Dataflow State Containers for the Core RF Amplifier Design Pipeline.
100% Pure Python & NumPy. Zero external RF libraries.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple
import numpy as np

from src.core.stability import StabilityResult
from src.core.matching import SingleStubResult, LSectionResult
from src.core.cosim import CoSimulationResult


@dataclass(frozen=True)
class SParameterData:
    """Immutable container for S-parameter frequency sweep with linear interpolation."""
    frequencies: np.ndarray
    s_matrices: np.ndarray
    z0: float = 50.0

    def get_at_freq(self, f_hz: float) -> np.ndarray:
        """Trả về ma trận S 2x2 tại f_hz (nội suy tuyến tính nếu nằm giữa 2 điểm tần số)."""
        if len(self.frequencies) == 1:
            return self.s_matrices[0]

        order = np.argsort(self.frequencies)
        freqs = self.frequencies[order]
        mats = self.s_matrices[order]

        exact_idx = int(np.argmin(np.abs(freqs - f_hz)))
        if abs(freqs[exact_idx] - f_hz) < 1e-3:
            return mats[exact_idx]

        f_clamped = float(np.clip(f_hz, freqs[0], freqs[-1]))
        s_interp = np.zeros((2, 2), dtype=complex)
        for r in range(2):
            for c in range(2):
                mags = np.abs(mats[:, r, c])
                angs = np.unwrap(np.angle(mats[:, r, c]))
                mag_v = float(np.interp(f_clamped, freqs, mags))
                ang_v = float(np.interp(f_clamped, freqs, angs))
                s_interp[r, c] = mag_v * np.exp(1j * ang_v)
        return s_interp


@dataclass(frozen=True)
class NoiseParameters:
    """Immutable container for 4-parameter Noise data with frequency interpolation."""
    frequencies: np.ndarray
    f_min_db: np.ndarray
    gamma_opt: np.ndarray
    r_n: np.ndarray

    def get_at_freq(self, f_hz: float) -> Tuple[float, complex, float]:
        """Trả về (Fmin_dB, gamma_opt, rn) tại f_hz (có nội suy)."""
        if len(self.frequencies) == 1:
            return float(self.f_min_db[0]), complex(self.gamma_opt[0]), float(self.r_n[0])

        order = np.argsort(self.frequencies)
        freqs = self.frequencies[order]
        fmins = self.f_min_db[order]
        gopts = self.gamma_opt[order]
        rns = self.r_n[order]

        f_clamped = float(np.clip(f_hz, freqs[0], freqs[-1]))
        fmin_v = float(np.interp(f_clamped, freqs, fmins))
        rn_v = float(np.interp(f_clamped, freqs, rns))
        gmag_v = float(np.interp(f_clamped, freqs, np.abs(gopts)))
        gang_v = float(np.interp(f_clamped, freqs, np.unwrap(np.angle(gopts))))
        return fmin_v, gmag_v * np.exp(1j * gang_v), rn_v


@dataclass(frozen=True)
class MatchingNetworkResult:
    """Thông số mạch phối hợp đã tổng hợp cho ngõ vào hoặc ngõ ra."""
    type: str  # 'single_stub' or 'l_section'
    gamma_target: complex
    z_target: complex
    topology: str
    stub_result: Optional[SingleStubResult] = None
    l_section_result: Optional[LSectionResult] = None
    physical_dimensions: Optional[Dict[str, float]] = None
    l_section_options: Tuple[LSectionResult, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class DesignState:
    """Immutable Global State cho chuỗi xử lý Dataflow DAG."""
    device_name: str = "Unknown"
    s2p_filename: Optional[str] = None
    s_data: Optional[SParameterData] = None
    noise_data: Optional[NoiseParameters] = None
    target_frequency: float = 0.0
    z0: float = 50.0
    bilateral: bool = True

    stability: Optional[StabilityResult] = None
    sfg_breakdown: Optional[Dict[str, object]] = None

    gamma_ms: Optional[complex] = None
    gamma_ml: Optional[complex] = None
    mag_db: Optional[float] = None

    chosen_gamma_s: Optional[complex] = None
    chosen_gamma_l: Optional[complex] = None
    achieved_gt_db: Optional[float] = None
    achieved_nf_db: Optional[float] = None
    vswr_in: Optional[float] = None
    vswr_out: Optional[float] = None
    tradeoff_feasible: Optional[bool] = None

    input_matching: Optional[MatchingNetworkResult] = None
    output_matching: Optional[MatchingNetworkResult] = None
    co_simulation: Optional[CoSimulationResult] = None

    warnings: Tuple[str, ...] = field(default_factory=tuple)
    execution_trace: Tuple[str, ...] = field(default_factory=tuple)

    def with_update(self, **kwargs) -> "DesignState":
        """Trả về bản sao DesignState mới với các trường đã cập nhật."""
        fields = {f.name: getattr(self, f.name) for f in self.__dataclass_fields__.values()}
        fields.update(kwargs)
        return DesignState(**fields)
