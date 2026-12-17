import json
import os


def get_saved_evaluation_report(model_dir):
    metrics_path = os.path.join(model_dir, "difficulty_metrics.json")
    metadata_path = os.path.join(model_dir, "difficulty_metadata.json")
    registry_path = os.path.join(model_dir, "registry.json")

    report = {
        "available": False,
        "metrics": None,
        "metadata": None,
        "registry": None,
    }
    if os.path.exists(registry_path):
        with open(registry_path, "r", encoding="utf-8") as f:
            report["registry"] = json.load(f)
    if os.path.exists(metrics_path):
        with open(metrics_path, "r", encoding="utf-8") as f:
            report["metrics"] = json.load(f)
        report["available"] = True
    if os.path.exists(metadata_path):
        with open(metadata_path, "r", encoding="utf-8") as f:
            report["metadata"] = json.load(f)
    return report
