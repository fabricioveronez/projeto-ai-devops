from pathlib import Path

import yaml


def test_deployment_image_uses_published_repository():
    manifest = Path(__file__).resolve().parents[2] / "k8s" / "deployment.yaml"
    deployment = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    containers = deployment["spec"]["template"]["spec"]["containers"]
    image = next(c["image"] for c in containers if c["name"] == "encontros-tech")
    repository = image.split("@", 1)[0].split(":", 1)[0]

    assert repository == "docker.io/fabricioveronez/encontros-tech"
