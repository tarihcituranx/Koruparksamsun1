---
name: oyun-ag-testi
description: Run comprehensive cross-platform gaming network and hardware diagnostics (OS/hardware/Wi-Fi/VPN/proxy check, ISP and IPv6 lookup, CGNAT/NAT STUN check, captive portal/TLS/ICMP/UDP-53/DNS-hijack obstacle detection, live Epic Games server status check, multi-region game server ping with TCP fallback, 30-second stability/spike test, traceroute bottleneck analysis, DNS resolver benchmarking, and auto-updated official Ookla Speedtest CLI with loaded-latency bufferbloat measurement) and export a user-friendly, AI-ready diagnostic report as Markdown (.md) or PDF (.pdf) with scientific plain-language term explanations and a concrete game-by-game real-world forecast (including official Fortnite subregion and latency troubleshooting guidance). Use when the user asks to test gaming internet performance, diagnose high ping, lag, spikes, jitter, bufferbloat, CGNAT, packet loss, DNS speed, ISP peering, Fortnite ping issues, or cafe/school network blocks, or asks to generate a shareable MD/PDF network diagnostic report.
---
# oyun-ag-testi

Run a complete end-to-end gaming network diagnostic, explain every technical metric in clear scientific plain language, tell the user concretely what works well and what issues they will face in specific games or daily tasks, and export a structured report in Markdown (`.md`) and/or PDF (`.pdf`).

## Language & Communication Rules

- **Match the user's language**: Write all chat explanations, scientific term definitions, real-world game forecasts, and exported `.md` / `.pdf` reports in the user's conversation language (for example, Turkish if the user writes in Turkish, English if in English, German if in German). Keep technical identifiers (IPs, hostnames, RFC numbers, protocol names, and reference URLs) unchanged.
- **No jargon without explanation**: Whenever a technical term appears in the findings (Ping/RTT, Jitter, Packet Loss, Bufferbloat, CGNAT/NAT, DNS Hijacking, Traceroute Hop, IPv6), explain what it physically means in 1-2 clear, scientifically accurate sentences so a non-technical user understands the cause, not just the number.
- **Concrete, context-aware verdict**: Never end with generic advice like "your internet is okay". State explicitly what the user can do smoothly on this connection and what exact symptoms they will experience in specific game genres or household scenarios.

## Privacy & Grounding Rules

- Never fabricate ping, speed, bufferbloat, CGNAT, DNS, traceroute, server status, or hardware numbers. If a step cannot run (missing tool, offline sandbox, blocked port), state what could not be measured and why.
- Offer or apply public IP masking (`xxx.xxx.xxx.xxx`) before saving a shareable `.md` or `.pdf` report if the user plans to post it publicly.
- Keep all diagnostic data local; do not upload reports to third-party paste services.

## Pre-Test Advisory: VPN, Proxy & DPI-Bypass Tools

Always check for and clearly inform the user about active VPNs, proxy clients, or DPI-bypass tools (such as **Hiddify**, sing-box, V2Ray/Xray, Clash, Cloudflare WARP, WireGuard, OpenVPN, Tailscale, GoodbyeDPI, or Zapret) because they can make results misleading:

- **Full-tunnel / TUN mode** (Hiddify TUN, WARP, WireGuard, OpenVPN): Routes all traffic through the VPN exit. ISP/geolocation, Speedtest server selection, DNS, CGNAT, ping, and traceroute will measure the VPN server rather than the user's real home line (and some virtual TUN adapters intercept ICMP replies locally with artificially low 0-1 ms ping).
- **System Proxy mode** (HTTP/SOCKS5 proxy such as Hiddify/Clash/V2Ray without TUN): Causes **split/contradictory results** because HTTP/HTTPS checks (like ISP lookup) go through the proxy while raw ICMP ping, UDP 53 DNS, STUN, and traceroute bypass the proxy and use the real ISP.
- **DPI-bypass tools** (GoodbyeDPI, Zapret, ByeDPI): Modify TCP/TLS packet framing or local DNS behavior and can affect HTTPS/TLS or Speedtest checks.
- **User guidance**: Advise the user to temporarily disable VPN/proxy/DPI-bypass tools if they want a true baseline of their ISP/home connection. If they intentionally want to test gaming performance *through* a VPN, keep it on and explicitly label the report as a VPN-routed test.

## Workflow

Execute the steps in order. For a quick check, run Steps 1-4 and 7-11; for a full diagnostic, run all steps.

### 1. System, Hardware, Connection Type & VPN/Proxy Check

Collect host context using native OS tools (no extra packages required):

- OS name, version, and architecture (Windows, macOS, Linux, FreeBSD).
- CPU model/cores, total RAM, GPU model, and active network interface type (`Wi-Fi` vs `Ethernet`).
- Check for active VPN/tunnel adapters (`tun`, `tap`, `wg`, `wintun`, `sing-box`, `tailscale`, `utun`, `ppp`, `CloudflareWARP`) and active system/environment proxy variables (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, OS proxy settings). If detected, prominently display the VPN/Proxy Advisory in the report.
- If the active connection is `Wi-Fi`, flag it immediately as a primary suspect for jitter and periodic lag spikes.

### 2. ISP, Geolocation, IPv6 & System DNS

Identify external routing and local resolver configuration:

- Query `https://ipinfo.io/json` (fallback: `http://ip-api.com/json/?fields=query,isp,as,city,country,lat,lon`) for public IPv4, ISP/ASN, city/country, and approximate coordinates.
- Check IPv6 reachability (for example, connecting to `2606:4700:4700::1111` or `https://api6.ipify.org`). Note whether the connection is IPv4-only or Dual-Stack (IPv4 + IPv6).
- Read active system DNS servers (`/etc/resolv.conf`, `/run/systemd/resolve/resolv.conf` if stub `127.0.0.53`, or `nslookup` on Windows).

### 3. Network Obstacle & CGNAT / NAT Detection

Check restrictions and address translation behavior:

- **Captive Portal**: Send HTTP GET to `http://connectivitycheck.gstatic.com/generate_204`. Status `204` means open HTTP; redirects or other status codes indicate a login portal.
- **HTTPS / TLS**: Request `https://www.cloudflare.com/cdn-cgi/trace`. Flag certificate errors as possible TLS inspection or missing root certificates.
- **ICMP Ping**: Test ping to `1.1.1.1`. If blocked, note that game server tests fall back to TCP 443.
- **External UDP 53 DNS & DNS Hijacking**: Query `example.com` via UDP 53 against `1.1.1.1`, `8.8.8.8`, and `9.9.9.9`. If reachable, probe reserved documentation IP `192.0.2.53`; a reply indicates transparent DNS hijacking by the network.
- **Game Service TCP 443**: Test TCP 443 connectivity to `www.epicgames.com` and `www.riotgames.com`.
- **CGNAT / NAT Check**: Send a lightweight STUN Binding Request over UDP to `stun.l.google.com:19302` (or inspect early traceroute hops for RFC 6598 `100.64.0.0/10` addresses). If `100.64.0.0/10` appears on the ISP side or the router WAN IP differs from the public IP, flag likely CGNAT / Double NAT.

### 4. Game Server Ping Benchmark

Measure latency and packet loss across key game and anycast targets:

- Send 5 ICMP ping packets per target (`-n 5 -w 2000` on Windows, `-n -c 5 -W 2` on Linux, `-n -c 5 -W 2000` on macOS/FreeBSD). Fall back to 5 TCP 443 timings if ICMP is blocked and mark with `[TCP]`.
- Optional smart distance filter (default `4500 km` from user coordinates) skips distant continents while never skipping anycast/locationless targets.
- Baseline targets (prefer live JSON target list if available):
  - Anycast DNS: Cloudflare (`one.one.one.one`), Google (`dns.google`), AdGuard (`unfiltered.adguard-dns.com`), NextDNS (`dns1.nextdns.io`).
  - Turkey / Istanbul: Riot (`104.160.143.212`), FACEIT (`5.188.190.149`), FIFA (`83.119.128.86`).
  - Europe / Global: Valve Frankfurt (`155.133.226.72`), Valve Vienna (`146.66.155.70`), eFootball Frankfurt (`34.159.137.177`), Epic DE (`ping-de.ds.on.epicgames.com`), Epic FR (`ping-fr.ds.on.epicgames.com`), Epic GB (`ping-gb.ds.on.epicgames.com`), Valorant Riot Direct (`162.249.79.1`), Valorant Vivox (`74.201.103.25`), Fortnite General (`3.66.90.29`), PUBG PC (`51.10.9.124`), PUBG Mobile (`162.62.70.178`), ETS2 TruckersMP (`51.210.228.169`).
- Quality thresholds:
  - `loss >= 50%`: `Poor (High Loss)`
  - `min < 40 ms`: `Very Good`
  - `40 <= min < 80 ms`: `Good`
  - `80 <= min < 130 ms`: `Fair`
  - `min >= 130 ms`: `Weak`
  - Append `Unstable` if `avg - min > 40 ms` or `loss > 0%`.

### 5. 30-Second Stability & Spike Test

Catch periodic lag spikes and micro-dropouts that 5-packet pings miss:

- Send 25-50 consecutive pings (Epic Games recommends 50 packets for Fortnite endpoints) to the fastest reliable game or anycast target.
- Report Min, Average, p95, Max, Jitter (mean absolute difference between consecutive samples), Packet Loss (%), and Spike Count (samples exceeding `min + 30 ms`).
- Note that packet loss should be `0%`; anything consistently above `~1%` causes noticeable in-game disruption even when average ping is low.

### 6. Route Analysis (Traceroute)

Trace the path to the user-selected target or the most relevant high-latency game server:

- Run `tracert -d -h 20 -w 1000 <host>` (Windows) or `traceroute -n -m 20 -w 1 -q 1 <host>` (Unix/macOS).
- Check the first responding private-IP hop (`10.x`, `172.16-31.x`, `192.168.x`): latency above `20 ms` points to local Wi-Fi, LAN congestion, or router queueing.
- Check for RFC 6598 (`100.64.0.0/10`) hops confirming ISP CGNAT.
- Identify the largest hop-to-hop latency jump to locate peering or internet exchange point (IXP) congestion.

### 7. DNS Resolver Comparison

Compare active system DNS against public resolvers:

- Resolvers: System DNS, Cloudflare (`1.1.1.1`, `1.0.0.1`), Google (`8.8.8.8`, `8.8.4.4`), Quad9 (`9.9.9.9`), OpenDNS (`208.67.222.222`), AdGuard (`94.140.14.14`).
- Query `epicgames.com`, `riotgames.com`, and `speedtest.net` twice each over UDP 53 (2s timeout).
- Report average ms, best ms, failure ratio (`X/6`), and identify the fastest reliable resolver.

### 8. Bandwidth, Jitter & Bufferbloat Test (Auto-Updated Official Ookla Speedtest CLI)

Always use the official Ookla Speedtest CLI (never unofficial Python `speedtest-cli` wrappers), checking for the latest release and installing safely into a user-scoped directory:

- **Version Check & Auto-Update**:
  - Check the official Ookla CLI release page (`https://www.speedtest.net/apps/cli`) over HTTPS to find the latest official version and matching OS/architecture archive URL under `https://install.speedtest.net/app/cli/` (Windows `win64.zip`, macOS `macosx-universal.tgz`, Linux `x86_64`/`aarch64`/`armhf`/`i386`).
  - If an existing `speedtest` / `speedtest.exe` is found, run `--version` to confirm it contains `Ookla` and compare its version against the latest official release. Update it if a newer official version is available.
- **Secure User-Scoped Installation (No Admin Rights Required)**:
  - Install portable binaries only into a private, user-owned folder rather than `/tmp`, Desktop, or system directories:
    - Windows: `%LOCALAPPDATA%\oyun-ag-testi\bin\speedtest.exe` (fallback: `%USERPROFILE%\.oyun_ag_test\bin\speedtest.exe`).
    - macOS / Linux / FreeBSD: `~/.local/share/oyun-ag-testi/bin/speedtest` (directory mode `0700`, binary mode `0755`).
  - Download only over HTTPS from official Ookla domains (`install.speedtest.net` / `www.speedtest.net`) or official OS package managers (`winget install Ookla.Speedtest.CLI`, `brew install teamookla/speedtest/speedtest`).
  - Validate archive member paths before extraction to prevent path traversal (`..` / Zip Slip), extract only the expected `speedtest` / `speedtest.exe` executable, delete the temporary archive immediately, and verify `--version` reports `Ookla` before executing.
- **Execution & Bufferbloat Grading**:
  - Run `speedtest --accept-license --accept-gdpr -f json -p no`.
  - Extract Download (Mbps), Upload (Mbps), Idle Latency (ms), Jitter (ms), Packet Loss (%), ISP, Test Server, Result URL, **Download Loaded Latency** (`download.latency.iqm`), and **Upload Loaded Latency** (`upload.latency.iqm`).
  - Grade **Bufferbloat** using the worst loaded latency delta (`max(dl_iqm, ul_iqm) - idle_ping`):
    - `< 20 ms` increase: `Low / Minimal Bufferbloat (Grade A)`
    - `20-60 ms` increase: `Moderate Bufferbloat (Grade B/C)`
    - `> 60 ms` increase: `Severe Bufferbloat (Grade D/F)`
  - Emphasize that **uploads are usually the most disruptive** on home connections because upload bandwidth is typically much smaller than download bandwidth.

### 9. Live Game Service Status & Fortnite-Specific Reference

Before blaming the user's home line for Epic Games / Fortnite issues, verify live service health and apply official guidance:

- **Live Epic Games Status API**: Query `https://status.epicgames.com/api/v2/status.json` (JSON fields: `status.indicator` such as `none`, `minor`, `major`, `critical` and `status.description` such as `All Systems Operational`, plus `page.updated_at`). If `indicator != "none"`, also query `https://status.epicgames.com/api/v2/summary.json` to identify affected components (Fortnite Matchmaking, Login, Voice Chat, etc.) and immediately tell the user whether the issue is on Epic's side rather than their ISP.
- **Official Fortnite Troubleshooting Reference**: Cite `https://www.epicgames.com/help/fortnite-battle-royale-c-34254770/technical-support-c-38015632/fortnite-latency-and-ping-troubleshooting-a22355516`.
- **Subregion variance**: Explain that a single Matchmaking Region (such as Europe: Germany, UK, France; or Middle East: Bahrain, Mumbai, Israel) spans multiple Subregions and datacenters, so ping can vary slightly between matches and modes (Zero Build, Reload, Ranked, Creative).
- **In-game and launcher optimizations**:
  - Set **Subregion Preference** (`Settings > Game > Language and Region`) to target the lowest-ping Subregion (note the trade-off: longer queue times).
  - On PC, enable **Epic Quality Assets** and pre-download **High Resolution Textures** in Epic Games Launcher (`Fortnite > Options`) so gameplay terrain/objects do not stream over the network mid-match (cosmetics still stream on demand).
  - Enable **Net Debug Stat** (`Settings > Game UI > HUD`) to compare live in-match ping and packet loss against external ping tests.
- **Router & ISP escalation**: Recommend enabling router **QoS / Smart Queue / Gaming Mode** and testing 5 GHz vs 2.4 GHz if stuck on Wi-Fi. When escalating to an ISP, remind the user to share the tested endpoint, results, and exact Fortnite mode, and explicitly mention that the ping test uses **ICMP** while Fortnite gameplay runs over **UDP**.

### 10. Scientific Plain-Language Glossary (Only for Relevant Metrics)

Include a short, clear glossary explaining the technical terms present in the user's report so they understand what each number physically means:

- **Ping (RTT - Round-Trip Time)**: Time in milliseconds for a data packet to travel from the device to the game server and back; lower means faster hit registration and response.
- **Jitter**: Variation in arrival time between consecutive packets; even with low average ping, high jitter causes stuttering and inconsistent movement.
- **Packet Loss**: Percentage of packets that never reach their destination; consistently exceeding ~1% causes rubberbanding, missed shots, and voice cutouts even at low ping.
- **Bufferbloat (Loaded Latency)**: Latency spike caused by oversized queues inside a modem/router when the line is busy (especially uploads, downloads, or 4K streams).
- **CGNAT / Double NAT**: ISP-level IPv4 address sharing where multiple households share one public IP; usually fine for dedicated-server games, but can cause Strict NAT, party-join errors, or P2P disconnects.
- **DNS & DNS Hijacking**: Translating domain names into IP addresses; hijacking occurs when a network silently intercepts external DNS requests and redirects them to its own resolver.

### 11. Real-World Usage & Game-by-Game Forecast

Translate raw metrics into concrete everyday expectations tailored strictly to the measured numbers:

- **What you can do smoothly on this network**: Specify concrete activities supported by the measured bandwidth, ping, and stability (for example: competitive FPS on local/EU servers, 4K streaming, Discord voice, live streaming bitrate capacity, cloud backups).
- **What issues you will likely face (and in which games/scenarios)**: Map each detected weakness to real symptoms (for example: high upload/download bufferbloat causing sudden ping spikes in Valorant/CS2/Fortnite whenever another device uploads or downloads; CGNAT causing Strict NAT or lobby/invite issues in P2P games like GTA Online, FIFA/EA FC, or CoD; Wi-Fi spikes causing brief freezes every 20-30s; match-to-match Fortnite ping shifts across EU/ME subregions; blocked UDP/ports on school/dorm networks breaking matchmaking or voice chat; active Epic Games outage causing disconnects regardless of a healthy home line).
- **Priority Fixes**: Give 2-4 ranked, realistic steps tied directly to the measurements (Ethernet cable, fastest measured DNS, router QoS/SQM for bufferbloat, Fortnite Subregion/asset pre-download tweaks, disabling forgotten VPN/proxy, or contacting ISP with ICMP-vs-UDP evidence).

### 12. Export Report (Markdown and/or PDF)

Deliver the report in the user's language in the requested format:

- **Markdown (`.md`)** - default format, structured so any AI assistant, gamer, or ISP support agent can read it cleanly:
  1. `# <Localized Report Title>` (Timestamp, OS, Connection Type, VPN/Proxy/IPv6 status, Overall Verdict)
  2. `## 1. Executive Summary & Real-World Forecast` (Key metrics table, VPN/Proxy notice if relevant, Live Epic Games status, What Works Smoothly, Expected Issues by Game/Scenario, Priority Fixes)
  3. `## 2. Plain-Language Metric Guide` (Concise scientific explanations of the metrics in the report)
  4. `## 3. System, Hardware, ISP & Connectivity` (Hardware, Wi-Fi/Ethernet, VPN/Proxy, IPv6, CGNAT/NAT, ISP, Location, Public IP [masked if requested], System DNS)
  5. `## 4. Network Obstacle Detection` (Check | Status | Detail)
  6. `## 5. Game Server Ping Benchmark` (Sorted by Min ms: Target | Host | Distance | Avg | Min | Max | Loss | Quality)
  7. `## 6. 30-Second Stability & Spike Analysis` (Min | Avg | p95 | Max | Jitter | Loss | Spikes + interpretation)
  8. `## 7. Route Analysis (Traceroute)` (Hop table + local-hop, CGNAT, and max-jump interpretation)
  9. `## 8. DNS Resolver Comparison` (Resolver | IP | Avg | Best | Failed + fastest recommendation)
  10. `## 9. Speedtest & Bufferbloat (Ookla)` (CLI version, Download, Upload, Idle Ping, Download/Upload Loaded Latency, Bufferbloat Grade, Jitter, Loss, Server, Result Link)
  11. `## 10. Live Service Status, Game-Specific Notes & References` (Epic Games live status API result, official Fortnite troubleshooting link, and Subregion/UDP notes)
- **PDF (`.pdf`)** - when requested (or alongside `.md`):
  - Render to a clean, print-ready PDF via HTML+CSS (WeasyPrint, wkhtmltopdf, headless Chromium) or ReportLab with summary cards, color-coded status badges, readable tables, monospace IPs/hops, and clean page breaks (`break-inside: avoid`).

## Gotchas

- **VPN, Proxy, and DPI-bypass distortion**: Hiddify, WARP, Clash, V2Ray, WireGuard, OpenVPN, and GoodbyeDPI/Zapret can either route all tests through a remote server (TUN mode) or create split results where HTTP uses the proxy while ICMP/UDP/traceroute use the direct ISP (System Proxy mode). Always surface this warning clearly.
- **ICMP or TCP 443 failure does not prove a game is blocked**: Many game servers ignore ICMP ping or do not listen on TCP 443 while real gameplay uses UDP. Likewise, a clean ICMP test does not guarantee zero UDP routing issues on the ISP path.
- **Single-probe traceroute caveats**: Routers often deprioritize ICMP TTL-exceeded replies. A high intermediate hop is only a true bottleneck if all subsequent hops stay high.
- **DNS hijacking skews DNS benchmarks**: If the `192.0.2.53` probe responds, warn that the DNS table may reflect the local router/ISP proxy instead of Cloudflare or Google.
- **Unofficial speedtest binaries**: Always verify `--version` contains `Ookla`; Python `speedtest-cli` returns incompatible JSON and lacks loaded-latency (bufferbloat) fields.