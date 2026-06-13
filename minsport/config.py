import yaml
from pathlib import Path


def load_config(path="config.yaml"):
    config_path = Path(path)
    if not config_path.exists():
        script_dir = Path(__file__).resolve().parent
        config_path = script_dir / path
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path.resolve()}")

    with config_path.open("r", encoding="utf-8") as stream:
        config = yaml.safe_load(stream) or {}

    output_dir = Path(config.get("output_dir", "./output")).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    config["output_dir"] = str(output_dir)

    if "logging" not in config:
        config["logging"] = {}
    config["logging"].setdefault("file", str(output_dir / "minsport_agent.log"))
    config["logging"].setdefault("level", "INFO")

    config.setdefault("ollama", {})
    config["ollama"].setdefault("api_url", "http://127.0.0.1:11434")
    config["ollama"].setdefault("model", "qwen2.5")
    config["ollama"].setdefault("max_tokens", 1024)
    config["ollama"].setdefault("timeout_seconds", 60)

    config.setdefault("ocr", {})
    config["ocr"].setdefault("language", "rus")
    config["ocr"].setdefault("dpi", 300)

    return config
