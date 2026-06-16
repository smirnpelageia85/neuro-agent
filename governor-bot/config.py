import yaml

_config = None

def load_config(path: str = "config.yaml") -> dict:
    global _config
    with open(path, "r", encoding="utf-8") as f:
        _config = yaml.safe_load(f)
    return _config

def get_config() -> dict:
    global _config
    if _config is None:
        load_config()
    return _config
