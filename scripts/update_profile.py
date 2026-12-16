#!/usr/bin/env python3
"""Build the profile's contribution city and quiet-day aquarium from GitHub GraphQL."""
import json
import os
import urllib.request
from collections import Counter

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
    followers { totalCount }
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

def svg_text(value):
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))

def build_city(user, days):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    contributions = calendar["totalContributions"]
    repos = user["repositories"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    forks = sum(r["forkCount"] for r in repos["nodes"])
    cc = user["contributionsCollection"]
    languages = Counter()
    for repo in repos["nodes"]:
        for lang in repo["languages"]["nodes"]:
            languages[lang["name"]] += 1
    top = ", ".join(name for name, _ in languages.most_common(4)) or "Not available"

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 430" role="img">',
        '<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#111b35"/><stop offset="1" stop-color="#06101e"/></linearGradient>',
        '<linearGradient id="front" x2="0" y2="1"><stop stop-color="#5fffe0"/><stop offset="1" stop-color="#2576bb"/></linearGradient>',
        '<linearGradient id="side" x2="0" y2="1"><stop stop-color="#238eaa"/><stop offset="1" stop-color="#12345e"/></linearGradient>',
        '<linearGradient id="roof" x2="1" y2="1"><stop stop-color="#a2fff0"/><stop offset="1" stop-color="#3987d8"/></linearGradient></defs>',
        '<rect width="1100" height="430" rx="24" fill="url(#bg)"/>',
        '<text x="34" y="43" fill="#effcff" font-size="23" font-family="sans-serif" font-weight="700">CONTRIBUTION CITY</text>',
        '<text x="34" y="68" fill="#91b4ce" font-size="13" font-family="sans-serif">A living skyline · each building is one day from the last 12 months</text>',
        f'<text x="34" y="105" fill="#5fffe0" font-size="23" font-family="sans-serif" font-weight="700">{contributions:,}</text>',
        '<text x="34" y="123" fill="#91b4ce" font-size="10" font-family="sans-serif">CONTRIBUTIONS</text>',
        f'<text x="210" y="105" fill="#effcff" font-size="21" font-family="sans-serif">{cc["totalCommitContributions"]:,}</text>',
        '<text x="210" y="123" fill="#91b4ce" font-size="10" font-family="sans-serif">COMMITS</text>',
        f'<text x="350" y="105" fill="#effcff" font-size="21" font-family="sans-serif">{cc["totalPullRequestContributions"]:,}</text>',
        '<text x="350" y="123" fill="#91b4ce" font-size="10" font-family="sans-serif">PULL REQUESTS</text>',
        f'<text x="540" y="105" fill="#effcff" font-size="21" font-family="sans-serif">{stars:,}</text>',
        '<text x="540" y="123" fill="#91b4ce" font-size="10" font-family="sans-serif">STARS</text>',
        f'<text x="665" y="105" fill="#effcff" font-size="21" font-family="sans-serif">{forks:,}</text>',
        '<text x="665" y="123" fill="#91b4ce" font-size="10" font-family="sans-serif">FORKS</text>',
        f'<text x="785" y="105" fill="#effcff" font-size="21" font-family="sans-serif">{repos["totalCount"]:,}</text>',
        '<text x="785" y="123" fill="#91b4ce" font-size="10" font-family="sans-serif">PUBLIC REPOS</text>',
        f'<text x="925" y="105" fill="#effcff" font-size="21" font-family="sans-serif">{user["followers"]["totalCount"]:,}</text>',
        '<text x="925" y="123" fill="#91b4ce" font-size="10" font-family="sans-serif">FOLLOWERS</text>',
        '<path d="M25 370 L550 185 L1075 370 L550 414 Z" fill="#102c47" stroke="#27516d" stroke-width="1"/>',
    ]

    # Isometric skyline. Height is proportional to daily contribution count.
    recent = days[-364:]
    for i, day in enumerate(recent):
        col, row = i % 52, i // 52
        x = 60 + col * 18 + row * 9
        y = 335 - row * 17 - col * 3.1
        count = day["contributionCount"]
        height = 5 + min(count, 12) * 4
        width = 10
        top_y = y - height
        opacity = 0.30 + min(count, 10) * 0.065
        out.append(
            f'<g opacity="{opacity:.2f}">'
            f'<path d="M{x} {top_y} l{width} -5 l0 {height} l-{width} 5 Z" fill="url(#front)"/>'
            f'<path d="M{x+width} {top_y-5} l8 4 l0 {height} l-8 -4 Z" fill="url(#side)"/>'
            f'<path d="M{x} {top_y} l8 -5 l10 4 l-8 5 Z" fill="url(#roof)"/>'
            f'<animate attributeName="opacity" values="{max(.18, opacity-.12):.2f};{min(1, opacity+.18):.2f};{max(.18, opacity-.12):.2f}" dur="{3+i%5}s" repeatCount="indefinite"/>'
            '</g>'
        )
    out.append(f'<text x="34" y="397" fill="#91b4ce" font-size="11" font-family="sans-serif">Top languages across public repositories: {svg_text(top)}</text>')
    out.append('</svg>')
    return "\n".join(out)

def build_fish(days):
    empty = [d for d in days[-364:] if d["contributionCount"] == 0]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 300" role="img">',
        '<defs><linearGradient id="water" x2="0" y2="1"><stop stop-color="#102c49"/><stop offset="1" stop-color="#061321"/></linearGradient>',
        '<linearGradient id="fish" x2="1" y2="1"><stop stop-color="#7dffe4"/><stop offset="1" stop-color="#32a7d6"/></linearGradient></defs>',
        '<rect width="1100" height="300" rx="24" fill="url(#water)"/>',
        '<text x="32" y="42" fill="#effcff" font-size="22" font-family="sans-serif" font-weight="700">THE QUIET-DAY AQUARIUM</text>',
        f'<text x="32" y="68" fill="#9bc2d9" font-size="13" font-family="sans-serif">{len(empty)} days without contributions in the last 12 months · contribution days are left untouched</text>',
        '<path d="M20 248 Q180 225 350 248 T680 248 T1080 248" fill="none" stroke="#1c5672" stroke-width="3"/>',
    ]
    for i, day in enumerate(empty[:60]):
        x = 45 + (i * 71) % 1010
        y = 105 + (i * 37) % 110
        out.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#ffd166" opacity=".9"><animate attributeName="opacity" values=".2;1;.2" dur="{2+i%4}s" repeatCount="indefinite"/></circle>')
    out += [
        '<g><animateTransform attributeName="transform" type="translate" values="-90 0;1120 -10;-90 0" dur="22s" repeatCount="indefinite"/>',
        '<g transform="translate(0 165)"><path d="M0 0 L-34 -20 L-34 20 Z" fill="#ff9f68"/><ellipse cx="0" cy="0" rx="42" ry="23" fill="url(#fish)"/><path d="M-5 -18 Q8 -38 20 -18" fill="none" stroke="#d5fff7" stroke-width="3"/><circle cx="22" cy="-6" r="4" fill="#071321"/><circle cx="23" cy="-7" r="1.4" fill="#fff"/></g></g>',
        '<text x="32" y="280" fill="#9bc2d9" font-size="11" font-family="sans-serif">Gold dots mark quiet days; the fish glides through the tank.</text>',
        '</svg>',
    ]
    return "\n".join(out)

def main():
    user = fetch_data()
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [day for week in calendar["weeks"] for day in week["contributionDays"]]
    os.makedirs("assets", exist_ok=True)
    with open("assets/contribution-city.svg", "w", encoding="utf-8") as f:
        f.write(build_city(user, days))
    with open("assets/fish-tank.svg", "w", encoding="utf-8") as f:
        f.write(build_fish(days))
    print(f"Generated profile visuals for {USER}: {calendar['totalContributions']} contributions")

if __name__ == "__main__":
    main()
