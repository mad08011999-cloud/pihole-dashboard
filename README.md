# Pi-hole dashboard

Live, read-only stats from the home Pi-hole (Raspberry Pi), published with GitHub Pages:
https://mad08011999-cloud.github.io/pihole-dashboard/

How it works
- `pi/collect.py` runs on the Pi every 10 minutes (user crontab, no sudo). It reads the local Pi-hole v6 API on `127.0.0.1:8081` and writes `stats.json` with aggregate counts only: totals, blocked %, blocklist size, top blocked (ad/tracker) domains, and query history.
- `pi/publish.sh` commits `stats.json` and pushes it here with a deploy key that can only write to this repo.
- No client IPs, device names, allowed/browsed domains, or passwords are ever published. The Pi-hole admin page stays on the home network.

# CPU temperature dashboard

Sibling page with live, read-only CPU temperature, per-core load, clock frequency and throttling flags:
https://mad08011999-cloud.github.io/pihole-dashboard/temp/

The Pi records a sample every minute and this publisher includes `temp/stats.json` in the same 10-minute push.

# Analytics dashboards

Sibling pages for CPU temperature, data usage and estimated electricity, in the same style:

- https://mad08011999-cloud.github.io/pihole-dashboard/analytics/
- https://mad08011999-cloud.github.io/pihole-dashboard/temp/
- https://mad08011999-cloud.github.io/pihole-dashboard/usage/
- https://mad08011999-cloud.github.io/pihole-dashboard/power/

The Pi records a sample every minute; this publisher includes `analytics/stats.json` in the same 10-minute push.

# Storage dashboard

Sibling page with used vs available space on the mergerfs pool and its two drives:
https://mad08011999-cloud.github.io/pihole-dashboard/storage/
