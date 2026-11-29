"""
Pure Matplotlib Smith Chart Drawing Engine.
Pure Python & Matplotlib, NO external RF library dependency.
References:
- David M. Pozar, Microwave Engineering (4th Ed.), Chapter 2 (pp. 64-70).
- P. H. Smith, 'Transmission Line Calculator', Electronics, Jan 1939.
"""

from typing import List, Optional, Tuple, Union
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle as MplCircle, Polygon


class SmithChart:
    """Engine vẽ và biểu diễn đồ thị Smith chuẩn tắc trên Matplotlib."""

    def __init__(self, ax: Optional[plt.Axes] = None, title: str = "Smith Chart"):
        if ax is None:
            self.fig, self.ax = plt.subplots(figsize=(7, 7), subplot_kw={'aspect': 'equal'})
        else:
            self.ax = ax
            self.fig = ax.figure

        self.title = title
        self._setup_axes()
        self.draw_grid()

    def _setup_axes(self):
        """Cấu hình khung nhìn của trục tọa độ mặt phẳng Gamma phức."""
        self.ax.set_xlim(-1.15, 1.15)
        self.ax.set_ylim(-1.15, 1.15)
        self.ax.set_aspect('equal')
        self.ax.axis('off')  # Ẩn trục vuông góc mặc định
        if self.title:
            self.ax.set_title(self.title, fontsize=12, pad=15, weight='bold')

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

    def plot_circle(
        self,
        center: complex,
        radius: float,
        color: str = 'red',
        label: Optional[str] = None,
        linestyle: str = '-',
        linewidth: float = 1.5,
        alpha: float = 0.9
    ):
        """Vẽ một vòng tròn tùy ý (ổn định, đẳng độ lợi, đẳng hệ số nhiễu) trên đồ thị."""
        theta = np.linspace(0, 2 * np.pi, 200)
        u = center.real + radius * np.cos(theta)
        v = center.imag + radius * np.sin(theta)

        line, = self.ax.plot(
            u, v, color=color, linestyle=linestyle,
            linewidth=linewidth, alpha=alpha, label=label
        )
        return line

    def plot_point(
        self,
        gamma: complex,
        label: Optional[str] = None,
        color: str = 'blue',
        marker: str = 'o',
        markersize: float = 7
    ):
        """Vẽ một điểm hệ số phản xạ phức Gamma trên đồ thị."""
        u = gamma.real
        v = gamma.imag
        self.ax.plot(u, v, marker=marker, color=color, markersize=markersize, zorder=5)
        if label:
            self.ax.text(
                u + 0.03, v + 0.03, label,
                fontsize=9, color=color, weight='bold', zorder=6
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
        from matplotlib.patches import Circle as MplCircle

        if np.isinf(radius) or np.isnan(radius) or radius <= 0 or radius > 25.0:
            return

        unit_disk = MplCircle((0, 0), 1.0, transform=self.ax.transData)
        if not is_inside_stable:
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
            patch = MplCircle(
                (center.real, center.imag),
                radius,
                facecolor='none',
                edgecolor=color,
                alpha=min(0.6, alpha * 2.5),
                linestyle='--',
                linewidth=1.3,
                hatch='//',
                zorder=2,
                label="Ngoài vòng là bất ổn định"
            )
            patch.set_clip_path(unit_disk)
            self.ax.add_patch(patch)

