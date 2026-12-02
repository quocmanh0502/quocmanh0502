"""Tạo stats.svg và langs.svg từ GitHub GraphQL API.

Chạy: GH_TOKEN=... python scripts/gen_cards.py <login>
  hoặc: python scripts/gen_cards.py <login> data.json
Chỉ tính repo public, không tính fork.
"""
import json
import os
import sys
import urllib.request
from html import escape

LOGIN = sys.argv[1] if len(sys.argv) > 1 else "quocmanh0502"
HIDE = set()          # ví dụ {"Jupyter Notebook"} để ẩn một ngôn ngữ
TOP = 6

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection { totalCommitContributions }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}"""

if len(sys.argv) > 2:      # đọc kết quả có sẵn, ví dụ từ: gh api graphql ... > data.json
    data = json.load(open(sys.argv[2], encoding="utf-8"))
else:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}", "User-Agent": "profile-cards"},
    )
    data = json.load(urllib.request.urlopen(req))
if "errors" in data:
    sys.exit(json.dumps(data["errors"], ensure_ascii=False))
u = data["data"]["user"]
repos = u["repositories"]["nodes"]

BG1, BG2, BORDER = "#0b1020", "#1b2450", "#2b3160"
TITLE, TEXT, MUTED, ACCENT = "#ffffff", "#e6e8f5", "#9aa0c3", "#7ee787"
FONT = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
W, H = 495, 195


def frame(title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
  .t {{ font: 700 18px {FONT}; fill: {TITLE}; }}
  .l {{ font: 400 14px {FONT}; fill: {MUTED}; }}
  .v {{ font: 700 14px {FONT}; fill: {TEXT}; }}
  .row {{ animation: in .6s ease-out both; }}
  @keyframes in {{ from {{ opacity: 0; transform: translateX(-8px); }} to {{ opacity: 1; transform: none; }} }}
  .bar {{ transform-origin: left; animation: grow 1.2s ease-out both; }}
  @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG2}"/></linearGradient></defs>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="url(#bg)" stroke="{BORDER}"/>
<text x="25" y="36" class="t">{escape(title)}</text>
{body}
</svg>
'''


# thẻ thống kê
stars = sum(r["stargazerCount"] for r in repos)
rows = [
    ("⭐", "Tổng số sao", stars),
    ("📦", "Repo public", u["repositories"]["totalCount"]),
    ("🔨", "Commit năm nay", u["contributionsCollection"]["totalCommitContributions"]),
    ("🔀", "Pull request", u["pullRequests"]["totalCount"]),
    ("❗", "Issue", u["issues"]["totalCount"]),
    ("🤝", "Đóng góp vào repo", u["repositoriesContributedTo"]["totalCount"]),
]
body = []
for i, (icon, label, val) in enumerate(rows):
    col, r = divmod(i, 3)
    x, y = 25 + col * 235, 75 + r * 38
    body.append(f'<g class="row" style="animation-delay:{i * 120}ms">'
                f'<text x="{x}" y="{y}" class="l">{icon}  {escape(label)}</text>'
                f'<text x="{x + 205}" y="{y}" class="v" text-anchor="end">{val}</text></g>')
open("stats.svg", "w", encoding="utf-8").write(frame("Thống kê GitHub", "".join(body)))

# thẻ ngôn ngữ
sizes, colors = {}, {}
for r in repos:   # mỗi repo có trọng số 1, chia theo tỉ lệ ngôn ngữ trong repo đó
    edges = [e for e in r["languages"]["edges"] if e["node"]["name"] not in HIDE]
    repo_total = sum(e["size"] for e in edges)
    for e in edges:
        n = e["node"]["name"]
        sizes[n] = sizes.get(n, 0) + e["size"] / repo_total
        colors[n] = e["node"]["color"] or "#8b949e"
total = sum(sizes.values()) or 1
top = [kv for kv in sorted(sizes.items(), key=lambda kv: -kv[1])[:TOP] if kv[1] / total >= 0.005]

body, x0, bw = [], 25, W - 50
x = x0
body.append(f'<clipPath id="c"><rect x="{x0}" y="55" width="{bw}" height="10" rx="5"/></clipPath><g clip-path="url(#c)" class="bar">')
for n, s in top:
    w = bw * s / sum(v for _, v in top)
    body.append(f'<rect x="{x:.1f}" y="55" width="{w + 0.5:.1f}" height="10" fill="{colors[n]}"/>')
    x += w
body.append('</g>')
for i, (n, s) in enumerate(top):
    col, r = divmod(i, 3)
    cx, cy = 25 + col * 235, 98 + r * 32
    body.append(f'<g class="row" style="animation-delay:{300 + i * 120}ms">'
                f'<circle cx="{cx + 6}" cy="{cy - 5}" r="6" fill="{colors[n]}"/>'
                f'<text x="{cx + 20}" y="{cy}" class="v">{escape(n)}</text>'
                f'<text x="{cx + 205}" y="{cy}" class="l" text-anchor="end">{100 * s / total:.1f}%</text></g>')
open("langs.svg", "w", encoding="utf-8").write(frame("Ngôn ngữ hay dùng", "".join(body)))
print("stats:", rows)
print("langs:", [(n, round(100 * s / total, 1)) for n, s in top])
