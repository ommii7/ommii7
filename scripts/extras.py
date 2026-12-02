"""Extra live sections for the profile README.

Writes:
  assets/heatmap.svg   animated contribution heatmap with streak stats
  README.md            "Thought of the day" and the heatmap block
"""
import datetime
import html
import json
import os
import pathlib
import urllib.request

USER = os.environ.get("GH_USER", "ommii7")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = pathlib.Path(__file__).resolve().parent.parent
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
FONT = "'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "Consolas, 'Fira Code', monospace"


def graphql(query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "profile-readme-bot",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


# ---------- contribution calendar ----------
weeks = []
if TOKEN:
    try:
        data = graphql(
            "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar"
            "{weeks{contributionDays{date contributionCount weekday}}}}}}",
            {"l": USER},
        )
        weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    except Exception as err:
        print("Could not load the contribution calendar:", err)

days = [d for w in weeks for d in w["contributionDays"]]
total = sum(d["contributionCount"] for d in days)
active = sum(1 for d in days if d["contributionCount"] > 0)
best = max(days, key=lambda d: d["contributionCount"], default=None)

longest = run = 0
for d in days:
    run = run + 1 if d["contributionCount"] > 0 else 0
    longest = max(longest, run)
current = 0
for i, d in enumerate(reversed(days)):
    if d["contributionCount"] > 0:
        current += 1
    elif i == 0:
        continue  # today can still be empty without breaking the streak
    else:
        break

# ---------- heatmap svg ----------
CELL, GAP, LEFT, TOP = 14, 4, 46, 118
cols = len(weeks)
width = max(LEFT + cols * (CELL + GAP) + 24, 760)
height = TOP + 7 * (CELL + GAP) + 54
peak = max((d["contributionCount"] for d in days), default=0) or 1
palette = ["#161b22", "#0e4f46", "#12806f", "#22b39a", "#3fe0c5"]


def level(n):
    if n == 0:
        return 0
    return min(4, 1 + int(3 * n / peak))


cells, months = [], []
last_month = None
for x, w in enumerate(weeks):
    for d in w["contributionDays"]:
        y = d["weekday"]
        n = d["contributionCount"]
        cx = LEFT + x * (CELL + GAP)
        cy = TOP + y * (CELL + GAP)
        tip = f'{n} contribution{"s" if n != 1 else ""} on {d["date"]}'
        glow = ' stroke="#3fe0c5" stroke-opacity="0.6"' if level(n) == 4 else ""
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="3.5" fill="{palette[level(n)]}"{glow} opacity="0">'
            f'<title>{tip}</title>'
            f'<animate attributeName="opacity" from="0" to="1" dur="0.4s" begin="{x * 0.025:.3f}s" fill="freeze"/></rect>'
        )
    first = w["contributionDays"][0]["date"]
    month = first[5:7]
    if month != last_month:
        label = datetime.date.fromisoformat(first).strftime("%b")
        months.append(f'<text x="{LEFT + x * (CELL + GAP)}" y="{TOP - 10}" font-size="12" fill="#8b949e">{label}</text>')
        last_month = month

for i, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
    months.append(f'<text x="{LEFT - 10}" y="{TOP + i * (CELL + GAP) + 11}" text-anchor="end" font-size="11" fill="#6e7681">{name}</text>')

stats = [
    (total, "contributions in the last year", "#3fe0c5"),
    (active, "active days", "#58a6ff"),
    (current, "day current streak", "#8b7cf6"),
    (longest, "day longest streak", "#db61a2"),
]
stat_svg = []
sx = 24
for n, label, color in stats:
    stat_svg.append(
        f'<text x="{sx}" y="58" font-size="30" font-weight="700" fill="{color}">{n}</text>'
        f'<text x="{sx}" y="80" font-size="13" fill="#8b949e">{html.escape(label)}</text>'
    )
    sx += max(150, 18 * len(str(n)) + 9 * len(label) // 1)
best_txt = ""
if best and best["contributionCount"] > 0:
    best_day = datetime.date.fromisoformat(best["date"]).strftime("%d %b %Y")
    best_txt = f'Best day: {best["contributionCount"]} on {best_day}'

legend_x = width - 24 - 5 * (CELL + 4) - 60
legend = [f'<text x="{legend_x}" y="{height - 18}" font-size="11" fill="#6e7681">Less</text>']
for i, color in enumerate(palette):
    legend.append(f'<rect x="{legend_x + 32 + i * (CELL + 4)}" y="{height - 30}" width="{CELL}" height="{CELL}" rx="3.5" fill="{color}"/>')
legend.append(f'<text x="{legend_x + 32 + 5 * (CELL + 4) + 4}" y="{height - 18}" font-size="11" fill="#6e7681">More</text>')

if days:
    body = "".join(months) + "".join(cells)
    scan = (
        f'<rect x="{LEFT}" y="{TOP - 4}" width="40" height="{7 * (CELL + GAP) + 4}" fill="url(#scan)" opacity="0.55">'
        f'<animate attributeName="x" from="{LEFT - 40}" to="{LEFT + cols * (CELL + GAP)}" dur="5s" repeatCount="indefinite"/></rect>'
    )
else:
    body = f'<text x="{width / 2}" y="{TOP + 60}" text-anchor="middle" font-size="15" fill="#8b949e">The calendar appears after the next automatic refresh.</text>'
    scan = ""

now = datetime.datetime.now(IST).strftime("%d %b %Y, %H:%M IST")
heatmap = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
    f'font-family="{FONT}" role="img" aria-label="Contribution heatmap">'
    f'<defs><linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="#3fe0c5" stop-opacity="0"/>'
    f'<stop offset="0.5" stop-color="#3fe0c5" stop-opacity="0.35"/><stop offset="1" stop-color="#3fe0c5" stop-opacity="0"/></linearGradient></defs>'
    f'<rect width="{width}" height="{height}" rx="16" fill="#0d1117"/>'
    f'<text x="24" y="26" font-size="13" font-weight="700" fill="#3fe0c5" letter-spacing="1.5">CONTRIBUTION HEATMAP</text>'
    + "".join(stat_svg) + body + scan + "".join(legend)
    + f'<text x="24" y="{height - 18}" font-size="11" fill="#6e7681">{html.escape(best_txt)}  ·  auto-updated {html.escape(now)}</text>'
    + "</svg>\n"
)

# ---------- thought of the day ----------
THOUGHTS = [
    ("The best way to predict the future is to invent it.", "Alan Kay"),
    ("Simplicity is prerequisite for reliability.", "Edsger W. Dijkstra"),
    ("Talk is cheap. Show me the code.", "Linus Torvalds"),
    ("First, solve the problem. Then, write the code.", "John Johnson"),
    ("Any sufficiently advanced technology is indistinguishable from magic.", "Arthur C. Clarke"),
    ("Programs must be written for people to read, and only incidentally for machines to execute.", "Harold Abelson"),
    ("Make it work, make it right, make it fast.", "Kent Beck"),
    ("Without data, you're just another person with an opinion.", "W. Edwards Deming"),
    ("Learning never exhausts the mind.", "Leonardo da Vinci"),
    ("It always seems impossible until it's done.", "Nelson Mandela"),
    ("Code is like humor. When you have to explain it, it's bad.", "Cory House"),
    ("Fix the cause, not the symptom.", "Steve Maguire"),
    ("The only way to learn a new programming language is by writing programs in it.", "Dennis Ritchie"),
    ("Machine learning is the science of getting computers to act without being explicitly programmed.", "Andrew Ng"),
]
today = datetime.datetime.now(IST).date()
quote, author = THOUGHTS[today.toordinal() % len(THOUGHTS)]
thought = (
    '<p align="center">\n'
    f'  <b>💡 Thought of the day</b><br/>\n'
    f'  <i>“{html.escape(quote)}”</i><br/>\n'
    f'  <sub>— {html.escape(author)} · changes every day</sub>\n'
    '</p>'
)

# ---------- README ----------
def put(text, key, content):
    start, end = f"<!--AUTO:{key}:START-->", f"<!--AUTO:{key}:END-->"
    a, b = text.find(start), text.find(end)
    if a < 0 or b < 0:
        return text
    return text[: a + len(start)] + "\n" + content + "\n" + text[b:]


def ensure(text, key, block, before):
    if f"<!--AUTO:{key}:START-->" in text:
        return text
    i = text.find(before)
    if i < 0:
        return text.rstrip() + "\n\n" + block + "\n"
    return text[:i] + block + "\n\n" + text[i:]


readme_path = ROOT / "README.md"
readme = readme_path.read_text(encoding="utf-8")
readme = ensure(readme, "THOUGHT", "<!--AUTO:THOUGHT:START-->\n<!--AUTO:THOUGHT:END-->\n\n---", "## 🧠 How I Build AI Systems")
readme = ensure(readme, "HEATMAP", "### 🟩 Contribution heatmap <sub>(auto-updated)</sub>\n<!--AUTO:HEATMAP:START-->\n<!--AUTO:HEATMAP:END-->", "### 🆕 Latest projects")
readme = put(readme, "THOUGHT", thought)
readme = put(readme, "HEATMAP", '<p align="center">\n  <img src="assets/heatmap.svg" width="100%" alt="Contribution heatmap"/>\n</p>')

(ROOT / "assets").mkdir(exist_ok=True)
(ROOT / "assets" / "heatmap.svg").write_text(heatmap, encoding="utf-8")
readme_path.write_text(readme, encoding="utf-8")
print(f"Heatmap: {len(days)} days, total={total}, active={active}, current={current}, longest={longest}; thought by {author}")
