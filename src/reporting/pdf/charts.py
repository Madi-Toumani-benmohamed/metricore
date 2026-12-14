"""Chart generation for PDF reports - Professional styling."""

import base64
import io
from typing import List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from reporting.reporting.engine import ServiceSummary, WorkspaceReportData, MetricAggregation


class ChartGenerator:
    """Generate professional charts as base64-encoded PNG images."""

    # Professional color palette
    COLORS = {
        "primary": "#1a237e",          # Dark indigo
        "primary_light": "#3949ab",    # Medium indigo
        "secondary": "#006064",        # Dark teal
        "secondary_light": "#00838f",  # Medium teal
        "accent": "#ff6f00",           # Amber
        "success": "#1b5e20",          # Dark green
        "success_light": "#2e7d32",    # Medium green
        "warning": "#e65100",          # Dark orange
        "danger": "#b71c1c",           # Dark red
        "surface": "#ffffff",          # White
        "surface_alt": "#f5f5f5",      # Light gray
        "text_primary": "#212121",     # Near black
        "text_secondary": "#616161",   # Medium gray
        "text_muted": "#9e9e9e",       # Light gray
        "border": "#e0e0e0",           # Border gray
        "grid": "#f0f0f0",             # Grid lines
    }

    # Chart color sequences
    BAR_COLORS = [
        "#1a237e", "#3949ab", "#006064", "#00838f",
        "#ff6f00", "#ff8f00", "#e65100", "#b71c1c",
        "#1b5e20", "#2e7d32", "#43a047", "#66bb6a",
    ]

    HEATMAP_CMAP = "Blues"

    def __init__(self, dpi: int = 200):
        self.dpi = dpi
        self._setup_style()

    def _setup_style(self) -> None:
        """Configure matplotlib style for professional appearance."""
        plt.rcParams.update({
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 13,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": self.COLORS["border"],
            "axes.linewidth": 0.8,
            "grid.color": self.COLORS["grid"],
            "grid.linewidth": 0.6,
            "grid.alpha": 0.5,
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": True,
            "axes.spines.bottom": True,
            "xtick.color": self.COLORS["text_secondary"],
            "ytick.color": self.COLORS["text_secondary"],
            "axes.labelcolor": self.COLORS["text_secondary"],
            "text.color": self.COLORS["text_primary"],
        })

    def _save_to_base64(self, fig: Figure) -> str:
        """Save figure to base64 encoded PNG."""
        buf = io.BytesIO()
        fig.savefig(
            buf, format="png", dpi=self.dpi,
            bbox_inches="tight", transparent=False,
            facecolor="white", edgecolor="none",
            pad_inches=0.1
        )
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode("utf-8")
        plt.close(fig)
        return img_base64

    def _format_value(self, value: float, unit: str) -> str:
        """Format value for display."""
        if unit in ("bytes", "B"):
            return self._format_bytes(value)
        elif unit in ("cores", "core"):
            return f"{value:.2f}"
        elif unit in ("requests", "count"):
            return f"{value:,.0f}"
        return f"{value:,.1f}"

    def _format_bytes(self, bytes_value: float) -> str:
        """Format bytes to human readable."""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if abs(bytes_value) < 1024:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024
        return f"{bytes_value:.1f} PB"

    def generate_service_comparison_chart(
        self, service_summaries: List[ServiceSummary], metric_name: str = "total_requests"
    ) -> Optional[str]:
        """Generate horizontal bar chart comparing services."""
        data = [(s.service_name, getattr(s, metric_name)) for s in service_summaries
                if getattr(s, metric_name) is not None]

        if not data:
            return None

        data.sort(key=lambda x: x[1], reverse=True)
        labels = [d[0] for d in data]
        values = [d[1] for d in data]

        fig, ax = plt.subplots(figsize=(10, max(3.5, len(labels) * 0.45)))

        # Create gradient bars
        bars = ax.barh(
            labels, values,
            height=0.55,
            color=self.BAR_COLORS[:len(labels)],
            edgecolor="none",
            alpha=0.9
        )

        # Add value labels
        max_val = max(values) if values else 1
        for bar, value in zip(bars, values):
            ax.text(
                value + max_val * 0.015,
                bar.get_y() + bar.get_height() / 2,
                f"{value:,.0f}",
                va="center", ha="left", fontsize=9,
                color=self.COLORS["text_primary"], fontweight="500"
            )

        ax.set_xlabel("Volume", fontsize=10, color=self.COLORS["text_secondary"], labelpad=10)
        ax.set_title("Activité des services par volume de requêtes", fontsize=13, fontweight="600", pad=15, color=self.COLORS["primary"])
        ax.invert_yaxis()

        # Style spines
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(self.COLORS["border"])
        ax.spines["bottom"].set_color(self.COLORS["border"])
        ax.tick_params(axis="both", length=0)

        # Grid only on x-axis
        ax.grid(axis="x", alpha=0.3, linestyle="-", linewidth=0.5)
        ax.set_axisbelow(True)

        # Set x-limit to accommodate labels
        ax.set_xlim(0, max_val * 1.25)

        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_usage_distribution_chart(
        self, service_summaries: List[ServiceSummary]
    ) -> Optional[str]:
        """Generate donut chart of usage classification distribution."""
        classifications = {}
        for s in service_summaries:
            if s.classification:
                label = s.classification.label
            else:
                label = "Non classé" if s.is_active else "Inactif"
            classifications[label] = classifications.get(label, 0) + 1

        if not classifications:
            return None

        # Define colors for each category
        category_colors = {
            "Non utilisé": self.COLORS["danger"],
            "Inactif": self.COLORS["danger"],
            "Faible utilisation": self.COLORS["warning"],
            "Faible": self.COLORS["warning"],
            "Utilisation régulière": self.COLORS["secondary"],
            "Régulier": self.COLORS["secondary"],
            "Forte utilisation": self.COLORS["success"],
            "Fort": self.COLORS["success"],
            "Non classé": self.COLORS["text_muted"],
        }

        labels = list(classifications.keys())
        sizes = list(classifications.values())
        colors = [category_colors.get(l, self.COLORS["text_muted"]) for l in labels]

        fig, ax = plt.subplots(figsize=(6, 6))

        # Create donut chart
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct="%1.0f%%",
            colors=colors,
            startangle=90,
            pctdistance=0.75,
            wedgeprops={"width": 0.45, "edgecolor": "white", "linewidth": 2},
            textprops={"fontsize": 9, "color": self.COLORS["text_primary"]},
        )

        # Style percentage labels
        for autotext in autotexts:
            autotext.set_color("white")
            autotext.set_fontweight("600")
            autotext.set_fontsize(10)

        # Style category labels
        for text in texts:
            text.set_color(self.COLORS["text_primary"])
            text.set_fontsize(9)

        ax.set_title("Répartition des niveaux d'utilisation", fontsize=13, fontweight="600", pad=20, color=self.COLORS["primary"])

        # Add center text
        total = sum(sizes)
        ax.text(0, 0.05, f"{total}\nServices", ha="center", va="center",
                fontsize=14, fontweight="600", color=self.COLORS["primary"])

        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_technical_comparison_chart(
        self,
        workspaces: List[WorkspaceReportData],
        metric_id: str,
        metric_name: str,
        unit: str,
    ) -> Optional[str]:
        """Generate horizontal bar chart for technical metrics across workspaces."""
        data = []
        for ws in workspaces:
            for metric in ws.technical_metrics:
                if metric.metric_id == metric_id and metric.has_data:
                    data.append((ws.workspace_name, metric.value))
                    break

        if not data:
            return None

        labels = [d[0] for d in data]
        values = [d[1] for d in data]

        fig, ax = plt.subplots(figsize=(10, max(3.5, len(labels) * 0.45)))

        bars = ax.barh(
            labels, values,
            height=0.55,
            color=self.COLORS["secondary"],
            edgecolor="none",
            alpha=0.9
        )

        max_val = max(values) if values else 1
        for bar, value in zip(bars, values):
            formatted = self._format_value(value, unit)
            ax.text(
                value + max_val * 0.015,
                bar.get_y() + bar.get_height() / 2,
                formatted,
                va="center", ha="left", fontsize=9,
                color=self.COLORS["text_primary"], fontweight="500"
            )

        ax.set_xlabel(unit, fontsize=10, color=self.COLORS["text_secondary"], labelpad=10)
        ax.set_title(f"{metric_name} par workspace", fontsize=13, fontweight="600", pad=15, color=self.COLORS["primary"])
        ax.invert_yaxis()

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(self.COLORS["border"])
        ax.spines["bottom"].set_color(self.COLORS["border"])
        ax.tick_params(axis="both", length=0)

        ax.grid(axis="x", alpha=0.3, linestyle="-", linewidth=0.5)
        ax.set_axisbelow(True)
        ax.set_xlim(0, max_val * 1.25)

        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_workspace_service_heatmap(
        self, workspaces: List[WorkspaceReportData], metric_id: str = "http_requests"
    ) -> Optional[str]:
        """Generate professional heatmap of service activity per workspace."""
        all_services = set()
        for ws in workspaces:
            for metric in ws.functional_metrics:
                if metric.metric_id == metric_id:
                    all_services.add(metric.service_id)

        if not all_services:
            return None

        services = sorted(all_services)
        workspace_names = [ws.workspace_name for ws in workspaces]

        # Build matrix
        matrix = []
        for ws in workspaces:
            row = []
            for svc_id in services:
                value = 0.0
                for metric in ws.functional_metrics:
                    if metric.metric_id == metric_id and metric.service_id == svc_id:
                        if metric.has_data and metric.value is not None:
                            value = metric.value
                        break
                row.append(value)
            matrix.append(row)

        # Normalize for color mapping
        max_val = max(max(row) for row in matrix) if matrix else 1

        fig, ax = plt.subplots(figsize=(max(8, len(services) * 0.9), max(4, len(workspace_names) * 0.55)))

        # Create heatmap with custom colormap
        im = ax.imshow(matrix, cmap="Blues", aspect="auto", vmin=0, vmax=max_val)

        ax.set_xticks(range(len(services)))
        ax.set_xticklabels(services, rotation=45, ha="right", fontsize=9, color=self.COLORS["text_primary"])
        ax.set_yticks(range(len(workspace_names)))
        ax.set_yticklabels(workspace_names, fontsize=9, color=self.COLORS["text_primary"])

        # Add value annotations
        for i in range(len(workspace_names)):
            for j in range(len(services)):
                value = matrix[i][j]
                if value > 0:
                    # Choose text color based on background intensity
                    intensity = value / max_val if max_val > 0 else 0
                    text_color = "white" if intensity > 0.55 else self.COLORS["text_primary"]
                    ax.text(j, i, f"{value:,.0f}", ha="center", va="center",
                            fontsize=8, color=text_color, fontweight="500")

        ax.set_title(f"Activité {metric_id} par workspace et service", fontsize=13, fontweight="600", pad=15, color=self.COLORS["primary"])

        # Colorbar
        cbar = plt.colorbar(im, ax=ax, shrink=0.8, aspect=30)
        cbar.set_label("Volume", fontsize=9, color=self.COLORS["text_secondary"])
        cbar.ax.tick_params(labelsize=8, colors=self.COLORS["text_secondary"])

        # Grid
        ax.set_xticks([x - 0.5 for x in range(1, len(services))], minor=True)
        ax.set_yticks([y - 0.5 for y in range(1, len(workspace_names))], minor=True)
        ax.grid(which="minor", color=self.COLORS["border"], linestyle="-", linewidth=0.5)
        ax.tick_params(which="minor", length=0)
        ax.tick_params(which="major", length=0)

        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_kpi_cards_data(self, report_data) -> List[dict]:
        """Generate KPI card data for executive summary."""
        cards = [
            {
                "label": "Workspaces analysés",
                "value": str(report_data.workspace_count),
                "unit": "",
                "icon": "📁",
                "color": self.COLORS["primary"],
                "bg": "#e8eaf6",
            },
            {
                "label": "Services disponibles",
                "value": str(report_data.service_count),
                "unit": "",
                "icon": "🔧",
                "color": self.COLORS["secondary"],
                "bg": "#e0f2f1",
            },
            {
                "label": "Services actifs",
                "value": str(report_data.active_service_count),
                "unit": "",
                "icon": "✅",
                "color": self.COLORS["success"],
                "bg": "#e8f5e9",
            },
            {
                "label": "Services sans activité",
                "value": str(report_data.inactive_service_count),
                "unit": "",
                "icon": "⚠️",
                "color": self.COLORS["warning"] if report_data.inactive_service_count > 0 else self.COLORS["success"],
                "bg": "#fff3e0" if report_data.inactive_service_count > 0 else "#e8f5e9",
            },
            {
                "label": "Couverture des données",
                "value": f"{report_data.data_coverage_ratio:.0%}",
                "unit": "",
                "icon": "📊",
                "color": self.COLORS["primary"],
                "bg": "#e8eaf6",
            },
        ]
        return cards

    def generate_trend_chart(
        self,
        observations: List[MetricObservation],
        metric_id: str,
        metric_name: str,
        unit: str,
    ) -> Optional[str]:
        """Generate time series trend chart for a metric."""
        # Group by window
        from collections import defaultdict
        daily = defaultdict(list)
        for obs in observations:
            if obs.metric_id == metric_id and obs.is_available:
                day = obs.window_start.date()
                daily[day].append(obs.value)

        if not daily:
            return None

        dates = sorted(daily.keys())
        values = [sum(daily[d]) / len(daily[d]) for d in dates]

        fig, ax = plt.subplots(figsize=(10, 4))

        ax.plot(dates, values, color=self.COLORS["primary"], linewidth=2.5, marker="o",
                markersize=5, markerfacecolor="white", markeredgewidth=2,
                markeredgecolor=self.COLORS["primary"], alpha=0.9)

        ax.fill_between(dates, values, alpha=0.1, color=self.COLORS["primary"])

        ax.set_xlabel("Date", fontsize=10, color=self.COLORS["text_secondary"], labelpad=10)
        ax.set_ylabel(unit, fontsize=10, color=self.COLORS["text_secondary"], labelpad=10)
        ax.set_title(f"Évolution de {metric_name} sur la période", fontsize=13, fontweight="600", pad=15, color=self.COLORS["primary"])

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(self.COLORS["border"])
        ax.spines["bottom"].set_color(self.COLORS["border"])
        ax.tick_params(axis="both", length=0)

        ax.grid(axis="y", alpha=0.3, linestyle="-", linewidth=0.5)
        ax.set_axisbelow(True)

        # Format x-axis dates
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: dates[int(x)].strftime("%d/%m") if 0 <= int(x) < len(dates) else ""))

        plt.tight_layout()
        return self._save_to_base64(fig)