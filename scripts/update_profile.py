#!/usr/bin/env python3
"""Generate animated contribution-city and quiet-day aquarium SVGs."""
import json, os, urllib.request, html
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_USER", "mhsupto7860")
TOKEN = os.environ["GITHUB_TOKEN"]

query = """query($login:String!) {
  user(login:$login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories( first:100, ownerAffiliations:OWNER, privacy:PUBLIC) {
      totalCount
    }
    followers { totalCount }
  }
}"""
payload = json.dumps({"query": query, "variables": {"login": USER}}).encode()
req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers={
    "Authorization": "Bearer " + TOKEN,
    "Content-Type": "application/json",
    "User-Agent": "github-profile-alive"
})
with urllib.request.urlopen(req) as response:
    result = json.load(response)
if result.get("errors") or not result.get("data", {}).get("user"):
    raise SystemExit("GitHub GraphQL query failed: " + str(result.get("errors", "user not found")))
user = result["data"]["user"]
cal = user["contributionsCollection"]["contributionCalendar"]
days = [d for w in cal["weeks"] for d in w["contributionDays"]][-364:]
total = cal["totalContributions"]
repos = user["repositories"]["totalCount"]
followers = user["followers"]["totalCount"]
os.makedirs("assets", exist_ok=True)

# City: each day becomes a small animated tower; height reflects contribution count.
W, H, base_y = 1000, 310, 245
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img">',
'<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#111b35"/><stop offset="1" stop-color="#07111f"/></linearGradient><linearGradient id="tower" x2="0" y2="1"><stop stop-color="#5fffe0"/><stop offset="1" stop-color="#3477db"/></linearGradient><filter id="glow"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
'<rect width="1000" height="310" rx="22" fill="url(#bg)"/>',
'<text x="30" y="38" fill="#e9f7ff" font-size="20" font-family="sans-serif" font-weight="700">CONTRIBUTION CITY · LAST 12 MONTHS</text>',
f'<text x="30" y="64" fill="#8ba9c7" font-size="12" font-family="sans-serif">{total} contributions · {repos} public repositories · {followers} followers</text>',
'<path d="M25 246H975" stroke="#2b4665"/>']
for i, d in enumerate(days):
    x = 28 + i * (944 / max(1, len(days)))
    count = d["contributionCount"]
    h = 5 + min(count, 12) * 10
    y = base_y - h
    opacity = 0.28 + min(count, 10) * 0.065
    parts.append(f'<g><rect x="{x:.1f}" y="{y:.1f}" width="2.1" height="{h:.1f}" rx="1" fill="url(#tower)" opacity="{opacity:.2f}"><animate attributeName="opacity" values="{opacity*.55:.2f};{min(1,opacity+.25):.2f};{opacity*.55:.2f}" dur="{3+(i%5)}s" repeatCount="indefinite"/></rect></g>')
parts += ['<text x="30" y="282" fill="#8ba9c7" font-size="11" font-family="sans-serif">Each tower represents a day · taller towers mean more contributions</text>', '</svg>']
open("assets/contribution-city.svg", "w").write("\n".join(parts))

# Aquarium: fish glide across only the no-contribution dates.
empty = [d for d in days if d["contributionCount"] == 0]
fish = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 270"><defs><linearGradient id="water" x2="0" y2="1"><stop stop-color="#102c49"/><stop offset="1" stop-color="#071321"/></linearGradient></defs>',
'<rect width="1000" height="270" rx="22" fill="url(#water)"/><text x="30" y="38" fill="#e9f7ff" font-size="20" font-family="sans-serif" font-weight="700">QUIET-DAY AQUARIUM</text>',
f'<text x="30" y="62" fill="#9bc2d9" font-size="12" font-family="sans-serif">{len(empty)} quiet days · contributions stay untouched</text>',
'<path d="M25 220 Q250 200 500 220 T975 220" fill="none" stroke="#1c5672" stroke-width="2"/>']
for i, d in enumerate(empty[:35]):
    x = 45 + (i * 26) % 900
    y = 100 + (i * 31) % 95
    fish.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#ffd166" opacity=".8"><animate attributeName="opacity" values=".25;1;.25" dur="{2+i%4}s" repeatCount="indefinite"/></circle>')
fish += ['<g><path d="M0 0 L-22 -13 L-22 13 Z" fill="#ff9f68"/><ellipse cx="0" cy="0" rx="28" ry="16" fill="#55e6d0"/><circle cx="13" cy="-4" r="3" fill="#071321"/></g><use href="#none"/>']
fish[-1] = '<g transform="translate(120 150)"><g><animateTransform attributeName="transform" type="translate" values="0 0;720 -15;0 0" dur="18s" repeatCount="indefinite"/><path d="M0 0 L-22 -13 L-22 13 Z" fill="#ff9f68"/><ellipse cx="0" cy="0" rx="28" ry="16" fill="#55e6d0"/><circle cx="13" cy="-4" r="3" fill="#071321"/></g></g>'
fish += ['<text x="30" y="250" fill="#9bc2d9" font-size="11" font-family="sans-serif">The fish swims among the empty-day food dots.</text></svg>']
open("assets/fish-tank.svg", "w").write("\n".join(fish))
print("Updated SVGs for", USER)
