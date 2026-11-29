"""
Signal Flow Graph (SFG) and Mason's Gain Rule Engine.
Pure Python & NumPy implementation.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 4 (Sec 4.5) & Chapter 12 (Sec 12.1).
- S. J. Mason, 'Feedback Theory - Further Properties of Signal Flow Graphs', Proc. IRE, 1956.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Set, Tuple, Optional
import numpy as np


@dataclass
class Path:
    """Đường truyền tiến (Forward path)."""
    nodes: List[str]
    gain: complex


@dataclass
class Loop:
    """Vòng lặp kín (Feedback loop)."""
    nodes: List[str]  # Chu trình chuẩn hóa (không lặp đỉnh cuối)
    gain: complex

    def touches(self, other: 'Loop') -> bool:
        """Kiểm tra xem hai vòng lặp có chung đỉnh (touching) hay không."""
        return bool(set(self.nodes) & set(other.nodes))

    def touches_path(self, path: Path) -> bool:
        """Kiểm tra xem vòng lặp có tiếp xúc với đường truyền tiến hay không."""
        return bool(set(self.nodes) & set(path.nodes))


class SignalFlowGraph:
    """
    Đồ thị dòng tín hiệu (SFG) tổng quát với thuật toán Mason.
    Hỗ trợ tìm đường tiến, các vòng hồi tiếp, các bộ vòng không chạm nhau và tính hàm truyền đạt.
    """

    def __init__(self):
        self.nodes: Set[str] = set()
        # adjacency: from_node -> dict(to_node -> branch_gain)
        self.adj: Dict[str, Dict[str, complex]] = {}

    def add_node(self, node: str):
        self.nodes.add(node)
        if node not in self.adj:
            self.adj[node] = {}

    def add_branch(self, from_node: str, to_node: str, gain: complex):
        self.add_node(from_node)
        self.add_node(to_node)
        # Nếu nhánh đã tồn tại thì cộng dồn độ lợi (parallel branches)
        if to_node in self.adj[from_node]:
            self.adj[from_node][to_node] += complex(gain)
        else:
            self.adj[from_node][to_node] = complex(gain)

    def find_forward_paths(self, source: str, target: str) -> List[Path]:
        """Tìm tất cả các đường truyền tiến từ source đến target (không lặp đỉnh)."""
        paths: List[Path] = []

        def dfs(current: str, visited: List[str], current_gain: complex):
            if current == target:
                paths.append(Path(nodes=list(visited), gain=current_gain))
                return

            for nxt, g in self.adj.get(current, {}).items():
                if nxt not in visited:
                    dfs(nxt, visited + [nxt], current_gain * g)

        dfs(source, [source], complex(1.0, 0.0))
        return paths

    def find_all_loops(self) -> List[Loop]:
        """Tìm tất cả các vòng lặp đơn (elementary loops) trong đồ thị bằng Johnson's Algorithm / DFS."""
        all_cycles: List[List[str]] = []
        nodes_list = sorted(list(self.nodes))

        def get_canonical(cycle: List[str]) -> Tuple[str, ...]:
            """Chuẩn hóa chu trình sao cho đỉnh nhỏ nhất theo thứ tự từ điển nằm đầu tiên."""
            min_idx = cycle.index(min(cycle))
            return tuple(cycle[min_idx:] + cycle[:min_idx])

        seen_canonical: Set[Tuple[str, ...]] = set()

        def dfs_cycle(start_node: str, current: str, visited: List[str], current_gain: complex):
            for nxt, g in self.adj.get(current, {}).items():
                if nxt == start_node and len(visited) >= 1:
                    canon = get_canonical(visited)
                    if canon not in seen_canonical:
                        seen_canonical.add(canon)
                        all_cycles.append((list(canon), current_gain * g))
                elif nxt not in visited and nxt >= start_node:
                    dfs_cycle(start_node, nxt, visited + [nxt], current_gain * g)

        for n in nodes_list:
            dfs_cycle(n, n, [n], complex(1.0, 0.0))

        return [Loop(nodes=c[0], gain=c[1]) for c in all_cycles]

    def compute_graph_determinant(self, loops: List[Loop]) -> complex:
        """
        Tính định thức đồ thị Delta = 1 - sum(L1) + sum(L2) - sum(L3) + ...
        theo quy tắc Mason.
        """
        n = len(loops)
        if n == 0:
            return complex(1.0, 0.0)

        # sum(L1): tổng độ lợi các vòng lặp riêng lẻ
        sum_l1 = sum(l.gain for l in loops)

        # sum(L2): tổng tích các cặp vòng không chạm nhau
        sum_l2 = complex(0.0, 0.0)
        non_touching_pairs: List[Tuple[int, int]] = []
        for i in range(n):
            for j in range(i + 1, n):
                if not loops[i].touches(loops[j]):
                    non_touching_pairs.append((i, j))
                    sum_l2 += loops[i].gain * loops[j].gain

        # sum(L3): tổng tích 3 vòng đôi một không chạm nhau
        sum_l3 = complex(0.0, 0.0)
        for i, j in non_touching_pairs:
            for k in range(j + 1, n):
                if not loops[k].touches(loops[i]) and not loops[k].touches(loops[j]):
                    sum_l3 += loops[i].gain * loops[j].gain * loops[k].gain

        # Đối với hầu hết đồ thị vi ba, bậc vòng không vượt quá 3
        delta = complex(1.0, 0.0) - sum_l1 + sum_l2 - sum_l3
        return delta

    def solve_transfer(self, source: str, target: str) -> complex:
        """Tính hàm truyền T = (sum P_k * Delta_k) / Delta bằng công thức Mason."""
        paths = self.find_forward_paths(source, target)
        all_loops = self.find_all_loops()
        delta = self.compute_graph_determinant(all_loops)

        if abs(delta) < 1e-15:
            raise ZeroDivisionError("Định thức đồ thị Delta xấp xỉ 0 (hệ thống có thể bất ổn định).")

        numerator = complex(0.0, 0.0)
        for p in paths:
            # Tìm các vòng không chạm với đường tiến p
            non_touching_loops = [l for l in all_loops if not l.touches_path(p)]
            delta_k = self.compute_graph_determinant(non_touching_loops)
            numerator += p.gain * delta_k

        return numerator / delta


@dataclass
class AmplifierSFGResult:
    """Kết quả phân tích đồ thị dòng tín hiệu của mạch khuếch đại."""
    gamma_in: complex         # Hệ số phản xạ nhìn vào cổng 1 (ngõ vào)
    gamma_out: complex        # Hệ số phản xạ nhìn vào cổng 2 (ngõ ra)
    transfer_b2_bs: complex   # Hàm truyền sóng ngõ ra b2 theo sóng nguồn bs
    delta: complex            # Định thức đồ thị vi ba


def solve_amplifier_sfg(
    S: np.ndarray,
    gamma_s: complex,
    gamma_l: complex
) -> AmplifierSFGResult:
    """
    Rút gọn đồ thị dòng tín hiệu mạch khuếch đại 2 cổng hoàn chỉnh bằng quy tắc Mason.
    
    Phương trình Pozar (Mục 12.1):
      Gamma_in = S11 + (S12 * S21 * Gamma_L) / (1 - S22 * Gamma_L)
      Gamma_out = S22 + (S12 * S21 * Gamma_S) / (1 - S11 * Gamma_S)
      b2 / bs = S21 / ((1 - S11 * Gamma_S) * (1 - S22 * Gamma_L) - S12 * S21 * Gamma_S * Gamma_L)
    """
    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])
    gs = complex(gamma_s)
    gl = complex(gamma_l)

    # 1. Định thức của toàn mạng
    delta = (1.0 - s11 * gs) * (1.0 - s22 * gl) - s12 * s21 * gs * gl

    # 2. Gamma_in = b1 / a1 khi tải nối với Gamma_L
    denom_in = 1.0 - s22 * gl
    if abs(denom_in) < 1e-15:
        gamma_in = complex(np.inf, np.inf)
    else:
        gamma_in = s11 + (s12 * s21 * gl) / denom_in

    # 3. Gamma_out = b2 / a2 khi nguồn nối với Gamma_S
    denom_out = 1.0 - s11 * gs
    if abs(denom_out) < 1e-15:
        gamma_out = complex(np.inf, np.inf)
    else:
        gamma_out = s22 + (s12 * s21 * gs) / denom_out

    # 4. Tỉ số b2 / bs
    if abs(delta) < 1e-15:
        transfer_b2_bs = complex(np.inf, np.inf)
    else:
        transfer_b2_bs = s21 / delta

    return AmplifierSFGResult(
        gamma_in=gamma_in,
        gamma_out=gamma_out,
        transfer_b2_bs=transfer_b2_bs,
        delta=delta
    )


def get_sfg_mason_breakdown(
    S: np.ndarray,
    gamma_s: complex,
    gamma_l: complex
) -> Dict[str, object]:
    """
    Rút gọn đồ thị dòng tín hiệu SFG đầy đủ theo 4 bước chuẩn bài giảng (Steps A -> D):
    - Step A: Các nút sóng [a1, b1, a2, b2, bS, bL]
    - Step B: Đường tiến P1 = S21; Vòng đơn L1, L2, L3
    - Step C: Cặp vòng không chạm L1*L2; Định thức Delta
    - Step D: Gamma_in, Gamma_out, b2/bS + 4 độ lợi công suất (GT, GA, GP, GTU) và hệ số U.
    """
    from src.core.power_gains import (
        calculate_transducer_gain,
        calculate_available_gain,
        calculate_operating_gain,
        calculate_unilateral_transducer_gain,
        calculate_unilateral_figure_of_merit,
    )

    s11 = complex(S[0, 0])
    s12 = complex(S[0, 1])
    s21 = complex(S[1, 0])
    s22 = complex(S[1, 1])
    gs = complex(gamma_s)
    gl = complex(gamma_l)

    p1 = s21
    l1 = s11 * gs
    l2 = s22 * gl
    l3 = s12 * s21 * gs * gl
    l1_l2 = l1 * l2

    sfg_res = solve_amplifier_sfg(S, gs, gl)

    gt_db = calculate_transducer_gain(S, gs, gl)
    ga_db = calculate_available_gain(S, gs)
    gp_db = calculate_operating_gain(S, gl)
    gtu_db = calculate_unilateral_transducer_gain(S, gs, gl)
    u_metric = calculate_unilateral_figure_of_merit(S)

    return {
        "step_a_nodes": ["a1", "b1", "a2", "b2", "bS", "bL"],
        "step_b": {"p1": p1, "l1": l1, "l2": l2, "l3": l3},
        "step_c": {"l1_l2": l1_l2, "delta": sfg_res.delta},
        "step_d": {
            "gamma_in": sfg_res.gamma_in,
            "gamma_out": sfg_res.gamma_out,
            "b2_bs": sfg_res.transfer_b2_bs,
        },
        "gains": {
            "gt": float(10.0 ** (gt_db / 10.0)) if np.isfinite(gt_db) else 0.0,
            "gt_db": float(gt_db),
            "ga": float(10.0 ** (ga_db / 10.0)) if np.isfinite(ga_db) else 0.0,
            "ga_db": float(ga_db),
            "gp": float(10.0 ** (gp_db / 10.0)) if np.isfinite(gp_db) else 0.0,
            "gp_db": float(gp_db),
            "gtu": float(10.0 ** (gtu_db / 10.0)) if np.isfinite(gtu_db) else 0.0,
            "gtu_db": float(gtu_db),
        },
        "unilateral": {
            "u": float(u_metric.U),
            "u_low_db": float(u_metric.lower_bound_db),
            "u_high_db": float(u_metric.upper_bound_db),
        },
    }


