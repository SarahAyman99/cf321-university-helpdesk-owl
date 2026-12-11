"""Smart University Help Desk. All routing/priority decisions come from the OWL reasoner (HermiT).
Run: python app/app.py -> http://127.0.0.1:5000"""
import io, os, json, contextlib
from flask import Flask, request, redirect, render_template_string
from owlready2 import *
HERE = os.path.dirname(os.path.abspath(__file__))
OWL = "file://" + os.path.join(HERE, "..", "ontology", "helpdesk.owl"); DATA = os.path.join(HERE, "data.json")
app = Flask(__name__)
STATE = {"tickets": [], "support": {}, "down": [], "unavailable": [], "period": "RegularPeriod"}
if os.path.exists(DATA): STATE = json.load(open(DATA))
def save(): json.dump(STATE, open(DATA, "w"), indent=1)

def reason():
    """Fresh world -> load OWL -> assert the UI facts -> HermiT -> return world."""
    w = World(); o = w.get_ontology(OWL).load()
    with o:
        for s, tm in STATE["support"].items(): getattr(o, s).supportedBy = [getattr(o, tm)]
        for s in STATE["down"]: getattr(o, s).isDown = True
        for t in STATE["unavailable"]: getattr(o, t).unavailable = True
        for t in STATE["tickets"]:
            u = getattr(o, t["utype"])("User_" + t["user"]); i = getattr(o, t["type"])(t["id"])
            i.reportedBy = [u]; i.affectsService = [getattr(o, t["service"])]; i.severity = t["severity"]
            i.reportedIn = [getattr(o, t["period"])]; i.status = t["status"]
    with o, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        sync_reasoner_hermit(w, infer_property_values=True)
    return o

def view():
    o = reason(); rows = []
    for t in STATE["tickets"]:
        i = getattr(o, t["id"]); has = lambda c: getattr(o, c) in i.INDIRECT_is_a
        team = ", ".join(x.name for x in i.assignedTo) or "—"; esc = ", ".join(x.name for x in i.escalationTeam)
        notes = []
        if has("EscalatedTicket"): notes.append(f"⚠ team offline → escalated to {esc}")
        if has("OutageRelatedTicket"): notes.append("🔴 outage fallout – root cause may be upstream at: " + ", ".join(sorted(x.name for x in i.mayInvolveTeam)))
        if has("ManualProcessTicket"): notes.append("📄 paper process – go to the office, no app can save you")
        if has("FinalsCriticalTicket"): notes.append("📝 finals-period critical")
        if has("GradesCriticalTicket"): notes.append("🎓 grades-period critical")
        rows.append(dict(t, team=team, high=has("HighPriorityTicket"), notes=" | ".join(notes)))
    rows.sort(key=lambda r: not r["high"])
    S = {s.name: dict(team=s.supportedBy[0].name, lvl=s.criticalityLevel, down=bool(s.isDown),
                      affected=o.AffectedService in s.INDIRECT_is_a) for s in o.Service.instances()}
    types = [c.name for c in o.Ticket.descendants() if c.name in ("LoginProblem","PasswordResetRequest","ConnectivityProblem","PerformanceProblem","ContentProblem")]
    return rows, S, types, [t.name for t in o.SupportTeam.instances()], [p.name for p in o.AcademicPeriod.instances()]

# direct dependency edges, read from the ontology file WITHOUT reasoning (so no inferred transitive edges)
_w = World(); _o = _w.get_ontology(OWL).load()
DEPS = [(d.name, s.name) for s in _o.Service.instances() for d in s.dependsOn]
POS = {"CampusNetwork": (400, 40), "SSO": (560, 130), "WiFi": (240, 130), "LMS": (400, 230), "SIS_Portal": (590, 230),
       "UniversityEmail": (770, 230), "SIS_MobileApp": (590, 330), "PaperAttendance": (110, 300)}

def graph(S):
    """SVG dependency graph coloured by what the reasoner inferred."""
    out = ['<svg viewBox="0 0 880 380" width="100%"><defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#8b8fa8"/></marker></defs>']
    for a, b in DEPS:   # arrow = "outage flows from a to b"
        (x1, y1), (x2, y2) = POS[a], POS[b]
        hot = S[a]["down"] or S[a]["affected"]
        out.append(f'<line x1="{x1}" y1="{y1+22}" x2="{x2}" y2="{y2-24}" stroke="{"#ff4d6d" if hot else "#44485f"}" stroke-width="{3 if hot else 2}" marker-end="url(#ar)" {"stroke-dasharray=\'6 4\'" if hot else ""}/>')
    for n, (x, y) in POS.items():
        s = S[n]; col, lab = ("#ff2e63", "DOWN 💀") if s["down"] else (("#ff9f1c", "affected 😵") if s["affected"] else ("#2de2a0", "ok ✅"))
        if n == "PaperAttendance": col, lab = "#8b8fa8", "paper 📄 (no deps)"
        pulse = ' class="pulse"' if s["down"] else ""
        out.append(f'<g{pulse}><rect x="{x-78}" y="{y-24}" width="156" height="48" rx="14" fill="#171a2b" stroke="{col}" stroke-width="3"/>'
                   f'<text x="{x}" y="{y-3}" text-anchor="middle" fill="#fff" font-size="14" font-weight="700">{n}</text>'
                   f'<text x="{x}" y="{y+14}" text-anchor="middle" fill="{col}" font-size="11">{lab} · lvl {s["lvl"]}</text></g>')
    return "".join(out) + "</svg>"

PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1"><title>Help Desk but make it ✨reasoned✨</title><style>
:root{--bg:#0d0f1c;--card:#171a2b;--line:#2a2e48;--tx:#eef0ff;--mut:#9aa0c3;--pink:#ff2e63;--mint:#2de2a0;--vio:#8f6bff}
*{box-sizing:border-box}body{background:radial-gradient(circle at 20% 0,#1d1740,var(--bg) 45%);color:var(--tx);font-family:system-ui,Segoe UI,sans-serif;max-width:1150px;margin:0 auto;padding:18px 14px}
h1{font-size:2rem;margin:.2em 0;background:linear-gradient(90deg,var(--pink),var(--vio),var(--mint));-webkit-background-clip:text;color:transparent}
h3{margin:22px 0 6px}.sub{color:var(--mut);margin-bottom:14px}.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px 14px;margin:10px 0}
.row{display:flex;gap:10px;flex-wrap:wrap}.row .card{flex:1;min-width:300px}
input,select,button{background:#0f1122;color:var(--tx);border:1px solid var(--line);border-radius:10px;padding:7px 9px;margin:2px;font-size:14px}
button{background:linear-gradient(90deg,var(--vio),var(--pink));border:0;font-weight:700;cursor:pointer}button:hover{filter:brightness(1.15)}
table{border-collapse:separate;border-spacing:0 6px;width:100%}th{color:var(--mut);font-size:12px;text-align:left;padding:2px 8px}
td{background:var(--card);padding:8px;font-size:13px;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}td:first-child{border-left:1px solid var(--line);border-radius:12px 0 0 12px}td:last-child{border-right:1px solid var(--line);border-radius:0 12px 12px 0}
tr.h td{border-color:var(--pink);box-shadow:0 0 12px #ff2e6355}.tag{padding:2px 8px;border-radius:99px;font-weight:700;font-size:12px}
.hi{background:var(--pink)}.lo{background:#2a2e48;color:var(--mut)}.team{color:var(--mint);font-weight:700}.note{color:#ffd166}
form.i{display:inline;border:0;padding:0;margin:0}.pulse rect{animation:p 1.1s infinite}@keyframes p{50%{stroke-width:7;opacity:.6}}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center}small{color:var(--mut)}</style>
<h1>Help Desk, but make it ✨reasoned✨</h1>
<div class=sub>No cap: every decision here (team, priority, escalation, outage blast radius) is <b>inferred by an OWL reasoner</b> 🧠 – not hardcoded if/else.</div>

<div class=row>
<form class=card method=post action=/period><b>📅 Vibe of the semester</b><br><select name=period>{% for p in periods %}<option {{'selected' if p==cur}}>{{p}}{% endfor %}</select><button>Set</button>
<br><small>Tickets inherit this period (finals/grades season hits different 😭)</small></form>
<form class=card method=post action=/submit><b>🗣️ Spill the issue</b><br><input name=user placeholder="Your name" required>
<select name=utype><option>Student<option>Instructor<option>Staff</select><br>
<select name=service>{% for s in S %}<option>{{s}}{% endfor %}</select><select name=type>{% for c in types %}<option>{{c}}{% endfor %}</select>
😤 <select name=severity>{% for n in range(1,6) %}<option>{{n}}{% endfor %}</select><button>Send it 🚀</button></form></div>

<h3>🕸️ Dependency map <small>(red = down, orange = reasoner says "you're cooked too", green = ok)</small></h3>
<div class=card>{{graph|safe}}</div>

<h3>🎫 The queue <small>(hot ones first)</small></h3>
<table><tr><th>ID<th>Who<th>Service<th>Type<th>😤<th>Period<th>Team (inferred)<th>Priority (inferred)<th>Reasoner receipts 🧾<th>Status</tr>
{% for t in rows %}<tr class="{{'h' if t.high}}"><td>{{t.id}}<td>{{t.user}} <small>({{t.utype}})</small><td>{{t.service}}<td>{{t.type}}<td>{{t.severity}}<td><small>{{t.period}}</small>
<td class=team>{{t.team}}<td><span class="tag {{'hi' if t.high else 'lo'}}">{{'🔥 HIGH – ASAP' if t.high else '😌 chill'}}</span><td class=note>{{t.notes}}
<td><form class=i method=post action=/status/{{t.id}}><select name=status>{% for s in ['Open','In Progress','Resolved'] %}<option {{'selected' if s==t.status}}>{{s}}{% endfor %}</select><button>✔</button></form></tr>{% endfor %}</table>
{% if not rows %}<div class=card>Queue is empty… suspiciously calm 👀 submit a ticket!</div>{% endif %}

<h3>🎛️ Chaos controls <small>(change a fact → reasoner reruns → everything updates)</small></h3>
<div class=row>
<div class=card><b>💥 Break / fix a service</b><table>{% for n,s in S.items() %}<tr><td>{{n}} <small>→ {{s.team}}</small><td>{{'💀 DOWN' if s.down else ('😵 affected' if s.affected else '✅')}}
<td><form class=i method=post action=/down/{{n}}><button>{{'Fix it 🩹' if s.down else 'Break it 💥'}}</button></form></tr>{% endfor %}</table></div>
<div><form class=card method=post action=/team><b>😴 Team went offline?</b><br><select name=team>{% for t in teams %}<option {{'selected' if t in unav}}>{{t}}{% endfor %}</select><button>Toggle</button><br><small>Offline now: {{unav or 'nobody'}}</small></form>
<form class=card method=post action=/support><b>🔀 Swap who owns a service</b><br><select name=service>{% for s in S %}<option>{{s}}{% endfor %}</select> → <select name=team>{% for t in teams %}<option>{{t}}{% endfor %}</select><button>Swap</button></form>
<form class=card method=post action=/reset onsubmit="return confirm('Clear all data?')"><button>🧹 Reset everything</button></form></div></div>"""

@app.get("/")
def index():
    rows, S, types, teams, periods = view()
    return render_template_string(PAGE, graph=graph(S), rows=rows, S=S, types=types, teams=teams, periods=periods, cur=STATE["period"], unav=STATE["unavailable"])
@app.post("/submit")
def submit():
    f = request.form; n = max([int(t["id"].split("_")[1]) for t in STATE["tickets"]] + [0]) + 1
    STATE["tickets"].append(dict(id=f"Ticket_{n}", user=f["user"].strip().replace(" ", "_"), utype=f["utype"], service=f["service"],
        type=f["type"], severity=int(f["severity"]), period=STATE["period"], status="Open")); save(); return redirect("/")
@app.post("/status/<tid>")
def status(tid):
    for t in STATE["tickets"]:
        if t["id"] == tid: t["status"] = request.form["status"]
    save(); return redirect("/")
@app.post("/period")
def period(): STATE["period"] = request.form["period"]; save(); return redirect("/")
@app.post("/down/<s>")
def down(s): STATE["down"] = [x for x in STATE["down"] if x != s] if s in STATE["down"] else STATE["down"] + [s]; save(); return redirect("/")
@app.post("/support")
def support(): STATE["support"][request.form["service"]] = request.form["team"]; save(); return redirect("/")
@app.post("/team")
def team():
    t = request.form["team"]; STATE["unavailable"] = [x for x in STATE["unavailable"] if x != t] if t in STATE["unavailable"] else STATE["unavailable"] + [t]
    save(); return redirect("/")
@app.post("/reset")
def reset():
    STATE.update(tickets=[], support={}, down=[], unavailable=[], period="RegularPeriod"); save(); return redirect("/")
if __name__ == "__main__": app.run(debug=False)
