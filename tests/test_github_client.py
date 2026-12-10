"""Tests for GitHub REST/GraphQL normalization, pagination, validation, and fallback safety."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import github_client as gc

FIXTURES = ROOT / "tests" / "fixtures"


def test_graphql_fixture_normalization_uses_code_bytes(tmp_path: Path) -> None:
    cache = tmp_path / "data.json"
    data, used_cache = gc.load_profile_data("csxark", cache, fixture_dir=FIXTURES)
    assert used_cache is False
    assert data["lang_basis"] == "code"
    assert data["contribs"] == 3216
    assert data["streak"] == 79
    assert data["stars"] == 21
    assert data["repos"] == 37
    # Total bytes: TypeScript=1,400,000 (70%), Python=500,000 (25%), CSS=100,000 (5%)
    langs = {name: pct for name, pct, _ in data["langs"]}
    assert langs["TypeScript"] == pytest.approx(70.0)
    assert langs["Python"] == pytest.approx(25.0)
    assert langs["CSS"] == pytest.approx(5.0)


def test_rest_fixture_excludes_forks_and_marks_unavailable_contribs(tmp_path: Path) -> None:
    rest_only_dir = tmp_path / "rest_fixtures"
    rest_only_dir.mkdir()
    for fname in ("rest_user.json", "rest_repos.json"):
        (rest_only_dir / fname).write_text((FIXTURES / fname).read_text(encoding="utf-8"), encoding="utf-8")

    cache = tmp_path / "data.json"
    data, used_cache = gc.load_profile_data("csxark", cache, fixture_dir=rest_only_dir)
    assert used_cache is False
    assert data["lang_basis"] == "repos"
    assert data["contribs"] is None
    assert data["streak"] is None
    assert data["contribs_source"] == "unavailable"
    # ForkedRepo (999 stars) must be excluded
    assert data["stars"] == 34
    assert all(r["name"] != "ForkedRepo" for r in data["top"])


def test_rest_preserves_verified_graphql_contribs_only(tmp_path: Path) -> None:
    rest_only_dir = tmp_path / "rest_fixtures"
    rest_only_dir.mkdir()
    for fname in ("rest_user.json", "rest_repos.json"):
        (rest_only_dir / fname).write_text((FIXTURES / fname).read_text(encoding="utf-8"), encoding="utf-8")

    cache = tmp_path / "data.json"
    cache.write_text(
        json.dumps({"contribs": 3216, "streak": 79, "contribs_source": "graphql", "top": [], "langs": [], "lang_basis": "code"}),
        encoding="utf-8",
    )
    data, _ = gc.load_profile_data("csxark", cache, fixture_dir=rest_only_dir)
    assert data["contribs"] == 3216
    assert data["streak"] == 79
    assert data["contribs_source"] == "cached_graphql"


def test_rest_pagination_fetches_all_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    page1 = [
        {"name": f"repo-{i}", "description": "", "stargazers_count": 1, "forks_count": 0, "pushed_at": "2026-01-01T00:00:00Z", "language": "Python", "fork": False}
        for i in range(100)
    ]
    page2 = [
        {"name": "repo-100", "description": "", "stargazers_count": 5, "forks_count": 0, "pushed_at": "2026-02-01T00:00:00Z", "language": "TypeScript", "fork": False}
    ]

    def fake_http(url: str, token=None, body=None, timeout=20, retries=2):
        if "/users/csxark/repos" in url:
            if "&page=1&" in url:
                return page1
            if "&page=2&" in url:
                return page2
            return []
        return {"public_repos": 101, "followers": 10}

    monkeypatch.setattr(gc, "http_json", fake_http)
    data = gc.fetch_from_rest("csxark", {})
    assert data["stars"] == 105
    assert data["top"][0]["name"] == "repo-100"
    assert len(data["repo_index"]) == 101


def test_graphql_pagination_fetches_all_cursor_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = {
        None: {
            "createdAt": "2025-01-01T00:00:00Z",
            "followers": {"totalCount": 12},
            "allRepos": {"totalCount": 2},
            "repositories": {
                "pageInfo": {"hasNextPage": True, "endCursor": "cursor-2"},
                "nodes": [
                    {
                        "name": "RepoOne",
                        "description": "First repo",
                        "homepageUrl": "",
                        "stargazerCount": 4,
                        "forkCount": 1,
                        "pushedAt": "2026-01-01T00:00:00Z",
                        "primaryLanguage": {"name": "Python"},
                        "languages": {"edges": [{"size": 600, "node": {"name": "Python", "color": "#3572A5"}}]},
                    }
                ],
            },
            "contributionsCollection": {"contributionCalendar": {"totalContributions": 42}},
        },
        "cursor-2": {
            "repositories": {
                "pageInfo": {"hasNextPage": False, "endCursor": None},
                "nodes": [
                    {
                        "name": "RepoTwo",
                        "description": "Second repo",
                        "homepageUrl": "",
                        "stargazerCount": 9,
                        "forkCount": 2,
                        "pushedAt": "2026-02-01T00:00:00Z",
                        "primaryLanguage": {"name": "TypeScript"},
                        "languages": {"edges": [{"size": 400, "node": {"name": "TypeScript", "color": "#3178c6"}}]},
                    }
                ],
            }
        },
    }

    def fake_gql(token: str, query: str, variables=None):
        variables = variables or {}
        if "contributionsCollection(from:" in query:
            return {
                "y2025": {"contributionCalendar": {"weeks": []}},
                "y2026": {"contributionCalendar": {"weeks": [{"contributionDays": [{"date": "2026-02-01", "contributionCount": 3}, {"date": "2026-02-02", "contributionCount": 2}]}]}},
            }
        return pages[variables.get("cursor")]

    monkeypatch.setattr(gc, "graphql_query", fake_gql)
    data = gc.fetch_from_graphql("csxark", "dummy-token", {})
    assert data["stars"] == 13
    assert data["contribs"] == 42
    assert data["streak"] == 2
    assert data["top"][0]["name"] == "RepoTwo"
    assert data["lang_basis"] == "code"


def test_failure_preserves_cache_in_non_strict_and_fails_in_strict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / "data.json"
    seed_data, _ = gc.load_profile_data("csxark", cache, fixture_dir=FIXTURES)
    original_text = cache.read_text(encoding="utf-8")

    def broken_http(*args, **kwargs):
        raise RuntimeError("network unreachable")

    monkeypatch.setattr(gc, "http_json", broken_http)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_PAT", raising=False)

    recovered, used_cache = gc.load_profile_data("csxark", cache, strict=False)
    assert used_cache is True
    assert recovered["stars"] == seed_data["stars"]
    assert cache.read_text(encoding="utf-8") == original_text

    with pytest.raises(RuntimeError, match="Could not retrieve GitHub data"):
        gc.load_profile_data("csxark", cache, strict=True)


def test_validate_profile_data_rejects_invalid_values() -> None:
    valid = {"repos": 0, "stars": 0, "followers": 0, "contribs": None, "streak": 0, "lang_basis": "code", "top": [], "langs": []}
    gc.validate_profile_data(valid)

    bad = dict(valid, stars=-1)
    with pytest.raises(ValueError):
        gc.validate_profile_data(bad)

    bad_basis = dict(valid, lang_basis="magic")
    with pytest.raises(ValueError):
        gc.validate_profile_data(bad_basis)
