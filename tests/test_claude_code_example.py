"""The Claude Code starter setup in examples/claude-code/ stays valid and safe."""

import json
from pathlib import Path

import pytest

from warden.cli import main
from warden.mcp_proxy import config_warnings, load_config

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "claude-code"


def test_policy_passes_strict_check(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", str(EXAMPLE / "policy.json"), "--strict"]) == 0
    assert "0 errors, 0 warnings" in capsys.readouterr().out


def test_policy_tests_pass(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["test", str(EXAMPLE / "policy-tests.json")]) == 0
    assert "0 failed" in capsys.readouterr().out


def test_proxy_config_is_valid_and_pinned() -> None:
    config = load_config(EXAMPLE / "proxy-config.json")
    assert config.tool_prefix == "fs."
    assert config.approval.mode == "wait"
    # The server package is pinned and no secrets are in the file: no start-up warnings.
    assert config_warnings(config) == []


def test_every_policy_tool_uses_the_proxy_prefix() -> None:
    policy = json.loads((EXAMPLE / "policy.json").read_text())
    names = set(policy["tools"]) | {rule["tool"] for rule in policy["rules"]}
    assert names and all(name.startswith("fs.") for name in names)


def test_no_tool_is_allowed_without_a_path_check() -> None:
    # Every allow rule except the argument-free one must limit where it works.
    policy = json.loads((EXAMPLE / "policy.json").read_text())
    for rule in policy["rules"]:
        if rule["effect"] == "allow" and rule["tool"] != "fs.list_allowed_directories":
            assert rule["when"], rule["id"]


def test_reading_many_files_at_once_is_not_allowed() -> None:
    # read_multiple_files takes a list of paths, which rules can't check one by one.
    policy = json.loads((EXAMPLE / "policy.json").read_text())
    assert "fs.read_multiple_files" not in policy["tools"]
    assert all(rule["tool"] != "fs.read_multiple_files" for rule in policy["rules"])
