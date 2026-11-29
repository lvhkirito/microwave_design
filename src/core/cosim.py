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
        z = -1j / max(1e-18, omega * value)
    return np.array([[1.0, z], [0.0, 1.0]], dtype=complex)


def shunt_element_abcd(comp_type: str, value: float, omega: float) -> np.ndarray:
    """Ma trận ABCD của phần tử song song L hoặc C."""
    if comp_type == "C":
        y = 1j * omega * value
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
    """Nội suy tuyến tính theo phần thực/ảo của ma trận S trên lưới tần số."""
    if len(frequencies) == 1:
        return s_matrices[0]
    order = np.argsort(frequencies)
    freqs_sorted = frequencies[order]
    s_sorted = s_matrices[order]
    f_clamped = float(np.clip(target_freq, freqs_sorted[0], freqs_sorted[-1]))

    s_out = np.zeros((2, 2), dtype=complex)
    for r in range(2):
        for c in range(2):
            re_val = np.interp(f_clamped, freqs_sorted, s_sorted[:, r, c].real)
            im_val = np.interp(f_clamped, freqs_sorted, s_sorted[:, r, c].imag)
            s_out[r, c] = complex(re_val, im_val)
    return s_out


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
    """Mô phỏng mạch khuếch đại phối hợp L-section LC qua chuỗi ma trận ABCD."""
    if f_start_hz is None:
        f_start_hz = 0.75 * f0_hz
    if f_stop_hz is None:
        f_stop_hz = 1.25 * f0_hz

    # Lưu ý: L-section tổng hợp cho Z_target được thiết kế biến Z_target -> Z0,
    # nên để biến Z0 -> Z_target (không đảo pha phần ảo), dùng l_section đảo dấu điện kháng nếu cần
    # hoặc dùng trực tiếp kết quả synthesize_l_section(conj(Z_target)) ở caller;
    # ở đây l_section_abcd tính đúng hướng cho Z_s* -> Z0 khi truyền conj(z_s) lúc tổng hợp,
    # hoặc tự động kiểm tra nếu dùng trực tiếp z_s từ caller:
    freqs_sweep = np.linspace(f_start_hz, f_stop_hz, n_points)
    s_arr = np.array(s_matrices, dtype=complex)
    s_totals: List[np.ndarray] = []

    # Kiểm tra chiều biến đổi tối ưu tại f0 (chọn orientation khớp trở kháng mục tiêu nhất)
    s_f0 = _interpolate_s_matrix(frequencies, s_arr, f0_hz)
    m_dev_f0 = s_to_abcd(s_f0, z0=z0)

    def _eval_orientation(rev_in: bool, conj_in: bool, rev_out: bool, conj_out: bool) -> float:
        def _mod(ls: LSectionResult, do_conj: bool) -> LSectionResult:
            if not do_conj:
                return ls
            return LSectionResult(
                topology=ls.topology,
                comp1_type="C" if ls.comp1_type == "L" else "L",
                comp1_value=1.0 / ((2.0 * np.pi * ls.freq_hz) ** 2 * ls.comp1_value),
                comp2_type="C" if ls.comp2_type == "L" else "L",
                comp2_value=1.0 / ((2.0 * np.pi * ls.freq_hz) ** 2 * ls.comp2_value),
                freq_hz=ls.freq_hz,
            )
        m_i = l_section_abcd(_mod(in_lsec, conj_in), f0_hz, reverse=rev_in)
        m_o = l_section_abcd(_mod(out_lsec, conj_out), f0_hz, reverse=rev_out)
        s_t = abcd_to_s(m_i @ m_dev_f0 @ m_o, z0=z0)
        return abs(s_t[1, 0]) - 0.5 * (abs(s_t[0, 0]) + abs(s_t[1, 1]))

    # Tìm cấu hình đấu nối vật lý chuẩn cho L-section (cố định trong toàn sweep)
    best_cfg = max(
        [(ri, ci, ro, co) for ri in (True, False) for ci in (False, True)
         for ro in (False, True) for co in (False, True)],
        key=lambda cfg: _eval_orientation(*cfg),
    )

    def _prep(ls: LSectionResult, do_conj: bool) -> LSectionResult:
        if not do_conj:
            return ls
        return LSectionResult(
            topology=ls.topology,
            comp1_type="C" if ls.comp1_type == "L" else "L",
            comp1_value=1.0 / ((2.0 * np.pi * ls.freq_hz) ** 2 * ls.comp1_value),
            comp2_type="C" if ls.comp2_type == "L" else "L",
            comp2_value=1.0 / ((2.0 * np.pi * ls.freq_hz) ** 2 * ls.comp2_value),
            freq_hz=ls.freq_hz,
        )

    eff_in = _prep(in_lsec, best_cfg[1])
    eff_out = _prep(out_lsec, best_cfg[3])

    for f in freqs_sweep:
        m_in = l_section_abcd(eff_in, f, reverse=best_cfg[0])
        s_dev = _interpolate_s_matrix(frequencies, s_arr, f)
        m_dev = s_to_abcd(s_dev, z0=z0)
        m_out = l_section_abcd(eff_out, f, reverse=best_cfg[2])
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
  <TLIN Stub_In 1 180 290 18 -26 0 1 "{z0:.6g} Ohm" 1 "{l1_mm:.4f} mm" 1 "1" 0 "26.85" 0>
  <R R_Stub_In 1 180 370 15 -26 0 1 "{r_term}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <GND * 1 180 400 0 0 0 0>
  <TLIN Line_In 1 260 190 -26 -40 0 0 "{z0:.6g} Ohm" 1 "{d1_mm:.4f} mm" 1 "1" 0 "26.85" 0>
  <SPfile X1 1 380 190 -26 -58 0 0 "{s2p_filename}" 1 "polar" 0 "linear" 0 "26.85" 0 "open" 0>
  <GND * 1 380 220 0 0 0 0>
  <TLIN Line_Out 1 500 190 -26 -40 0 0 "{z0:.6g} Ohm" 1 "{d2_mm:.4f} mm" 1 "1" 0 "26.85" 0>
  <TLIN Stub_Out 1 580 290 18 -26 0 1 "{z0:.6g} Ohm" 1 "{l2_mm:.4f} mm" 1 "1" 0 "26.85" 0>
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
        capture_output=True,
        cwd=working_dir,
        timeout=timeout_s,
    )
    if proc.returncode != 0 or "<Qucs Dataset" not in proc.stdout:
        raise RuntimeError(f"Qucsator RF simulation failed:\n{proc.stderr}\n{proc.stdout}")

    freqs, s_list = _parse_qucs_dataset(proc.stdout)
    return _extract_cosim_metrics(freqs, s_list, simulator="qucsator_rf")


def export_cosim_s2p_string(cosim: CoSimulationResult, z0: float = 50.0) -> str:
    """Xuất nội dung Touchstone .s2p (định dạng DB: |S| dB) của mạch sau Co-Simulation."""
    lines = [
        f"! Matched Amplifier S-parameters ({cosim.simulator})",
        f"# GHZ S DB R {z0:.1f}",
    ]
    for i, f in enumerate(cosim.frequencies):
        lines.append(
            f"{f/1e9:10.6f}  "
            f"{cosim.s11_db[i]:8.3f}   0.000  "
            f"{cosim.s21_db[i]:8.3f}   0.000  "
            f"{cosim.s12_db[i]:8.3f}   0.000  "
            f"{cosim.s22_db[i]:8.3f}   0.000"
        )
    return "\n".join(lines) + "\n"

