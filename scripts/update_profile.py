"""Rebuilds the dynamic parts of the GitHub profile from live GitHub data.

Writes:
  assets/header.svg     animated banner with greeting and live stats
  assets/languages.svg  animated language bars
  assets/stats.svg      animated stats cards
  README.md             the auto-updated sections (latest projects, recent activity, last refresh)
"""
import datetime
import html
import json
import os
import pathlib
import re
import urllib.request

USER = os.environ.get("GH_USER", "ommii7")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = pathlib.Path(__file__).resolve().parent.parent
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
FONT = "'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "Consolas, 'Fira Code', monospace"


def api(url, body=None):
    req = urllib.request.Request(url, data=body, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-readme-bot",
    })
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def graphql_year():
    if not TOKEN:
        return None, None
    query = {
        "query": "query($l:String!){user(login:$l){contributionsCollection"
                 "{totalCommitContributions contributionCalendar{totalContributions}}}}",
        "variables": {"l": USER},
    }
    try:
        data = api("https://api.github.com/graphql", json.dumps(query).encode())
        c = data["data"]["user"]["contributionsCollection"]
        return c["contributionCalendar"]["totalContributions"], c["totalCommitContributions"]
    except Exception:
        return None, None


# ---------- collect data ----------
user = api(f"https://api.github.com/users/{USER}")
repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
own = [r for r in repos if not r["fork"] and r["name"].lower() != USER.lower()]

stars = sum(r["stargazers_count"] for r in own)
followers = user.get("followers", 0)
contribs, commits = graphql_year()

lang_bytes = {}
for r in own[:30]:
    try:
        for lang, size in api(r["languages_url"]).items():
            lang_bytes[lang] = lang_bytes.get(lang, 0) + size
    except Exception:
        pass
total_bytes = sum(lang_bytes.values()) or 1
top_langs = sorted(lang_bytes.items(), key=lambda x: -x[1])[:6]

try:
    events = api(f"https://api.github.com/users/{USER}/events/public?per_page=100")
except Exception:
    events = []

now = datetime.datetime.now(IST)
hour = now.hour
if 5 <= hour < 12:
    greeting = "Good morning from India"
elif 12 <= hour < 17:
    greeting = "Good afternoon from India"
elif 17 <= hour < 21:
    greeting = "Good evening from India"
else:
    greeting = "Late-night coding session in India"
updated = now.strftime("%d %b %Y, %H:%M IST")

# ---------- banner ----------
typing = [
    "$ building AI agents with n8n + LLMs",
    "$ shipping RAG apps with LangChain + FAISS",
    "$ training YOLO models for real-time vision",
    "$ serving ML models through FastAPI",
    "$ automating SAP ERP processes with AI",
]
cycle = 4 * len(typing)
k1, k2, k3, k4 = 1.5 / cycle, 3.5 / cycle, 4 / cycle, 4.1 / cycle
clips, lines = [], []
for i, text in enumerate(typing):
    clips.append(
        f'<clipPath id="c{i}"><rect x="80" y="215" height="40" width="0">'
        f'<animate attributeName="width" values="0;1000;1000;1000;0;0" '
        f'keyTimes="0;{k1:.4f};{k2:.4f};{k3:.4f};{k4:.4f};1" dur="{cycle}s" begin="{i * 4}s" repeatCount="indefinite"/>'
        f'</rect></clipPath>'
    )
    lines.append(f'<text x="80" y="245" clip-path="url(#c{i})">{html.escape(text)}</text>')

layers = [(880, [90, 150, 210, 270], "#3fb8a3"), (990, [120, 180, 240], "#58a6ff"), (1100, [150, 210], "#8b7cf6")]
net = ['<g stroke="#3fb8a3" stroke-opacity="0.22" stroke-width="1.2">']
for (x1, ys1, _), (x2, ys2, _) in zip(layers, layers[1:]):
    for y1 in ys1:
        for y2 in ys2:
            net.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
net.append("</g>")
delay = 0.0
for x, ys, color in layers:
    for y in ys:
        net.append(
            f'<circle cx="{x}" cy="{y}" r="8" fill="{color}">'
            f'<animate attributeName="opacity" values="0.35;1;0.35" dur="2.4s" begin="{delay:.1f}s" repeatCount="indefinite"/></circle>'
        )
        delay += 0.3
for path, dur, begin in [("M880 90 L990 180 L1100 210", 2.8, 0), ("M880 270 L990 120 L1100 150", 3.4, 1), ("M880 150 L990 240 L1100 210", 3.0, 2)]:
    net.append(f'<circle r="4" fill="#ffffff"><animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/></circle>')

header = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 340" width="1200" height="340" role="img" aria-label="Om Ruikar, AI and ML Developer">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0d1117"/><stop offset="0.55" stop-color="#0f2a33"/><stop offset="1" stop-color="#1b1640"/>
    </linearGradient>
    <linearGradient id="name" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#3fb8a3"/>
      <stop offset="1" stop-color="#8b7cf6"><animate attributeName="stop-color" values="#8b7cf6;#58a6ff;#8b7cf6" dur="6s" repeatCount="indefinite"/></stop>
    </linearGradient>
    {"".join(clips)}
  </defs>
  <rect width="1200" height="340" rx="18" fill="url(#bg)"/>
  {"".join(net)}
  <text x="80" y="88" font-family="{MONO}" font-size="21" fill="#8b949e">&gt; {html.escape(greeting)}, I'm</text>
  <text x="80" y="155" font-family="{FONT}" font-size="64" font-weight="700" fill="url(#name)">Om Ruikar</text>
  <text x="80" y="192" font-family="{FONT}" font-size="21" fill="#c9d1d9">AI / ML Developer  ·  B.Sc Computer Science 2026</text>
  <g font-family="{MONO}" font-size="24" fill="#3fb8a3">{"".join(lines)}</g>
  <text x="80" y="300" font-family="{FONT}" font-size="16" fill="#8b949e">Python  ·  Generative AI  ·  AI Agents  ·  RAG  ·  Computer Vision  ·  FastAPI  ·  SAP ERP</text>
  <circle cx="86" cy="318" r="4" fill="#3fb8a3"><animate attributeName="opacity" values="1;0.2;1" dur="1.6s" repeatCount="indefinite"/></circle>
  <text x="98" y="322" font-family="{FONT}" font-size="12" fill="#6e7681">live · auto-updated {html.escape(updated)}</text>
</svg>
'''

# ---------- stats cards ----------
cards = [(len(own), "Public repos", "#3fb8a3"), (stars, "Stars earned", "#e3b341"), (followers, "Followers", "#58a6ff")]
if contribs is not None:
    cards.append((contribs, "Contributions this year", "#8b7cf6"))
if commits is not None:
    cards.append((commits, "Commits this year", "#db61a2"))
cw, gap = 220, 16
sw = len(cards) * cw + (len(cards) - 1) * gap + 40
parts = []
for i, (n, label, color) in enumerate(cards):
    x = 20 + i * (cw + gap)
    parts.append(
        f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.6s" begin="{i * 0.2:.1f}s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" from="0 12" to="0 0" dur="0.6s" begin="{i * 0.2:.1f}s" fill="freeze"/>'
        f'<rect x="{x}" y="20" width="{cw}" height="110" rx="14" fill="#161b22" stroke="{color}" stroke-opacity="0.5"/>'
        f'<rect x="{x}" y="20" width="{cw}" height="4" rx="2" fill="{color}"/>'
        f'<text x="{x + cw / 2}" y="85" text-anchor="middle" font-size="40" font-weight="700" fill="{color}">{n}</text>'
        f'<text x="{x + cw / 2}" y="112" text-anchor="middle" font-size="14" fill="#8b949e">{html.escape(label)}</text></g>'
    )
stats = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {sw} 150" width="{sw}" height="150" font-family="{FONT}" role="img" aria-label="GitHub stats">'
    + "".join(parts) + "</svg>\n"
)

# ---------- language chart ----------
colors = ["#3fb8a3", "#58a6ff", "#8b7cf6", "#f0883e", "#db61a2", "#e3b341"]
row_h = 38
height = 70 + row_h * max(1, len(top_langs))
bars = []
for i, (lang, size) in enumerate(top_langs):
    pct = size / total_bytes * 100
    width = round(560 * pct / 100, 1)
    y = 60 + i * row_h
    bars.append(
        f'<text x="24" y="{y + 15}" font-size="15" fill="#c9d1d9">{html.escape(lang)}</text>'
        f'<rect x="170" y="{y}" width="560" height="20" rx="10" fill="#21262d"/>'
        f'<rect x="170" y="{y}" width="{width}" height="20" rx="10" fill="{colors[i % len(colors)]}">'
        f'<animate attributeName="width" from="0" to="{width}" dur="1.4s" begin="{i * 0.2:.1f}s" fill="freeze"/></rect>'
        f'<text x="750" y="{y + 15}" font-size="15" fill="#8b949e">{pct:.1f}%</text>'
    )
if not bars:
    bars.append('<text x="24" y="75" font-size="15" fill="#8b949e">No language data yet. Push some code!</text>')
languages = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {height}" width="820" height="{height}" '
    f'font-family="{FONT}" role="img" aria-label="Most used languages">'
    f'<rect width="820" height="{height}" rx="14" fill="#0d1117"/>'
    f'<text x="24" y="36" font-size="18" font-weight="700" fill="#3fb8a3">Most used languages</text>'
    f'<text x="796" y="36" text-anchor="end" font-size="12" fill="#6e7681">by code size · auto-updated</text>'
    + "".join(bars) + "</svg>\n"
)

# ---------- recent activity ----------
def describe(e):
    repo = e["repo"]["name"]
    link = f"[{repo}](https://github.com/{repo})"
    kind = e["type"]
    p = e.get("payload") or {}
    if kind == "PushEvent":
        return "push", repo, p.get("size") or p.get("distinct_size") or len(p.get("commits") or []) or 1
    if kind == "CreateEvent":
        what = p.get("ref_type") or "repository"
        ref = f" <code>{html.escape(p['ref'])}</code> in" if p.get("ref") else ""
        return "line", repo, f"🆕 Created {what}{ref} {link}"
    if kind == "WatchEvent":
        return "line", repo, f"⭐ Starred {link}"
    if kind == "ForkEvent":
        return "line", repo, f"🍴 Forked {link}"
    if kind == "PullRequestEvent":
        return "line", repo, f"🔀 {str(p.get('action', 'updated')).capitalize()} a pull request in {link}"
    if kind == "IssuesEvent":
        return "line", repo, f"📌 {str(p.get('action', 'updated')).capitalize()} an issue in {link}"
    if kind == "ReleaseEvent":
        return "line", repo, f"🚀 Published a release in {link}"
    if kind == "PublicEvent":
        return "line", repo, f"🌍 Made {link} public"
    return None


activity = []
for e in events:
    d = describe(e)
    if not d:
        continue
    day = e["created_at"][:10]
    kind, repo, value = d
    last = activity[-1] if activity else None
    if kind == "push" and last and last["kind"] == "push" and last["repo"] == repo and last["day"] == day:
        last["n"] += value
        continue
    activity.append({"kind": kind, "repo": repo, "n": value if kind == "push" else 0, "text": value if kind == "line" else "", "day": day})
    if len(activity) >= 8:
        break

act_lines = []
for i, a in enumerate(activity, 1):
    if a["kind"] == "push":
        s = "s" if a["n"] != 1 else ""
        text = f"🔨 Pushed {a['n']} commit{s} to [{a['repo']}](https://github.com/{a['repo']})"
    else:
        text = a["text"]
    nice_day = datetime.date.fromisoformat(a["day"]).strftime("%d %b %Y")
    act_lines.append(f"{i}. {text} <sub>· {nice_day}</sub>")
if not act_lines:
    act_lines.append("_No public activity in the last 90 days yet._")

# ---------- README sections ----------
def put(text, key, content):
    pattern = re.compile(rf"(<!--AUTO:{key}:START-->).*?(<!--AUTO:{key}:END-->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text)


rows = ["| 📦 Project | 📝 About | 💻 Language | ⭐ | 🕒 Last push |", "|:--|:--|:--:|:--:|:--:|"]
for r in sorted(own, key=lambda r: r["pushed_at"], reverse=True)[:6]:
    desc = (r["description"] or "—").replace("|", "/")
    rows.append(f"| [**{r['name']}**]({r['html_url']}) | {desc} | {r['language'] or '—'} | {r['stargazers_count']} | {r['pushed_at'][:10]} |")

readme_path = ROOT / "README.md"
readme = readme_path.read_text(encoding="utf-8")
readme = readme.replace("<!--START_SECTION:activity-->", "<!--AUTO:ACTIVITY:START-->").replace("<!--END_SECTION:activity-->", "<!--AUTO:ACTIVITY:END-->")
readme = put(readme, "REPOS", "\n".join(rows))
readme = put(readme, "ACTIVITY", "\n".join(act_lines))
readme = put(readme, "UPDATED", f'<p align="center"><sub>🤖 This profile rebuilds itself with GitHub Actions every 3 hours · last refresh {updated}</sub></p>')

(ROOT / "assets").mkdir(exist_ok=True)
(ROOT / "assets" / "header.svg").write_text(header, encoding="utf-8")
(ROOT / "assets" / "stats.svg").write_text(stats, encoding="utf-8")
(ROOT / "assets" / "languages.svg").write_text(languages, encoding="utf-8")
readme_path.write_text(readme, encoding="utf-8")
print(f"Updated: {len(own)} repos, {stars} stars, {followers} followers, contributions={contribs}, commits={commits}, activity={len(act_lines)}")
