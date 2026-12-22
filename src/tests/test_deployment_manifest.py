from pathlib import Path

import yaml


def _web_container():
    manifest = Path(__file__).resolve().parents[2] / "k8s" / "deployment.yaml"
    deployment = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    containers = deployment["spec"]["template"]["spec"]["containers"]
    return next(c for c in containers if c["name"] == "encontros-tech")


def test_deployment_image_uses_published_repository():
    image = _web_container()["image"]
    repository = image.split("@", 1)[0].split(":", 1)[0]

    assert repository == "docker.io/fabricioveronez/encontros-tech"


def test_deployment_reads_database_url_from_required_secret():
    env = {entry["name"]: entry for entry in _web_container().get("env", [])}

    assert "DATABASE_URL" in env
    database_url = env["DATABASE_URL"]["valueFrom"]["secretKeyRef"]
    assert database_url["name"] == "encontros-tech-secrets"
    assert database_url["key"] == "database-url"
    assert database_url.get("optional", False) is False


def test_deployment_loads_application_configmap():
    configmaps = {
        entry.get("configMapRef", {}).get("name")
        for entry in _web_container().get("envFrom", [])
    }

    assert "encontros-tech-config" in configmaps
