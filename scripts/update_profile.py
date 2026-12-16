#!/usr/bin/env python3
"""Generate the profile's contribution city and quiet-day aquarium from GitHub GraphQL."""
# All generated visuals are local SVG assets embedded by README.md.
import json
import os
import urllib.request
from collections import Counter
from datetime import date

USER = os.environ.get("GITHUB_USER", "mhsupto7860")
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          nodes { name }
        }
      }
    }
  }
}
"""

def fetch_data():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Content-Type": "application/json",
            "User-Agent": "github-profile-alive",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        raise RuntimeError("GitHub GraphQL error: " + str(payload.get("errors", "user not found")))
    return payload["data"]["user"]

def esc(value):
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))

def best_streak(days):
    best = current = 0
    previous = None
    for item in days:
        day = date.fromisoformat(item["date"])
        if item["contributionCount"] > 0:
            current = current + 1 if previous and (day - previous).days == 1 else 1
            best = max(best, current)
        else:
            current = 0
        previous = day
    return best

def build_city(user, days):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    cc = user["contributionsCollection"]
    repos = user["repositories"]
    stars = sum(repo["stargazerCount"] for repo in repos["nodes"])
    forks = sum(repo["forkCount"] for repo in repos["nodes"])
    languages = Counter()
    for repo in repos["nodes"]:
        for language in repo["languages"]["nodes"]:
            languages[language["name"]] += 1
    top = ", ".join(name for name, _ in languages.most_common(4)) or "Not available"
    streak = best_streak(days)
    metrics = [
        ("COMMITS", cc["totalCommitContributions"]),
        ("PULL REQUESTS", cc["totalPullRequestContributions"]),
        ("STARS", stars),
        ("FORKS", forks),
        ("PUBLIC REPOS", repos["totalCount"]),
        ("BEST STREAK", f"{streak} days"),
    ]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 450" role="img">',
        '<defs>',
        '<linearGradient id="city-bg" x2="1" y2="1"><stop stop-color="#111b35"/><stop offset="1" stop-color="#06101e"/></linearGradient>',
        '<linearGradient id="city-front" x2="0" y2="1"><stop stop-color="#75ffe3"/><stop offset="1" stop-color="#2576bb"/></linearGradient>',
        '<linearGradient id="city-side" x2="0" y2="1"><stop stop-color="#238eaa"/><stop offset="1" stop-color="#12345e"/></linearGradient>',
        '<linearGradient id="city-roof" x2="1" y2="1"><stop stop-color="#c0fff3"/><stop offset="1" stop-color="#3987d8"/></linearGradient>',
        '</defs>',
        '<rect width="1100" height="450" rx="24" fill="url(#city-bg)"/>',
        '<text x="36" y="43" fill="#effcff" font-size="23" font-family="sans-serif" font-weight="700">CONTRIBUTION CITY</text>',
        '<text x="36" y="68" fill="#91b4ce" font-size="13" font-family="sans-serif">One building per day · last 12 months · taller means more contributions</text>',
        f'<text x="36" y="119" fill="#75ffe3" font-size="34" font-family="sans-serif" font-weight="700">{calendar["totalContributions"]:,}</text>',
        '<text x="38" y="139" fill="#91b4ce" font-size="10" font-family="sans-serif" letter-spacing="1.5">TOTAL CONTRIBUTIONS</text>',
    ]
    x_positions = [250, 395, 555, 680, 805, 950]
    for (label, value), x in zip(metrics, x_positions):
        out.append(f'<text x="{x}" y="113" fill="#effcff" font-size="20" font-family="sans-serif" font-weight="700">{esc(value)}</text>')
        out.append(f'<text x="{x}" y="133" fill="#91b4ce" font-size="9" font-family="sans-serif" letter-spacing=".8">{label}</text>')
    out.append('<path d="M25 382 L550 205 L1075 382 L550 430 Z" fill="#102c47" stroke="#27516d" stroke-width="1"/>')
    recent = days[-364:]
    for i, item in enumerate(recent):
        col, row = i % 52, i // 52
        x = 65 + col * 18 + row * 8
        ground = 355 - row * 13 - col * 1.05
        count = item["contributionCount"]
        height = 5 + min(count, 12) * 2.7
        top_y = ground - height
        opacity = 0.28 + min(count, 10) * 0.065
        out.append(
            f'<g opacity="{opacity:.2f}">'
            f'<path d="M{x} {top_y:.1f} l10 -5 l0 {height:.1f} l-10 5 Z" fill="url(#city-front)"/>'
            f'<path d="M{x+10} {top_y-5:.1f} l8 4 l0 {height:.1f} l-8 -4 Z" fill="url(#city-side)"/>'
            f'<path d="M{x} {top_y:.1f} l8 -5 l10 4 l-8 5 Z" fill="url(#city-roof)"/>'
            f'<animate attributeName="opacity" values="{max(.18, opacity-.10):.2f};{min(1, opacity+.14):.2f};{max(.18, opacity-.10):.2f}" dur="{4+i%5}s" repeatCount="indefinite"/>'
            '</g>'
        )
    out.append(f'<text x="36" y="423" fill="#91b4ce" font-size="11" font-family="sans-serif">Top languages in public repositories: {esc(top)}</text>')
    out.append('</svg>')
    return "\n".join(out)

def build_fish(days):
    recent = days[-364:]
    quiet = [(i, item) for i, item in enumerate(recent) if item["contributionCount"] == 0]
    points = []
    for index, _ in quiet:
        x = 45 + (index / max(1, len(recent)-1)) * 1010
        y = 105 + ((index * 37) % 105)
        points.append((x, y))
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 300" role="img">',
        '<defs><linearGradient id="tank-water" x2="0" y2="1"><stop stop-color="#102c49"/><stop offset="1" stop-color="#061321"/></linearGradient>',
        '<linearGradient id="tank-fish" x2="1" y2="1"><stop stop-color="#9affeb"/><stop offset="1" stop-color="#32a7d6"/></linearGradient></defs>',
        '<rect width="1100" height="300" rx="24" fill="url(#tank-water)"/>',
        '<text x="32" y="42" fill="#effcff" font-size="22" font-family="sans-serif" font-weight="700">THE QUIET-DAY AQUARIUM</text>',
        f'<text x="32" y="68" fill="#9bc2d9" font-size="13" font-family="sans-serif">{len(quiet)} quiet days in the last 12 months · only empty days become food dots</text>',
        '<path d="M20 248 Q180 225 350 248 T680 248 T1080 248" fill="none" stroke="#1c5672" stroke-width="3"/>',
    ]
    # Every food dot maps to an actual zero-contribution day; cap visual density only.
    stride = max(1, len(points) // 85)
    visible = points[::stride][:85]
    for i, (x, y) in enumerate(visible):
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#ffd166">'
            f'<animate attributeName="opacity" values="1;.25;1" dur="{2+i%4}s" repeatCount="indefinite"/>'
            '</circle>'
        )
    if len(points) > 0:
        # Fish follows a route built only from quiet-day coordinates.
        route_points = points[::stride][:85]
        if len(route_points) == 1:
            route_points = route_points * 2
        path = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in route_points)
        out.append(
            '<g><animateMotion dur="34s" repeatCount="indefinite" rotate="0" '
            f'path="{path}"/>'
            '<g transform="translate(0 0)"><path d="M0 0 L-34 -20 L-34 20 Z" fill="#ff9f68"/>'
            '<ellipse cx="0" cy="0" rx="42" ry="23" fill="url(#tank-fish)"/>'
            '<path d="M-5 -18 Q8 -38 20 -18" fill="none" stroke="#d5fff7" stroke-width="3"/>'
            '<circle cx="22" cy="-6" r="4" fill="#071321"/><circle cx="23" cy="-7" r="1.4" fill="#fff"/></g></g>'
        )
    else:
        out.append('<text x="550" y="160" fill="#9bc2d9" font-size="16" font-family="sans-serif" text-anchor="middle">No quiet days to swim through — keep building!</text>')
    out.append('<text x="32" y="280" fill="#9bc2d9" font-size="11" font-family="sans-serif">The fish follows only zero-contribution days; active days are left untouched.</text>')
    out.append('</svg>')
    return "\n".join(out)

def main():
    user = fetch_data()
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [day for week in calendar["weeks"] for day in week["contributionDays"]]
    os.makedirs("assets", exist_ok=True)
    with open("assets/contribution-city.svg", "w", encoding="utf-8") as file:
        file.write(build_city(user, days))
    with open("assets/fish-tank.svg", "w", encoding="utf-8") as file:
        file.write(build_fish(days))
    print(f"Generated visuals for {USER}: {calendar['totalContributions']} contributions")

if __name__ == "__main__":
    main()
