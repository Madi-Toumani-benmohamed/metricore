"""PDF renderer using HTML/CSS templates and WeasyPrint."""

from pathlib import Path

from weasyprint import CSS, HTML
from weasyprint.text.fonts import FontConfiguration

from reporting.pdf.charts import ChartGenerator
from reporting.reporting.engine import ReportData


class PDFRendererError(Exception):
    """PDF renderer error."""

    pass


class PDFRenderer:
    """Render reports to PDF using HTML/CSS templates."""

    def __init__(self, template_dir: Path | None = None):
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
        """Default CSS for report styling."""
        return """
        @page {
            size: A4;
            margin: 2cm 2cm 2cm 2cm;
            @top-center {
                content: "Service Consumption Report";
                font-size: 8pt;
                color: #7f8c8d;
            }
            @bottom-center {
                content: counter(page) " / " counter(pages);
                font-size: 8pt;
                color: #7f8c8d;
            }
        }

        * {
            box-sizing: border-box;
        }

        body {
            font-family: 'DejaVu Sans', sans-serif;
            font-size: 10pt;
            line-height: 1.5;
            color: #2c3e50;
            margin: 0;
            padding: 0;
        }

        .page-break {
            page-break-after: always;
        }

        .avoid-break {
            page-break-inside: avoid;
        }

        /* Cover Page */
        .cover {
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            height: 100vh;
            text-align: center;
            page-break-after: always;
        }

        .cover .logo {
            font-size: 12pt;
            font-weight: bold;
            color: #1e3a5f;
            margin-bottom: 2rem;
        }

        .cover h1 {
            font-size: 28pt;
            color: #1e3a5f;
            margin: 0 0 1rem 0;
            font-weight: 300;
        }

        .cover .subtitle {
            font-size: 14pt;
            color: #2e86c1;
            margin-bottom: 2rem;
        }

        .cover .meta {
            font-size: 11pt;
            color: #7f8c8d;
            line-height: 2;
        }

        /* Headings */
        h1, h2, h3 {
            color: #1e3a5f;
            margin-top: 1.5rem;
            margin-bottom: 0.5rem;
        }

        h1 { font-size: 18pt; border-bottom: 2px solid #2e86c1; padding-bottom: 0.3rem; }
        h2 { font-size: 14pt; border-bottom: 1px solid #bdc3c7; padding-bottom: 0.2rem; }
        h3 { font-size: 12pt; }

        /* KPI Cards */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1rem;
            margin: 1.5rem 0;
        }

        .kpi-card {
            background: #f8f9fa;
            border: 1px solid #e1e8ed;
            border-radius: 6px;
            padding: 1rem;
            text-align: center;
        }

        .kpi-card .label {
            font-size: 9pt;
            color: #7f8c8d;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 0.3rem;
        }

        .kpi-card .value {
            font-size: 20pt;
            font-weight: 300;
            color: #1e3a5f;
        }

        .kpi-card .unit {
            font-size: 9pt;
            color: #7f8c8d;
        }

        /* Tables */
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 1rem 0;
            font-size: 8.5pt;
        }

        th, td {
            padding: 6px 8px;
            text-align: left;
            border-bottom: 1px solid #ecf0f1;
        }

        th {
            background: #1e3a5f;
            color: white;
            font-weight: 500;
            font-size: 8pt;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        tr:hover td {
            background: #f8f9fa;
        }

        td.numeric {
            text-align: right;
            font-variant-numeric: tabular-nums;
        }

        td.status-available { color: #27ae60; font-weight: 500; }
        td.status-missing { color: #c0392b; }
        td.status-na { color: #7f8c8d; font-style: italic; }
        td.status-ni { color: #f39c12; }

        /* Charts */
        .chart-container {
            text-align: center;
            margin: 1.5rem 0;
            page-break-inside: avoid;
        }

        .chart-container img {
            max-width: 100%;
            height: auto;
            border: 1px solid #e1e8ed;
            border-radius: 4px;
        }

        .chart-caption {
            font-size: 8pt;
            color: #7f8c8d;
            margin-top: 0.5rem;
            font-style: italic;
        }

        /* Section */
        .section {
            margin-bottom: 2rem;
        }

        .section-header {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 1rem;
        }

        .badge {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 7pt;
            font-weight: 500;
            text-transform: uppercase;
        }

        .badge-unused { background: #c0392b; color: white; }
        .badge-low { background: #f39c12; color: white; }
        .badge-regular { background: #2e86c1; color: white; }
        .badge-high { background: #27ae60; color: white; }
        .badge-na { background: #7f8c8d; color: white; }

        /* Workspace Detail */
        .workspace-detail {
            margin-bottom: 2rem;
            page-break-inside: avoid;
        }

        .workspace-header {
            background: #1e3a5f;
            color: white;
            padding: 0.8rem 1rem;
            margin: -1rem -1rem 1rem -1rem;
            border-radius: 4px 4px 0 0;
        }

        .workspace-title {
            font-size: 12pt;
            margin: 0;
        }

        .workspace-tenant {
            font-size: 9pt;
            opacity: 0.8;
        }

        /* Methodology */
        .methodology {
            font-size: 8.5pt;
            line-height: 1.6;
            color: #555;
        }

        .methodology h3 {
            font-size: 10pt;
            margin-top: 1rem;
        }

        .methodology ul {
            margin: 0.5rem 0;
            padding-left: 1.5rem;
        }

        .methodology li {
            margin: 0.2rem 0;
        }

        /* Alerts */
        .alert {
            padding: 0.8rem 1rem;
            border-radius: 4px;
            margin: 1rem 0;
            font-size: 9pt;
        }

        .alert-warning {
            background: #fff3cd;
            border: 1px solid #ffc107;
            color: #856404;
        }

        .alert-info {
            background: #d1ecf1;
            border: 1px solid #bee5eb;
            color: #0c5460;
        }

        /* Executive Summary Observations */
        .observations {
            list-style: none;
            padding: 0;
        }

        .observations li {
            padding: 0.5rem 0;
            border-bottom: 1px solid #ecf0f1;
        }

        .observations li:last-child {
            border-bottom: none;
        }

        .observation-label {
            font-weight: 500;
            color: #1e3a5f;
        }

        .observation-value {
            color: #2c3e50;
        }
        """

    def _render_html(self, report_data: ReportData) -> str:
        """Render complete HTML for the report."""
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
        <html lang="{report_data.report_data.language if hasattr(report_data, 'report_data') else 'fr'}">
        <head>
            <meta charset="UTF-8">
            <title>{report_data.program_name} - {report_data.report_title}</title>
        </head>
        <body>
            {''.join(sections)}
        </body>
        </html>
        """

    def _render_cover(self, report_data: ReportData) -> str:
        """Render cover page."""
        return f"""
        <div class="cover">
            <div class="logo">Platform Engineering</div>
            <h1>{report_data.report_title}</h1>
            <div class="subtitle">{report_data.program_name}</div>
            <div class="meta">
                <div>Période: {report_data.period_start} → {report_data.period_end}</div>
                <div>Généré le: {report_data.generated_at}</div>
                <div>Workspaces: {report_data.workspace_count}</div>
                <div>Services: {report_data.service_count}</div>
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

        kpi_html = ""
        for card in kpi_cards:
            kpi_html += f"""
            <div class="kpi-card">
                <div class="label">{card['label']}</div>
                <div class="value" style="color: {card['color']}">{card['value']}</div>
                <div class="unit">{card['unit']}</div>
            </div>
            """

        chart_html = ""
        if comparison_chart:
            chart_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{comparison_chart}" alt="Service comparison">
                <div class="chart-caption">Figure 1: Comparaison du volume d'activité par service</div>
            </div>
            """

        if distribution_chart:
            chart_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{distribution_chart}" alt="Usage distribution">
                <div class="chart-caption">Figure 2: Répartition des niveaux d'utilisation</div>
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
            <li><span class="observation-label">Service le plus utilisé:</span>
                <span class="observation-value">{top_service.service_name} ({total_req:,.0f} requêtes)</span></li>
            """

        if inactive_services:
            obs_html += f"""
            <li><span class="observation-label">Services sans activité mesurée:</span>
                <span class="observation-value">{', '.join(s.service_name for s in inactive_services)}</span></li>
            """

        if report_data.data_coverage_ratio < 0.8:
            obs_html += f"""
            <li><span class="observation-label">Attention:</span>
                <span class="observation-value">Couverture des données limitée ({report_data.data_coverage_ratio:.0%})</span></li>
            """

        warnings_html = ""
        if report_data.warnings:
            warnings_html = '<div class="alert alert-warning">'
            warnings_html += "<strong>Points d'attention:</strong><ul>"
            for w in report_data.warnings[:10]:  # Limit to 10
                warnings_html += f"<li>{w}</li>"
            warnings_html += "</ul></div>"

        return f"""
        <div class="section">
            <h1>Synthèse Exécutive</h1>
            <div class="kpi-grid">{kpi_html}</div>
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
                badge_class = "badge-unused"
                badge_label = "Inactif"

            total_requests_str = f"{svc.total_requests:,.0f}" if svc.total_requests is not None else "—"
            rows += f"""
            <tr>
                <td>{svc.service_name}</td>
                <td><span class="badge {badge_class}">{badge_label}</span></td>
                <td class="numeric">{total_requests_str}</td>
                <td class="numeric">{svc.workspace_count}</td>
                <td class="numeric">{svc.active_workspace_count}</td>
            </tr>
            """

        # Generate heatmap
        heatmap_chart = self.chart_generator.generate_workspace_service_heatmap(report_data.workspaces)

        chart_html = ""
        if heatmap_chart:
            chart_html = f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{heatmap_chart}" alt="Service activity heatmap">
                <div class="chart-caption">Figure 3: Carte de chaleur de l'activité par workspace et service</div>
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
                        <th class="numeric">Requêtes Totales</th>
                        <th class="numeric">Workspaces</th>
                        <th class="numeric">Workspaces Actifs</th>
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
                <img src="data:image/png;base64,{cpu_chart}" alt="CPU usage">
                <div class="chart-caption">Consommation CPU moyenne par workspace</div>
            </div>
            """

        # Memory chart
        memory_chart = self.chart_generator.generate_technical_comparison_chart(
            report_data.workspaces, "memory_usage", "Utilisation Mémoire", "bytes"
        )
        if memory_chart:
            charts_html += f"""
            <div class="chart-container">
                <img src="data:image/png;base64,{memory_chart}" alt="Memory usage">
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
                <img src="data:image/png;base64,{storage_chart}" alt="Storage usage">
                <div class="chart-caption">Stockage utilisé par workspace</div>
            </div>
            """

        # Technical metrics table
        rows = ""
        for ws in report_data.workspaces:
            for metric in ws.technical_metrics:
                if metric.has_data:
                    value_str = self._format_value(metric.value, metric.unit)
                else:
                    value_str = self._get_status_label(metric.result)

                rows += f"""
                <tr>
                    <td>{ws.workspace_name}</td>
                    <td>{metric.service_id}/{metric.metric_name}</td>
                    <td class="numeric">{value_str}</td>
                    <td>{metric.unit}</td>
                    <td><span class="badge badge-{'available' if metric.has_data else 'na'}">{'Disponible' if metric.has_data else 'Indisponible'}</span></td>
                </tr>
                """

        if not rows:
            rows = '<tr><td colspan="5" style="text-align:center;color:#7f8c8d;">Aucune donnée technique disponible</td></tr>'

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
                value_str = self._format_value(metric.value, metric.unit)
            else:
                value_str = self._get_status_label(metric.result)

            func_rows += f"""
            <tr>
                <td>{metric.service_id}</td>
                <td>{metric.metric_name}</td>
                <td class="numeric">{value_str}</td>
                <td>{metric.unit}</td>
                <td><span class="badge badge-{'available' if metric.has_data else 'na'}">{'Disponible' if metric.has_data else 'Indisponible'}</span></td>
            </tr>
            """

        if not func_rows:
            func_rows = '<tr><td colspan="5" style="text-align:center;color:#7f8c8d;">Aucune métrique fonctionnelle disponible</td></tr>'

        # Technical metrics table
        tech_rows = ""
        for metric in ws.technical_metrics:
            if metric.has_data:
                value_str = self._format_value(metric.value, metric.unit)
            else:
                value_str = self._get_status_label(metric.result)

            tech_rows += f"""
            <tr>
                <td>{metric.service_id}</td>
                <td>{metric.metric_name}</td>
                <td class="numeric">{value_str}</td>
                <td>{metric.unit}</td>
                <td><span class="badge badge-{'available' if metric.has_data else 'na'}">{'Disponible' if metric.has_data else 'Indisponible'}</span></td>
            </tr>
            """

        if not tech_rows:
            tech_rows = '<tr><td colspan="5" style="text-align:center;color:#7f8c8d;">Aucune métrique technique disponible</td></tr>'

        # Unavailable metrics
        unavail_rows = ""
        for metric in ws.unavailable_metrics:
            # Determine status from aggregation result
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

        return f"""
        <div class="workspace-detail">
            <div class="workspace-header">
                <div class="workspace-title">{ws.workspace_name}</div>
                <div class="workspace-tenant">Tenant: {ws.tenant_name} ({ws.tenant_id})</div>
            </div>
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
        if unit in ("bytes", "B"):
            return self._format_bytes(value)
        if unit in ("cores", "core"):
            return f"{value:.2f}"
        if unit in ("requests", "count"):
            return f"{value:,.0f}"
        return f"{value:,.2f}"

    def _format_bytes(self, bytes_value: float) -> str:
        """Format bytes to human readable."""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if abs(bytes_value) < 1024:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024
        return f"{bytes_value:.1f} PB"

    def _get_status_label(self, result) -> str:
        """Get label for observation status."""
        if result.missing_count > 0:
            return "Donnée indisponible"
        if result.not_applicable_count > 0:
            return "Non applicable"
        if result.not_instrumented_count > 0:
            return "Non instrumenté"
        return "—"
