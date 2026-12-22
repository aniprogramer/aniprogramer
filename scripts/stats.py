"""Draws the GitHub cards. Run with GH_TOKEN set; --placeholder draws them without data."""
import datetime as dt, json, os, sys, urllib.request

LOGIN = os.environ.get("GH_LOGIN", "aniprogramer")
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
QUERY = """query($login:String!){user(login:$login){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        {"Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": "flight-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        sys.exit(f"GitHub API error: {out['errors']}")   # keep the last good cards
    return out["data"]["user"]

def text(x, y, s, size, fill, extra=""):
    return f'<text class="m" x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{s}</text>'

def save(name, w, h, label, css, body):
    with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
                f'<style>.m{{font-family:{MONO}}}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
                f'<rect width="{w}" height="{h}" rx="18" fill="#0b0f17"/>{body}</svg>')

def flight_log(u):
    if u:
        cal = u["contributionsCollection"]["contributionCalendar"]
        counts = [d["contributionCount"] for wk in cal["weeks"] for d in wk["contributionDays"]]
        best = run = 0
        for c in counts:
            run = run + 1 if c else 0
            best = max(best, run)
        repos = u["repositories"]
        stats = [("MILES FLOWN", cal["totalContributions"], "contributions"),
                 ("LONGEST NONSTOP", best, "day streak"),
                 ("PEAK ALTITUDE", max(counts, default=0), "in one day"),
                 ("HANGAR", repos["totalCount"], "public repos"),
                 ("STARS SPOTTED", sum(r["stargazerCount"] for r in repos["nodes"]), "stars earned")]
    else:
        stats = [(k, "--", "awaiting data") for k in ("MILES FLOWN", "LONGEST NONSTOP", "PEAK ALTITUDE", "HANGAR", "STARS SPOTTED")]
    b = text(34, 46, "FLIGHT LOG · LAST 12 MONTHS", 22, "#fbbf24", 'font-weight="700" letter-spacing="4"')
    for i, (key, val, unit) in enumerate(stats):
        x = 34 + i * 230
        b += f'<rect x="{x}" y="70" width="212" height="150" rx="12" fill="#111827" stroke="#1f2937"/>'
        b += text(x + 106, 102, key, 14, "#7dd3fc", 'text-anchor="middle" letter-spacing="2"')
        b += f'<g class="roll" style="animation-delay:{i*.18}s">' + text(x + 106, 164, val, 52, "#fde68a", 'text-anchor="middle" font-weight="700"') + '</g>'
        b += text(x + 106, 200, unit, 14, "#94a3b8", 'text-anchor="middle"')
    css = ('.roll{animation:r 8s cubic-bezier(.2,.9,.3,1) infinite both}'
           '@keyframes r{0%{opacity:0;transform:translateY(34px)}10%,92%{opacity:1;transform:translateY(0)}100%{opacity:0;transform:translateY(-34px)}}')
    save("flight-log", 1200, 244, "Flight log: " + ", ".join(f"{v} {n}" for _, v, n in stats), css, b)

def flight_map(u):
    if u:
        weeks = [wk["contributionDays"] for wk in u["contributionsCollection"]["contributionCalendar"]["weeks"]]
    else:
        weeks = [[{"contributionCount": 0, "weekday": d} for d in range(7)] for _ in range(53)]
    top = max((d["contributionCount"] for wk in weeks for d in wk), default=0) or 1
    colors = ["#172033", "#1e3a8a", "#2563eb", "#60a5fa", "#fde68a"]
    b = text(34, 46, "FLIGHT PATH · EVERY DAY IN THE AIR", 22, "#7dd3fc", 'font-weight="700" letter-spacing="4"')
    for i, wk in enumerate(weeks[-53:]):
        for d in wk:
            c = d["contributionCount"]
            level = 0 if not c else min(4, 1 + int(3 * c / top + .5))
            cls = f' class="c" style="animation-delay:{i*.11:.2f}s"' if level else ""
            b += f'<rect{cls} x="{34+i*21.4:.1f}" y="{112+d["weekday"]*21}" width="17" height="17" rx="4" fill="{colors[level]}"/>'
    b += ('<g class="p"><rect x="-190" y="-1" width="140" height="2" fill="#93c5fd" opacity=".5"/>'
          '<path d="M22 0L-4 -5L-14 -20H-20L-15 -4L-24 -3L-30 -10H-33L-30 0L-33 10H-30L-24 3L-15 4L-20 20H-14L-4 5Z" fill="#f8fafc"/></g>')
    css = ('.c{transform-box:fill-box;transform-origin:center;animation:c 7s infinite}'
           '@keyframes c{0%,100%{transform:scale(1);filter:none}5%{transform:scale(1.35);filter:brightness(1.8)}12%{transform:scale(1);filter:none}}'
           '.p{transform:translate(1140px,84px);animation:p 7s linear infinite}@keyframes p{0%{transform:translate(10px,84px)}84%,100%{transform:translate(1400px,84px)}}')
    save("flight-map", 1200, 282, "Contribution calendar for the last year", css, b)

def fuel(u):
    sizes = {}
    for repo in (u["repositories"]["nodes"] if u else []):
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    b = text(34, 46, "FUEL MIX · LANGUAGES BY CODE SIZE", 22, "#4ade80", 'font-weight="700" letter-spacing="4"')
    if not top:
        b += text(34, 180, "Refuelling: awaiting data", 20, "#94a3b8")
    for i, (name, size) in enumerate(top):
        pct = 100 * size / total
        y = 80 + i * 40
        b += text(34, y + 16, name, 18, "#f1f5f9")
        b += f'<rect x="300" y="{y}" width="740" height="20" rx="10" fill="#111827"/>'
        b += f'<rect class="g" style="animation-delay:{i*.2}s" x="300" y="{y}" width="{max(20, 7.4*pct):.0f}" height="20" rx="10" fill="{["#4ade80","#22d3ee","#60a5fa","#a78bfa","#f472b6","#fbbf24"][i]}"/>'
        b += text(1166, y + 16, f"{pct:.1f}%", 18, "#94a3b8", 'text-anchor="end"')
    css = ('.g{transform-box:fill-box;transform-origin:left;animation:g 8s ease-out infinite both}'
           '@keyframes g{0%{transform:scaleX(0)}22%,92%{transform:scaleX(1)}100%{transform:scaleX(0)}}')
    save("fuel", 1200, 336, "Top languages: " + ", ".join(n for n, _ in top), css, b)

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    user = None if "--placeholder" in sys.argv else fetch()
    for card in (flight_log, flight_map, fuel):
        card(user)
