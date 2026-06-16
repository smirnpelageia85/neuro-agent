import pytest
import yaml
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from esed_router import load_rules, match_executor


@pytest.fixture
def rules_file(tmp_path):
    data = {
        "rules": [
            {"sender": "Министерство финансов РФ", "executor": "Иванов Иван Иванович"},
            {"sender": "Росспорт", "executor": "Петрова Мария Сергеевна"},
        ],
        "default_executor": None,
    }
    path = tmp_path / "routing_rules.yaml"
    path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
    return str(path)


@pytest.fixture
def rules_file_with_default(tmp_path):
    data = {
        "rules": [
            {"sender": "Росспорт", "executor": "Петрова Мария Сергеевна"},
        ],
        "default_executor": "Сидоров Алексей Петрович",
    }
    path = tmp_path / "routing_rules.yaml"
    path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
    return str(path)


def test_load_rules_returns_dict(rules_file):
    result = load_rules(rules_file)
    assert isinstance(result, dict)


def test_load_rules_has_rules_list(rules_file):
    result = load_rules(rules_file)
    assert "rules" in result
    assert len(result["rules"]) == 2


def test_match_executor_exact_match(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("Министерство финансов РФ", rules) == "Иванов Иван Иванович"


def test_match_executor_case_insensitive(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("министерство финансов рф", rules) == "Иванов Иван Иванович"


def test_match_executor_partial_match(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("Росспорт (г. Москва)", rules) == "Петрова Мария Сергеевна"


def test_match_executor_unknown_returns_none(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("Неизвестная организация", rules) is None


def test_match_executor_uses_default(rules_file_with_default):
    rules = load_rules(rules_file_with_default)
    assert match_executor("Неизвестная организация", rules) == "Сидоров Алексей Петрович"


def test_match_executor_empty_sender(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("", rules) is None


def test_match_executor_empty_sender_with_default(rules_file_with_default):
    rules = load_rules(rules_file_with_default)
    assert match_executor("", rules) == "Сидоров Алексей Петрович"
