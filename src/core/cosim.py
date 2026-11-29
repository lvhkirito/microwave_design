"""
Closed-Loop Circuit Co-Simulation Engine (Pure Python & NumPy ABCD Cascade)
and Qucs-S (qucsator_rf) Single-Stub Verification & Netlist/Schematic Exporter.

100% Pure Python & NumPy for all RF calculations (Zero scikit-rf imports).
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 4 (ABCD matrices) & Chapter 12.
"""

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import List, Optional, Tuple
import numpy as np

from src.core.matching import LSectionResult


C_0 = 299792458.0  # Speed of light in vacuum (m/s)


@dataclass
class CoSimulationResult:
    """Kết quả mô phỏng lại toàn mạch qua chuỗi ma trận ABCD hoặc Qucs-S."""
    frequencies: np.ndarray
    s11_db: np.ndarray
    s21_db: np.ndarray
    s12_db: np.ndarray
    s22_db: np.ndarray
    gt_db: np.ndarray
    vswr_in: np.ndarray
    vswr_out: np.ndarray
    simulator: str = "abcd_python"
    s_matrices: Optional[np.ndarray] = None


def s_to_abcd(S: np.ndarray, z0: float = 50.0) -> np.ndarray:
    """Chuyển đổi ma trận tán xạ 2x2 S sang ma trận truyền sóng ABCD (Pozar Table 4.2)."""
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])

    denom = 2.0 * s21
    if abs(denom) < 1e-15:
        denom = 1e-15 + 0.0j

    a = ((1.0 + s11) * (1.0 - s22) + s12 * s21) / denom
    b = z0 * ((1.0 + s11) * (1.0 + s22) - s12 * s21) / denom
    c = ((1.0 - s11) * (1.0 - s22) - s12 * s21) / (z0 * denom)
    d = ((1.0 - s11) * (1.0 + s22) + s12 * s21) / denom

    return np.array([[a, b], [c, d]], dtype=complex)


def abcd_to_s(abcd: np.ndarray, z0: float = 50.0) -> np.ndarray:
    """Chuyển đổi ma trận truyền sóng 2x2 ABCD sang ma trận tán xạ S (Pozar Table 4.2)."""
    a = complex(abcd[0, 0])
    b = complex(abcd[0, 1])
    c = complex(abcd[1, 0])
    d = complex(abcd[1, 1])

    denom = a + b / z0 + c * z0 + d
    if abs(denom) < 1e-15:
        denom = 1e-15 + 0.0j

    s11 = (a + b / z0 - c * z0 - d) / denom
    s12 = 2.0 * (a * d - b * c) / denom
    s21 = 2.0 / denom
    s22 = (-a + b / z0 - c * z0 + d) / denom

    return np.array([[s11, s12], [s21, s22]], dtype=complex)


def tline_abcd(theta_rad: float, z0: float = 50.0) -> np.ndarray:
    """Ma trận ABCD của đường truyền lý tưởng chiều dài điện theta (rad)."""
    cos_th = np.cos(theta_rad)
    sin_th = np.sin(theta_rad)
    return np.array([
        [cos_th, 1j * z0 * sin_th],
        [1j * (1.0 / z0) * sin_th, cos_th]
    ], dtype=complex)


def shunt_stub_abcd(theta_rad: float, stub_type: str = "open", z0: float = 50.0) -> np.ndarray:
    """Ma trận ABCD của dây chêm song song hở mạch ('open') hoặc ngắn mạch ('short')."""
    y0 = 1.0 / z0
    if stub_type == "open":
        y_stub = 1j * y0 * np.tan(theta_rad)
    else:
        tan_th = np.tan(theta_rad)
        y_stub = -1j * y0 / (tan_th if abs(tan_th) > 1e-12 else 1e-12)
    return np.array([[1.0, 0.0], [y_stub, 1.0]], dtype=complex)


def series_element_abcd(comp_type: str, value: float, omega: float) -> np.ndarray:
    """Ma trận ABCD của phần tử nối tiếp L hoặc C."""
    if comp_type == "L":
        z = 1j * omega * value
    else:
        if abs(value) < 1e-18:
            z = 0.0j
        else:
            z = -1j / max(1e-18, omega * value)
    return np.array([[1.0, z], [0.0, 1.0]], dtype=complex)


def shunt_element_abcd(comp_type: str, value: float, omega: float) -> np.ndarray:
    """Ma trận ABCD của phần tử song song L hoặc C."""
    if comp_type == "C":
        y = 1j * omega * value
    else:
        if abs(value) < 1e-18:
            y = 0.0j
        else:
            y = -1j / max(1e-18, omega * value)
    return np.array([[1.0, 0.0], [y, 1.0]], dtype=complex)


def l_section_abcd(lsec: LSectionResult, freq_hz: float, reverse: bool = False) -> np.ndarray:
    """
    Ma trận ABCD của mạch L-section tại tần số freq_hz.
    Mặc định synthesize_l_section trả về (comp1 -> comp2) tính từ phía tải z_load về nguồn z0.
    - Ngõ ra (transistor -> load Z0): reverse=False (transistor ở phía comp1).
    - Ngõ vào (source Z0 -> transistor): reverse=True (Z0 ở phía comp2, transistor ở phía comp1).
    """
    omega = 2.0 * np.pi * freq_hz
    if lsec.topology == "shunt_then_series":
        m_comp1 = shunt_element_abcd(lsec.comp1_type, lsec.comp1_value, omega)
        m_comp2 = series_element_abcd(lsec.comp2_type, lsec.comp2_value, omega)
    else:
        m_comp1 = series_element_abcd(lsec.comp1_type, lsec.comp1_value, omega)
        m_comp2 = shunt_element_abcd(lsec.comp2_type, lsec.comp2_value, omega)

    return (m_comp2 @ m_comp1) if reverse else (m_comp1 @ m_comp2)


def _interpolate_s_matrix(frequencies: np.ndarray, s_matrices: np.ndarray, target_freq: float) -> np.ndarray:
    """
    Nội suy tuyến tính theo tọa độ cực (Biên độ |S| và Pha liên tục unwrap) trên lưới tần số.
    Khớp chuẩn nội suy RF CAD (ADS/AWR/Qucs-S SPfile Data='polar' Interpolator='linear').
    """
    if len(frequencies) == 1:
        return s_matrices[0]
    order = np.argsort(frequencies)
    freqs_sorted = frequencies[order]
    s_sorted = s_matrices[order]
    f_clamped = float(np.clip(target_freq, freqs_sorted[0], freqs_sorted[-1]))

    exact_idx = int(np.argmin(np.abs(freqs_sorted - f_clamped)))
    if abs(freqs_sorted[exact_idx] - f_clamped) < 1e-3:
        return s_sorted[exact_idx]

    s_out = np.zeros((2, 2), dtype=complex)
    for r in range(2):
        for c in range(2):
            mags = np.abs(s_sorted[:, r, c])
            angs = np.unwrap(np.angle(s_sorted[:, r, c]))
            mag_v = float(np.interp(f_clamped, freqs_sorted, mags))
            ang_v = float(np.interp(f_clamped, freqs_sorted, angs))
            s_out[r, c] = mag_v * np.exp(1j * ang_v)
    return s_out


def verify_broadband_stability(cosim: CoSimulationResult) -> dict:
    """
    Kiểm tra độ ổn định băng rộng của toàn mạch khuếch đại sau phối hợp trên toàn dải quét
    (Pozar Ví dụ 12.3 trang 575): yêu cầu |S11_tot(f)| < 1 và |S22_tot(f)| < 1 tại mọi tần số.
    """
    if cosim.s_matrices is not None and len(cosim.s_matrices) == len(cosim.frequencies):
        s11_mag = np.abs(cosim.s_matrices[:, 0, 0])
        s22_mag = np.abs(cosim.s_matrices[:, 1, 1])
    else:
        s11_mag = 10.0 ** (cosim.s11_db / 20.0)
        s22_mag = 10.0 ** (cosim.s22_db / 20.0)

    idx_s11 = int(np.argmax(s11_mag))
    idx_s22 = int(np.argmax(s22_mag))
    max_s11 = float(s11_mag[idx_s11])
    max_s22 = float(s22_mag[idx_s22])
    return {
        "is_stable": bool(max_s11 < 1.0 and max_s22 < 1.0),
        "max_s11_mag": max_s11,
        "max_s22_mag": max_s22,
        "worst_freq_s11_hz": float(cosim.frequencies[idx_s11]),
        "worst_freq_s22_hz": float(cosim.frequencies[idx_s22]),
    }


def calculate_cosim_bandwidth_and_rl(cosim: CoSimulationResult, f0_hz: float) -> dict:
    """
    Tính Input/Output Return Loss tại f0 và băng thông tương đối (1-dB từ đỉnh và ±1 dB quanh f0)
    theo chuẩn đánh giá của Pozar Ví dụ 12.3 (BW 1-dB ≈ 2.5%) & Ví dụ 12.4 (BW ±1 dB ≈ 25%).
    """
    freqs = cosim.frequencies
    s21 = cosim.s21_db
    idx_f0 = int(np.argmin(np.abs(freqs - f0_hz)))

    rl_in_db = float(-cosim.s11_db[idx_f0])
    rl_out_db = float(-cosim.s22_db[idx_f0])
    g_f0 = float(s21[idx_f0])

    def _contiguous_bw_pct(mask: np.ndarray) -> float:
        if not mask[idx_f0]:
            return 0.0
        lo = idx_f0
        while lo > 0 and mask[lo - 1]:
            lo -= 1
        hi = idx_f0
        while hi < len(freqs) - 1 and mask[hi + 1]:
            hi += 1
        return float(100.0 * (freqs[hi] - freqs[lo]) / f0_hz)

    bw_1db_pct = _contiguous_bw_pct(s21 >= (g_f0 - 1.0))
    bw_pm1db_pct = _contiguous_bw_pct(np.abs(s21 - g_f0) <= 1.0)

    return {
        "rl_in_db": rl_in_db,
        "rl_out_db": rl_out_db,
        "gain_at_f0_db": g_f0,
        "bw_1db_pct": bw_1db_pct,
        "bw_pm1db_pct": bw_pm1db_pct,
    }


def _extract_cosim_metrics(freqs: np.ndarray, s_total_list: List[np.ndarray], simulator: str) -> CoSimulationResult:
    """Chuyển danh sách S_total(f) thành CoSimulationResult."""
    s11_db, s21_db, s12_db, s22_db = [], [], [], []
    vswr_in_list, vswr_out_list = [], []

    for s_tot in s_total_list:
        s11 = s_tot[0, 0]
        s12 = s_tot[0, 1]
        s21 = s_tot[1, 0]
        s22 = s_tot[1, 1]

        s11_db.append(20.0 * np.log10(max(1e-6, abs(s11))))
        s21_db.append(20.0 * np.log10(max(1e-6, abs(s21))))
        s12_db.append(20.0 * np.log10(max(1e-6, abs(s12))))
        s22_db.append(20.0 * np.log10(max(1e-6, abs(s22))))

        s11_mag = min(0.9999, abs(s11))
        s22_mag = min(0.9999, abs(s22))
        vswr_in_list.append((1.0 + s11_mag) / (1.0 - s11_mag))
        vswr_out_list.append((1.0 + s22_mag) / (1.0 - s22_mag))

    s21_arr = np.array(s21_db, dtype=float)
    return CoSimulationResult(
        frequencies=np.array(freqs, dtype=float),
        s11_db=np.array(s11_db, dtype=float),
        s21_db=s21_arr,
        s12_db=np.array(s12_db, dtype=float),
        s22_db=np.array(s22_db, dtype=float),
        gt_db=s21_arr.copy(),
        vswr_in=np.array(vswr_in_list, dtype=float),
        vswr_out=np.array(vswr_out_list, dtype=float),
        simulator=simulator,
        s_matrices=np.array(s_total_list, dtype=complex),
    )


def run_single_stub_cosim(
    frequencies: np.ndarray,
    s_matrices: np.ndarray,
    f0_hz: float,
    in_d_lambda: float,
    in_l_lambda: float,
    out_d_lambda: float,
    out_l_lambda: float,
    stub_type: str = "open",
    f_start_hz: Optional[float] = None,
    f_stop_hz: Optional[float] = None,
    n_points: int = 101,
    z0: float = 50.0,
) -> CoSimulationResult:
    """
    Mô phỏng mạch khuếch đại phối hợp Single-Stub (hỗ trợ cả 'open' và 'short') qua chuỗi ABCD.
    Cấu trúc: Port1(Z0) -> ShuntStub(l1) -> TLine(d1) -> Transistor -> TLine(d2) -> ShuntStub(l2) -> Port2(Z0).
    """
    if f_start_hz is None:
        f_start_hz = 0.75 * f0_hz
    if f_stop_hz is None:
        f_stop_hz = 1.25 * f0_hz

    freqs_sweep = np.linspace(f_start_hz, f_stop_hz, n_points)
    s_arr = np.array(s_matrices, dtype=complex)
    s_totals: List[np.ndarray] = []

    for f in freqs_sweep:
        ratio = f / f0_hz
        m_in = (
            shunt_stub_abcd(2.0 * np.pi * in_l_lambda * ratio, stub_type=stub_type, z0=z0)
            @ tline_abcd(2.0 * np.pi * in_d_lambda * ratio, z0=z0)
        )
        s_dev = _interpolate_s_matrix(frequencies, s_arr, f)
        m_dev = s_to_abcd(s_dev, z0=z0)
        m_out = (
            tline_abcd(2.0 * np.pi * out_d_lambda * ratio, z0=z0)
            @ shunt_stub_abcd(2.0 * np.pi * out_l_lambda * ratio, stub_type=stub_type, z0=z0)
        )
        s_totals.append(abcd_to_s(m_in @ m_dev @ m_out, z0=z0))

    return _extract_cosim_metrics(freqs_sweep, s_totals, simulator=f"abcd_single_stub_{stub_type}")


def run_l_section_cosim(
    frequencies: np.ndarray,
    s_matrices: np.ndarray,
    f0_hz: float,
    in_lsec: LSectionResult,
    out_lsec: LSectionResult,
    f_start_hz: Optional[float] = None,
    f_stop_hz: Optional[float] = None,
    n_points: int = 101,
    z0: float = 50.0,
) -> CoSimulationResult:
    """
    Mô phỏng mạch khuếch đại phối hợp L-section LC qua chuỗi ma trận ABCD.
    Chiều đấu nối vật lý chuẩn (khi synthesize_l_section nhận conj(Z_target)):
    - Ngõ vào: Port1(Z0) -> comp2 -> comp1 -> Gate (reverse=True)
    - Ngõ ra: Drain -> comp1 -> comp2 -> Port2(Z0) (reverse=False)
    """
    if f_start_hz is None:
        f_start_hz = 0.75 * f0_hz
    if f_stop_hz is None:
        f_stop_hz = 1.25 * f0_hz

    freqs_sweep = np.linspace(f_start_hz, f_stop_hz, n_points)
    s_arr = np.array(s_matrices, dtype=complex)
    s_totals: List[np.ndarray] = []

    for f in freqs_sweep:
        m_in = l_section_abcd(in_lsec, f, reverse=True)
        s_dev = _interpolate_s_matrix(frequencies, s_arr, f)
        m_dev = s_to_abcd(s_dev, z0=z0)
        m_out = l_section_abcd(out_lsec, f, reverse=False)
        s_totals.append(abcd_to_s(m_in @ m_dev @ m_out, z0=z0))

    return _extract_cosim_metrics(freqs_sweep, s_totals, simulator="abcd_l_section")


def generate_qucss_single_stub_netlist(
    s2p_filename: str,
    f0_hz: float,
    in_d_lambda: float,
    in_l_lambda: float,
    out_d_lambda: float,
    out_l_lambda: float,
    stub_type: str = "open",
    f_start_hz: Optional[float] = None,
    f_stop_hz: Optional[float] = None,
    n_points: int = 101,
    z0: float = 50.0,
) -> str:
    """Sinh netlist chuẩn cho Qucsator RF (Qucs-S RF backend) mô phỏng mạch Single-Stub."""
    if f_start_hz is None:
        f_start_hz = 0.75 * f0_hz
    if f_stop_hz is None:
        f_stop_hz = 1.25 * f0_hz

    lambda0_mm = (C_0 / f0_hz) * 1e3
    d1_mm = in_d_lambda * lambda0_mm
    l1_mm = in_l_lambda * lambda0_mm
    d2_mm = out_d_lambda * lambda0_mm
    l2_mm = out_l_lambda * lambda0_mm

    lines = [
        f"# Qucs-S (Qucsator RF) Single-Stub Amplifier Verification Netlist ({stub_type.upper()} stub)",
        f"# Center frequency f0 = {f0_hz/1e9:.4f} GHz, Z0 = {z0:.1f} Ohm",
        f'Pac:P1 _in gnd Num="1" Z="{z0:.6g} Ohm" P="0 dBm" f="{f0_hz/1e9:.6g} GHz"',
        f'TLIN:Stub_In _in _stub_in_end Z="{z0:.6g} Ohm" L="{l1_mm:.6f} mm"',
    ]
    if stub_type == "open":
        lines.append('R:R_Open_In _stub_in_end gnd R="1e12 Ohm"')
    else:
        lines.append('R:R_Short_In _stub_in_end gnd R="1e-6 Ohm"')

    lines.extend([
        f'TLIN:Line_In _in _gate Z="{z0:.6g} Ohm" L="{d1_mm:.6f} mm"',
        f'SPfile:DUT _gate _drain gnd File="{s2p_filename}" Data="polar" Interpolator="linear"',
        f'TLIN:Line_Out _drain _out Z="{z0:.6g} Ohm" L="{d2_mm:.6f} mm"',
        f'TLIN:Stub_Out _out _stub_out_end Z="{z0:.6g} Ohm" L="{l2_mm:.6f} mm"',
    ])
    if stub_type == "open":
        lines.append('R:R_Open_Out _stub_out_end gnd R="1e12 Ohm"')
    else:
        lines.append('R:R_Short_Out _stub_out_end gnd R="1e-6 Ohm"')

    lines.extend([
        f'Pac:P2 _out gnd Num="2" Z="{z0:.6g} Ohm" P="0 dBm" f="{f0_hz/1e9:.6g} GHz"',
        f'.SP:SP1 Type="lin" Start="{f_start_hz/1e9:.6g} GHz" Stop="{f_stop_hz/1e9:.6g} GHz" Points="{n_points}" Noise="no"',
    ])
    return "\n".join(lines) + "\n"


def generate_qucss_single_stub_schematic(
    s2p_filename: str,
    f0_hz: float,
    in_d_lambda: float,
    in_l_lambda: float,
    out_d_lambda: float,
    out_l_lambda: float,
    stub_type: str = "open",
    f_start_hz: Optional[float] = None,
    f_stop_hz: Optional[float] = None,
    n_points: int = 101,
    z0: float = 50.0,
) -> str:
    """Sinh file sơ đồ nguyên lý Qucs-S (.sch) mở được trực tiếp trong GUI Qucs-S."""
    if f_start_hz is None:
        f_start_hz = 0.75 * f0_hz
    if f_stop_hz is None:
        f_stop_hz = 1.25 * f0_hz

    lambda0_mm = (C_0 / f0_hz) * 1e3
    d1_mm = in_d_lambda * lambda0_mm
    l1_mm = in_l_lambda * lambda0_mm
    d2_mm = out_d_lambda * lambda0_mm
    l2_mm = out_l_lambda * lambda0_mm
    r_term = "1e12 Ohm" if stub_type == "open" else "1e-6 Ohm"

    return f"""<Qucs Schematic 24.3.2>
<Properties>
  <View=0,-60,960,520,1,0,0>
  <Grid=10,10,1>
  <DataSet=amplifier_single_stub.dat>
  <DataDisplay=amplifier_single_stub.dpl>
  <OpenDisplay=0>
  <Script=amplifier_single_stub.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=Title>
  <FrameText1=Single-Stub Amplifier ({stub_type})>
  <FrameText2=KTSCT De Tai 9>
  <FrameText3=f0={f0_hz/1e9:.3f} GHz>
</Properties>
<Symbol>
</Symbol>
<Components>
  <Pac P1 1 80 220 -26 -62 0 1 "1" 1 "{z0:.6g} Ohm" 1 "0 dBm" 0 "{f0_hz/1e9:.6g} GHz" 0 "26.85" 0>
  <GND * 1 80 250 0 0 0 0>
  <TLIN Stub_In 1 180 290 18 -26 0 1 "{z0:.6g} Ohm" 1 "{l1_mm:.6f} mm" 1 "0 dB" 0 "26.85" 0>
  <R R_Stub_In 1 180 370 15 -26 0 1 "{r_term}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <GND * 1 180 400 0 0 0 0>
  <TLIN Line_In 1 260 190 -26 -40 0 0 "{z0:.6g} Ohm" 1 "{d1_mm:.6f} mm" 1 "0 dB" 0 "26.85" 0>
  <SPfile X1 1 380 190 -26 -58 0 0 "{s2p_filename}" 1 "polar" 0 "linear" 0 "open" 0 "2" 0>
  <GND * 1 380 220 0 0 0 0>
  <TLIN Line_Out 1 500 190 -26 -40 0 0 "{z0:.6g} Ohm" 1 "{d2_mm:.6f} mm" 1 "0 dB" 0 "26.85" 0>
  <TLIN Stub_Out 1 580 290 18 -26 0 1 "{z0:.6g} Ohm" 1 "{l2_mm:.6f} mm" 1 "0 dB" 0 "26.85" 0>
  <R R_Stub_Out 1 580 370 15 -26 0 1 "{r_term}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <GND * 1 580 400 0 0 0 0>
  <Pac P2 1 680 220 18 -62 0 1 "2" 1 "{z0:.6g} Ohm" 1 "0 dBm" 0 "{f0_hz/1e9:.6g} GHz" 0 "26.85" 0>
  <GND * 1 680 250 0 0 0 0>
  <.SP SP1 1 100 60 0 60 0 0 "lin" 1 "{f_start_hz/1e9:.6g} GHz" 1 "{f_stop_hz/1e9:.6g} GHz" 1 "{n_points}" 1 "no" 0 "1" 0 "2" 0 "no" 0 "no" 0>
</Components>
<Wires>
  <80 190 180 190 "" 0 0 0 "">
  <180 190 230 190 "" 0 0 0 "">
  <180 190 180 260 "" 0 0 0 "">
  <180 320 180 340 "" 0 0 0 "">
  <290 190 350 190 "" 0 0 0 "">
  <410 190 470 190 "" 0 0 0 "">
  <530 190 580 190 "" 0 0 0 "">
  <580 190 680 190 "" 0 0 0 "">
  <580 190 580 260 "" 0 0 0 "">
  <580 320 580 340 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
</Paintings>
"""


def _fmt_lc_qucs_val(comp_type: str, value: float) -> str:
    """Định dạng giá trị L (nH) / C (pF) chuẩn Qucsator RF."""
    if comp_type == "L":
        return f"{value * 1e9:.6f} nH"
    return f"{value * 1e12:.6f} pF"


def _net_lc_line(name: str, comp_type: str, value: float, n1: str, n2: str) -> str:
    """Sinh 1 dòng netlist Qucsator RF cho phần tử L hoặc C."""
    val_str = _fmt_lc_qucs_val(comp_type, value)
    if comp_type == "L":
        return f'L:{name} {n1} {n2} L="{val_str}"'
    return f'C:{name} {n1} {n2} C="{val_str}"'


def generate_qucss_l_section_netlist(
    s2p_filename: str,
    f0_hz: float,
    in_lsec: LSectionResult,
    out_lsec: LSectionResult,
    f_start_hz: Optional[float] = None,
    f_stop_hz: Optional[float] = None,
    n_points: int = 101,
    z0: float = 50.0,
) -> str:
    """Sinh netlist chuẩn cho Qucsator RF mô phỏng mạch khuếch đại phối hợp L-Section (LC)."""
    if f_start_hz is None:
        f_start_hz = 0.75 * f0_hz
    if f_stop_hz is None:
        f_stop_hz = 1.25 * f0_hz

    lines = [
        "# Qucs-S (Qucsator RF) L-Section LC Amplifier Verification Netlist",
        f"# Center frequency f0 = {f0_hz/1e9:.4f} GHz, Z0 = {z0:.1f} Ohm",
        f'Pac:P1 _in gnd Num="1" Z="{z0:.6g} Ohm" P="0 dBm" f="{f0_hz/1e9:.6g} GHz"',
    ]

    # Ngõ vào: Port1(_in) -> comp2 -> comp1 -> Gate(_gate)
    if in_lsec.topology == "series_then_shunt":
        # comp2 = shunt tại _in, comp1 = series từ _in -> _gate
        if in_lsec.comp2_value > 1e-18:
            lines.append(_net_lc_line("In_Shunt", in_lsec.comp2_type, in_lsec.comp2_value, "_in", "gnd"))
        if in_lsec.comp1_value > 1e-18:
            lines.append(_net_lc_line("In_Series", in_lsec.comp1_type, in_lsec.comp1_value, "_in", "_gate"))
        else:
            lines.append('R:In_Short _in _gate R="1e-6 Ohm"')
    else:
        # shunt_then_series: comp2 = series từ _in -> _gate, comp1 = shunt tại _gate
        if in_lsec.comp2_value > 1e-18:
            lines.append(_net_lc_line("In_Series", in_lsec.comp2_type, in_lsec.comp2_value, "_in", "_gate"))
        else:
            lines.append('R:In_Short _in _gate R="1e-6 Ohm"')
        if in_lsec.comp1_value > 1e-18:
            lines.append(_net_lc_line("In_Shunt", in_lsec.comp1_type, in_lsec.comp1_value, "_gate", "gnd"))

    lines.append(f'SPfile:DUT _gate _drain gnd File="{s2p_filename}" Data="polar" Interpolator="linear"')

    # Ngõ ra: Drain(_drain) -> comp1 -> comp2 -> Port2(_out)
    if out_lsec.topology == "series_then_shunt":
        # comp1 = series từ _drain -> _out, comp2 = shunt tại _out
        if out_lsec.comp1_value > 1e-18:
            lines.append(_net_lc_line("Out_Series", out_lsec.comp1_type, out_lsec.comp1_value, "_drain", "_out"))
        else:
            lines.append('R:Out_Short _drain _out R="1e-6 Ohm"')
        if out_lsec.comp2_value > 1e-18:
            lines.append(_net_lc_line("Out_Shunt", out_lsec.comp2_type, out_lsec.comp2_value, "_out", "gnd"))
    else:
        # shunt_then_series: comp1 = shunt tại _drain, comp2 = series từ _drain -> _out
        if out_lsec.comp1_value > 1e-18:
            lines.append(_net_lc_line("Out_Shunt", out_lsec.comp1_type, out_lsec.comp1_value, "_drain", "gnd"))
        if out_lsec.comp2_value > 1e-18:
            lines.append(_net_lc_line("Out_Series", out_lsec.comp2_type, out_lsec.comp2_value, "_drain", "_out"))
        else:
            lines.append('R:Out_Short _drain _out R="1e-6 Ohm"')

    lines.extend([
        f'Pac:P2 _out gnd Num="2" Z="{z0:.6g} Ohm" P="0 dBm" f="{f0_hz/1e9:.6g} GHz"',
        f'.SP:SP1 Type="lin" Start="{f_start_hz/1e9:.6g} GHz" Stop="{f_stop_hz/1e9:.6g} GHz" Points="{n_points}" Noise="no"',
    ])
    return "\n".join(lines) + "\n"


def generate_qucss_l_section_schematic(
    s2p_filename: str,
    f0_hz: float,
    in_lsec: LSectionResult,
    out_lsec: LSectionResult,
    f_start_hz: Optional[float] = None,
    f_stop_hz: Optional[float] = None,
    n_points: int = 101,
    z0: float = 50.0,
) -> str:
    """Sinh file sơ đồ nguyên lý Qucs-S (.sch) chuẩn cho mạch phối hợp L-Section (LC)."""
    if f_start_hz is None:
        f_start_hz = 0.75 * f0_hz
    if f_stop_hz is None:
        f_stop_hz = 1.25 * f0_hz

    def _sch_series_comp(name: str, comp_type: str, value: float, cx: int, cy: int) -> str:
        val_str = _fmt_lc_qucs_val(comp_type, value)
        if comp_type == "L":
            return f'  <L {name} 1 {cx} {cy} -26 -40 0 0 "{val_str}" 1 "" 0>'
        return f'  <C {name} 1 {cx} {cy} -26 -40 0 0 "{val_str}" 1 "" 0 "neutral" 0>'

    def _sch_shunt_comp(name: str, comp_type: str, value: float, cx: int, cy: int) -> str:
        val_str = _fmt_lc_qucs_val(comp_type, value)
        if comp_type == "L":
            return f'  <L {name} 1 {cx} {cy} 17 -26 0 1 "{val_str}" 1 "" 0>'
        return f'  <C {name} 1 {cx} {cy} 17 -26 0 1 "{val_str}" 1 "" 0 "neutral" 0>'

    comps = [
        f'  <Pac P1 1 80 220 -26 -62 0 1 "1" 1 "{z0:.6g} Ohm" 1 "0 dBm" 0 "{f0_hz/1e9:.6g} GHz" 0 "26.85" 0>',
        "  <GND * 1 80 250 0 0 0 0>",
    ]
    wires = []

    # Input L-section: Port1(80,190) -> Series@(260,190) [pins 230..290] -> Gate(350,190)
    if in_lsec.topology == "series_then_shunt":
        in_ser_t, in_ser_v = in_lsec.comp1_type, in_lsec.comp1_value
        in_sh_t, in_sh_v = in_lsec.comp2_type, in_lsec.comp2_value
        in_sh_x = 180
    else:
        in_ser_t, in_ser_v = in_lsec.comp2_type, in_lsec.comp2_value
        in_sh_t, in_sh_v = in_lsec.comp1_type, in_lsec.comp1_value
        in_sh_x = 320

    if in_ser_v > 1e-18:
        comps.append(_sch_series_comp("In_Ser", in_ser_t, in_ser_v, 260, 190))
        wires.append('  <80 190 230 190 "" 0 0 0 "">')
        wires.append('  <290 190 350 190 "" 0 0 0 "">')
    else:
        wires.append('  <80 190 350 190 "" 0 0 0 "">')

    if in_sh_v > 1e-18:
        comps.append(_sch_shunt_comp("In_Sh", in_sh_t, in_sh_v, in_sh_x, 290))
        comps.append(f"  <GND * 1 {in_sh_x} 320 0 0 0 0>")
        wires.append(f'  <{in_sh_x} 190 {in_sh_x} 260 "" 0 0 0 "">')

    # DUT 2-port SPfile
    comps.append(f'  <SPfile X1 1 380 190 -26 -58 0 0 "{s2p_filename}" 1 "polar" 0 "linear" 0 "open" 0 "2" 0>')
    comps.append("  <GND * 1 380 220 0 0 0 0>")

    # Output L-section: Drain(410,190) -> Series@(500,190) [pins 470..530] -> Port2(680,190)
    if out_lsec.topology == "series_then_shunt":
        out_ser_t, out_ser_v = out_lsec.comp1_type, out_lsec.comp1_value
        out_sh_t, out_sh_v = out_lsec.comp2_type, out_lsec.comp2_value
        out_sh_x = 580
    else:
        out_ser_t, out_ser_v = out_lsec.comp2_type, out_lsec.comp2_value
        out_sh_t, out_sh_v = out_lsec.comp1_type, out_lsec.comp1_value
        out_sh_x = 440

    if out_ser_v > 1e-18:
        comps.append(_sch_series_comp("Out_Ser", out_ser_t, out_ser_v, 500, 190))
        wires.append('  <410 190 470 190 "" 0 0 0 "">')
        wires.append('  <530 190 680 190 "" 0 0 0 "">')
    else:
        wires.append('  <410 190 680 190 "" 0 0 0 "">')

    if out_sh_v > 1e-18:
        comps.append(_sch_shunt_comp("Out_Sh", out_sh_t, out_sh_v, out_sh_x, 290))
        comps.append(f"  <GND * 1 {out_sh_x} 320 0 0 0 0>")
        wires.append(f'  <{out_sh_x} 190 {out_sh_x} 260 "" 0 0 0 "">')

    comps.extend([
        f'  <Pac P2 1 680 220 18 -62 0 1 "2" 1 "{z0:.6g} Ohm" 1 "0 dBm" 0 "{f0_hz/1e9:.6g} GHz" 0 "26.85" 0>',
        "  <GND * 1 680 250 0 0 0 0>",
        f'  <.SP SP1 1 100 60 0 60 0 0 "lin" 1 "{f_start_hz/1e9:.6g} GHz" 1 "{f_stop_hz/1e9:.6g} GHz" 1 "{n_points}" 1 "no" 0 "1" 0 "2" 0 "no" 0 "no" 0>',
    ])

    comps_block = "\n".join(comps)
    wires_block = "\n".join(wires)
    return f"""<Qucs Schematic 24.3.2>
<Properties>
  <View=0,-60,960,520,1,0,0>
  <Grid=10,10,1>
  <DataSet=amplifier_l_section.dat>
  <DataDisplay=amplifier_l_section.dpl>
  <OpenDisplay=0>
  <Script=amplifier_l_section.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=Title>
  <FrameText1=L-Section LC Amplifier>
  <FrameText2=KTSCT De Tai 9>
  <FrameText3=f0={f0_hz/1e9:.3f} GHz>
</Properties>
<Symbol>
</Symbol>
<Components>
{comps_block}
</Components>
<Wires>
{wires_block}
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
</Paintings>
"""


def _parse_qucs_dataset(dataset_text: str) -> Tuple[np.ndarray, List[np.ndarray]]:
    """Parse output XML-like <Qucs Dataset> từ qucsator_rf."""
    freq_match = re.search(r"<indep frequency \d+>(.*?)</indep>", dataset_text, re.S)
    if not freq_match:
        raise RuntimeError("Không tìm thấy trục tần số trong kết quả qucsator_rf.")

    freqs = np.array([float(tok) for tok in freq_match.group(1).split()], dtype=float)

    def _parse_complex_col(name: str) -> np.ndarray:
        m = re.search(rf"<dep {re.escape(name)} frequency>(.*?)</dep>", dataset_text, re.S)
        if not m:
            raise RuntimeError(f"Không tìm thấy dữ liệu {name} trong kết quả qucsator_rf.")
        vals = []
        for line in m.group(1).strip().splitlines():
            s = line.strip().replace("+j", "+").replace("-j", "-")
            # Format: <real><sign>j<imag> -> convert to Python complex
            raw = line.strip()
            jm = re.match(r"^([+-]?[0-9.eE+-]+)([+-])j([0-9.eE+-]+)$", raw)
            if jm:
                re_v = float(jm.group(1))
                im_v = float(jm.group(3)) * (-1.0 if jm.group(2) == "-" else 1.0)
                vals.append(complex(re_v, im_v))
            else:
                vals.append(complex(float(raw), 0.0))
        return np.array(vals, dtype=complex)

    s11 = _parse_complex_col("S[1,1]")
    s12 = _parse_complex_col("S[1,2]")
    s21 = _parse_complex_col("S[2,1]")
    s22 = _parse_complex_col("S[2,2]")

    s_list = [
        np.array([[s11[i], s12[i]], [s21[i], s22[i]]], dtype=complex)
        for i in range(len(freqs))
    ]
    return freqs, s_list


def run_qucss_simulation(netlist_text: str, working_dir: str, timeout_s: float = 10.0) -> CoSimulationResult:
    """Chạy mô phỏng trực tiếp bằng qucsator_rf (engine của Qucs-S) và trả về kết quả."""
    exe = shutil.which("qucsator_rf")
    if exe is None:
        raise RuntimeError("Không tìm thấy `qucsator_rf` (Qucs-S backend) trên hệ thống.")

    proc = subprocess.run(
        [exe],
        input=netlist_text,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        cwd=working_dir,
        timeout=timeout_s,
    )
    if proc.returncode != 0 or "<Qucs Dataset" not in proc.stdout:
        raise RuntimeError(f"Qucsator RF simulation failed:\n{proc.stderr}\n{proc.stdout}")

    freqs, s_list = _parse_qucs_dataset(proc.stdout)
    return _extract_cosim_metrics(freqs, s_list, simulator="qucsator_rf")


def export_cosim_s2p_string(cosim: CoSimulationResult, z0: float = 50.0) -> str:
    """Xuất nội dung Touchstone .s2p (định dạng DB: |S| dB và pha độ) của mạch sau Co-Simulation."""
    lines = [
        f"! Matched Amplifier S-parameters ({cosim.simulator})",
        f"# GHZ S DB R {z0:.1f}",
    ]
    for i, f in enumerate(cosim.frequencies):
        if cosim.s_matrices is not None and i < len(cosim.s_matrices):
            s_mat = cosim.s_matrices[i]
            ang11 = float(np.angle(s_mat[0, 0], deg=True))
            ang21 = float(np.angle(s_mat[1, 0], deg=True))
            ang12 = float(np.angle(s_mat[0, 1], deg=True))
            ang22 = float(np.angle(s_mat[1, 1], deg=True))
        else:
            ang11 = ang21 = ang12 = ang22 = 0.0
        lines.append(
            f"{f/1e9:10.6f}  "
            f"{cosim.s11_db[i]:8.3f} {ang11:8.3f}  "
            f"{cosim.s21_db[i]:8.3f} {ang21:8.3f}  "
            f"{cosim.s12_db[i]:8.3f} {ang12:8.3f}  "
            f"{cosim.s22_db[i]:8.3f} {ang22:8.3f}"
        )
    return "\n".join(lines) + "\n"

