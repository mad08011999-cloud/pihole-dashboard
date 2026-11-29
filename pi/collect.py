#!/usr/bin/env python3
"""Pi-hole public stats collector (runs on the Pi as poojith8, no sudo).

Reads summary stats from the LOCAL Pi-hole v6 API (http://127.0.0.1:8081/api),
then writes a sanitized stats.json: aggregate counts, blocked ad/tracker domains,
query history. It never includes client IPs/names, permitted (browsed) domains,
or anything secret. The admin password is read from ~/pihole/.webpass and never
leaves the Pi.
"""
import json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

API = os.environ.get("PIHOLE_API", "http://127.0.0.1:8081/api")
PWFILE = os.path.expanduser(os.environ.get("PIHOLE_PWFILE", "~/pihole/.webpass"))
OUT = sys.argv[1] if len(sys.argv) > 1 else "stats.json"

def req(path, data=None, sid=None, method=None):
    h = {"Content-Type": "application/json", "Accept": "application/json"}
    if sid:
        h["X-FTL-SID"] = sid
    r = urllib.request.Request(API + path, data=json.dumps(data).encode() if data is not None else None,
                               headers=h, method=method)
    with urllib.request.urlopen(r, timeout=20) as f:
        body = f.read()
        return json.loads(body) if body else {}

def safe(fn, default=None):
    try:
        return fn()
    except Exception as e:  # keep going with partial data
        print(f"warn: {e}", file=sys.stderr)
        return default

BLOCKED_STATUSES = {"GRAVITY", "REGEX", "DENYLIST", "EXTERNAL_BLOCKED_IP", "EXTERNAL_BLOCKED_NULL",
                    "EXTERNAL_BLOCKED_NXRA", "GRAVITY_CNAME", "REGEX_CNAME", "DENYLIST_CNAME",
                    "SPECIAL_DOMAIN", "EXTERNAL_BLOCKED_EDE15"}

def main():
    pw = open(PWFILE).read().strip()
    auth = req("/auth", {"password": pw})
    sid = auth["session"]["sid"]
    try:
        s = req("/stats/summary", sid=sid)
        top = safe(lambda: req("/stats/top_domains?blocked=true&count=15", sid=sid), {})
        hist = safe(lambda: req("/history", sid=sid), {})
        ups = safe(lambda: req("/stats/upstreams", sid=sid), {})
        ver = safe(lambda: req("/info/version", sid=sid), {})
        ftl = safe(lambda: req("/info/ftl", sid=sid), {})
        blk = safe(lambda: req("/dns/blocking", sid=sid), {})
        now = int(time.time())
        # last 7 days (calendar days, Pacific) + 30-day totals from the long-term database
        tz = timezone(timedelta(hours=-8))
        daily = []
        midnight = datetime.fromtimestamp(now, tz).replace(hour=0, minute=0, second=0, microsecond=0)
        for i in range(6, -1, -1):
            start = midnight - timedelta(days=i)
            a, b = int(start.timestamp()), min(int((start + timedelta(days=1)).timestamp()), now)
            r = safe(lambda: req(f"/stats/database/summary?from={a}&until={b}", sid=sid), None)
            if r:
                daily.append({"date": start.strftime("%Y-%m-%d"), "total": r.get("sum_queries", 0),
                              "blocked": r.get("sum_blocked", 0)})
        m = safe(lambda: req(f"/stats/database/summary?from={now - 30*86400}&until={now}", sid=sid), {}) or {}
        month = {"total": m.get("sum_queries", 0), "blocked": m.get("sum_blocked", 0),
                 "percent_blocked": round(float(m.get("percent_blocked", 0) or 0), 2)}
    finally:
        safe(lambda: req("/auth", sid=sid, method="DELETE"))

    q = s.get("queries", {})
    status = q.get("status", {})
    blocked_by = {k.lower(): v for k, v in status.items() if k in BLOCKED_STATUSES and v}
    up_list = []
    for u in (ups or {}).get("upstreams", []):
        name = u.get("name") or u.get("ip") or "?"
        if u.get("ip") in ("blocklist", "cache"):
            name = u["ip"]
        up_list.append({"name": name, "count": u.get("count", 0)})
    v = (ver or {}).get("version", {})
    vget = lambda k: (v.get(k, {}).get("local") or {}).get("version")
    out = {
        "schema": 1,
        "generated": now,
        "summary": {
            "total": q.get("total", 0),
            "blocked": q.get("blocked", 0),
            "percent_blocked": round(float(q.get("percent_blocked", 0) or 0), 2),
            "unique_domains": q.get("unique_domains", 0),
            "forwarded": q.get("forwarded", 0),
            "cached": q.get("cached", 0),
            "queries_per_sec": round(float(q.get("frequency", 0) or 0), 3),
        },
        "gravity": s.get("gravity", {}),
        "blocking": (blk or {}).get("blocking"),
        "query_types": {k: v for k, v in q.get("types", {}).items() if v},
        "blocked_by": blocked_by,
        "top_blocked": [{"domain": d["domain"], "count": d["count"]} for d in (top or {}).get("domains", [])],
        "upstreams": up_list,
        "history": [{"t": h["timestamp"], "total": h.get("total", 0), "blocked": h.get("blocked", 0),
                     "cached": h.get("cached", 0), "forwarded": h.get("forwarded", 0)}
                    for h in (hist or {}).get("history", [])],
        "daily": daily,
        "last_30_days": month,
        "versions": {"core": vget("core"), "web": vget("web"), "ftl": vget("ftl")},
        "ftl_uptime_s": None,
    }
    up = ((ftl or {}).get("ftl") or {}).get("uptime")
    if isinstance(up, (int, float)):
        out["ftl_uptime_s"] = int(up / 1000)  # API reports milliseconds
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    os.replace(tmp, OUT)

if __name__ == "__main__":
    main()
