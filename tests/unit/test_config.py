"""Unit tests for configuration loader."""

import tempfile
from pathlib import Path

import pytest

from reporting.config.loader import ConfigError, ConfigLoader


def test_load_valid_configs():
    """Test loading valid configuration files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        (tmpdir / "programs.yaml").write_text("""
version: 1
programs:
  - id: prog-1
    name: "Program 1"
    tenants:
      - id: tenant-1
        name: "Tenant 1"
        workspaces:
          - id: ws-1
            name: "Workspace 1"
""")

        (tmpdir / "services.yaml").write_text("""
version: 1
services:
  - id: svc-1
    name: "Service 1"
    metrics:
      - id: metric-1
        name: "Metric 1"
        category: functional
        type: counter
        unit: requests
        aggregation: sum
""")

        (tmpdir / "report.yaml").write_text("""
version: 1
report:
  title: "Test Report"
  storage:
    enabled: false
""")

        loader = ConfigLoader(
            programs_path=tmpdir / "programs.yaml",
            services_path=tmpdir / "services.yaml",
            report_path=tmpdir / "report.yaml",
        )
        loader.load_all()

        assert len(loader.programs) == 1
        assert loader.programs[0].id == "prog-1"
        assert len(loader.services) == 1
        assert loader.services[0].id == "svc-1"
        assert loader.report_config.title == "Test Report"


def test_duplicate_program_id():
    """Test that duplicate program IDs are rejected."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        (tmpdir / "programs.yaml").write_text("""
version: 1
programs:
  - id: prog-1
    name: "Program 1"
    tenants:
      - id: tenant-1
        name: "Tenant 1"
        workspaces:
          - id: ws-1
            name: "Workspace 1"
  - id: prog-1
    name: "Program 1 Duplicate"
    tenants:
      - id: tenant-2
        name: "Tenant 2"
        workspaces:
          - id: ws-2
            name: "Workspace 2"
""")

        (tmpdir / "services.yaml").write_text("version: 1\nservices: []\n")
        (tmpdir / "report.yaml").write_text("version: 1\nreport:\n  storage:\n    enabled: false\n")

        loader = ConfigLoader(
            programs_path=tmpdir / "programs.yaml",
            services_path=tmpdir / "services.yaml",
            report_path=tmpdir / "report.yaml",
        )

        with pytest.raises(ConfigError, match="Duplicate program ID"):
            loader.load_all()


def test_workspace_in_multiple_programs():
    """Test that workspace in multiple programs is rejected."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        (tmpdir / "programs.yaml").write_text("""
version: 1
programs:
  - id: prog-1
    name: "Program 1"
    tenants:
      - id: tenant-1
        name: "Tenant 1"
        workspaces:
          - id: ws-1
            name: "Workspace 1"
  - id: prog-2
    name: "Program 2"
    tenants:
      - id: tenant-2
        name: "Tenant 2"
        workspaces:
          - id: ws-1
            name: "Workspace 1"
""")

        (tmpdir / "services.yaml").write_text("version: 1\nservices: []\n")
        (tmpdir / "report.yaml").write_text("version: 1\nreport:\n  storage:\n    enabled: false\n")

        loader = ConfigLoader(
            programs_path=tmpdir / "programs.yaml",
            services_path=tmpdir / "services.yaml",
            report_path=tmpdir / "report.yaml",
        )

        with pytest.raises(ConfigError, match="multiple programs"):
            loader.load_all()


def test_invalid_yaml():
    """Test that invalid YAML is rejected."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        (tmpdir / "programs.yaml").write_text("invalid: yaml: content: [")
        (tmpdir / "services.yaml").write_text("version: 1\nservices: []\n")
        (tmpdir / "report.yaml").write_text("version: 1\nreport:\n  storage:\n    enabled: false\n")

        loader = ConfigLoader(
            programs_path=tmpdir / "programs.yaml",
            services_path=tmpdir / "services.yaml",
            report_path=tmpdir / "report.yaml",
        )

        with pytest.raises(ConfigError, match="Invalid YAML"):
            loader.load_all()


def test_missing_version():
    """Test that missing version is rejected."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        (tmpdir / "programs.yaml").write_text("programs: []")
        (tmpdir / "services.yaml").write_text("version: 1\nservices: []\n")
        (tmpdir / "report.yaml").write_text("version: 1\nreport:\n  storage:\n    enabled: false\n")

        loader = ConfigLoader(
            programs_path=tmpdir / "programs.yaml",
            services_path=tmpdir / "services.yaml",
            report_path=tmpdir / "report.yaml",
        )

        with pytest.raises(ConfigError, match="Invalid or missing version"):
            loader.load_all()


def test_get_program_and_service():
    """Test getting program and service by ID."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        (tmpdir / "programs.yaml").write_text("""
version: 1
programs:
  - id: prog-1
    name: "Program 1"
    tenants:
      - id: tenant-1
        name: "Tenant 1"
        workspaces:
          - id: ws-1
            name: "Workspace 1"
""")

        (tmpdir / "services.yaml").write_text("""
version: 1
services:
  - id: svc-1
    name: "Service 1"
    metrics:
      - id: metric-1
        name: "Metric 1"
        category: functional
        type: counter
        unit: requests
        aggregation: sum
""")

        (tmpdir / "report.yaml").write_text("version: 1\nreport:\n  storage:\n    enabled: false\n")

        loader = ConfigLoader(
            programs_path=tmpdir / "programs.yaml",
            services_path=tmpdir / "services.yaml",
            report_path=tmpdir / "report.yaml",
        )
        loader.load_all()

        program = loader.get_program("prog-1")
        assert program is not None
        assert program.id == "prog-1"

        assert loader.get_program("non-existent") is None

        service = loader.get_service("svc-1")
        assert service is not None
        assert service.id == "svc-1"

        assert loader.get_service("non-existent") is None

        metric = loader.get_metric("svc-1", "metric-1")
        assert metric is not None
        assert metric.id == "metric-1"

        assert loader.get_metric("svc-1", "non-existent") is None
        assert loader.get_metric("non-existent", "metric-1") is None
