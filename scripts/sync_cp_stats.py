#!/usr/bin/env python3
"""
Zero-secret live stats updater for @AyushJCoder (LeetCode & Codeforces).
Updates ./assets/leetcode-arena.svg and ./assets/codeforces-arena.svg in place,
preserving bespoke SVG styling and gracefully keeping existing metrics if an API
is temporarily unreachable or unrated.
"""

from __future__ import annotations

import json
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
LC_HANDLE = "AyushJCoder"
CF_HANDLE = "AyushJCoder"


def fetch_leetcode(username: str) -> dict | None:
    query = """
    query userProfile($username: String!) {
      matchedUser(username: $username) {
        submitStatsGlobal {
          acSubmissionNum {
            difficulty
            count
          }
        }
      }
      userContestRanking(username: $username) {
        rating
        topPercentage
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"username": username}}).encode()
    req = urllib.request.Request(
        "https://leetcode.com/graphql",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "AJCoder01-Profile-Sync/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        user = (data.get("data") or {}).get("matchedUser")
        if not user:
            return None
        nums = {
            item["difficulty"]: int(item["count"])
            for item in user["submitStatsGlobal"]["acSubmissionNum"]
        }
        contest = (data.get("data") or {}).get("userContestRanking") or {}
        return {
            "total": nums.get("All", 0),
            "easy": nums.get("Easy", 0),
            "medium": nums.get("Medium", 0),
            "hard": nums.get("Hard", 0),
            "rating": round(contest["rating"]) if contest.get("rating") else None,
            "top_pct": contest.get("topPercentage"),
        }
    except Exception as exc:
        print(f"[warn] LeetCode fetch skipped: {exc}")
        return None


def fetch_codeforces(handle: str) -> dict | None:
    url = f"https://codeforces.com/api/user.info?handles={handle}"
    req = urllib.request.Request(url, headers={"User-Agent": "AJCoder01-Profile-Sync/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        if data.get("status") != "OK" or not data.get("result"):
            return None
        info = data["result"][0]
        return {
            "rank": (info.get("rank") or "Active").title(),
            "rating": info.get("rating"),
            "max_rating": info.get("maxRating"),
            "max_rank": (info.get("maxRank") or "Arena").title(),
        }
    except Exception as exc:
        print(f"[warn] Codeforces fetch skipped: {exc}")
        return None


def update_leetcode_svg(stats: dict) -> None:
    if stats["total"] <= 0:
        print("[info] LeetCode total is 0; keeping demo showcase metrics.")
        return
    svg_path = ROOT / "assets" / "leetcode-arena.svg"
    svg = svg_path.read_text(encoding="utf-8")
    svg = re.sub(
        r'(<text[^>]*id="lc-total"[^>]*>)[^<]*(</text>)',
        rf"\g<1>{stats['total']}\g<2>",
        svg,
    )
    svg = svg.replace("DEMO · SYNC", "LIVE SYNCED")
    svg_path.write_text(svg, encoding="utf-8")
    print(f"[ok] Updated LeetCode SVG -> {stats['total']} solved")


def update_codeforces_svg(stats: dict) -> None:
    if not stats.get("rating"):
        print("[info] Codeforces unrated; keeping demo showcase metrics.")
        return
    svg_path = ROOT / "assets" / "codeforces-arena.svg"
    svg = svg_path.read_text(encoding="utf-8")
    svg = re.sub(
        r'(<text[^>]*id="cf-rating"[^>]*>)[^<]*(</text>)',
        rf"\g<1>{stats['rank']} · {stats['rating']}\g<2>",
        svg,
    )
    svg = svg.replace("· Demo", "· Live")
    svg_path.write_text(svg, encoding="utf-8")
    print(f"[ok] Updated Codeforces SVG -> {stats['rank']} ({stats['rating']})")


if __name__ == "__main__":
    lc = fetch_leetcode(LC_HANDLE)
    if lc:
        update_leetcode_svg(lc)
    cf = fetch_codeforces(CF_HANDLE)
    if cf:
        update_codeforces_svg(cf)
