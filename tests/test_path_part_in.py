"""The `path_part_in` op: deny a file or folder name anywhere in a path.

Security properties tested here:
- `path_part_in` in an allow rule is a load error (allowing "a folder named src" would
  allow "/etc/src/shadow").
- A name anywhere in the path matches: ".env" catches "config/.env", ".ssh" catches
  "/home/me/.ssh/id_rsa".
- Every way of spelling a path so the tool reads another name than the rule sees denies
  the whole request: "//", ".", "..", backslashes, %-escapes, URLs, trailing dots or
  spaces, ":stream", "::$DATA", Windows short names, hidden or look-alike characters,
  ambiguous case.
- A missing argument still lets the rule apply; a non-text argument denies.
- Known limits (text, not meaning) are tested as such.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from warden.check import check_policy
from warden.engine import evaluate
from warden.models import ActionRequest, Decision, Rule
from warden.policy import Policy

SECRETS = [".env", ".ssh", "id_rsa"]
ALLOW_READ: dict[str, Any] = {"id": "allow-read", "tool": "read", "effect": "allow"}


def deny(value: object = SECRETS, **extra: Any) -> dict[str, Any]:
    return {
        "id": "no-secrets",
        "tool": "read",
        "effect": "deny",
        "when": [{"arg": "path", "op": "path_part_in", "value": value, **extra}],
    }


def rules(*items: dict[str, Any]) -> tuple[Rule, ...]:
    return Policy.model_validate_json(json.dumps({"rules": list(items)})).rules


def ask(policy_rules: tuple[Rule, ...], arguments: dict[str, Any]) -> Decision:
    request = ActionRequest.model_validate(
        {"agent_id": "a", "tool": "read", "arguments": arguments}
    )
    return evaluate(request, policy_rules).decision


def read(path: object, **extra: Any) -> Decision:
    return ask(rules(ALLOW_READ, deny(**extra)), {"path": path})


# --- Loading ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        None,
        ".env",  # a list is needed
        [],
        [""],
        ["."],
        [".."],
        ["..."],
        [" "],
        [". ."],
        ["config/.env"],
        ["config\\.env"],
        [".env", 5],
        [True],
        ["x"] * 101,
        {"a": "b"},
        ["\u200b.env"],  # invisible character
        ["\uff45nv"],  # full-width letter
        [" .env"],  # edge space
    ],
)
def test_bad_values_are_load_errors(value: object) -> None:
    with pytest.raises(ValidationError):
        rules(deny(value))


@pytest.mark.parametrize("value", [[".env"], SECRETS, ["x"] * 100, ["a.b"], ["...x"], ["~"]])
def test_good_values_load(value: object) -> None:
    assert rules(deny(value))


def test_bad_value_message_says_what_is_needed() -> None:
    with pytest.raises(ValidationError, match=r"'path_part_in' needs a list of 1 to 100"):
        rules(deny(["a/b"]))


@pytest.mark.parametrize("otherwise", [None, "require_approval", "deny"])
def test_path_part_in_in_an_allow_rule_is_a_load_error(otherwise: str | None) -> None:
    rule = {**deny(), "effect": "allow"}
    if otherwise:
        rule["otherwise"] = otherwise
    with pytest.raises(ValidationError, match="'path_part_in' can't be used in an allow rule"):
        rules(rule)


def test_require_approval_rule_loads() -> None:
    assert rules({**deny(), "effect": "require_approval"})


def test_ignore_case_is_accepted() -> None:
    assert rules(deny(ignore_case=True))


# --- Matching --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        "config/.env",
        "/Users/me/project/.env",
        "/home/me/.ssh/id_ed25519",
        ".ssh/",
        "/home/me/.ssh/",
        "a/b/c/d/id_rsa",
        "/id_rsa",
    ],
)
def test_a_listed_name_anywhere_in_the_path_denies(path: str) -> None:
    assert read(path) is Decision.DENY


@pytest.mark.parametrize(
    "path",
    [
        "notes.txt",
        "/Users/me/project/src/app.py",
        ".envrc",
        "config/.env.local",
        "my.ssh.txt",
        "/home/me/ssh/key",
        "id_rsa.pub",
        "/srv/.environment/x",
        "",
    ],
)
def test_other_paths_are_allowed(path: str) -> None:
    assert read(path) is Decision.ALLOW


def test_case_matters_without_ignore_case() -> None:
    assert read("config/.ENV") is Decision.ALLOW


@pytest.mark.parametrize("path", ["config/.ENV", "/home/me/.SSH/x", "ID_RSA"])
def test_ignore_case(path: str) -> None:
    assert read(path, ignore_case=True) is Decision.DENY


def test_missing_argument_still_denies() -> None:
    assert ask(rules(ALLOW_READ, deny()), {}) is Decision.DENY


@pytest.mark.parametrize("path", [5, None, True, [".env"], {"p": ".env"}, ["notes.txt"]])
def test_non_text_argument_denies_the_request(path: object) -> None:
    assert read(path) is Decision.DENY


def test_require_approval_rule_asks_for_a_listed_name() -> None:
    policy = rules(ALLOW_READ, {**deny(), "effect": "require_approval"})
    assert ask(policy, {"path": "config/.env"}) is Decision.REQUIRE_APPROVAL
    assert ask(policy, {"path": "config/app.json"}) is Decision.ALLOW


def test_with_otherwise_branch() -> None:
    rule = {**deny(), "effect": "require_approval", "otherwise": "deny"}
    policy = rules(rule)
    assert ask(policy, {"path": "config/.env"}) is Decision.REQUIRE_APPROVAL
    assert ask(policy, {"path": "config/app.json"}) is Decision.DENY


def test_nested_argument() -> None:
    rule = deny()
    rule["when"][0]["arg"] = ["file", "path"]
    policy = rules(ALLOW_READ, rule)
    assert ask(policy, {"file": {"path": "a/.env"}}) is Decision.DENY
    assert ask(policy, {"file": {"path": "a/b"}}) is Decision.ALLOW


# --- Tricks: every respelling denies, even of harmless paths --------------------------


@pytest.mark.parametrize(
    "path",
    [
        "config//.env",
        "config//app.json",  # unclean, even without a listed name
        "./.env",
        "config/./.env",
        "a/../.env",
        "a/../b",
        "config/...",
        "config\\.env",
        "C:\\Users\\me\\.env",
        "config/%2eenv",
        "config/%2Fx",
        "config/a%20b",
        " config/.env",
        "config/.env ",
        "config/.env\x00",
        "file:///home/me/.env",
        "https://x.com/.env",
        "https://x.com/notes.txt",
        "PROGRA~1/x",
        "config/ENV~1",
    ],
)
def test_respelled_or_unclean_paths_deny_the_request(path: str) -> None:
    assert read(path) is Decision.DENY


@pytest.mark.parametrize(
    "path",
    [
        "config/.env.",  # Windows drops the trailing dot
        "config/.env..",
        "config/.env /x",  # and trailing spaces
        "config/.env::$DATA",  # an NTFS stream of .env
        "config/.env:stream",
        "/home/me/.ssh./id",
    ],
)
def test_file_system_spellings_of_a_listed_name_deny(path: str) -> None:
    assert read(path) is Decision.DENY


@pytest.mark.parametrize(
    "path",
    [
        "config/.e\u200bnv",  # zero-width space
        "config/.en\u00adv",  # soft hyphen
        "config/.\uff45nv",  # full-width e
        "config/\u212a",  # Kelvin sign, normalizes to "K"
    ],
)
def test_hidden_or_lookalike_characters_deny_the_request(path: str) -> None:
    assert read(path) is Decision.DENY


def test_ambiguous_case_denies_the_request() -> None:
    # "ß" is "ss" under one case reading and not under another.
    assert read("config/stra\u00dfe", value=["strasse"], ignore_case=True) is Decision.DENY


def test_ordinary_dots_and_colons_are_not_refused() -> None:
    assert read("/srv/v1.2/notes:2024.txt") is Decision.ALLOW
    assert read("/srv/env/.envoy.yaml") is Decision.ALLOW


# --- Properties ------------------------------------------------------------------------

_PART = st.text(alphabet="abcxyz.-_", min_size=1, max_size=8).filter(lambda s: s.strip("."))


@given(st.lists(_PART, max_size=5), st.lists(_PART, max_size=5), st.booleans())
def test_a_listed_name_between_any_clean_folders_denies(
    before: list[str], after: list[str], absolute: bool
) -> None:
    path = ("/" if absolute else "") + "/".join([*before, ".env", *after])
    assert read(path) is Decision.DENY


@given(st.lists(_PART, min_size=1, max_size=6), st.booleans())
def test_clean_paths_without_a_listed_name_are_allowed(parts: list[str], absolute: bool) -> None:
    path = ("/" if absolute else "") + "/".join(parts)
    expected = Decision.DENY if any(p in SECRETS for p in parts) else Decision.ALLOW
    assert read(path) is expected


# --- warden check ----------------------------------------------------------------------


def test_check_reports_path_part_in_in_allow_rule_as_error(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"rules": [{**deny(), "effect": "allow"}]}))
    report = check_policy(path)
    assert report.errors and "path_part_in" in " ".join(report.errors)


def test_check_accepts_a_deny_rule(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    policy = {"tools": {"read": {"arguments": ["path"]}}, "rules": [ALLOW_READ, deny()]}
    path.write_text(json.dumps(policy))
    report = check_policy(path)
    assert not report.errors


@pytest.mark.parametrize(
    ("arg", "op", "value"),
    [
        ("path", "eq", ".env"),
        ("file_path", "in", ["id_rsa", ".env"]),
        ("destination", "eq", ".env"),
        ("targetDir", "in", [".ssh"]),
    ],
)
def test_check_warns_about_a_bare_name_compared_exactly(
    tmp_path: Path, arg: str, op: str, value: object
) -> None:
    rule: dict[str, Any] = {"id": "r", "tool": "read", "effect": "deny"}
    rule["when"] = [{"arg": arg, "op": op, "value": value}]
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"rules": [rule]}))
    warnings = " ".join(check_policy(path).warnings)
    assert "W025" in warnings and "path_part_in" in warnings


@pytest.mark.parametrize(
    ("arg", "op", "value", "effect"),
    [
        ("path", "eq", "/srv/.env", "deny"),  # a full path: exact on purpose
        ("path", "eq", ".env", "allow"),  # allowing an exact name is fine
        ("path", "startswith", "secrets", "deny"),  # not an exact comparison
        ("recipient", "eq", "boss", "deny"),  # not a path argument
        ("path", "in", [5], "deny"),  # numbers are not names
        ("file", "eq", "a@b.com", "deny"),  # an email, not a file name
    ],
)
def test_check_does_not_warn_otherwise(
    tmp_path: Path, arg: str, op: str, value: object, effect: str
) -> None:
    rule: dict[str, Any] = {"id": "r", "tool": "read", "effect": effect}
    rule["when"] = [{"arg": arg, "op": op, "value": value}]
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"rules": [rule]}))
    assert "W025" not in " ".join(check_policy(path).warnings)
