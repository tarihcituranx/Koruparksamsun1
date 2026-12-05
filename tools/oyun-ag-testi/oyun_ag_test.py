#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Oyun Ağ Testi - Windows / macOS / Linux / FreeBSD
  * İşletim sistemini tespit eder
  * Ookla Speedtest CLI (resmi) kurar (portable, yönetici yetkisi gerekmez)
  * Oyun sunucularına ping, DNS sunucu karşılaştırması, ISS tespiti, hız testi
Sadece Python 3.8+ ve tkinter gerekir (ek paket yok).
"""
import os, sys, platform, shutil, subprocess, socket, struct, random, time
import base64, unicodedata
import json, re, threading, queue, tarfile, zipfile, stat, urllib.request
import http.client, ssl, ipaddress
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk, messagebox

# ----------------------------------------------------------------- AYARLAR
# (ad, adres, enlem, boylam)
# enlem=None -> konum belirsiz / anycast: akıllı filtre bunları ASLA atlamaz
IST = (41.01, 28.98)
FRA = (50.11, 8.68)
DEFAULT_PING_TARGETS = [
    # --- DNS / ağ servisleri (anycast)
    ("DNS - Cloudflare", "one.one.one.one", None, None),
    ("DNS - Google", "dns.google", None, None),
    ("DNS - AdGuard", "unfiltered.adguard-dns.com", None, None),
    ("DNS - NextDNS", "dns1.nextdns.io", None, None),
    # --- Türkiye / İstanbul
    ("FIFA - İstanbul", "83.119.128.86", *IST),
    ("FACEIT - İstanbul", "5.188.190.149", *IST),
    ("Riot - İstanbul", "104.160.143.212", *IST),
    # --- Çeşitli oyunlar
    ("Valve - Frankfurt", "155.133.226.72", *FRA),
    ("Valve - Viyana", "146.66.155.70", 48.21, 16.37),
    ("eFootball - Frankfurt", "34.159.137.177", *FRA),
    ("Fortnite - Genel", "3.66.90.29", None, None),
    ("Euro Truck Simulator 2 (TMP)", "51.210.228.169", None, None),
    ("PUBG Mobile", "162.62.70.178", None, None),
    ("PUBG PC", "51.10.9.124", None, None),
    ("Valorant - Oyun içi (Riot Direct)", "162.249.79.1", None, None),
    ("Valorant - Sesli sohbet (Vivox)", "74.201.103.25", None, None),
    # --- Fortnite / Epic: Avrupa
    ("Epic - Birleşik Krallık", "ping-gb.ds.on.epicgames.com", 51.51, -0.13),
    ("Epic - Fransa", "ping-fr.ds.on.epicgames.com", 48.86, 2.35),
    ("Epic - Almanya", "ping-de.ds.on.epicgames.com", *FRA),
    # --- Epic: Ortadoğu
    ("Epic - İsrail", "ping-il.ds.on.epicgames.com", 32.08, 34.78),
    ("Epic - Bahreyn", "ping-bah.ds.on.epicgames.com", 26.23, 50.59),
    ("Epic - Mumbai", "ping-mum.ds.on.epicgames.com", 19.08, 72.88),
    # --- Epic: Kuzey Amerika
    ("Epic - Virginia", "ping-va.ds.on.epicgames.com", 39.04, -77.49),
    ("Epic - Ohio", "ping-oh.ds.on.epicgames.com", 39.96, -83.00),
    ("Epic - Iowa", "ping-ia.ds.on.epicgames.com", 41.26, -95.86),
    ("Epic - Teksas", "ping-tx.ds.on.epicgames.com", 32.78, -96.80),
    ("Epic - Meksika", "ping-mx.ds.on.epicgames.com", 20.59, -100.39),
    ("Epic - Oregon", "ping-or.ds.on.epicgames.com", 45.60, -121.18),
    ("Epic - Kuzey Kaliforniya", "ping-ncal.ds.on.epicgames.com", 37.39, -122.08),
    # --- Epic: diğer
    ("Epic - São Paulo", "ping-sao.ds.on.epicgames.com", -23.55, -46.63),
    ("Epic - Tokyo", "ping-tok.ds.on.epicgames.com", 35.68, 139.69),
    ("Epic - Sidney", "ping-syd.ds.on.epicgames.com", -33.87, 151.21),
]
SMART_LIMIT_KM = 4500   # bu mesafeden uzak (konumu bilinen) hedefler akıllı filtrede atlanır
PING_COUNT = 5

DNS_SERVERS = [
    ("Cloudflare", "1.1.1.1"), ("Cloudflare 2", "1.0.0.1"),
    ("Google", "8.8.8.8"), ("Google 2", "8.8.4.4"),
    ("Quad9", "9.9.9.9"), ("OpenDNS", "208.67.222.222"),
    ("AdGuard", "94.140.14.14"),
]
DNS_TEST_DOMAINS = ["epicgames.com", "riotgames.com", "speedtest.net"]

PING_DATA_URL = "https://raw.githubusercontent.com/tarihcituranx/Koruparksamsun1/main/tools/oyun-ag-testi/data/ping_targets.json"
LOGO_MANIFEST_URL = "https://raw.githubusercontent.com/tarihcituranx/Koruparksamsun1/main/tools/oyun-ag-testi/data/logo_manifest.json"
LOGO_DATA_BASE_URL = "https://raw.githubusercontent.com/tarihcituranx/Koruparksamsun1/main/tools/oyun-ag-testi/data"

ST_VERSION = "1.2.0"
ST_BASE = "https://install.speedtest.net/app/cli/"
APP_DIR = Path.home() / ".oyun_ag_test"
BIN_DIR = APP_DIR / "bin"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

# Resmi paket yöneticisi komutları (portable kurulum yerine istenirse)
PKG_COMMANDS = {
    "macos": "brew tap teamookla/speedtest\nbrew update\n"
             "brew install speedtest --force",
    "debian": "sudo apt-get install curl\n"
              "curl -s https://packagecloud.io/install/repositories/ookla/speedtest-cli/script.deb.sh | sudo bash\n"
              "sudo apt-get install speedtest",
    "rpm": "curl -s https://packagecloud.io/install/repositories/ookla/speedtest-cli/script.rpm.sh | sudo bash\n"
           "sudo yum install speedtest",
    "freebsd": "sudo pkg update && sudo pkg install -g libidn2 ca_root_nss\n"
               "# FreeBSD 12:\nsudo pkg add \"" + ST_BASE + "ookla-speedtest-1.2.0-freebsd12-x86_64.pkg\"\n"
               "# FreeBSD 13:\nsudo pkg add \"" + ST_BASE + "ookla-speedtest-1.2.0-freebsd13-x86_64.pkg\"",
    "windows": "winget install Ookla.Speedtest.CLI",
    "linux": "# Dağıtımına uygun paket yöneticisini kullan veya portable kurulumu seç.",
}


# ------------------------------------------------------------- SİSTEM BİLGİSİ
def detect_os():
    s = platform.system()
    arch = platform.machine().lower()
    d = {"system": s, "arch": arch, "family": "linux", "pretty": s}
    if s == "Windows":
        d.update(family="windows", pretty="Windows " + platform.release())
    elif s == "Darwin":
        d.update(family="macos", pretty="macOS " + platform.mac_ver()[0])
    elif s == "FreeBSD":
        d.update(family="freebsd", pretty="FreeBSD " + platform.release())
    elif s == "Linux":
        osr = {}
        try:
            for line in open("/etc/os-release", encoding="utf-8"):
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    osr[k] = v.strip('"')
        except OSError:
            pass
        ids = (osr.get("ID", "") + " " + osr.get("ID_LIKE", "")).lower()
        d["pretty"] = osr.get("PRETTY_NAME", "Linux")
        if any(x in ids for x in ("debian", "ubuntu", "mint")):
            d["family"] = "debian"
        elif any(x in ids for x in ("rhel", "fedora", "centos", "rocky", "alma")):
            d["family"] = "rpm"
    return d


def portable_url(osinfo):
    f, a = osinfo["family"], osinfo["arch"]
    v = ST_VERSION
    if f == "windows":
        return f"{ST_BASE}ookla-speedtest-{v}-win64.zip"
    if f == "macos":
        return f"{ST_BASE}ookla-speedtest-{v}-macosx-universal.tgz"
    if f in ("debian", "rpm", "linux"):
        if a in ("x86_64", "amd64"):
            arch = "x86_64"
        elif a in ("aarch64", "arm64"):
            arch = "aarch64"
        elif a.startswith("armv"):
            arch = "armhf"
        elif a in ("i386", "i686"):
            arch = "i386"
        else:
            return None
        return f"{ST_BASE}ookla-speedtest-{v}-linux-{arch}.tgz"
    return None  # FreeBSD: sadece .pkg


def http_get(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "oyun-ag-testi/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _valid_ping_host(host):
    if not host or host.startswith("-") or len(host) > 253:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return bool(re.fullmatch(r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)*[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", host))


def load_ping_targets():
    """GitHub list is primary; validated built-in list is used if offline/invalid."""
    try:
        raw = http_get(PING_DATA_URL, timeout=8)
        if len(raw) > 128 * 1024:
            raise ValueError("sunucu listesi 128 KB sınırını aşıyor")
        obj = json.loads(raw.decode("utf-8"))
        entries = obj.get("targets") if obj.get("schema_version") == 1 else None
        if not isinstance(entries, list) or not entries or len(entries) > 100:
            raise ValueError("sunucu listesi biçimi geçersiz")
        parsed, seen = [], set()
        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("hedef kaydı nesne değil")
            name, host = item.get("name"), item.get("host")
            if not isinstance(name, str) or not name.strip() or len(name) > 100:
                raise ValueError("hedef adı geçersiz")
            if not isinstance(host, str) or not _valid_ping_host(host):
                raise ValueError(f"hedef adresi geçersiz: {host}")
            if host in seen:
                raise ValueError(f"yinelenen hedef: {host}")
            seen.add(host)
            lat, lon = item.get("lat"), item.get("lon")
            if (lat is None) != (lon is None):
                raise ValueError(f"koordinat çifti eksik: {host}")
            if lat is not None:
                if isinstance(lat, bool) or isinstance(lon, bool):
                    raise ValueError(f"koordinat geçersiz: {host}")
                lat, lon = float(lat), float(lon)
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError(f"koordinat aralık dışı: {host}")
            parsed.append((name.strip(), host, lat, lon))
        return parsed, "GitHub", None
    except Exception as e:
        return list(DEFAULT_PING_TARGETS), "yerleşik yedek", f"GitHub listesi alınamadı: {type(e).__name__}: {e}"


def _norm_isp(value):
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "", value.lower())


_LOGO_MANIFEST_CACHE = None
_LOGO_MANIFEST_CACHE_AT = 0.0


def fetch_isp_logo(isp):
    """Download only the matched PNG and keep it in memory; never write logo files locally."""
    global _LOGO_MANIFEST_CACHE, _LOGO_MANIFEST_CACHE_AT
    now = time.monotonic()
    if _LOGO_MANIFEST_CACHE is None or now - _LOGO_MANIFEST_CACHE_AT > 3600:
        raw = http_get(LOGO_MANIFEST_URL, timeout=8)
        if len(raw) > 128 * 1024:
            raise ValueError("logo manifesti 128 KB sınırını aşıyor")
        _LOGO_MANIFEST_CACHE = json.loads(raw.decode("utf-8"))
        _LOGO_MANIFEST_CACHE_AT = now
    needle = _norm_isp(isp)
    matches = []
    for entry in _LOGO_MANIFEST_CACHE.get("logos", []):
        for alias in entry.get("aliases", []):
            key = _norm_isp(alias)
            if key and key in needle:
                matches.append((len(key), entry))
    if not matches:
        return None, "ISS için eşleşen logo yok."
    entry = max(matches, key=lambda x: x[0])[1]
    rel = entry.get("file", "")
    if not isinstance(rel, str) or rel.startswith("/") or ".." in rel.split("/"):
        raise ValueError("logo manifestinde geçersiz dosya yolu")
    payload = http_get(LOGO_DATA_BASE_URL + "/" + rel, timeout=8)
    if len(payload) > 512 * 1024 or not payload.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("logo geçerli PNG değil veya 512 KB sınırını aşıyor")
    return payload, None


def get_isp():
    """Genel IP'den ISS / konum bilgisi."""
    try:
        j = json.loads(http_get("https://ipinfo.io/json"))
        la, lo = (j.get("loc") or ",").split(",")
        return {"ip": j.get("ip", "?"), "isp": j.get("org", "?"),
                "loc": f'{j.get("city", "?")}, {j.get("country", "?")}',
                "lat": float(la) if la else None, "lon": float(lo) if lo else None}
    except Exception:
        pass
    try:
        j = json.loads(http_get("http://ip-api.com/json/?fields=query,isp,as,city,country,lat,lon"))
        return {"ip": j.get("query", "?"), "isp": f'{j.get("as", "")} {j.get("isp", "")}'.strip(),
                "loc": f'{j.get("city", "?")}, {j.get("country", "?")}',
                "lat": j.get("lat"), "lon": j.get("lon")}
    except Exception:
        return None


def get_system_dns():
    out = []
    try:
        for line in open("/etc/resolv.conf", encoding="utf-8"):
            p = line.split()
            if len(p) >= 2 and p[0] == "nameserver" and re.match(r"^\d+\.\d+\.\d+\.\d+$", p[1]):
                out.append(p[1])
    except OSError:
        pass
    if out == ["127.0.0.53"]:  # systemd-resolved stub: gerçek (upstream) DNS'i bul
        try:
            up = []
            for line in open("/run/systemd/resolve/resolv.conf", encoding="utf-8"):
                p = line.split()
                if len(p) >= 2 and p[0] == "nameserver" and re.match(r"^\d+\.\d+\.\d+\.\d+$", p[1]):
                    up.append(p[1])
            out = up or out
        except OSError:
            pass
    if not out:  # Windows ve resolv.conf olmayan sistemler
        try:
            r = subprocess.run(["nslookup", "-type=A", "example.com"], capture_output=True,
                               text=True, timeout=8, creationflags=NO_WINDOW)
            m = re.search(r"Address:\s*(\d+\.\d+\.\d+\.\d+)", r.stdout)
            if m:
                out.append(m.group(1))
        except Exception:
            pass
    return out


# ------------------------------------------------------------------ DONANIM
def _run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           creationflags=NO_WINDOW, errors="replace")
        return r.stdout.strip()
    except Exception:
        return ""


def _gb(b):
    return f"{b / 1024**3:.1f} GB"


def _as_list(x):
    return x if isinstance(x, list) else ([] if x in (None, "") else [x])


def get_hardware(osinfo):
    """Ek paket gerektirmez: sadece işletim sisteminin kendi araçlarını kullanır.
    -> [(etiket, değer), ...]"""
    f = osinfo["family"]
    rows = [("İşletim sistemi", f"{osinfo['pretty']} ({osinfo['arch']})")]
    conn = None
    try:
        if f == "windows":
            ps = ("$c=Get-CimInstance Win32_Processor|select -first 1;"
                  "$s=Get-CimInstance Win32_ComputerSystem;"
                  "$g=@(Get-CimInstance Win32_VideoController|select Name,DriverVersion);"
                  "$d=@(Get-CimInstance Win32_DiskDrive|select Model,Size);"
                  "$n=@(Get-NetAdapter|?{$_.Status -eq 'Up'}|select InterfaceDescription,LinkSpeed,PhysicalMediaType);"
                  "@{cpu=$c.Name;cores=$c.NumberOfCores;threads=$c.NumberOfLogicalProcessors;"
                  "ram=$s.TotalPhysicalMemory;model=\"$($s.Manufacturer) $($s.Model)\";"
                  "gpu=$g;disk=$d;net=$n}|ConvertTo-Json -Depth 4 -Compress")
            j = json.loads(_run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], 40))
            rows.append(("Bilgisayar", j.get("model", "?")))
            rows.append(("İşlemci", f"{str(j.get('cpu', '?')).strip()}  "
                                    f"({j.get('cores')}Ç / {j.get('threads')}T)"))
            rows.append(("RAM", _gb(int(j.get("ram") or 0))))
            for g in _as_list(j.get("gpu")):
                rows.append(("Ekran kartı", f"{g.get('Name')}  (sürücü {g.get('DriverVersion')})"))
            for d in _as_list(j.get("disk")):
                rows.append(("Disk", f"{d.get('Model')}  {_gb(int(d.get('Size') or 0))}"))
            for n in _as_list(j.get("net")):
                kind = "Wi-Fi" if "802.11" in str(n.get("PhysicalMediaType")) else "Ethernet/diğer"
                rows.append(("Ağ kartı", f"{n.get('InterfaceDescription')}  [{kind}, {n.get('LinkSpeed')}]"))
                conn = conn or kind
        elif f == "macos":
            rows.append(("Bilgisayar", _run(["sysctl", "-n", "hw.model"])))
            cpu = _run(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor()
            rows.append(("İşlemci", f"{cpu}  ({_run(['sysctl', '-n', 'hw.ncpu'])} çekirdek)"))
            rows.append(("RAM", _gb(int(_run(["sysctl", "-n", "hw.memsize"]) or 0))))
            gp = re.findall(r"Chipset Model:\s*(.+)", _run(["system_profiler", "SPDisplaysDataType"], 40))
            for g in gp:
                rows.append(("Ekran kartı", g.strip()))
            ifc = re.search(r"interface:\s*(\S+)", _run(["route", "-n", "get", "default"]))
            if ifc:
                m = re.search(r"Hardware Port:\s*(.+)\nDevice:\s*" + re.escape(ifc.group(1)),
                              _run(["networksetup", "-listallhardwareports"]))
                conn = "Wi-Fi" if m and "Wi-Fi" in m.group(1) else "Ethernet/diğer"
                rows.append(("Aktif ağ", f"{ifc.group(1)} ({m.group(1) if m else '?'})"))
        elif f == "freebsd":
            rows.append(("İşlemci", f"{_run(['sysctl', '-n', 'hw.model'])}  "
                                    f"({_run(['sysctl', '-n', 'hw.ncpu'])} çekirdek)"))
            rows.append(("RAM", _gb(int(_run(["sysctl", "-n", "hw.physmem"]) or 0))))
            m = re.search(r"vgapci\d+.*?device\s*=\s*'([^']+)'", _run(["pciconf", "-lv"]), re.S)
            rows.append(("Ekran kartı", m.group(1) if m else "tespit edilemedi"))
        else:  # linux
            try:
                ci = open("/proc/cpuinfo", encoding="utf-8").read()
                name = re.search(r"model name\s*:\s*(.+)", ci)
                rows.append(("İşlemci", f"{name.group(1) if name else platform.processor()}  "
                                        f"({os.cpu_count()} thread)"))
                mi = re.search(r"MemTotal:\s*(\d+)", open("/proc/meminfo").read())
                rows.append(("RAM", _gb(int(mi.group(1)) * 1024)))
            except OSError:
                pass
            gp = [l.split(": ", 1)[-1] for l in _run(["lspci"]).splitlines()
                  if re.search(r"VGA|3D|Display", l)]
            for g in gp or ["tespit edilemedi (lspci yok olabilir)"]:
                rows.append(("Ekran kartı", g))
            for l in _run(["lsblk", "-dnb", "-o", "MODEL,SIZE,ROTA"]).splitlines():
                p = l.rsplit(None, 2)
                if len(p) >= 2 and p[-2].isdigit() and int(p[-2]) > 8 * 1024**3:
                    model = p[0] if len(p) == 3 else "Disk"
                    rows.append(("Disk", f"{model}  {_gb(int(p[-2]))}  [{'HDD' if p[-1] == '1' else 'SSD/NVMe'}]"))
            try:
                for line in open("/proc/net/route").read().splitlines()[1:]:
                    c = line.split()
                    if c[1] == "00000000":
                        conn = "Wi-Fi" if os.path.isdir(f"/sys/class/net/{c[0]}/wireless") else "Ethernet/diğer"
                        rows.append(("Aktif ağ", f"{c[0]} [{conn}]"))
                        break
            except OSError:
                pass
        du = shutil.disk_usage(Path.home().anchor or "/")
        rows.append(("Sistem diski", f"{_gb(du.total)} toplam, {_gb(du.free)} boş"))
    except Exception as e:
        rows.append(("Uyarı", f"Donanım bilgisinin bir kısmı alınamadı: {e}"))
    if conn == "Wi-Fi":
        rows.append(("İpucu", "Wi-Fi kullanıyorsun: kablo (Ethernet) ping ve jitter'ı genelde belirgin düşürür."))
    return rows


def is_private(ip):
    try:
        return ipaddress.ip_address(ip).is_private
    except ValueError:
        return False


def quality(mn, av, loss_pct):
    if loss_pct >= 50:
        return "kötü (kayıp)"
    q = "çok iyi" if mn < 40 else "iyi" if mn < 80 else "orta" if mn < 130 else "zayıf"
    if av - mn > 40 or loss_pct > 0:
        q += ", dalgalı"
    return q


def check_network(family):
    """Kafe/otel/okul ağlarındaki tipik engelleri tespit eder. -> [(ok|warn|fail, ad, açıklama)]"""
    res = []
    add = lambda st, n, d: res.append((st, n, d))
    # 1) captive portal (giriş sayfası)
    try:
        c = http.client.HTTPConnection("connectivitycheck.gstatic.com", 80, timeout=6)
        c.request("GET", "/generate_204", headers={"User-Agent": "Mozilla/5.0"})
        r = c.getresponse()
        loc = r.getheader("Location", "")
        c.close()
        if r.status == 204:
            add("ok", "Giriş sayfası (captive portal)", "yok, HTTP doğrudan açık")
        else:
            add("fail", "Giriş sayfası (captive portal)",
                f"büyük ihtimalle VAR (HTTP {r.status} {loc}). Önce tarayıcıdan ağın giriş sayfasını geç")
    except Exception as e:
        add("fail", "HTTP erişimi", f"kurulamadı ({type(e).__name__}): ağ HTTP'yi engelliyor veya internet yok")
    # 2) HTTPS
    try:
        http_get("https://www.cloudflare.com/cdn-cgi/trace", 6)
        add("ok", "HTTPS (TLS)", "çalışıyor")
    except Exception as e:
        why = getattr(e, "reason", e)
        if isinstance(why, ssl.SSLCertVerificationError):
            add("warn", "HTTPS (TLS)", "sertifika doğrulanamadı: ağ HTTPS'i denetliyor olabilir "
                                       "(ya da bu sistemde kök sertifikalar eksik)")
        else:
            add("fail", "HTTPS (TLS)", f"kurulamadı ({type(why).__name__})")
    # 3) ICMP
    times, _ = run_ping(family, "1.1.1.1")
    if times:
        add("ok", "ICMP (ping)", f"çalışıyor (1.1.1.1 en iyi {min(times):.0f} ms)")
    else:
        add("warn", "ICMP (ping)", "yanıt yok: ağ ping'i engelliyor olabilir. Ping tablosu TCP yedeğiyle ölçmeyi dener")
    # 4) dış DNS (UDP 53)
    okdns = [ip for ip in ("1.1.1.1", "8.8.8.8", "9.9.9.9") if dns_query_time(ip, "example.com", 1.5) is not None]
    if okdns:
        add("ok", "Dış DNS (UDP 53)", "erişilebilir: " + ", ".join(okdns))
        # 5) DNS müdahalesi: var olmayan/ayrılmış bir adrese sorgu atınca cevap geliyorsa ağ DNS'i yakalıyor demektir
        if dns_query_time("192.0.2.53", "example.com", 1.5) is not None:
            add("warn", "DNS müdahalesi", "VAR: ağ, DNS sorgularını kendi sunucusuna yönlendiriyor. "
                                          "DNS karşılaştırması gerçek sunucuları değil ağın kendisini ölçüyor olabilir")
        else:
            add("ok", "DNS müdahalesi", "yok")
    else:
        add("fail", "Dış DNS (UDP 53)", "engelli: yalnızca ağın verdiği DNS ile çalışabilirsin")
    # 6) oyun servislerine TCP 443
    for host in ("www.epicgames.com", "www.riotgames.com"):
        try:
            socket.create_connection((host, 443), timeout=4).close()
            add("ok", f"TCP 443 → {host}", "erişilebilir")
        except OSError as e:
            add("fail", f"TCP 443 → {host}", f"erişilemiyor ({type(e).__name__}): servis veya kategori engelli olabilir")
    return res


def tcp_ping(host, port=443, n=PING_COUNT):
    """'ping' komutu olmayan sistemler için yedek (sadece TCP erişilebilir hedeflerde çalışır)."""
    out = []
    for _ in range(n):
        try:
            t0 = time.perf_counter()
            socket.create_connection((host, port), timeout=2).close()
            out.append((time.perf_counter() - t0) * 1000)
        except OSError:
            pass
    return out


# ---------------------------------------------------------------------- PING
def haversine(la1, lo1, la2, lo2):
    from math import radians, sin, cos, asin, sqrt
    p1, p2 = radians(la1), radians(la2)
    a = sin((p2 - p1) / 2) ** 2 + cos(p1) * cos(p2) * sin(radians(lo2 - lo1) / 2) ** 2
    return 12742 * asin(sqrt(a))


def run_trace(family, host):
    """-> (hops [(no, ip, ms|None)], hata). Windows: tracert, diğerleri: traceroute."""
    if family == "windows":
        cmd = ["tracert", "-d", "-h", "20", "-w", "1000", host]
    else:
        cmd = ["traceroute", "-n", "-m", "20", "-w", "1", "-q", "1", host]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=120, creationflags=NO_WINDOW)
    except FileNotFoundError:
        return None, "tracert/traceroute komutu yok (Linux: 'traceroute' paketini kur)"
    except subprocess.TimeoutExpired:
        return None, "zaman aşımı"
    hops = []
    for line in r.stdout.decode("utf-8", "replace").splitlines():
        m = re.match(r"^\s*(\d+)\s+(.*)$", line)
        if not m:
            continue
        ips = re.findall(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", m.group(2))
        ms = re.findall(r"<?\s*(\d+(?:[.,]\d+)?)\s*ms", m.group(2))
        hops.append((int(m.group(1)), ips[-1] if ips else "*",
                     float(ms[0].replace(",", ".")) if ms else None))
    return hops, None


def ping_cmd(family, host):
    if family == "windows":
        return ["ping", "-n", str(PING_COUNT), "-w", "2000", host]
    if family in ("macos", "freebsd"):
        return ["ping", "-n", "-c", str(PING_COUNT), "-W", "2000", host]
    return ["ping", "-n", "-c", str(PING_COUNT), "-W", "2", host]


def run_ping(family, host):
    """-> (times_ms list, hata mesajı veya None). Yerel dilden bağımsız ayrıştırma."""
    try:
        r = subprocess.run(ping_cmd(family, host), capture_output=True, timeout=30,
                           creationflags=NO_WINDOW)
    except FileNotFoundError:
        t = tcp_ping(host)
        return t, None if t else "ping komutu yok (TCP yedeği de yanıtsız)"
    except subprocess.TimeoutExpired:
        return [], "zaman aşımı"
    text = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
    times = []
    for line in text.splitlines():
        if "ttl" in line.lower():
            m = re.findall(r"[=<]\s*([\d.,]+)\s*ms", line, re.I)
            if m:
                times.append(float(m[-1].replace(",", ".")))
    return times, None


# ----------------------------------------------------------------------- DNS
def dns_query_time(server, domain, timeout=2.0):
    tid = random.randint(0, 65535)
    q = b"".join(bytes([len(p)]) + p.encode() for p in domain.split(".")) + b"\x00"
    pkt = struct.pack(">HHHHHH", tid, 0x0100, 1, 0, 0, 0) + q + struct.pack(">HH", 1, 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        t0 = time.perf_counter()
        s.sendto(pkt, (server, 53))
        data, _ = s.recvfrom(2048)
        dt = (time.perf_counter() - t0) * 1000
        if len(data) < 12 or struct.unpack(">H", data[:2])[0] != tid:
            return None
        if (data[3] & 0x0F) != 0:  # RCODE
            return None
        return dt
    except OSError:
        return None
    finally:
        s.close()


# ----------------------------------------------------------------- SPEEDTEST
def _is_ookla(path):
    try:
        r = subprocess.run([str(path), "--version"], capture_output=True, text=True,
                           timeout=10, creationflags=NO_WINDOW)
        return "ookla" in (r.stdout + r.stderr).lower()
    except Exception:
        return False


def find_speedtest():
    exe = "speedtest.exe" if os.name == "nt" else "speedtest"
    local = BIN_DIR / exe
    if local.exists() and _is_ookla(local):
        return str(local)
    w = shutil.which("speedtest")
    if w and _is_ookla(w):   # speedtest-cli (python) gibi gayriresmi olanları eler
        return w
    return None


def install_speedtest(osinfo, log):
    url = portable_url(osinfo)
    if not url:
        log("Bu sistem için portable paket yok. 'Paket komutları' butonuna bak.")
        return None
    log(f"İndiriliyor: {url}")
    BIN_DIR.mkdir(parents=True, exist_ok=True)
    arc = APP_DIR / url.rsplit("/", 1)[1]
    arc.write_bytes(http_get(url, timeout=60))
    if arc.suffix == ".zip":
        with zipfile.ZipFile(arc) as z:
            z.extractall(BIN_DIR)
    else:
        with tarfile.open(arc) as t:
            t.extractall(BIN_DIR)
    arc.unlink(missing_ok=True)
    exe = BIN_DIR / ("speedtest.exe" if os.name == "nt" else "speedtest")
    if exe.exists():
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    log(f"Kuruldu: {exe}")
    return find_speedtest()


def run_speedtest(path):
    r = subprocess.run([path, "--accept-license", "--accept-gdpr", "-f", "json", "-p", "no"],
                       capture_output=True, text=True, timeout=180, creationflags=NO_WINDOW)
    data = None
    for line in reversed(r.stdout.strip().splitlines()):
        try:
            j = json.loads(line)
            if j.get("type") == "result" or "download" in j:
                data = j
                break
        except ValueError:
            continue
    if not data:
        raise RuntimeError((r.stderr or r.stdout or "çıktı alınamadı").strip()[:300])
    return data


# ----------------------------------------------------------------------- GUI
class App:
    def __init__(self, root):
        self.root = root
        self.os = detect_os()
        self.q = queue.Queue()
        self.busy = False
        self.report = []
        self.me = None   # (enlem, boylam)
        root.title("Oyun Ağ Testi")
        root.geometry("920x700")

        self.smart = tk.BooleanVar(value=False)
        self.limit = tk.IntVar(value=SMART_LIMIT_KM)

        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True, padx=8, pady=(8, 0))
        self.t_info = self._tab(nb, "Ana Menü", None)
        self.t_ping = self._tab(nb, "Ping", ("Hedef", "Adres", "Mesafe", "Ort (ms)", "Min", "Max", "Kayıp", "Kalite"))
        self.t_dns = self._tab(nb, "DNS", ("Sunucu", "Adres", "Ort (ms)", "En iyi", "Başarısız"))
        self.t_speed = self._tab(nb, "Hız", ("Değer", "Sonuç"))
        self.nb = nb

        # --- Ana menü: donanım kartı + test butonları + günlük
        hw = ttk.LabelFrame(self.t_info, text=" Bu bilgisayar ", padding=6)
        hw.pack(fill="x")
        hw_content = ttk.Frame(hw)
        hw_content.pack(fill="x")
        self.hw_box = tk.Text(hw_content, height=9, wrap="word", state="disabled")
        self.hw_box.pack(side="left", fill="x", expand=True)
        self.logo_label = ttk.Label(hw_content)
        self.logo_label.pack(side="right", padx=10, anchor="n")
        self.logo_photo = None
        self._set_text(self.hw_box, "Donanım bilgisi toplanıyor...")

        menu = ttk.LabelFrame(self.t_info, text=" Testler ", padding=6)
        menu.pack(fill="x", pady=6)
        self.btn_all = ttk.Button(menu, text="▶ Hepsini çalıştır",
                                  command=lambda: self.start(self.job_all))
        self.btn_all.grid(row=0, column=0, padx=3, sticky="ew")
        for i, (txt, fn, tab) in enumerate((("Ping testi", self.job_ping, 1),
                                            ("DNS testi", self.job_dns, 2),
                                            ("Hız testi", self.job_speed, 3)), 1):
            ttk.Button(menu, text=txt,
                       command=lambda f=fn, t=tab: (self.nb.select(t), self.start(f))
                       ).grid(row=0, column=i, padx=3, sticky="ew")
        ttk.Button(menu, text="Yol analizi (seçili hedef)", command=self.trace_selected
                   ).grid(row=0, column=4, padx=3, sticky="ew")
        ttk.Button(menu, text="Donanımı yenile", command=self.load_hw).grid(row=1, column=0, padx=3, pady=4, sticky="ew")
        ttk.Checkbutton(menu, text="Mesafe filtresi: uzakları atla (km):",
                        variable=self.smart).grid(row=1, column=1, columnspan=2, sticky="e")
        ttk.Spinbox(menu, from_=500, to=20000, increment=500, width=6,
                    textvariable=self.limit).grid(row=1, column=3, sticky="w")
        ttk.Button(menu, text="Raporu kopyala", command=self.copy_report).grid(row=1, column=4, padx=3, sticky="ew")
        ttk.Button(menu, text="Engel tespiti", command=lambda: self.start(self.job_net)
                   ).grid(row=1, column=5, padx=3, sticky="ew")
        ttk.Button(menu, text="Paket komutları", command=self.show_pkg).grid(row=0, column=5, padx=3, sticky="ew")
        for c in range(6):
            menu.columnconfigure(c, weight=1)

        self.status = tk.StringVar(value="Hazır")
        ttk.Label(root, textvariable=self.status, anchor="w", padding=6).pack(fill="x")
        self.log_box = tk.Text(self.t_info, height=8, wrap="word", state="disabled")
        self.log_box.pack(fill="both", expand=True)
        self.log(f"Sistem: {self.os['pretty']} ({self.os['arch']}) — aile: {self.os['family']}")
        self.root.after(100, self.pump)
        self.load_hw()

    def _set_text(self, box, text):
        box.config(state="normal")
        box.delete("1.0", "end")
        box.insert("end", text)
        box.config(state="disabled")

    def load_hw(self):
        def work():
            rows = get_hardware(self.os)
            txt = "\n".join(f"{k:<16}{v}" for k, v in rows)
            self.q.put(("hw", txt))
            self.report.extend(f"HW {k}: {v}" for k, v in rows)
        threading.Thread(target=work, daemon=True).start()

    def _tab(self, nb, title, cols):
        f = ttk.Frame(nb, padding=4)
        nb.add(f, text=title)
        if not cols:
            return f
        tv = ttk.Treeview(f, columns=cols, show="headings")
        for c in cols:
            tv.heading(c, text=c)
            tv.column(c, width=90 if c != cols[0] else 230, anchor="w")
        tv.pack(fill="both", expand=True)
        return tv

    # --- thread -> GUI köprüsü
    def pump(self):
        try:
            while True:
                kind, *a = self.q.get_nowait()
                if kind == "log":
                    self.log_box.config(state="normal")
                    self.log_box.insert("end", a[0] + "\n")
                    self.log_box.see("end")
                    self.log_box.config(state="disabled")
                elif kind == "row":
                    tv, iid, vals = a
                    if tv.exists(iid):
                        tv.item(iid, values=vals)
                    else:
                        tv.insert("", "end", iid=iid, values=vals)
                elif kind == "sortrows":
                    for i, iid in enumerate(a[1]):
                        if a[0].exists(iid):
                            a[0].move(iid, "", i)
                elif kind == "hw":
                    self._set_text(self.hw_box, a[0])
                elif kind == "logo":
                    try:
                        photo = tk.PhotoImage(data=base64.b64encode(a[0]).decode("ascii"))
                        factor = max(1, (photo.width() + 199) // 200)
                        if factor > 1:
                            photo = photo.subsample(factor, factor)
                        self.logo_photo = photo
                        self.logo_label.configure(image=photo)
                    except tk.TclError as e:
                        self.log(f"ISS logosu gösterilemedi: {e}")
                elif kind == "clear":
                    a[0].delete(*a[0].get_children())
                elif kind == "status":
                    self.status.set(a[0])
                elif kind == "done":
                    self.busy = False
                    self.btn_all.state(["!disabled"])
        except queue.Empty:
            pass
        self.root.after(100, self.pump)

    def log(self, msg):
        self.q.put(("log", msg))
        self.report.append(msg)

    def start(self, job):
        if self.busy:
            return
        self.busy = True
        self.btn_all.state(["disabled"])

        def run():
            try:
                job()
            except Exception as e:
                self.log(f"HATA: {e}")
            self.q.put(("status", "Bitti"))
            self.q.put(("done",))
        threading.Thread(target=run, daemon=True).start()

    # --- işler
    def job_info(self):
        self.q.put(("status", "ISS tespit ediliyor..."))
        i = get_isp()
        if i:
            if i.get("lat") is not None and i.get("lon") is not None:
                self.me = (i["lat"], i["lon"])
            self.log(f"Genel IP: {i['ip']} | ISS: {i['isp']} | Konum: {i['loc']}")
            try:
                logo, err = fetch_isp_logo(i.get("isp", ""))
                if logo:
                    self.q.put(("logo", logo))
                    self.log("ISS logosu GitHub'dan alındı; dosyaya kaydedilmeden bellekte gösteriliyor.")
                elif err:
                    self.log(err)
            except Exception as e:
                self.log(f"ISS logosu alınamadı: {type(e).__name__}: {e}")
        else:
            self.log("ISS bilgisi alınamadı (internet yok olabilir).")
        sd = get_system_dns()
        self.log("Sistem DNS: " + (", ".join(sd) if sd else "tespit edilemedi"))

    def job_ping(self):
        self.q.put(("clear", self.t_ping))
        try:
            smart, limit = self.smart.get(), self.limit.get()
        except tk.TclError:
            smart, limit = True, SMART_LIMIT_KM
        if smart and self.me is None:
            self.job_info()          # konumu öğren
        targets, source, list_error = load_ping_targets()
        self.log(f"Ping hedef listesi: {len(targets)} hedef ({source}).")
        if list_error:
            self.log(list_error)
        todo, skipped = [], 0
        for n, h, la, lo in targets:
            d = haversine(self.me[0], self.me[1], la, lo) if (self.me and la is not None) else None
            ds = f"{d:.0f} km" if d is not None else "?"
            if smart and d is not None and d > limit:
                skipped += 1
                self.q.put(("row", self.t_ping, h, (n, h, ds, "atlandı (uzak)", "", "", "", "")))
                continue
            self.q.put(("row", self.t_ping, h, (n, h, ds, "...", "", "", "", "")))
            todo.append((n, h, ds))
        if skipped:
            self.log(f"Akıllı filtre: {skipped} uzak hedef atlandı (sınır {limit} km).")

        mins = {}

        def one(t):
            n, h, ds = t
            self.q.put(("status", f"Ping: {n}"))
            times, err = run_ping(self.os["family"], h)
            via = ""
            if not times:                     # ICMP yanıtsız -> TCP 443 yedeği
                times = tcp_ping(h)
                via = " [TCP]" if times else ""
            if times:
                lp = round((PING_COUNT - len(times)) * 100 / PING_COUNT)
                mn, av = min(times), sum(times) / len(times)
                mins[h] = mn
                vals = (n, h, ds, f"{av:.1f}", f"{mn:.1f}", f"{max(times):.1f}", f"%{lp}",
                        quality(mn, av, lp) + via)
            else:
                vals = (n, h, ds, "yanıt yok", "-", "-", "%100", err or "ICMP ve TCP yanıtsız")
            self.q.put(("row", self.t_ping, h, vals))
            self.report.append("PING " + " | ".join(map(str, vals)))
        with ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(one, todo))
        self.q.put(("sortrows", self.t_ping, sorted(mins, key=mins.get)))   # en iyi (min ms) üstte

    def trace_selected(self):
        sel = self.t_ping.selection()
        if not sel:
            messagebox.showinfo("Yol analizi", "Önce Ping sekmesinden bir hedef seç.")
            return
        self.start(lambda: self.job_trace(sel[0]))

    def job_trace(self, host):
        self.q.put(("status", f"Yol izleniyor: {host} (~30-60 sn)"))
        hops, err = run_trace(self.os["family"], host)
        if err:
            self.log(f"Yol analizi hatası: {err}")
            return
        self.log(f"--- Yol: {host} ({len(hops)} hop) ---")
        prev, best = None, (0.0, None)
        for no, ip, ms in hops:
            self.log(f"  {no:>2}  {ip:<16} {'%.1f ms' % ms if ms is not None else '*'}")
            if ms is not None:
                if prev is not None and ms - prev > best[0]:
                    best = (ms - prev, no)
                prev = ms
        first = next(((n_, ip_, m_) for n_, ip_, m_ in hops if m_ is not None), None)
        if first and is_private(first[1]) and first[2] > 20:
            self.log(f"⚠ İlk hop (yerel ağ geçidi {first[1]}) {first[2]:.0f} ms: yavaşlık internet hattında değil, "
                     "yerel ağda (Wi-Fi sinyali, kalabalık ağ ya da hız testinden kalan yük/bufferbloat). "
                     "Sonraki tüm hop'lar bu gecikmenin üstüne biner.")
        if best[1]:
            self.log(f"En büyük gecikme sıçraması: hop {best[1]} (+{best[0]:.0f} ms), "
                     "uzun mesafe/denizaşırı link veya sıkışık bir ISS çıkışı olabilir.")

    def job_dns(self):
        self.q.put(("clear", self.t_dns))
        servers = [("Sistem DNS", ip) for ip in get_system_dns()] + DNS_SERVERS
        for n, ip in servers:
            self.q.put(("status", f"DNS: {n} ({ip})"))
            res = [dns_query_time(ip, d) for d in DNS_TEST_DOMAINS for _ in range(2)]
            ok = [x for x in res if x is not None]
            vals = (n, ip, f"{sum(ok)/len(ok):.1f}" if ok else "yanıt yok",
                    f"{min(ok):.1f}" if ok else "-", f"{len(res) - len(ok)}/{len(res)}")
            self.q.put(("row", self.t_dns, ip + n, vals))
            self.report.append("DNS " + " | ".join(vals))

    def job_speed(self):
        self.q.put(("clear", self.t_speed))
        path = find_speedtest()
        if not path:
            self.q.put(("status", "Speedtest CLI kuruluyor..."))
            path = install_speedtest(self.os, self.log)
        if not path:
            self.log("Speedtest CLI kurulamadı. 'Paket komutları' butonunu dene.")
            return
        self.q.put(("status", "Hız testi çalışıyor (~30 sn)..."))
        try:
            j = run_speedtest(path)
        except Exception:
            self.log("Hız testi başarısız. Ağ Ookla'nın portlarını (TCP 8080, 5060) engelliyor olabilir; "
                     "'Engel tespiti' sonucuna bak.")
            raise
        mbps = lambda k: f"{j[k]['bandwidth'] * 8 / 1e6:.1f} Mbps"
        rows = [
            ("İndirme", mbps("download")), ("Yükleme", mbps("upload")),
            ("Ping", f"{j['ping']['latency']:.1f} ms"), ("Jitter", f"{j['ping']['jitter']:.1f} ms"),
            ("Paket kaybı", f"%{j.get('packetLoss', 0)}"), ("ISS", j.get("isp", "?")),
            ("Sunucu", f"{j['server']['name']} - {j['server']['location']}"),
            ("Sonuç linki", j.get("result", {}).get("url", "-")),
        ]
        for i, (k, v) in enumerate(rows):
            self.q.put(("row", self.t_speed, str(i), (k, v)))
            self.report.append(f"SPEED {k}: {v}")

    def job_net(self):
        self.q.put(("status", "Ağ engelleri kontrol ediliyor..."))
        icon = {"ok": "✔", "warn": "⚠", "fail": "✖"}
        self.log("--- Ağ engel tespiti ---")
        for st, name, detail in check_network(self.os["family"]):
            self.log(f" {icon[st]} {name}: {detail}")

    def job_all(self):
        self.job_info()
        self.job_net()
        self.job_ping()
        self.job_dns()
        self.job_speed()

    # --- yardımcılar
    def show_pkg(self):
        cmd = PKG_COMMANDS.get(self.os["family"], PKG_COMMANDS["linux"])
        if messagebox.askyesno("Resmi kurulum komutları",
                               f"{self.os['pretty']} için:\n\n{cmd}\n\nPanoya kopyalansın mı?"):
            self.root.clipboard_clear()
            self.root.clipboard_append(cmd)

    def copy_report(self):
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(self.report))
        self.status.set("Rapor panoya kopyalandı")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
