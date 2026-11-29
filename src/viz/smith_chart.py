"""
Pure Matplotlib Smith Chart Drawing Engine.
Pure Python & Matplotlib, NO external RF library dependency.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 2 (pp. 64-70).
- P. H. Smith, 'Transmission Line Calculator', Electronics, Jan 1939.
"""

from typing import List, Optional, Tuple, Union
import re
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle as MplCircle, Polygon


class SmithChart:
    """Engine vẽ và biểu diễn đồ thị Smith chuẩn tắc trên Matplotlib (hỗ trợ Zoom In/Out & định tuyến nhãn bằng đường kẻ dẫn)."""

    def __init__(
        self,
        ax: Optional[plt.Axes] = None,
        title: str = "Smith Chart",
        zoom_level: float = 1.0,
        zoom_center: complex = 0.0j,
    ):
        if ax is None:
            self.fig, self.ax = plt.subplots(figsize=(7, 7), subplot_kw={'aspect': 'equal'})
        else:
            self.ax = ax
            self.fig = ax.figure

        self.title = title
        self.zoom_level = max(0.25, float(zoom_level))
        self.zoom_center = complex(zoom_center)
        self._placed_boxes: List[Tuple[float, float, float, float]] = []
        self._reserved_points: List[Tuple[float, float]] = []
        self._leader_segments: List[Tuple[float, float, float, float]] = []
        self._circles_drawn: List[Tuple[float, float, float]] = []
        self._setup_axes()
        self.draw_grid()

    def _setup_axes(self):
        """Cấu hình khung nhìn của trục tọa độ mặt phẳng Gamma phức (có Zoom In/Out)."""
        half_span = 1.15 / self.zoom_level
        cx = self.zoom_center.real if self.zoom_level > 1.0 else 0.0
        cy = self.zoom_center.imag if self.zoom_level > 1.0 else 0.0
        self.ax.set_xlim(cx - half_span, cx + half_span)
        self.ax.set_ylim(cy - half_span, cy + half_span)
        self.ax.set_aspect('equal')
        if self.zoom_level != 1.0:
            self.ax.set_xticks([])
            self.ax.set_yticks([])
            for spine in self.ax.spines.values():
                spine.set_edgecolor('#94a3b8')
                spine.set_linewidth(0.8)
                spine.set_linestyle(':')
        else:
            self.ax.axis('off')  # Ẩn trục vuông góc mặc định
        if self.title:
            self.ax.set_title(self.title, fontsize=11.5, pad=12, weight='bold')

    def draw_grid(self):
        """Vẽ lưới các đường đẳng điện trở r và đẳng điện kháng x."""
        # 1. Đường tròn biên đơn vị (|Gamma| = 1)
        outer_circle = plt.Circle((0, 0), 1.0, color='black', fill=False, linewidth=1.5)
        self.ax.add_patch(outer_circle)

        # Trục thực u (v = 0)
        self.ax.plot([-1.0, 1.0], [0.0, 0.0], color='gray', linestyle='-', linewidth=0.8, alpha=0.7)

        # 2. Các vòng tròn đẳng điện trở chuẩn hóa r = const
        # Tâm: (r / (r + 1), 0), Bán kính: 1 / (r + 1)
        r_values = [0.2, 0.5, 1.0, 2.0, 5.0]
        for r in r_values:
            center_u = r / (r + 1.0)
            radius = 1.0 / (r + 1.0)
            circ = plt.Circle(
                (center_u, 0.0), radius,
                color='#cbd5e1', fill=False, linestyle='-', linewidth=0.7, alpha=0.8
            )
            self.ax.add_patch(circ)
            # Nhãn giá trị r
            self.ax.text(
                center_u - radius + 0.015, 0.015, f"{r}",
                fontsize=7, color='#64748b', va='bottom', ha='left'
            )

        # 3. Các cung đẳng điện kháng chuẩn hóa x = const
        # Tâm: (1, 1/x), Bán kính: 1/|x|
        x_values = [0.2, 0.5, 1.0, 2.0, 5.0]
        for x in x_values:
            for sign in [1.0, -1.0]:
                val_x = sign * x
                center_v = 1.0 / val_x
                radius = 1.0 / abs(val_x)

                # Vẽ cung tròn nằm bên trong đường tròn đơn vị
                # Điểm giao với đường tròn đơn vị: |Gamma| = 1
                # cos(phi) = (u - 1) / radius, sin(phi) = (v - center_v) / radius
                # Cung đi từ điểm (1, 0) đến điểm trên vòng biên
                theta = np.linspace(0, 2 * np.pi, 300)
                u = 1.0 + radius * np.cos(theta)
                v = center_v + radius * np.sin(theta)

                # Lọc các điểm bên trong đường tròn đơn vị
                mask = (u**2 + v**2) <= 1.002
                if np.any(mask):
                    self.ax.plot(
                        u[mask], v[mask],
                        color='#e2e8f0', linestyle='--', linewidth=0.6, alpha=0.9
                    )

                # Nhãn giá trị x trên đường biên
                # Giao điểm với đường biên |Gamma| = 1:
                # u = (x^2 - 1) / (x^2 + 1), v = 2x / (x^2 + 1)
                u_edge = (val_x**2 - 1.0) / (val_x**2 + 1.0)
                v_edge = (2.0 * val_x) / (val_x**2 + 1.0)
                label_text = f"+j{x}" if sign > 0 else f"-j{x}"
                self.ax.text(
                    u_edge * 1.05, v_edge * 1.05, label_text,
                    fontsize=7, color='#94a3b8',
                    ha='center', va='center'
                )

        # Nhãn tâm gốc (0,0) - Phối hợp hoàn hảo 50 Ohm
        self.ax.plot(0, 0, 'k+', markersize=6, alpha=0.5)
        self.ax.text(0.02, -0.05, "Z0", fontsize=8, color='#475569')
        self.reserve_point(0.0 + 0.0j)
        self._placed_boxes.append((0.0, -0.09, 0.12, -0.01))

    def reserve_point(self, gamma: complex):
        """Đăng ký trước tọa độ các điểm mốc quan trọng để nhãn không che lấp."""
        px, py = float(gamma.real), float(gamma.imag)
        if not any((px - rx)**2 + (py - ry)**2 < 1e-6 for rx, ry in self._reserved_points):
            self._reserved_points.append((px, py))

    @staticmethod
    def _visible_text_len(text: str) -> int:
        """Ước lượng số ký tự hiển thị thực sau khi bỏ macro LaTeX."""
        s = text.replace(r"\Gamma_{opt}", "Gopt").replace(r"\Gamma_{MS}", "GMS").replace(r"\Gamma_{ML}", "GML")
        s = s.replace(r"\Gamma_S", "GS").replace(r"\Gamma_L", "GL").replace("$", "")
        s = re.sub(r"[\\{}]", "", s)
        return max(2, len(s))

    def _estimate_box_size(self, text: str, fontsize: float) -> Tuple[float, float]:
        """Quy đổi kích thước hộp chữ (pts) sang đơn vị tọa độ dữ liệu (tính chuẩn theo aspect='equal')."""
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        view_w = max(1e-4, xlim[1] - xlim[0])
        view_h = max(1e-4, ylim[1] - ylim[0])
        pos = self.ax.get_position()
        fig_w_in, fig_h_in = self.fig.get_size_inches()
        # Vì aspect='equal' với khung nhìn vuông, kích thước thực bị giới hạn bởi cạnh nhỏ hơn của subplot
        ax_side_pts = max(150.0, min(float(fig_w_in * max(0.20, pos.width)), float(fig_h_in * max(0.20, pos.height))) * 72.0)

        n_chars = self._visible_text_len(text)
        w_pts = n_chars * (0.80 * fontsize) + 18.0
        h_pts = fontsize * 1.75 + 14.0
        return w_pts * (view_w / ax_side_pts), h_pts * (view_h / ax_side_pts)

    @staticmethod
    def _make_box(lx: float, ly: float, w: float, h: float, ha: str, va: str) -> Tuple[float, float, float, float]:
        if ha == 'left':
            x0, x1 = lx, lx + w
        elif ha == 'right':
            x0, x1 = lx - w, lx
        else:
            x0, x1 = lx - 0.5 * w, lx + 0.5 * w

        if va == 'bottom':
            y0, y1 = ly, ly + h
        elif va == 'top':
            y0, y1 = ly - h, ly
        else:
            y0, y1 = ly - 0.5 * h, ly + 0.5 * h
        return (x0, y0, x1, y1)

    @staticmethod
    def _segments_intersect(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> bool:
        def _ccw(p1, p2, p3):
            return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
        p1, p2 = (a[0], a[1]), (a[2], a[3])
        p3, p4 = (b[0], b[1]), (b[2], b[3])
        if max(p1[0], p2[0]) < min(p3[0], p4[0]) or max(p3[0], p4[0]) < min(p1[0], p2[0]):
            return False
        if max(p1[1], p2[1]) < min(p3[1], p4[1]) or max(p3[1], p4[1]) < min(p1[1], p2[1]):
            return False
        return (_ccw(p1, p3, p4) != _ccw(p2, p3, p4)) and (_ccw(p1, p2, p3) != _ccw(p1, p2, p4))

    def _score_callout_candidate(
        self,
        anchor_xy: Tuple[float, float],
        lx: float,
        ly: float,
        w: float,
        h: float,
        ha: str,
        va: str,
        lead_dist: float,
        ang_penalty: float,
    ) -> float:
        """Chấm điểm phương án đặt nhãn: phạt nặng nếu trùng hộp nhãn khác, che điểm mốc hoặc cắt ra ngoài khung."""
        box = self._make_box(lx, ly, w, h, ha, va)
        x0, y0, x1, y1 = box
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        scale = max(1e-4, (xlim[1] - xlim[0]) / 2.30)
        pad_edge = 0.03 * scale
        score = 0.0

        # 1. Giữ gọn trong khung nhìn Axes
        if x0 < xlim[0] + pad_edge or x1 > xlim[1] - pad_edge or y0 < ylim[0] + pad_edge or y1 > ylim[1] - pad_edge:
            score += 5000.0

        # 2. Phạt cực nặng khi giao cắt hộp nhãn đã đặt trước
        margin = 0.025 * scale
        for pb in self._placed_boxes:
            ix = max(0.0, min(x1 + margin, pb[2] + margin) - max(x0 - margin, pb[0] - margin))
            iy = max(0.0, min(y1 + margin, pb[3] + margin) - max(y0 - margin, pb[1] - margin))
            if ix > 0.0 and iy > 0.0:
                score += 12000.0 + 45000.0 * (ix * iy) / max(1e-6, scale * scale)

        # 3. Tránh đè lên các điểm mốc đang hiện diện
        pt_margin = 0.035 * scale
        for rx, ry in self._reserved_points:
            if (x0 - pt_margin) <= rx <= (x1 + pt_margin) and (y0 - pt_margin) <= ry <= (y1 + pt_margin):
                score += 2000.0

        # 4. Hạn chế đường kẻ dẫn cắt chéo đường kẻ khác hoặc xuyên qua hộp nhãn đã đặt
        bcx, bcy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        seg = (anchor_xy[0], anchor_xy[1], bcx, bcy)
        for o_seg in self._leader_segments:
            if self._segments_intersect(seg, o_seg):
                score += 220.0
        for pb in self._placed_boxes:
            if (
                self._segments_intersect(seg, (pb[0], pb[1], pb[2], pb[3]))
                or self._segments_intersect(seg, (pb[0], pb[3], pb[2], pb[1]))
            ):
                score += 700.0

        # 5. Ưu tiên kéo nhãn ra khoảng trống ngoài các vòng tròn bận rộn, dây dẫn ngắn vừa phải
        for cu, cv, cr in self._circles_drawn:
            if np.hypot(bcx - cu, bcy - cv) < max(0.0, cr - 0.03 * scale):
                score += 16.0
        score += 14.0 * (lead_dist / scale) + 0.5 * ang_penalty
        r_box = np.hypot(bcx, bcy) / max(1e-4, scale)
        if r_box < 0.45 and self.zoom_level <= 1.2:
            score += 18.0 * (0.45 - r_box)
        return float(score)

    def add_callout(
        self,
        anchor_xy: Tuple[float, float],
        text: str,
        color: str = 'black',
        prefer_angle_deg: Optional[float] = None,
        fontsize: float = 8.0,
        weight: str = 'bold',
        edge_color: Optional[str] = None,
        candidate_anchors: Optional[List[Tuple[float, float, float]]] = None,
        zorder: int = 8,
    ):
        """
        Đặt nhãn bằng đường kẻ dẫn (leader line + arrow) tự động né chồng lấn.
        `candidate_anchors` là danh sách (u, v, outward_deg) cho phép nhãn trượt dọc cung tròn để tìm khoảng trống.
        """
        xlim = self.ax.get_xlim()
        scale = max(1e-4, (xlim[1] - xlim[0]) / 2.30)
        w, h = self._estimate_box_size(text, fontsize)

        if not candidate_anchors:
            pref = float(prefer_angle_deg) if prefer_angle_deg is not None else float(
                np.rad2deg(np.arctan2(anchor_xy[1], anchor_xy[0]))
            )
            anchors_to_try = [(float(anchor_xy[0]), float(anchor_xy[1]), pref)]
        else:
            anchors_to_try = candidate_anchors

        dist_steps = [0.18 * scale, 0.28 * scale, 0.40 * scale, 0.54 * scale, 0.72 * scale]
        angle_offsets = [0.0, 22.0, -22.0, 48.0, -48.0, 78.0, -78.0, 115.0, -115.0, 150.0, -150.0, 180.0]

        best_score = float("inf")
        best_choice = None

        for a_idx, (au, av, out_deg) in enumerate(anchors_to_try):
            anchor_pen = 0.08 * a_idx
            for d in dist_steps:
                for d_ang in angle_offsets:
                    ang_deg = out_deg + d_ang
                    ang_rad = np.deg2rad(ang_deg)
                    lx = au + d * float(np.cos(ang_rad))
                    ly = av + d * float(np.sin(ang_rad))
                    cos_a, sin_a = np.cos(ang_rad), np.sin(ang_rad)
                    ha = 'left' if cos_a > 0.28 else ('right' if cos_a < -0.28 else 'center')
                    va = 'bottom' if sin_a > 0.28 else ('top' if sin_a < -0.28 else 'center')
                    sc = self._score_callout_candidate(
                        (au, av), lx, ly, w, h, ha, va, d, abs(d_ang) * 0.05 + anchor_pen
                    )
                    if sc < best_score:
                        best_score = sc
                        best_choice = ((au, av), (lx, ly), ha, va)
                        if best_score < 6.0:
                            break
                if best_score < 6.0:
                    break
            if best_score < 6.0:
                break

        if best_choice is None:
            best_choice = (anchor_xy, (anchor_xy[0] + 0.15 * scale, anchor_xy[1] + 0.15 * scale), 'left', 'bottom')

        chosen_anchor, chosen_lxy, ha, va = best_choice
        chosen_box = self._make_box(chosen_lxy[0], chosen_lxy[1], w, h, ha, va)
        self._placed_boxes.append(chosen_box)
        bcx, bcy = 0.5 * (chosen_box[0] + chosen_box[2]), 0.5 * (chosen_box[1] + chosen_box[3])
        self._leader_segments.append((chosen_anchor[0], chosen_anchor[1], bcx, bcy))

        ec = edge_color if edge_color is not None else color
        return self.ax.annotate(
            text,
            xy=chosen_anchor,
            xytext=chosen_lxy,
            ha=ha,
            va=va,
            fontsize=fontsize,
            color=color,
            weight=weight,
            zorder=zorder,
            bbox=dict(
                boxstyle='round,pad=0.18',
                facecolor='white',
                edgecolor=ec,
                alpha=0.92,
                linewidth=0.75,
            ),
            arrowprops=dict(
                arrowstyle='-|>',
                color=color,
                lw=0.95,
                alpha=0.88,
                shrinkA=1.5,
                shrinkB=2.0,
                connectionstyle='arc3,rad=0.06',
            ),
        )

    def plot_circle(
        self,
        center: complex,
        radius: float,
        color: str = 'red',
        label: Optional[str] = None,
        linestyle: str = '-',
        linewidth: float = 1.5,
        alpha: float = 0.9,
        annotate_text: Optional[str] = None,
        annotate_angle_deg: Optional[float] = None,
        clip_to_unit_disk: bool = True,
    ):
        """Vẽ một vòng tròn tùy ý (ổn định, đẳng độ lợi, đẳng hệ số nhiễu, đẳng VSWR) kèm nhãn đường kẻ dẫn."""
        theta = np.linspace(0, 2 * np.pi, 360)
        u = center.real + radius * np.cos(theta)
        v = center.imag + radius * np.sin(theta)

        line, = self.ax.plot(
            u, v, color=color, linestyle=linestyle,
            linewidth=linewidth, alpha=alpha, label=label, zorder=4
        )
        if np.isfinite(radius) and 0.0 < radius < 5.0:
            self._circles_drawn.append((float(center.real), float(center.imag), float(radius)))
        if clip_to_unit_disk:
            clip_disk = MplCircle((0, 0), 1.01, transform=self.ax.transData)
            line.set_clip_path(clip_disk)

        if annotate_text and np.isfinite(radius) and radius >= 0.0:
            xlim = self.ax.get_xlim()
            ylim = self.ax.get_ylim()
            in_view = (u >= xlim[0] + 0.05) & (u <= xlim[1] - 0.05) & (v >= ylim[0] + 0.05) & (v <= ylim[1] - 0.05)
            if clip_to_unit_disk:
                in_view = in_view & ((u**2 + v**2) <= 0.96**2)
            idxs = np.where(in_view)[0]
            if len(idxs) > 0:
                # Lấy tối đa 20 điểm neo ứng viên trải đều dọc phần cung nằm trong khung nhìn
                step = max(1, len(idxs) // 20)
                sampled = idxs[::step]
                cand_anchors: List[Tuple[float, float, float]] = []
                for k in sampled:
                    th_deg = float(np.rad2deg(theta[k])) % 360.0
                    # Hướng tỏa ra ngoài vòng tròn (hoặc hướng từ gốc tọa độ ra nếu vòng bao gốc)
                    out_deg = th_deg if radius < 0.85 else float(np.rad2deg(np.arctan2(v[k], u[k])))
                    cand_anchors.append((float(u[k]), float(v[k]), out_deg))

                if annotate_angle_deg is not None:
                    pref_rad = np.deg2rad(annotate_angle_deg % 360.0)
                    cand_anchors.sort(
                        key=lambda item: abs(np.angle(np.exp(1j * (np.arctan2(item[1] - center.imag, item[0] - center.real) - pref_rad))))
                    )
                self.add_callout(
                    anchor_xy=(cand_anchors[0][0], cand_anchors[0][1]),
                    text=annotate_text,
                    color=color,
                    prefer_angle_deg=annotate_angle_deg,
                    fontsize=7.6,
                    candidate_anchors=cand_anchors,
                    zorder=8,
                )
        return line

    def plot_point(
        self,
        gamma: complex,
        label: Optional[str] = None,
        color: str = 'blue',
        marker: str = 'o',
        markersize: float = 7,
        label_offset: Tuple[float, float] = (0.03, 0.03),
        use_leader: bool = True,
    ):
        """Vẽ một điểm hệ số phản xạ phức Gamma trên đồ thị kèm đường kẻ dẫn chống chồng chữ."""
        u = float(gamma.real)
        v = float(gamma.imag)
        self.reserve_point(gamma)
        self.ax.plot(u, v, marker=marker, color=color, markersize=markersize, zorder=6)
        if label:
            if use_leader:
                if abs(label_offset[0]) > 1e-6 or abs(label_offset[1]) > 1e-6:
                    pref_deg = float(np.rad2deg(np.arctan2(label_offset[1], label_offset[0])))
                else:
                    pref_deg = float(np.rad2deg(np.arctan2(v, u))) if abs(gamma) > 1e-3 else 45.0
                self.add_callout(
                    anchor_xy=(u, v),
                    text=label,
                    color=color,
                    prefer_angle_deg=pref_deg,
                    fontsize=8.0,
                    zorder=9,
                )
            else:
                self.ax.text(
                    u + label_offset[0], v + label_offset[1], label,
                    fontsize=8.5, color=color, weight='bold', zorder=8,
                    bbox=dict(boxstyle='round,pad=0.12', facecolor='white', edgecolor='none', alpha=0.72),
                )

    def fill_stability_region(
        self,
        center: complex,
        radius: float,
        is_inside_stable: bool,
        color: str = 'red',
        alpha: float = 0.15
    ):
        """Tô bóng miền bất ổn định (Unstable Region) có cắt gọn trong đĩa đơn vị Smith."""
        from matplotlib.patches import Circle as MplCircle, PathPatch
        from matplotlib.path import Path as MplPath

        if np.isinf(radius) or np.isnan(radius) or radius <= 0 or radius > 25.0:
            return

        dist_origin = abs(center)
        unit_disk = MplCircle((0, 0), 1.0, transform=self.ax.transData)
        if not is_inside_stable:
            # Miền bất ổn định nằm bên trong vòng tròn ổn định; bỏ qua nếu nằm hoàn toàn ngoài đĩa đơn vị
            if dist_origin - radius >= 1.0:
                return
            patch = MplCircle(
                (center.real, center.imag),
                radius,
                facecolor=color,
                edgecolor=color,
                alpha=alpha,
                linestyle='--',
                linewidth=1.1,
                zorder=2,
                label="Miền bất ổn định"
            )
            patch.set_clip_path(unit_disk)
            self.ax.add_patch(patch)
        else:
            # Miền ổn định nằm bên trong vòng tròn; phần bên ngoài vòng tròn là bất ổn định
            if radius - dist_origin >= 1.0:
                # Vòng tròn ổn định bao trọn toàn bộ đĩa đơn vị Smith -> không có miền bất ổn định bên trong
                return
            n_pts = 180
            theta_ccw = np.linspace(0.0, 2.0 * np.pi, n_pts, endpoint=False)
            theta_cw = np.linspace(2.0 * np.pi, 0.0, n_pts, endpoint=False)

            outer_verts = np.column_stack([np.cos(theta_ccw), np.sin(theta_ccw)])
            inner_verts = np.column_stack([
                center.real + radius * np.cos(theta_cw),
                center.imag + radius * np.sin(theta_cw),
            ])
            verts = np.vstack([outer_verts, outer_verts[0], inner_verts, inner_verts[0]])
            codes = (
                [MplPath.MOVETO]
                + [MplPath.LINETO] * (n_pts - 1)
                + [MplPath.CLOSEPOLY]
                + [MplPath.MOVETO]
                + [MplPath.LINETO] * (n_pts - 1)
                + [MplPath.CLOSEPOLY]
            )
            compound_path = MplPath(verts, codes)
            patch = PathPatch(
                compound_path,
                facecolor=color,
                edgecolor=color,
                alpha=alpha,
                linestyle='--',
                linewidth=1.1,
                zorder=2,
                label="Miền bất ổn định",
            )
            patch.set_clip_path(unit_disk)
            self.ax.add_patch(patch)

