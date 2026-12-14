"""Chart generation for PDF reports."""

import base64
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from reporting.reporting.engine import ServiceSummary, WorkspaceReportData


class ChartGenerator:
    """Generate charts as base64-encoded PNG images."""

    # Color palette
    COLORS = {
        "primary": "#1e3a5f",      # Bleu nuit
        "secondary": "#2e86c1",    # Bleu
        "success": "#27ae60",      # Vert
        "warning": "#f39c12",      # Orange
        "danger": "#c0392b",       # Rouge
        "light": "#ecf0f1",        # Gris clair
        "text": "#2c3e50",         # Texte principal
        "muted": "#7f8c8d",        # Texte secondaire
    }

    CATEGORY_COLORS = {
        "functional": "#2e86c1",
        "technical": "#27ae60",
    }

    def __init__(self, dpi: int = 150):
        self.dpi = dpi
        self._setup_style()

    def _setup_style(self) -> None:
        """Configure matplotlib style."""
        plt.rcParams.update({
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titlesize": 11,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#bdc3c7",
            "axes.linewidth": 0.8,
            "grid.color": "#ecf0f1",
            "grid.linewidth": 0.5,
            "grid.alpha": 0.7,
        })

    def _save_to_base64(self, fig: Figure) -> str:
        """Save figure to base64 encoded PNG."""
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=self.dpi, bbox_inches="tight", transparent=False)
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode("utf-8")
        plt.close(fig)
        return img_base64

    def generate_service_comparison_chart(
        self, service_summaries: list[ServiceSummary], metric_name: str = "total_requests"
    ) -> str | None:
        """Generate horizontal bar chart comparing services."""
        # Filter services with data
        data = [(s.service_name, getattr(s, metric_name)) for s in service_summaries
                if getattr(s, metric_name) is not None]

        if not data:
            return None

        data.sort(key=lambda x: x[1], reverse=True)
        labels = [d[0] for d in data]
        values = [d[1] for d in data]

        fig, ax = plt.subplots(figsize=(8, max(3, len(labels) * 0.4)))

        bars = ax.barh(labels, values, color=self.COLORS["secondary"], height=0.6,
                       edgecolor=self.COLORS["primary"], linewidth=0.5)

        # Add value labels
        for bar, value in zip(bars, values):
            ax.text(value, bar.get_y() + bar.get_height()/2,
                    f"{value:,.0f}", va="center", ha="left", fontsize=8,
                    color=self.COLORS["text"])

        ax.set_xlabel("Volume")
        ax.set_title("Comparaison de l'activité des services")
        ax.invert_yaxis()
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="x", alpha=0.3)

        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_usage_distribution_chart(
        self, service_summaries: list[ServiceSummary]
    ) -> str | None:
        """Generate pie chart of usage classification distribution."""
        classifications = {}
        for s in service_summaries:
            if s.classification:
                label = s.classification.label
            else:
                label = "Non classé"
            classifications[label] = classifications.get(label, 0) + 1

        if not classifications:
            return None

        fig, ax = plt.subplots(figsize=(5, 5))

        colors = [
            self.COLORS["danger"],
            self.COLORS["warning"],
            self.COLORS["secondary"],
            self.COLORS["success"],
            self.COLORS["muted"],
        ]

        wedges, texts, autotexts = ax.pie(
            classifications.values(),
            labels=classifications.keys(),
            autopct="%1.0f%%",
            colors=colors[:len(classifications)],
            startangle=90,
            textprops={"fontsize": 8},
        )

        ax.set_title("Répartition des niveaux d'utilisation")
        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_technical_comparison_chart(
        self,
        workspaces: list[WorkspaceReportData],
        metric_id: str,
        metric_name: str,
        unit: str,
    ) -> str | None:
        """Generate grouped bar chart for technical metrics across workspaces."""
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

        fig, ax = plt.subplots(figsize=(8, max(3, len(labels) * 0.4)))

        bars = ax.barh(labels, values, color=self.CATEGORY_COLORS["technical"], height=0.6,
                       edgecolor=self.COLORS["primary"], linewidth=0.5)

        for bar, value in zip(bars, values):
            ax.text(value, bar.get_y() + bar.get_height()/2,
                    f"{value:,.2f}", va="center", ha="left", fontsize=8,
                    color=self.COLORS["text"])

        ax.set_xlabel(unit)
        ax.set_title(f"{metric_name} par workspace")
        ax.invert_yaxis()
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="x", alpha=0.3)

        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_workspace_service_heatmap(
        self, workspaces: list[WorkspaceReportData], metric_id: str = "http_requests"
    ) -> str | None:
        """Generate heatmap of service activity per workspace."""
        # Get all services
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

        fig, ax = plt.subplots(figsize=(max(6, len(services) * 0.8), max(3, len(workspace_names) * 0.4)))

        im = ax.imshow(matrix, cmap="Blues", aspect="auto")

        ax.set_xticks(range(len(services)))
        ax.set_xticklabels(services, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(workspace_names)))
        ax.set_yticklabels(workspace_names, fontsize=8)

        # Add values
        for i in range(len(workspace_names)):
            for j in range(len(services)):
                value = matrix[i][j]
                if value > 0:
                    color = "white" if value > max(max(row) for row in matrix) * 0.5 else "black"
                    ax.text(j, i, f"{value:,.0f}", ha="center", va="center", fontsize=7, color=color)

        ax.set_title(f"Activité {metric_id} par workspace et service")
        plt.colorbar(im, ax=ax, label="Volume")
        plt.tight_layout()
        return self._save_to_base64(fig)

    def generate_kpi_cards_data(self, report_data) -> list[dict]:
        """Generate KPI card data for executive summary."""
        cards = [
            {
                "label": "Workspaces analysés",
                "value": str(report_data.workspace_count),
                "unit": "",
                "color": self.COLORS["primary"],
            },
            {
                "label": "Services disponibles",
                "value": str(report_data.service_count),
                "unit": "",
                "color": self.COLORS["secondary"],
            },
            {
                "label": "Services actifs",
                "value": str(report_data.active_service_count),
                "unit": "",
                "color": self.COLORS["success"],
            },
            {
                "label": "Services sans activité",
                "value": str(report_data.inactive_service_count),
                "unit": "",
                "color": self.COLORS["warning"] if report_data.inactive_service_count > 0 else self.COLORS["success"],
            },
            {
                "label": "Couverture des données",
                "value": f"{report_data.data_coverage_ratio:.0%}",
                "unit": "",
                "color": self.COLORS["primary"],
            },
        ]
        return cards
