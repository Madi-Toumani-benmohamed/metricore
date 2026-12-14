"""PDF renderer using HTML/CSS templates and WeasyPrint - Professional design."""

import os
from pathlib import Path
from typing import Optional

from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration

from reporting.pdf.charts import ChartGenerator
from reporting.reporting.engine import ReportData


class PDFRendererError(Exception):
    """PDF renderer error."""

    pass


class PDFRenderer:
    """Render reports to PDF using HTML/CSS templates."""

    def __init__(self, template_dir: Optional[Path] = None):
        self.template_dir = template_dir or Path(__file__).parent / "templates"
        self.chart_generator = ChartGenerator()
        self.font_config = FontConfiguration()

    def render(self, report_data: ReportData, output_path: Path) -> Path:
        """Render report to PDF."""
        html_content = self._render_html(report_data)

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Generate PDF
        try:
            html = HTML(string=html_content, base_url=str(self.template_dir))
            css = self._get_css()
            html.write_pdf(
                target=str(output_path),
                stylesheets=[css],
                font_config=self.font_config,
            )
        except Exception as e:
            raise PDFRendererError(f"Failed to generate PDF: {e}") from e

        return output_path

    def _get_css(self) -> CSS:
        """Get the CSS stylesheet."""
        css_path = self.template_dir / "styles" / "report.css"
        if css_path.exists():
            return CSS(filename=str(css_path), font_config=self.font_config)

        # Fallback embedded CSS
        return CSS(string=self._get_default_css(), font_config=self.font_config)

    def _get_default_css(self) -> str:
        """Default professional CSS for report styling."""
        return """
        /* ============================================
           PROFESSIONAL REPORT STYLESHEET
           ============================================ */

        @page {
            size: A4;
            margin: 20mm 18mm 20mm 18mm;

            @top-center {
                content: "Service Consumption Report";
                font-size: 7.5pt;
                color: #9e9e9e;
                font-weight: 400;
                letter-spacing: 0.5px;
                text-transform: uppercase;
            }

            @bottom-left {
                content: "CONFIDENTIEL";
                font-size: 7pt;
                color: #9e9e9e;
                font-weight: 500;
            }

            @bottom-center {
                content: counter(page) " / " counter(pages);
                font-size: 8pt;
                color: #9e9e9e;
            }

            @bottom-right {
                content: string(program-period);
                font-size: 7.5pt;
                color: #9e9e9e;
            }
        }

        /* ---- CSS Variables ---- */
        :root {
            --primary: #1a237e;
            --primary-light: #3949ab;
            --secondary: #006064;
            --secondary-light: #00838f;
            --accent: #ff6f00;
            --success: #1b5e20;
            --success-light: #2e7d32;
            --warning: #e65100;
            --danger: #b71c1c;
            --surface: #ffffff;
            --surface-alt: #f5f5f5;
            --text-primary: #212121;
            --text-secondary: #616161;
            --text-muted: #9e9e9e;
            --border: #e0e0e0;
            --grid: #f0f0f0;
            --shadow: 0 2px 8px rgba(0,0,0,0.06);
            --shadow-hover: 0 4px 16px rgba(0,0,0,0.1);
            --radius: 6px;
            --radius-sm: 4px;
        }

        /* ---- Reset & Base ---- */
        * {
            box-sizing: border-box;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
        }

        body {
            font-family: 'DejaVu Sans', 'Helvetica Neue', Arial, sans-serif;
            font-size: 9.5pt;
            line-height: 1.6;
            color: var(--text-primary);
            margin: 0;
            padding: 0;
            background: white;
        }

        .page-break {
            page-break-after: always;
        }

        .avoid-break {
            page-break-inside: avoid;
        }

        /* ---- Typography ---- */
        h1, h2, h3, h4 {
            color: var(--primary);
            margin: 0 0 0.5em 0;
            font-weight: 600;
            line-height: 1.3;
        }

        h1 { font-size: 16pt; border-bottom: 3px solid var(--primary); padding-bottom: 0.4em; }
        h2 { font-size: 13pt; border-bottom: 2px solid var(--border); padding-bottom: 0.3em; margin-top: 1.5em; }
        h3 { font-size: 11pt; color: var(--primary-light); margin-top: 1.2em; }
        h4 { font-size: 10pt; color: var(--secondary); margin-top: 1em; }

        p { margin: 0.5em 0; }
        ul, ol { margin: 0.5em 0; padding-left: 1.5em; }
        li { margin: 0.25em 0; }

        a { color: var(--primary); text-decoration: none; }
        a:hover { text-decoration: underline; }

        /* ---- Utility Classes ---- */
        .text-center { text-align: center; }
        .text-right { text-align: right; }
        .text-muted { color: var(--text-muted); font-size: 9pt; }
        .text-sm { font-size: 8.5pt; }
        .fw-500 { font-weight: 500; }
        .fw-600 { font-weight: 600; }

        .numeric {
            font-variant-numeric: tabular-nums;
            font-family: 'DejaVu Sans Mono', 'Consolas', monospace;
        }

        /* ---- Badges ---- */
        .badge {
            display: inline-block;
            padding: 2px 8px;
            border-radius: var(--radius-sm);
            font-size: 7pt;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.3px;
            line-height: 1;
        }

        .badge-unused     { background: #fdeaea; color: var(--danger); }
        .badge-low        { background: #fff3e0; color: var(--warning); }
        .badge-regular    { background: #e0f2f1; color: var(--secondary); }
        .badge-high       { background: #e8f5e9; color: var(--success); }
        .badge-na         { background: #f5f5f5; color: var(--text-muted); }
        .badge-inactive   { background: #fdeaea; color: var(--danger); }
        .badge-active     { background: #e8f5e9; color: var(--success); }

        /* ---- Tables ---- */
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 1em 0;
            font-size: 8.5pt;
        }

        th, td {
            padding: 7px 10px;
            text-align: left;
            border-bottom: 1px solid var(--border);
        }

        th {
            background: var(--primary);
            color: white;
            font-weight: 500;
            font-size: 7.5pt;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            white-space: nowrap;
        }

        th:first-child { border-top-left-radius: var(--radius); }
        th:last-child { border-top-right-radius: var(--radius); }

        tr:last-child td { border-bottom: 2px solid var(--primary); }

        tr:hover td {
            background: var(--surface-alt);
        }

        td.numeric { text-align: right; }

        .status-available { color: var(--success); font-weight: 500; }
        .status-missing   { color: var(--danger); }
        .status-na        { color: var(--text-muted); font-style: italic; }
        .status-ni        { color: var(--warning); }

        /* ---- Charts ---- */
        .chart-container {
            text-align: center;
            margin: 1.5em 0;
            page-break-inside: avoid;
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            padding: 1em;
            box-shadow: var(--shadow);
        }

        .chart-container img {
            max-width: 100%;
            height: auto;
            border-radius: var(--radius-sm);
        }

        .chart-caption {
            margin-top: 0.75em;
            font-size: 8pt;
            color: var(--text-muted);
            font-style: italic;
        }

        /* ---- Sections ---- */
        .section {
            margin-bottom: 2em;
        }

        .section-header {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 1em;
            flex-wrap: wrap;
            gap: 0.5em;
        }

        /* ---- KPI Cards ---- */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 12px;
            margin: 1.5em 0;
        }

        .kpi-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            padding: 16px 12px;
            text-align: center;
            transition: transform 0.2s, box-shadow 0.2s;
            box-shadow: var(--shadow);
        }

        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-hover);
        }

        .kpi-card .icon {
            font-size: 20pt;
            margin-bottom: 6px;
            line-height: 1;
        }

        .kpi-card .label {
            font-size: 7.5pt;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 4px;
            font-weight: 500;
        }

        .kpi-card .value {
            font-size: 22pt;
            font-weight: 600;
            color: var(--text-primary);
            line-height: 1.2;
        }

        .kpi-card .unit {
            font-size: 8pt;
            color: var(--text-muted);
            margin-top: 2px;
        }

        /* ---- Alerts ---- */
        .alert {
            padding: 12px 16px;
            border-radius: var(--radius);
            margin: 1em 0;
            font-size: 9pt;
            border-left: 4px solid;
        }

        .alert-warning {
            background: #fff8e1;
            border-color: var(--warning);
            color: #7b5b00;
        }

        .alert-info {
            background: #e3f2fd;
            border-color: var(--primary);
            color: #0d47a1;
        }

        .alert-success {
            background: #e8f5e9;
            border-color: var(--success);
            color: #1b5e20;
        }

        /* ---- Observations List ---- */
        .observations {
            list-style: none;
            padding: 0;
            margin: 0;
        }

        .observations li {
            padding: 10px 12px;
            border-bottom: 1px solid var(--border);
            background: var(--surface);
        }

        .observations li:last-child {
            border-bottom: none;
        }

        .observations li:nth-child(even) {
            background: var(--surface-alt);
        }

        .observation-label {
            font-weight: 600;
            color: var(--primary);
            margin-right: 8px;
        }

        .observation-value {
            color: var(--text-primary);
        }

        /* ---- Workspace Detail ---- */
        .workspace-detail {
            margin-bottom: 2em;
            page-break-inside: avoid;
        }

        .workspace-header {
            background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%);
            color: white;
            padding: 14px 18px;
            margin: -1px -1px 1em -1px;
            border-radius: var(--radius) var(--radius) 0 0;
            box-shadow: var(--shadow);
        }

        .workspace-title {
            font-size: 13pt;
            margin: 0;
            border: none;
            color: white;
        }

        .workspace-tenant {
            font-size: 8.5pt;
            opacity: 0.9;
            margin-top: 2px;
        }

        .workspace-meta {
            display: flex;
            gap: 24px;
            margin-top: 8px;
            font-size: 8pt;
            opacity: 0.8;
        }

        /* ---- Cover Page ---- */
        .cover {
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            text-align: center;
            page-break-after: always;
            position: relative;
            overflow: hidden;
        }

        .cover::before {
            content: "";
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 50%, var(--secondary) 100%);
            opacity: 0.03;
            z-index: 0;
        }

        .cover > * { position: relative; z-index: 1; }

        .cover .logo {
            font-size: 11pt;
            font-weight: 600;
            color: var(--primary);
            margin-bottom: 2.5rem;
            letter-spacing: 1px;
            text-transform: uppercase;
        }

        .cover h1 {
            font-size: 32pt;
            font-weight: 300;
            color: var(--primary);
            margin: 0 0 1rem 0;
            border: none;
            line-height: 1.2;
        }

        .cover .subtitle {
            font-size: 16pt;
            font-weight: 400;
            color: var(--primary-light);
            margin-bottom: 3rem;
        }

        .cover .meta {
            font-size: 11pt;
            color: var(--text-secondary);
            line-height: 2.2;
        }

        .cover .meta .highlight {
            color: var(--primary);
            font-weight: 500;
        }

        /* ---- Methodology ---- */
        .methodology {
            font-size: 8.5pt;
            line-height: 1.7;
            color: var(--text-secondary);
        }

        .methodology h3 {
            font-size: 10pt;
            margin-top: 1.5em;
            color: var(--primary);
        }

        .methodology ul {
            margin: 0.5em 0;
            padding-left: 1.5em;
        }

        .methodology li {
            margin: 0.3em 0;
        }

        .methodology code {
            background: var(--surface-alt);
            padding: 1px 4px;
            border-radius: 3px;
            font-family: 'DejaVu Sans Mono', monospace;
            font-size: 8pt;
        }

        /* ---- Metric Definition Table ---- */
        .metric-def-table {
            width: 100%;
            font-size: 8pt;
        }

        .metric-def-table th {
            background: var(--surface-alt);
            color: var(--text-primary);
            font-size: 7.5pt;
        }

        .metric-def-table td {
            padding: 6px 8px;
        }

        /* ---- Executive Summary Specific ---- */
        .exec-summary {
            padding: 0.5em 0;
        }

        .exec-summary h2 {
            font-size: 12pt;
            margin-top: 1.5em;
        }

        /* ---- Two-column layout for workspace ---- */
        .two-col {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1.5em;
        }

        @media print {
            .two-col {
                display: grid;
                grid-template-columns: 1fr 1fr;
            }
        }

        /* ---- Print adjustments ---- */
        @media print {
            .kpi-card { box-shadow: none; border: 1px solid var(--border); }
            .chart-container { box-shadow: none; }
            .workspace-header { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
        }
        """

    def _render_html(self, report_data: ReportData) -> str:
        """Render complete HTML for the report."""
        # Store program-period string for footer
        program_period = f"{report_data.program_name} • {report_data.period_start} → {report_data.period_end}"

        sections = []

        # Cover page
        sections.append(self._render_cover(report_data))

        # Executive Summary
        sections.append(self._render_executive_summary(report_data))

        # Global Service View
        sections.append(self._render_global_services(report_data))

        # Technical Consumption
        sections.append(self._render_technical_consumption(report_data))

        # Workspace Details
        for ws in report_data.workspaces:
            sections.append(self._render_workspace_detail(ws, report_data))

        # Methodology
        sections.append(self._render_methodology(report_data))

        return f"""
        <!DOCTYPE html>
        <html lang="fr">
        <head>
            <meta charset="UTF-8">
            <title>{report_data.program_name} - {report_data.report_title}</title>
            <style>
                @bottom-right {{
                    content: "{program_period}";
                }}
            </style>
        </head>
        <body>
            {''.join(sections)}
        </body>
        </html>
        """

    def _render_cover(self, report_data: ReportData) -> str:
        """Render professional cover page."""
        return f"""
        <div class="cover">
            <div class="logo">Platform Engineering</div>
            <h1>{report_data.report_title}</h1>
            <div class="subtitle">{report_data.program_name}</div>
            <div class="meta">
                <div>Période analysée : <span class="highlight">{report_data.period_start}</span> → <span class="highlight">{report_data.period_end}</span></div>
                <div>Généré le : <span class="highlight">{report_data.generated_at}</span></div>
                <div>Workspaces : <span class="highlight">{report_data.workspace_count}</span></div>
                <div>Services suivis : <span class="highlight">{report_data.service_count}</span></div>
            </div>
        </div>
        <div class="page-break"></div>
        """

    def _render_executive_summary(self, report_data: ReportData) -> str:
        """Render executive summary page."""
        # Generate charts
        comparison_chart = self.chart_generator.generate_service_comparison_chart(
            report_data.service_summaries
        )
        distribution_chart = self.chart_generator.generate_usage_distribution_chart(
            report_data.service_summaries
        )
        kpi_cards = self.chart_generator.generate_kpi_cards_data(report_data)

        # KPI Cards HTML
        kpi_html = '<div class="kpi-grid">'
        for card in kpi_cards:
            kpi_html += f"""
            <div class="kpi-card">
                <div class="icon">{card['icon']}</div>
                <div class="label">{card['label']}</div>
                <div class="value" style="color: {card['color']}">{card['value']}</div>
                <div class="unit">{card['unit']}</div>
            </div>
            """
        kpi_html += '</div>'

        # Charts HTML
        chart_html = ""
        if comparison_chart:
            chart_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{comparison_chart}" alt="Service comparison chart">
                <div class="chart-caption">Figure 1 — Volume d'activité par service (requêtes HTTP totales)</div>
            </div>
            """

        if distribution_chart:
            chart_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{distribution_chart}" alt="Usage distribution chart">
                <div class="chart-caption">Figure 2 — Répartition des services par niveau d'utilisation</div>
            </div>
            """

        # Build observations
        obs_html = ""
        active_services = [s for s in report_data.service_summaries if s.is_active]
        inactive_services = [s for s in report_data.service_summaries if not s.is_active]

        if active_services:
            top_service = max(active_services, key=lambda s: s.total_requests or 0)
            total_req = top_service.total_requests or 0
            obs_html += f"""
            <li><span class="observation-label">Service le plus utilisé :</span>
                <span class="observation-value">{top_service.service_name} ({total_req:,.0f} requêtes)</span></li>
            """

        if inactive_services:
            obs_html += f"""
            <li><span class="observation-label">Services sans activité mesurée :</span>
                <span class="observation-value">{', '.join(s.service_name for s in inactive_services)}</span></li>
            """

        if report_data.data_coverage_ratio < 0.8:
            obs_html += f"""
            <li><span class="observation-label">Attention :</span>
                <span class="observation-value">Couverture des données limitée ({report_data.data_coverage_ratio:.0%}) — certaines métriques sont manquantes</span></li>
            """

        # Service count observations
        obs_html += f"""
        <li><span class="observation-label">Taux d'activation des services :</span>
            <span class="observation-value">{report_data.active_service_count} / {report_data.service_count} services actifs ({report_data.active_service_count/report_data.service_count*100:.0f}%)</span></li>
        """

        warnings_html = ""
        if report_data.warnings:
            warnings_html = '<div class="alert alert-warning"><strong>⚠ Points d\'attention :</strong><ul>'
            for w in report_data.warnings[:8]:
                warnings_html += f"<li>{w}</li>"
            warnings_html += "</ul></div>"

        return f"""
        <div class="section exec-summary">
            <h1>Synthèse Exécutive</h1>
            {kpi_html}
            {chart_html}
            <h2>Principaux Constats</h2>
            <ul class="observations">{obs_html}</ul>
            {warnings_html}
        </div>
        <div class="page-break"></div>
        """

    def _render_global_services(self, report_data: ReportData) -> str:
        """Render global service view."""
        # Service table
        rows = ""
        for svc in report_data.service_summaries:
            badge_class = ""
            badge_label = "—"
            if svc.classification:
                badge_class = f"badge-{svc.classification.id}"
                badge_label = svc.classification.label
            elif not svc.is_active:
                badge_class = "badge-inactive"
                badge_label = "Inactif"
            elif svc.is_active:
                badge_class = "badge-active"
                badge_label = "Actif"

            total_requests_str = f"{svc.total_requests:,.0f}" if svc.total_requests is not None else "—"
            activation_rate = f"{svc.active_workspace_count}/{svc.workspace_count}"

            rows += f"""
            <tr>
                <td><strong>{svc.service_name}</strong></td>
                <td><span class="badge {badge_class}">{badge_label}</span></td>
                <td class="numeric">{total_requests_str}</td>
                <td class="numeric">{activation_rate}</td>
                <td class="numeric">{svc.workspace_count}</td>
            </tr>
            """

        # Generate heatmap
        heatmap_chart = self.chart_generator.generate_workspace_service_heatmap(report_data.workspaces)

        chart_html = ""
        if heatmap_chart:
            chart_html = f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{heatmap_chart}" alt="Service activity heatmap">
                <div class="chart-caption">Figure 3 — Carte de chaleur de l'activité HTTP par workspace et service</div>
            </div>
            """

        return f"""
        <div class="section">
            <h1>Vue Globale des Services</h1>
            {chart_html}
            <h2>Tableau de Synthèse</h2>
            <table>
                <thead>
                    <tr>
                        <th>Service</th>
                        <th>Niveau</th>
                        <th class="numeric">Requêtes totales</th>
                        <th class="numeric">Workspaces actifs</th>
                        <th class="numeric">Workspaces total</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>
        <div class="page-break"></div>
        """

    def _render_technical_consumption(self, report_data: ReportData) -> str:
        """Render technical consumption page."""
        charts_html = ""

        # CPU chart
        cpu_chart = self.chart_generator.generate_technical_comparison_chart(
            report_data.workspaces, "cpu_usage", "Utilisation CPU", "cores"
        )
        if cpu_chart:
            charts_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{cpu_chart}" alt="CPU usage chart">
                <div class="chart-caption">Consommation CPU moyenne par workspace (cœurs)</div>
            </div>
            """

        # Memory chart
        memory_chart = self.chart_generator.generate_technical_comparison_chart(
            report_data.workspaces, "memory_usage", "Utilisation Mémoire", "bytes"
        )
        if memory_chart:
            charts_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{memory_chart}" alt="Memory usage chart">
                <div class="chart-caption">Pic de mémoire par workspace</div>
            </div>
            """

        # Storage chart
        storage_chart = self.chart_generator.generate_technical_comparison_chart(
            report_data.workspaces, "storage_usage", "Stockage Utilisé", "bytes"
        )
        if storage_chart:
            charts_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{storage_chart}" alt="Storage usage chart">
                <div class="chart-caption">Stockage utilisé par workspace</div>
            </div>
            """

        # Technical metrics table
        rows = ""
        for ws in report_data.workspaces:
            for metric in ws.technical_metrics:
                if metric.has_data:
                    value_str = self.chart_generator._format_value(metric.value, metric.unit)
                    status_badge = '<span class="badge badge-available">Disponible</span>'
                else:
                    value_str = self._get_status_label(metric.result)
                    status_badge = '<span class="badge badge-na">Indisponible</span>'

                rows += f"""
                <tr>
                    <td>{ws.workspace_name}</td>
                    <td>{metric.service_id} / {metric.metric_name}</td>
                    <td class="numeric">{value_str}</td>
                    <td>{metric.unit}</td>
                    <td>{status_badge}</td>
                </tr>
                """

        if not rows:
            rows = '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:2em;">Aucune donnée technique disponible</td></tr>'

        return f"""
        <div class="section">
            <h1>Consommation Technique</h1>
            {charts_html}
            <h2>Détail des Métriques Techniques</h2>
            <table>
                <thead>
                    <tr>
                        <th>Workspace</th>
                        <th>Métrique</th>
                        <th class="numeric">Valeur</th>
                        <th>Unité</th>
                        <th>Statut</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>
        <div class="page-break"></div>
        """

    def _render_workspace_detail(self, ws: WorkspaceReportData, report_data: ReportData) -> str:
        """Render workspace detail section."""
        # Functional metrics table
        func_rows = ""
        for metric in ws.functional_metrics:
            if metric.has_data:
                value_str = self.chart_generator._format_value(metric.value, metric.unit)
                status_badge = '<span class="badge badge-available">Disponible</span>'
            else:
                value_str = self._get_status_label(metric.result)
                status_badge = '<span class="badge badge-na">Indisponible</span>'

            func_rows += f"""
            <tr>
                <td>{metric.service_id}</td>
                <td>{metric.metric_name}</td>
                <td class="numeric">{value_str}</td>
                <td>{metric.unit}</td>
                <td>{status_badge}</td>
            </tr>
            """

        if not func_rows:
            func_rows = '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:1.5em;">Aucune métrique fonctionnelle disponible</td></tr>'

        # Technical metrics table
        tech_rows = ""
        for metric in ws.technical_metrics:
            if metric.has_data:
                value_str = self.chart_generator._format_value(metric.value, metric.unit)
                status_badge = '<span class="badge badge-available">Disponible</span>'
            else:
                value_str = self._get_status_label(metric.result)
                status_badge = '<span class="badge badge-na">Indisponible</span>'

            tech_rows += f"""
            <tr>
                <td>{metric.service_id}</td>
                <td>{metric.metric_name}</td>
                <td class="numeric">{value_str}</td>
                <td>{metric.unit}</td>
                <td>{status_badge}</td>
            </tr>
            """

        if not tech_rows:
            tech_rows = '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:1.5em;">Aucune métrique technique disponible</td></tr>'

        # Unavailable metrics
        unavail_rows = ""
        for metric in ws.unavailable_metrics:
            if metric.result.missing_count > 0:
                status_label = "Donnée indisponible"
            elif metric.result.not_applicable_count > 0:
                status_label = "Non applicable"
            elif metric.result.not_instrumented_count > 0:
                status_label = "Non instrumenté"
            else:
                status_label = "Indisponible"

            unavail_rows += f"""
            <tr>
                <td>{metric.service_id}</td>
                <td>{metric.metric_name}</td>
                <td>{metric.unit}</td>
                <td><span class="badge badge-na">{status_label}</span></td>
            </tr>
            """

        workspace_tenant = f"{ws.tenant_name} ({ws.tenant_id})"

        return f"""
        <div class="workspace-detail">
            <div class="workspace-header">
                <div class="workspace-title">{ws.workspace_name}</div>
                <div class="workspace-tenant">Tenant : {workspace_tenant}</div>
                <div class="workspace-meta">
                    <span>📦 {ws.service_count} services</span>
                    <span>✅ {ws.active_service_count} actifs</span>
                </div>
            </div>

            <div class="two-col">
                <div class="section">
                    <h3>Indicateurs Fonctionnels</h3>
                    <table>
                        <thead>
                            <tr>
                                <th>Service</th>
                                <th>Métrique</th>
                                <th class="numeric">Valeur</th>
                                <th>Unité</th>
                                <th>Statut</th>
                            </tr>
                        </thead>
                        <tbody>
                            {func_rows}
                        </tbody>
                    </table>
                </div>

                <div class="section">
                    <h3>Indicateurs Techniques</h3>
                    <table>
                        <thead>
                            <tr>
                                <th>Service</th>
                                <th>Métrique</th>
                                <th class="numeric">Valeur</th>
                                <th>Unité</th>
                                <th>Statut</th>
                            </tr>
                        </thead>
                        <tbody>
                            {tech_rows}
                        </tbody>
                    </table>
                </div>
            </div>

            {f'''
            <div class="section">
                <h3>Métriques Indisponibles</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Service</th>
                            <th>Métrique</th>
                            <th>Unité</th>
                            <th>Statut</th>
                        </tr>
                    </thead>
                    <tbody>
                        {unavail_rows}
                    </tbody>
                </table>
            </div>
            ''' if unavail_rows else ''}
        </div>
        """

    def _render_methodology(self, report_data: ReportData) -> str:
        """Render methodology section."""
        return f"""
        <div class="section methodology">
            {report_data.methodology.replace('{{generated_at}}', report_data.generated_at)}
        </div>
        """

    def _format_value(self, value: float, unit: str) -> str:
        """Format a value with appropriate precision."""
        return self.chart_generator._format_value(value, unit)

    def _get_status_label(self, result) -> str:
        """Get label for observation status."""
        if result.missing_count > 0:
            return "Donnée indisponible"
        elif result.not_applicable_count > 0:
            return "Non applicable"
        elif result.not_instrumented_count > 0:
            return "Non instrumenté"
        return "—"