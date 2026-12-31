"""Validate the dependency preflight without installing any packages."""
import pytest

from scripts import ci_checks


def write_pins(root, runtime, lock):
    (root / "requirements.txt").write_text(runtime)
    (root / "requirements-dev.txt").write_text("-r requirements.txt\npytest==9.2.0\n")
    (root / "requirements.lock").write_text(lock + "\npytest==9.2.0\n")


def test_preflight_does_not_require_installed_packages(tmp_path, monkeypatch):
    write_pins(tmp_path, "uvicorn==0.55.0\n", "uvicorn==0.55.0")
    def unexpected_lookup(name):
        pytest.fail(f"Preflight looked up installed package: {name}")
    monkeypatch.setattr(ci_checks, "version", unexpected_lookup)
    ci_checks.check_pins(tmp_path, installed=False)


def test_preflight_rejects_stale_lock(tmp_path):
    write_pins(tmp_path, "uvicorn==0.55.0\n", "uvicorn==0.54.0")
    with pytest.raises(ValueError, match="uvicorn: requirements.txt=0.55.0, lock=0.54.0"):
        ci_checks.check_pins(tmp_path, installed=False)


def test_preflight_rejects_missing_development_pin(tmp_path):
    write_pins(tmp_path, "uvicorn==0.55.0\n", "uvicorn==0.55.0")
    (tmp_path / "requirements.lock").write_text("uvicorn==0.55.0\n")
    with pytest.raises(ValueError, match="pytest: requirements-dev.txt=9.2.0, lock=None"):
        ci_checks.check_pins(tmp_path, installed=False)
