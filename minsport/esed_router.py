import logging
from pathlib import Path

import yaml


def load_rules(rules_path: str) -> dict:
    path = Path(rules_path)
    if not path.is_absolute():
        path = Path(__file__).resolve().parent / path
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data


def match_executor(sender: str, rules_data: dict) -> str | None:
    if not sender:
        return rules_data.get("default_executor")
    sender_lower = sender.lower().strip()
    for rule in rules_data.get("rules", []):
        rule_sender = rule.get("sender", "").lower().strip()
        if rule_sender and rule_sender in sender_lower:
            executor = rule.get("executor")
            if executor:
                return executor
    return rules_data.get("default_executor")
