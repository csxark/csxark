#!/usr/bin/env python3
"""GitHub REST and GraphQL client with pagination, normalization, validation, and atomic caching.

Distinguishes unavailable metrics (None) from genuine zero values (0), and explicitly
tracks whether language shares come from GraphQL code bytes ("code") or REST primary-language
repository counts ("repos").
"""
from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from svg_theme import LANG_COLORS, PALETTE

DEFAULT_USER = "csxark"
DEFAULT_TIMEOUT = 20
MAX_TOP_REPOS = 6
MAX_LANGS = 8
EXCLUDE_LANGS: set[str] = set()

# Verified concise summaries used ONLY when a repository's GitHub description field is empty.
# Every summary below was verified directly from the repository's own README in csxark/*.
VERIFIED_REPO_SUMMARIES: dict[str, str] = {
    "CryptoViz": "Client-side Next.js cryptography visualizer running in Web Workers.",
    "Wealth-Vault": "Financial wellness platform for spending insights, goals & analytics.",
    "CyberGauntlet": "Lightweight CTF platform focused on interactive cipher challenges.",
    "Dosha-Predictor": "AI Ayurvedic Dosha predictor built with XGBoost, FastAPI, and React.",
    "AlgoViz": "Interactive DSA visualizer with step-by-step algorithm playback.",
    "VedicWell": "Ayurvedic Dosha assessment and wellness platform with XGBoost & FastAPI.",
    "DevBlocks": "Component ecosystem for deterministic SVG profile cards and CLI builds.",
    "RAG_Pilot": "Local RAG evaluation prototype with caching and Mistral model routing.",
    "CyberDetectionAI": "Safety-first agentic defensive cybersecurity investigation platform.",
}


def atomic_write_text(path: Path, content: str) -> None:
    """Write text atomically to path using a same-directory temp file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def http_json(
    url: str,
    token: str | None = None,
    body: bytes | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = 2,
) -> Any:
    """Execute an HTTP request returning parsed JSON with retries on transient errors."""
    headers = {
        "User-Agent": "csxark-cosmic-orbit-generator/2.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"bearer {token}"
    if body is not None:
        headers["Content-Type"] = "application/json"

    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            # Do not retry auth or not-found errors.
            if err.code in (400, 401, 403, 404, 422):
                raise
            last_err = err
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            last_err = err
        if attempt < retries:
            time.sleep(0.8 * (attempt + 1))
    assert last_err is not None
    raise last_err


def graphql_query(token: str, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute a GitHub GraphQL query and return the user object."""
    payload = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
    res = http_json("https://api.github.com/graphql", token=token, body=payload)
    if res.get("errors") and not res.get("data"):
        raise RuntimeError(f"GraphQL error: {res['errors']}")
    user = (res.get("data") or {}).get("user")
    if not user:
        raise RuntimeError("GraphQL response missing user object")
    return user


def normalize_and_pack(
    repos: list[dict[str, Any]],
    langs: dict[str, list[Any]],
    base_data: dict[str, Any],
    lang_basis: str,
    data_source: str,
) -> dict[str, Any]:
    """Normalize repository and language distributions into a validated profile payload."""
    ordered = sorted(
        repos,
        key=lambda r: (int(r.get("stars", 0)), str(r.get("pushed", "")), str(r.get("name", ""))),
        reverse=True,
    )

    total_lang_weight = sum(v[0] for v in langs.values()) or 1
    ranked_langs = sorted(
        (
            (name, round(val[0] / total_lang_weight * 100.0, 2), str(val[1]))
            for name, val in langs.items()
            if name not in EXCLUDE_LANGS and val[0] > 0
        ),
        key=lambda item: (-item[1], item[0]),
    )[:MAX_LANGS]

    top_repos: list[dict[str, Any]] = []
    for repo in ordered[:MAX_TOP_REPOS]:
        name = str(repo["name"])
        raw_desc = str(repo.get("desc") or "").strip()
        summary = raw_desc or VERIFIED_REPO_SUMMARIES.get(name, "")
        top_repos.append(
            {
                "name": name,
                "desc": summary,
                "desc_source": "github" if raw_desc else ("verified_readme" if summary else "none"),
                "lang": str(repo.get("lang") or ""),
                "stars": int(repo.get("stars", 0)),
                "forks": int(repo.get("forks", 0)),
                "homepage": str(repo.get("homepage") or ""),
            }
        )

    all_repo_map = {
        str(r["name"]): {
            "name": str(r["name"]),
            "stars": int(r.get("stars", 0)),
            "forks": int(r.get("forks", 0)),
            "lang": str(r.get("lang") or ""),
            "homepage": str(r.get("homepage") or ""),
        }
        for r in ordered
    }

    packed = {
        "user": str(base_data.get("user") or DEFAULT_USER),
        "repos": base_data.get("repos"),
        "stars": sum(int(r.get("stars", 0)) for r in repos),
        "followers": base_data.get("followers"),
        "contribs": base_data.get("contribs"),
        "streak": base_data.get("streak"),
        "contribs_source": base_data.get("contribs_source", "unavailable"),
        "top": top_repos,
        "repo_index": all_repo_map,
        "langs": [[name, pct, col] for name, pct, col in ranked_langs],
        "lang_basis": lang_basis,
        "data_source": data_source,
        "fetched_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    validate_profile_data(packed)
    return packed


def validate_profile_data(data: dict[str, Any]) -> None:
    """Validate structure and invariants of normalized profile telemetry."""
    if not isinstance(data, dict):
        raise ValueError("Profile data must be a dictionary")
    for count_key in ("repos", "stars", "followers", "contribs", "streak"):
        val = data.get(count_key)
        if val is not None and (not isinstance(val, int) or isinstance(val, bool) or val < 0):
            raise ValueError(f"Invalid metric {count_key}={val!r}: must be non-negative int or None")
    if data.get("lang_basis") not in ("code", "repos"):
        raise ValueError(f"Invalid lang_basis: {data.get('lang_basis')!r}")
    top = data.get("top")
    if not isinstance(top, list):
        raise ValueError("Profile 'top' must be a list")
    for item in top:
        if not item.get("name"):
            raise ValueError("Top repository entry missing 'name'")
        if int(item.get("stars", -1)) < 0:
            raise ValueError(f"Invalid star count on {item.get('name')}")
    langs = data.get("langs")
    if not isinstance(langs, list):
        raise ValueError("Profile 'langs' must be a list")
    for entry in langs:
        if not (isinstance(entry, list) and len(entry) == 3):
            raise ValueError(f"Invalid language entry: {entry!r}")


def fetch_from_graphql(user: str, token: str, previous: dict[str, Any]) -> dict[str, Any]:
    """Fetch complete profile telemetry and paginated repository language bytes via GraphQL."""
    repo_query = """
    query($login: String!, $cursor: String) {
      user(login: $login) {
        createdAt
        followers { totalCount }
        allRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
        repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $cursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            name
            description
            homepageUrl
            stargazerCount
            forkCount
            pushedAt
            primaryLanguage { name }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name color } }
            }
          }
        }
        contributionsCollection {
          contributionCalendar { totalContributions }
        }
      }
    }
    """
    repos: list[dict[str, Any]] = []
    langs: dict[str, list[Any]] = {}
    cursor: str | None = None
    first_page: dict[str, Any] | None = None

    while True:
        u = graphql_query(token, repo_query, {"login": user, "cursor": cursor})
        if first_page is None:
            first_page = u
        repo_conn = u["repositories"]
        for node in repo_conn["nodes"]:
            repos.append(
                {
                    "name": node["name"],
                    "desc": node.get("description") or "",
                    "homepage": node.get("homepageUrl") or "",
                    "stars": node.get("stargazerCount", 0),
                    "forks": node.get("forkCount", 0),
                    "pushed": node.get("pushedAt") or "",
                    "lang": (node.get("primaryLanguage") or {}).get("name", ""),
                }
            )
            for edge in node["languages"]["edges"]:
                lang_name = edge["node"]["name"]
                color = edge["node"].get("color") or LANG_COLORS.get(lang_name, PALETTE["cyan"])
                langs.setdefault(lang_name, [0, color])[0] += edge["size"]
        page_info = repo_conn["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]

    assert first_page is not None
    streak_val: int | None = previous.get("streak")
    try:
        start_year = int(first_page["createdAt"][:4])
        now = dt.datetime.now(dt.timezone.utc)
        parts = []
        for year in range(start_year, now.year + 1):
            end = now.strftime("%Y-%m-%dT%H:%M:%SZ") if year == now.year else f"{year}-12-31T23:59:59Z"
            parts.append(
                f'y{year}: contributionsCollection(from:"{year}-01-01T00:00:00Z",to:"{end}")'
                "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}"
            )
        cal = graphql_query(token, f'query($login: String!){{ user(login: $login){{ {" ".join(parts)} }} }}', {"login": user})
        days: dict[str, int] = {}
        for block in cal.values():
            for week in block["contributionCalendar"]["weeks"]:
                for day in week["contributionDays"]:
                    days[day["date"]] = max(days.get(day["date"], 0), day["contributionCount"])
        best = run = 0
        prev_day: dt.date | None = None
        for iso_day in sorted(days):
            cur = dt.date.fromisoformat(iso_day)
            if days[iso_day] > 0:
                run = run + 1 if (prev_day is not None and (cur - prev_day).days == 1) else 1
                best = max(best, run)
            else:
                run = 0
            prev_day = cur
        streak_val = best
    except Exception as exc:
        print(f"Warning: multi-year streak query failed ({exc}); preserving previous streak.", flush=True)

    base = {
        "user": user,
        "repos": first_page["allRepos"]["totalCount"],
        "followers": first_page["followers"]["totalCount"],
        "contribs": first_page["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "streak": streak_val,
        "contribs_source": "graphql",
    }
    return normalize_and_pack(repos, langs, base, lang_basis="code", data_source="graphql")


def fetch_from_rest(user: str, previous: dict[str, Any], fixture_dir: Path | None = None) -> dict[str, Any]:
    """Fetch public profile and paginated repository metadata via REST API or local fixtures."""
    if fixture_dir is not None:
        user_payload = json.loads((fixture_dir / "rest_user.json").read_text(encoding="utf-8"))
        repos_raw = json.loads((fixture_dir / "rest_repos.json").read_text(encoding="utf-8"))
        source = "fixture_rest"
    else:
        user_payload = http_json(f"https://api.github.com/users/{user}")
        repos_raw = []
        page = 1
        while True:
            batch = http_json(f"https://api.github.com/users/{user}/repos?per_page=100&page={page}&type=owner")
            if not batch:
                break
            repos_raw.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        source = "rest"

    repos = [
        {
            "name": r["name"],
            "desc": r.get("description") or "",
            "homepage": r.get("homepage") or "",
            "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0),
            "pushed": r.get("pushed_at") or "",
            "lang": r.get("language") or "",
        }
        for r in repos_raw
        if not r.get("fork")
    ]

    langs: dict[str, list[Any]] = {}
    for repo in repos:
        lang = repo["lang"]
        if lang:
            langs.setdefault(lang, [0, LANG_COLORS.get(lang, PALETTE["cyan"])])[0] += 1

    # REST API does not expose contribution calendar or longest streak.
    # Carry forward cached values only if they came from an earlier verified GraphQL run.
    has_gql_cache = previous.get("contribs_source") in ("graphql", "cached_graphql")
    base = {
        "user": user,
        "repos": user_payload.get("public_repos"),
        "followers": user_payload.get("followers"),
        "contribs": previous.get("contribs") if has_gql_cache else None,
        "streak": previous.get("streak") if has_gql_cache else None,
        "contribs_source": "cached_graphql" if has_gql_cache else "unavailable",
    }
    return normalize_and_pack(repos, langs, base, lang_basis="repos", data_source=source)


def fetch_from_graphql_fixture(user: str, fixture_path: Path) -> dict[str, Any]:
    """Load and normalize a GraphQL JSON fixture for offline verification."""
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    u = payload["data"]["user"]
    repos: list[dict[str, Any]] = []
    langs: dict[str, list[Any]] = {}
    for node in u["repositories"]["nodes"]:
        repos.append(
            {
                "name": node["name"],
                "desc": node.get("description") or "",
                "homepage": node.get("homepageUrl") or "",
                "stars": node.get("stargazerCount", 0),
                "forks": node.get("forkCount", 0),
                "pushed": node.get("pushedAt") or "",
                "lang": (node.get("primaryLanguage") or {}).get("name", ""),
            }
        )
        for edge in node["languages"]["edges"]:
            nm = edge["node"]["name"]
            col = edge["node"].get("color") or LANG_COLORS.get(nm, PALETTE["cyan"])
            langs.setdefault(nm, [0, col])[0] += edge["size"]
    base = {
        "user": user,
        "repos": u["allRepos"]["totalCount"],
        "followers": u["followers"]["totalCount"],
        "contribs": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "streak": payload.get("computed_streak"),
        "contribs_source": "fixture_graphql",
    }
    return normalize_and_pack(repos, langs, base, lang_basis="code", data_source="fixture_graphql")


def load_profile_data(
    user: str,
    cache_path: Path,
    fixture_dir: Path | None = None,
    strict: bool = False,
) -> tuple[dict[str, Any], bool]:
    """Load profile telemetry from fixtures, GraphQL (with token), or REST, with safe cache fallback.

    Returns (data, used_fallback_cache).
    """
    previous: dict[str, Any] = {}
    if cache_path.exists():
        try:
            previous = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"Warning: unreadable cache {cache_path}: {exc}", flush=True)

    token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")

    try:
        if fixture_dir is not None:
            gql_fixture = fixture_dir / "graphql_response.json"
            if gql_fixture.exists() and not (fixture_dir / "prefer_rest").exists():
                data = fetch_from_graphql_fixture(user, gql_fixture)
            else:
                data = fetch_from_rest(user, previous, fixture_dir=fixture_dir)
        elif token:
            data = fetch_from_graphql(user, token, previous)
        else:
            data = fetch_from_rest(user, previous)
        atomic_write_text(cache_path, json.dumps(data, indent=2) + "\n")
        return data, False
    except Exception as exc:
        if strict or "top" not in previous:
            raise RuntimeError(f"Could not retrieve GitHub data and no valid cache fallback exists: {exc}") from exc
        validate_profile_data(previous)
        print(f"Warning: live fetch failed ({exc}); preserving last valid cached telemetry.", flush=True)
        return previous, True
