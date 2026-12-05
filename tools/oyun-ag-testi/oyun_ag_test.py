#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ağ Testi - Windows / macOS / Linux / FreeBSD
  * İşletim sistemini tespit eder
  * Ookla Speedtest CLI (resmi) kurar (portable, yönetici yetkisi gerekmez)
  * Temel (son kullanıcı) ve Gelişmiş test modlarıyla modern koyu arayüz
  * Oyun sunucularına ping, DNS karşılaştırması, ISS tespiti, ağ engel analizi, hız testi
Sadece Python 3.8+ ve tkinter gerekir (ek paket yok).
"""
import os, sys, platform, shutil, subprocess, socket, struct, random, time, logging
import base64, unicodedata
import json, re, threading, queue, tarfile, zipfile, stat, urllib.request
from logging.handlers import RotatingFileHandler
import http.client, ssl, ipaddress
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk, messagebox

# ----------------------------------------------------------------- AYARLAR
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
SMART_LIMIT_KM = 4500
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
SERVICE_LOGO_MANIFEST_URL = "https://raw.githubusercontent.com/tarihcituranx/Koruparksamsun1/main/tools/oyun-ag-testi/data/service_logo_manifest.json"
SERVICE_LOGO_DATA_BASE_URL = "https://raw.githubusercontent.com/tarihcituranx/Koruparksamsun1/main/tools/oyun-ag-testi/data"
APP_ICON_URL = "https://raw.githubusercontent.com/tarihcituranx/Koruparksamsun1/main/tools/oyun-ag-testi/data/ag_testi_icon.png"

ST_VERSION = "1.2.0"
ST_BASE = "https://install.speedtest.net/app/cli/"


def persistent_data_dir():
    """Per-user data location that survives app updates/removal of the download."""
    if os.name == "nt":
        root = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        return Path(root) / "OyunAgTesti" if root else Path.home() / "AppData" / "Local" / "OyunAgTesti"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "OyunAgTesti"
    root = os.environ.get("XDG_DATA_HOME")
    return (Path(root) if root else Path.home() / ".local" / "share") / "oyun-ag-testi"


APP_DIR = persistent_data_dir()
BIN_DIR = APP_DIR / "bin"
LOG_DIR = APP_DIR / "logs"
LOG_FILE = LOG_DIR / "ag_testi.log"
APP_LOGGER = logging.getLogger("ag_testi")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
UI_SCALE = 1.0


def ui_px(value):
    return max(1, int(round(value * UI_SCALE)))


def configure_display(root):
    """Size the initial window and typography for the active display resolution."""
    global UI_SCALE
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    UI_SCALE = max(0.72, min(1.55, min(sw / 1280.0, sh / 720.0)))
    width = min(int(sw * 0.92), ui_px(1280))
    height = min(int(sh * 0.90), ui_px(720))
    width, height = max(1, width), max(1, height)
    root.geometry(f"{width}x{height}+{max(0, (sw-width)//2)}+{max(0, (sh-height)//2)}")
    root.minsize(min(width, ui_px(860)), min(height, ui_px(620)))
    return sw, sh


def redact_log_text(text):
    """Remove personal/network identifiers before diagnostics are written to disk."""
    text = str(text)
    text = re.sub(r"(?i)github_pat_[A-Za-z0-9_]+|gh[pousr]_[A-Za-z0-9]+", "[TOKEN]", text)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[E-POSTA]", text)
    text = re.sub(r"(?i)(?:/home/)[^/\s]+", "~", text)
    text = re.sub(r"(?i)[A-Z]:\\Users\\[^\\\s]+", r"%USERPROFILE%", text)
    text = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[IP]", text)
    text = re.sub(r"\b(?:[0-9A-Fa-f]{1,4}:){2,}[0-9A-Fa-f:.]*\b", "[IPv6]", text)
    text = re.sub(r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b", "[MAC]", text)
    text = re.sub(r"(🔑|🔓)\s*([^•|,\n]+?)(?=\s*(?:•|\||$))",
                  r"\1 [SSID gizlendi]", text)
    text = re.sub(r"(?i)(SSID\s*[:=]\s*)[^,|\n]+", r"\1[SSID gizlendi]", text)
    text = re.sub(r"(?i)(ISS:\s*)[^|\n]*?(\|)", r"\1[GİZLENDİ] \2", text)
    text = re.sub(r"(?i)(Konum:\s*)[^|\n]*?(\|)", r"\1[GİZLENDİ] \2", text)
    text = re.sub(r"(?i)(ISS:\s*)[^|\n]+", r"\1[GİZLENDİ]", text)
    text = re.sub(r"(?i)(Konum:\s*)[^|\n]+", r"\1[GİZLENDİ]", text)
    text = re.sub(r"(?i)(password|passwd|token|api[_ -]?key|şifre|parola)\s*[:=]\s*[^\s,;]+",
                  r"\1=[GİZLENDİ]", text)
    return text


class PrivacyFormatter(logging.Formatter):
    def format(self, record):
        return redact_log_text(super().format(record))


def configure_logging():
    """Keep a small rotating diagnostic log in persistent per-user storage."""
    if APP_LOGGER.handlers:
        return LOG_FILE
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            LOG_FILE, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
        )
        handler.setFormatter(PrivacyFormatter(
            "%(asctime)s %(levelname)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        ))
        APP_LOGGER.addHandler(handler)
        APP_LOGGER.setLevel(logging.INFO)
        APP_LOGGER.propagate = False
        return LOG_FILE
    except OSError as exc:
        # If persistent storage is unavailable, keep diagnostics in stderr.
        stream = logging.StreamHandler()
        stream.setFormatter(PrivacyFormatter("%(asctime)s %(levelname)s %(message)s"))
        APP_LOGGER.addHandler(stream)
        APP_LOGGER.setLevel(logging.INFO)
        APP_LOGGER.error("Log dosyası açılamadı: %s", exc)
        return None


def install_exception_logging():
    configure_logging()
    old_hook = sys.excepthook

    def main_exception_hook(exc_type, exc, tb):
        APP_LOGGER.critical("Yakalanmamış ana iş parçacığı hatası", exc_info=(exc_type, exc, tb))
        old_hook(exc_type, exc, tb)

    sys.excepthook = main_exception_hook
    if hasattr(threading, "excepthook"):
        def thread_exception_hook(args):
            APP_LOGGER.critical(
                "Yakalanmamış arka plan iş parçacığı hatası (%s)", args.thread.name,
                exc_info=(args.exc_type, args.exc_value, args.exc_traceback)
            )
        threading.excepthook = thread_exception_hook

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

# ------------------------------------------------------------------ TEMA
THEME = {
    "bg": "#0f172a",
    "surface": "#1e293b",
    "surface_alt": "#263449",
    "border": "#334155",
    "text": "#f1f5f9",
    # Yardımcı metinler koyu panellerde soluk kalmasın; WCAG kontrastını yükselt.
    "muted": "#cbd5e1",
    "accent": "#3b82f6",
    "accent_hover": "#2563eb",
    "accent_soft": "#1d4ed8",
    "success": "#22c55e",
    "warn": "#f59e0b",
    "danger": "#ef4444",
    "row_even": "#1e293b",
    "row_odd": "#172033",
}


def ui_font(size=10, weight="normal", mono=False):
    if mono:
        family = "Consolas" if os.name == "nt" else ("Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono")
    else:
        family = "Segoe UI" if os.name == "nt" else ("Helvetica Neue" if sys.platform == "darwin" else "DejaVu Sans")
    return (family, max(7, int(round(size * UI_SCALE))), weight)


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
    return None


def http_get(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "oyun-ag-testi/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def load_service_logo_assets(out_queue):
    """Fetch the public manifest and icon PNGs into memory only."""
    try:
        raw = http_get(SERVICE_LOGO_MANIFEST_URL, timeout=5)
        if len(raw) > 128 * 1024:
            raise ValueError("servis logo manifesti çok büyük")
        manifest = json.loads(raw.decode("utf-8"))
        if manifest.get("schema_version") != 1 or not isinstance(manifest.get("logos"), list):
            raise ValueError("servis logo manifesti geçersiz")
        entries = [e for e in manifest["logos"][:40] if isinstance(e, dict)]

        def get_one(entry):
            key, rel = entry.get("id"), entry.get("file", "")
            if (not isinstance(key, str) or not re.fullmatch(r"[a-z0-9_-]{1,40}", key)
                    or not isinstance(rel, str) or rel.startswith("/") or ".." in rel.split("/")):
                return None
            try:
                data = http_get(SERVICE_LOGO_DATA_BASE_URL + "/" + rel, timeout=5)
                if len(data) > 256 * 1024 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
                    return None
                aliases = [str(a) for a in entry.get("aliases", []) if isinstance(a, str)]
                return key, aliases, data
            except Exception:
                APP_LOGGER.warning("Servis logosu alınamadı: %s", key)
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            for result in pool.map(get_one, entries):
                if result:
                    out_queue.put(("service_logo",) + result)
    except Exception as exc:
        APP_LOGGER.warning("Oyun/DNS logo listesi alınamadı: %s", type(exc).__name__)


def load_app_icon(root):
    """Load app branding from GitHub without persisting it locally."""
    try:
        data = http_get(APP_ICON_URL, timeout=4)
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) > 1024 * 1024:
            raise ValueError("uygulama simgesi geçersiz")

        def apply_icon():
            try:
                photo = tk.PhotoImage(data=base64.b64encode(data).decode("ascii"))
                root.iconphoto(True, photo)
                root._network_test_icon = photo
            except tk.TclError as exc:
                APP_LOGGER.warning("Uygulama simgesi gösterilemedi: %s", type(exc).__name__)
        root.after(0, apply_icon)
    except Exception as exc:
        APP_LOGGER.warning("Uygulama simgesi indirilemedi: %s", type(exc).__name__)


def _valid_ping_host(host):
    if not host or host.startswith("-") or len(host) > 253:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return bool(re.fullmatch(
            r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)*[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",
            host
        ))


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


def short_isp_name(value):
    """Turn network registry/ASN labels into compact user-facing brand names."""
    normalized = _norm_isp(value)
    brands = [
        ("Türk Telekom", ("as9121", "turktelekom", "ttnet")),
        ("Turkcell Superonline", ("as34984", "superonline")),
        ("Türksat Kablo", ("kablonet", "uydunet", "turksat")),
        ("Vodafone", ("as15897", "vodafone")),
        ("Turkcell", ("as16135",)),
        ("TurkNet", ("turknet",)),
        ("GıbırNet", ("gibirnet",)),
        ("Millenicom", ("millenicom", "milleni")),
        ("Netspeed", ("netspeed",)),
        ("D-Smart", ("dsmart", "andromedatv")),
    ]
    for label, aliases in brands:
        if any(alias in normalized for alias in aliases):
            return label
    return str(value).strip()


TR_CITY_NAMES = {
    "adana": "Adana", "adiyaman": "Adıyaman", "afyon": "Afyonkarahisar",
    "afyonkarahisar": "Afyonkarahisar", "agri": "Ağrı", "aksaray": "Aksaray",
    "amasya": "Amasya", "ankara": "Ankara", "antalya": "Antalya",
    "ardahan": "Ardahan", "artvin": "Artvin", "aydin": "Aydın",
    "balikesir": "Balıkesir", "bartin": "Bartın", "batman": "Batman",
    "bayburt": "Bayburt", "bilecik": "Bilecik",
    "bingol": "Bingöl", "bitlis": "Bitlis", "bolu": "Bolu",
    "burdur": "Burdur", "bursa": "Bursa", "canakkale": "Çanakkale",
    "cankiri": "Çankırı", "corum": "Çorum", "denizli": "Denizli",
    "diyarbakir": "Diyarbakır", "duzce": "Düzce", "edirne": "Edirne",
    "elazig": "Elazığ", "erzincan": "Erzincan", "erzurum": "Erzurum",
    "eskisehir": "Eskişehir", "gaziantep": "Gaziantep", "giresun": "Giresun",
    "gumushane": "Gümüşhane", "hakkari": "Hakkâri", "hatay": "Hatay",
    "igdir": "Iğdır", "isparta": "Isparta", "istanbul": "İstanbul",
    "izmir": "İzmir", "kahramanmaras": "Kahramanmaraş", "karabuk": "Karabük",
    "karaman": "Karaman", "kars": "Kars", "kastamonu": "Kastamonu",
    "kayseri": "Kayseri", "kilis": "Kilis", "kirikkale": "Kırıkkale",
    "kirklareli": "Kırklareli", "kirsehir": "Kırşehir", "kocaeli": "Kocaeli",
    "konya": "Konya", "kutahya": "Kütahya", "malatya": "Malatya",
    "manisa": "Manisa", "mardin": "Mardin", "mersin": "Mersin",
    "icel": "Mersin", "mugla": "Muğla", "mus": "Muş",
    "nevsehir": "Nevşehir", "nigde": "Niğde", "ordu": "Ordu",
    "osmaniye": "Osmaniye", "rize": "Rize", "sakarya": "Sakarya",
    "samsun": "Samsun", "sanliurfa": "Şanlıurfa", "urfa": "Şanlıurfa",
    "siirt": "Siirt", "sinop": "Sinop", "sirnak": "Şırnak", "sivas": "Sivas",
    "tekirdag": "Tekirdağ", "tokat": "Tokat", "trabzon": "Trabzon",
    "tunceli": "Tunceli", "usak": "Uşak", "van": "Van", "yalova": "Yalova",
    "yozgat": "Yozgat", "zonguldak": "Zonguldak",
}


def format_location(city, country):
    """Display Turkish cities and country names in Turkish when location is in TR."""
    city = str(city or "?").strip()
    country = str(country or "?").strip()
    if _norm_isp(country) in {"tr", "turkey", "turkiye"}:
        city = TR_CITY_NAMES.get(_norm_isp(city), city)
        country = "Türkiye"
    return f"{city}, {country}"


_LOGO_MANIFEST_CACHE = None
_LOGO_MANIFEST_CACHE_AT = 0.0
_LOGO_MANIFEST_LOCK = threading.Lock()


def _get_isp_logo_manifest():
    global _LOGO_MANIFEST_CACHE, _LOGO_MANIFEST_CACHE_AT
    if _LOGO_MANIFEST_CACHE is not None and time.monotonic() - _LOGO_MANIFEST_CACHE_AT <= 3600:
        return _LOGO_MANIFEST_CACHE
    with _LOGO_MANIFEST_LOCK:
        if _LOGO_MANIFEST_CACHE is not None and time.monotonic() - _LOGO_MANIFEST_CACHE_AT <= 3600:
            return _LOGO_MANIFEST_CACHE
        raw = http_get(LOGO_MANIFEST_URL, timeout=4)
        if len(raw) > 128 * 1024:
            raise ValueError("logo manifesti 128 KB sınırını aşıyor")
        _LOGO_MANIFEST_CACHE = json.loads(raw.decode("utf-8"))
        _LOGO_MANIFEST_CACHE_AT = time.monotonic()
        return _LOGO_MANIFEST_CACHE


def preload_isp_logo_manifest():
    try:
        _get_isp_logo_manifest()
    except Exception as exc:
        APP_LOGGER.warning("ISS logo eşlemesi önceden alınamadı: %s", type(exc).__name__)


def fetch_isp_logo(isp):
    """Download only the matched PNG and keep it in memory; never write logo files locally."""
    manifest = _get_isp_logo_manifest()
    needle = _norm_isp(isp)
    matches = []
    for entry in manifest.get("logos", []):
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
    payload = http_get(LOGO_DATA_BASE_URL + "/" + rel, timeout=4)
    if len(payload) > 512 * 1024 or not payload.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("logo geçerli PNG değil veya 512 KB sınırını aşıyor")
    return payload, None


def get_isp():
    """Genel IP'den ISS / konum bilgisi."""
    answers = queue.Queue()

    def ipinfo():
        try:
            j = json.loads(http_get("https://ipinfo.io/json", timeout=4))
            la, lo = (j.get("loc") or ",").split(",")
            answers.put({"ip": j.get("ip", "?"), "isp": j.get("org", "?"),
                         "loc": format_location(j.get("city"), j.get("country")),
                         "lat": float(la) if la else None, "lon": float(lo) if lo else None})
        except Exception:
            answers.put(None)

    def ip_api():
        try:
            j = json.loads(http_get("http://ip-api.com/json/?fields=query,isp,as,city,country,lat,lon", timeout=4))
            if j.get("status") == "fail":
                answers.put(None)
            else:
                answers.put({"ip": j.get("query", "?"), "isp": f'{j.get("as", "")} {j.get("isp", "")}'.strip(),
                             "loc": format_location(j.get("city"), j.get("country")),
                             "lat": j.get("lat"), "lon": j.get("lon")})
        except Exception:
            answers.put(None)

    threading.Thread(target=ipinfo, daemon=True).start()
    threading.Thread(target=ip_api, daemon=True).start()
    deadline = time.monotonic() + 4.5
    while time.monotonic() < deadline:
        try:
            answer = answers.get(timeout=max(0.05, deadline - time.monotonic()))
        except queue.Empty:
            break
        if answer:
            return answer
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
    if out == ["127.0.0.53"]:
        try:
            up = []
            for line in open("/run/systemd/resolve/resolv.conf", encoding="utf-8"):
                p = line.split()
                if len(p) >= 2 and p[0] == "nameserver" and re.match(r"^\d+\.\d+\.\d+\.\d+$", p[1]):
                    up.append(p[1])
            out = up or out
        except OSError:
            pass
    if not out:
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


def _wifi_band(freq_mhz=None, channel=None):
    try:
        freq = int(float(re.search(r"\d+(?:\.\d+)?", str(freq_mhz)).group()))
        if 2400 <= freq < 2500:
            return "2.4 GHz"
        if 4900 <= freq < 5925:
            return "5 GHz"
        if 5925 <= freq <= 7125:
            return "6 GHz"
    except (AttributeError, TypeError, ValueError):
        pass
    try:
        ch = int(channel)
        if 1 <= ch <= 14:
            return "2.4 GHz"
        if 32 <= ch <= 177:
            return "5 GHz"
    except (TypeError, ValueError):
        pass
    return "bant bilinmiyor"


def _wifi_security_label(raw):
    value = str(raw or "").upper()
    if not value.strip():
        return "Açık ağ", "🔓"
    versions = [v for v in ("WPA3", "WPA2", "WPA", "WEP") if v in value]
    if versions:
        label = "/".join(versions[:2])
        return label, "🔑"
    if "OWE" in value:
        return "Gelişmiş açık (OWE)", "🔓"
    return "Şifreli", "🔑"


def get_wifi_details(osinfo):
    """Read the active Wi-Fi SSID, security, channel and band without root."""
    family = osinfo.get("family")
    result = {"ssid": "", "security": "", "icon": "🔑", "channel": "", "band": ""}
    if family in ("debian", "rpm", "linux"):
        # nmcli's active row reports actual security and frequency (including 6 GHz).
        output = _run(["nmcli", "-t", "-f", "ACTIVE,SSID,CHAN,FREQ,SECURITY", "dev", "wifi"], 8)
        for row in output.splitlines():
            fields = row.split(":", 4)
            if len(fields) >= 5 and fields[0].strip().lower() in ("yes", "*"):
                result["ssid"] = fields[1].strip()
                result["channel"] = fields[2].strip()
                result["band"] = _wifi_band(fields[3], fields[2])
                result["security"], result["icon"] = _wifi_security_label(fields[4])
                return result
        # Fallback for minimal NetworkManager setups where `nmcli dev wifi`
        # omits the active row: `iw` can still report the current association.
        interfaces = _run(["iw", "dev"], 8)
        for block in re.split(r"(?=\n\s*Interface\s+)", "\n" + interfaces):
            iface = re.search(r"\bInterface\s+(\S+)", block)
            ssid = re.search(r"^\s*ssid\s+(.+)$", block, re.M)
            if not iface or not ssid:
                continue
            link = _run(["iw", "dev", iface.group(1), "link"], 8)
            if "Not connected" in link or not link:
                continue
            link_ssid = re.search(r"^\s*SSID:\s*(.+)$", link, re.M)
            freq = re.search(r"^\s*freq:\s*([\d.]+)", link, re.M)
            channel = re.search(r"\bchannel\s+(\d+)", block)
            result["ssid"] = (link_ssid.group(1) if link_ssid else ssid.group(1)).strip()
            result["channel"] = channel.group(1) if channel else ""
            result["band"] = _wifi_band(freq.group(1) if freq else None, result["channel"])
            profile = _run(["nmcli", "-g", "GENERAL.CONNECTION", "dev", "show", iface.group(1)], 5)
            key_mgmt = _run(["nmcli", "-g", "802-11-wireless-security.key-mgmt",
                             "connection", "show", profile], 5).lower() if profile else ""
            if "sae" in key_mgmt:
                result["security"], result["icon"] = "WPA3", "🔑"
            elif "wpa-psk" in key_mgmt:
                result["security"], result["icon"] = "WPA2", "🔑"
            elif "wpa-eap" in key_mgmt:
                result["security"], result["icon"] = "WPA Enterprise", "🔑"
            elif "owe" in key_mgmt:
                result["security"], result["icon"] = "Gelişmiş açık (OWE)", "🔓"
            else:
                result["security"], result["icon"] = "Güvenlik bilinmiyor", "🔑"
            return result
    elif family == "macos":
        airport = "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport"
        output = _run([airport, "-I"], 8)
        m = re.search(r"^\s*SSID:\s*(.+)$", output, re.M)
        c = re.search(r"^\s*channel:\s*(\d+)", output, re.M)
        sec = re.search(r"^\s*link auth:\s*(.+)$", output, re.M)
        if m:
            result["ssid"] = m.group(1).strip()
            result["channel"] = c.group(1) if c else ""
            result["band"] = _wifi_band(channel=result["channel"])
            result["security"], result["icon"] = _wifi_security_label(sec.group(1) if sec else "")
            return result
    elif family == "windows":
        output = _run(["netsh", "wlan", "show", "interfaces"], 8)
        def field(*labels):
            for label in labels:
                m = re.search(r"^\s*" + label + r"\s*:\s*(.+)$", output, re.M | re.I)
                if m:
                    return m.group(1).strip()
            return ""
        result["ssid"] = field("SSID")
        result["channel"] = field("Channel", "Kanal")
        auth = field("Authentication", "Kimlik doğrulaması", "Kimlik Doğrulaması")
        if result["ssid"]:
            result["security"], result["icon"] = _wifi_security_label(auth)
            result["band"] = _wifi_band(channel=result["channel"])
            return result
    return None


def active_linux_wifi_interface():
    """Find connected Wi-Fi even when a VPN/TUN owns the default route."""
    for row in _run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "dev", "status"], 6).splitlines():
        fields = row.split(":", 2)
        if len(fields) == 3 and fields[1].strip().lower() == "wifi" and fields[2].strip().lower() == "connected":
            return fields[0].strip()
    devices = _run(["iw", "dev"], 6)
    for iface in re.findall(r"\bInterface\s+(\S+)", devices):
        link = _run(["iw", "dev", iface, "link"], 5)
        if link and "Not connected" not in link and "Connected to" in link:
            return iface
    return None


def wifi_summary(details):
    if not details:
        return "Wi-Fi ayrıntısı alınamadı"
    ssid = details.get("ssid") or "SSID bilinmiyor"
    if len(ssid) > 28:
        ssid = ssid[:25] + "…"
    channel = details.get("channel")
    parts = [f"{details.get('icon', '')} {ssid}", details.get("security", "")]
    if channel:
        parts.append(f"Kanal {channel}")
    if details.get("band"):
        parts.append(details["band"])
    return " • ".join(x for x in parts if x)


def get_hardware(osinfo):
    """Ek paket gerektirmez: sadece işletim sisteminin kendi araçlarını kullanır.
    -> ([(etiket, değer), ...], conn_type)"""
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
        else:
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
            wifi_iface = active_linux_wifi_interface()
            if wifi_iface:
                conn = "Wi-Fi"
                rows.append(("Aktif Wi-Fi", wifi_iface))
            try:
                for line in open("/proc/net/route").read().splitlines()[1:]:
                    c = line.split()
                    if c[1] == "00000000":
                        route_type = "Wi-Fi" if os.path.isdir(f"/sys/class/net/{c[0]}/wireless") else "Ethernet/diğer"
                        if not wifi_iface:
                            conn = route_type
                            rows.append(("Varsayılan ağ", f"{c[0]} [{route_type}]"))
                        else:
                            rows.append(("Varsayılan ağ", f"{c[0]} (VPN/tünel veya yönlendirilen arayüz olabilir)"))
                        break
            except OSError:
                pass
        du = shutil.disk_usage(Path.home().anchor or "/")
        rows.append(("Sistem diski", f"{_gb(du.total)} toplam, {_gb(du.free)} boş"))
    except Exception as e:
        rows.append(("Uyarı", f"Donanım bilgisinin bir kısmı alınamadı: {e}"))
    wifi = get_wifi_details(osinfo) if conn == "Wi-Fi" else None
    if wifi:
        rows.append(("Wi-Fi bağlantısı", wifi_summary(wifi)))
    if conn == "Wi-Fi":
        rows.append(("İpucu", "Wi-Fi kullanıyorsun: kablo (Ethernet) ping ve jitter'ı genelde belirgin düşürür."))
    return rows, conn, wifi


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


def quality_tag(mn, av, loss_pct):
    if loss_pct >= 50 or mn >= 130:
        return "bad"
    if mn < 40 and loss_pct == 0 and (av - mn) <= 40:
        return "good"
    if mn < 80 and loss_pct == 0:
        return "ok"
    return "mid"


def check_network(family):
    """Kafe/otel/okul ağlarındaki tipik engelleri tespit eder. -> [(ok|warn|fail, ad, açıklama)]"""
    res = []
    add = lambda st, n, d: res.append((st, n, d))
    try:
        c = http.client.HTTPConnection("connectivitycheck.gstatic.com", 80, timeout=6)
        c.request("GET", "/generate_204", headers={"User-Agent": "Mozilla/5.0"})
        r = c.getresponse()
        loc = r.getheader("Location", "")
        c.close()
        if r.status == 204:
            add("ok", "Giriş sayfası (captive portal)", "Yok, HTTP doğrudan açık")
        else:
            add("fail", "Giriş sayfası (captive portal)",
                f"Büyük ihtimalle VAR (HTTP {r.status} {loc}). Önce tarayıcıdan giriş sayfasını geç")
    except Exception as e:
        add("fail", "HTTP erişimi", f"Kurulamadı ({type(e).__name__}): ağ HTTP'yi engelliyor veya internet yok")
    try:
        http_get("https://www.cloudflare.com/cdn-cgi/trace", 6)
        add("ok", "HTTPS (TLS)", "Çalışıyor")
    except Exception as e:
        why = getattr(e, "reason", e)
        if isinstance(why, ssl.SSLCertVerificationError):
            add("warn", "HTTPS (TLS)", "Sertifika doğrulanamadı: ağ HTTPS'i denetliyor olabilir")
        else:
            add("fail", "HTTPS (TLS)", f"Kurulamadı ({type(why).__name__})")
    times, _ = run_ping(family, "1.1.1.1")
    if times:
        add("ok", "ICMP (ping)", f"Çalışıyor (1.1.1.1 en iyi {min(times):.0f} ms)")
    else:
        add("warn", "ICMP (ping)", "Yanıt yok: ağ ping'i engelliyor olabilir (TCP yedeği denenir)")
    okdns = [ip for ip in ("1.1.1.1", "8.8.8.8", "9.9.9.9") if dns_query_time(ip, "example.com", 1.5) is not None]
    if okdns:
        add("ok", "Dış DNS (UDP 53)", "Erişilebilir: " + ", ".join(okdns))
        if dns_query_time("192.0.2.53", "example.com", 1.5) is not None:
            add("warn", "DNS müdahalesi", "VAR: ağ DNS sorgularını kendi sunucusuna yönlendiriyor")
        else:
            add("ok", "DNS müdahalesi", "Yok")
    else:
        add("fail", "Dış DNS (UDP 53)", "Engelli: yalnızca ağın verdiği DNS ile çalışabilirsin")
    for host in ("www.epicgames.com", "www.riotgames.com"):
        try:
            socket.create_connection((host, 443), timeout=4).close()
            add("ok", f"TCP 443 → {host}", "Erişilebilir")
        except OSError as e:
            add("fail", f"TCP 443 → {host}", f"Erişilemiyor ({type(e).__name__})")
    return res


def tcp_ping(host, port=443, n=PING_COUNT):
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
        if (data[3] & 0x0F) != 0:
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
    w = shutil.which("speedtest")
    if w and _is_ookla(w):
        return w
    local = BIN_DIR / exe
    if local.exists() and _is_ookla(local):
        return str(local)
    return None


def speedtest_version(path):
    try:
        r = subprocess.run([str(path), "--version"], capture_output=True, text=True,
                           timeout=10, creationflags=NO_WINDOW)
        m = re.search(r"Speedtest by Ookla\s+([0-9]+(?:\.[0-9]+)+)", r.stdout + r.stderr, re.I)
        return m.group(1) if m else "bilinmiyor"
    except Exception:
        return "bilinmiyor"


def install_speedtest(osinfo, log):
    url = portable_url(osinfo)
    if not url:
        log("Bu sistem için portable paket yok. Gelişmiş > Hız sekmesindeki 'Paket komutları' butonuna bak.")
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
    return str(exe) if exe.exists() and _is_ookla(exe) else None


def check_speedtest_update(path, osinfo, log):
    """Check the installed Ookla version against the official stable package URL."""
    version = speedtest_version(path)
    log(f"Sistemde Ookla Speedtest CLI bulundu: {version} ({path})")
    # Ookla publishes OS archives under a stable versioned URL. Confirm that the
    # official package for this platform is reachable before considering an update.
    url = portable_url(osinfo)
    if not url:
        log("Bu işletim sistemi için resmi portable güncelleme paketi yok; bulunan CLI kullanılacak.")
        return path
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "oyun-ag-testi/2.0"})
        with urllib.request.urlopen(req, timeout=8) as response:
            if response.status == 200:
                current = re.match(r"([0-9]+(?:\.[0-9]+)*)", version)
                if current and tuple(map(int, current.group(1).split("."))) < tuple(map(int, ST_VERSION.split("."))):
                    log(f"Ookla resmi paketinde {ST_VERSION} bulundu; kullanıcı dizinine güncelleniyor.")
                    managed = install_speedtest(osinfo, log)
                    return managed or path
                log(f"Resmi Ookla kararlı paket kaynağı erişilebilir ({ST_VERSION}); mevcut CLI korunuyor.")
    except Exception as exc:
        log(f"Ookla resmi güncelleme kontrolü yapılamadı ({exc}); mevcut CLI kullanılacak.")
    return path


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
        self.screen_size = (root.winfo_screenwidth(), root.winfo_screenheight())
        self.q = queue.Queue()
        self.busy = False
        self.report = []
        self.me = None
        self.logo_photo = None
        self.service_logo_photos = {}
        self.service_logo_aliases = {}
        self.mode = "basic"
        self.action_buttons = []
        self.summary_data = {
            "best_ping": None,
            "best_ping_name": "",
            "download": None,
            "upload": None,
            "jitter": None,
            "loss": None,
            "net_fails": 0,
            "net_warns": 0,
            "isp": "",
            "loc": "",
        }

        root.title("Ağ Testi")
        root.configure(bg=THEME["bg"])

        self.smart = tk.BooleanVar(value=True)
        self.limit = tk.IntVar(value=SMART_LIMIT_KM)
        self.status_var = tk.StringVar(value="ISS ve konum uygulama açılırken tespit ediliyor...")
        self.progress_var = tk.DoubleVar(value=0.0)

        self._setup_styles()
        self._build_header()

        # Ana içerik alanı (Temel veya Gelişmiş ekranı gösterir)
        self.content = tk.Frame(root, bg=THEME["bg"])
        self.content.pack(fill="both", expand=True, padx=18, pady=(12, 8))

        self.basic_frame = tk.Frame(self.content, bg=THEME["bg"])
        self.adv_frame = tk.Frame(self.content, bg=THEME["bg"])

        self._build_basic_view()
        self._build_advanced_view()
        self._build_footer()

        self.switch_mode("basic")
        self.log(f"Sistem: {self.os['pretty']} ({self.os['arch']}) — aile: {self.os['family']}")
        self.root.after(100, self.pump)
        self.root.after(200, lambda: threading.Thread(
            target=load_app_icon, args=(self.root,), daemon=True).start())
        self.root.after(250, lambda: threading.Thread(
            target=load_service_logo_assets, args=(self.q,), daemon=True).start())
        self.load_hw()
        self.log(f"Tanılama günlük dosyası: {LOG_FILE}")
        # ISS bilgisi test butonuna basılmasını beklemeden arka planda alınır.
        self.root.after(350, self._startup_info)

    # ------------------------------------------------------------ STİL
    def _setup_styles(self):
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass

        st.configure(".", background=THEME["bg"], foreground=THEME["text"], font=ui_font(10))
        st.configure("TFrame", background=THEME["bg"])
        st.configure("Card.TFrame", background=THEME["surface"])
        st.configure("TLabel", background=THEME["bg"], foreground=THEME["text"])
        st.configure("Card.TLabel", background=THEME["surface"], foreground=THEME["text"])
        st.configure("Muted.TLabel", background=THEME["surface"], foreground=THEME["muted"], font=ui_font(9))

        # Birincil vurgu butonu
        st.configure(
            "Primary.TButton",
            background=THEME["accent"], foreground="#ffffff",
            font=ui_font(11, "bold"), padding=(18, 10), borderwidth=0, focusthickness=0
        )
        st.map(
            "Primary.TButton",
            background=[("active", THEME["accent_hover"]), ("disabled", THEME["border"])],
            foreground=[("disabled", THEME["muted"])]
        )

        # İkincil koyu buton
        st.configure(
            "Secondary.TButton",
            background=THEME["surface_alt"], foreground=THEME["text"],
            font=ui_font(9, "bold"), padding=(12, 7), borderwidth=0, focusthickness=0
        )
        st.map(
            "Secondary.TButton",
            background=[("active", THEME["border"]), ("disabled", THEME["surface"])],
            foreground=[("disabled", THEME["muted"])]
        )

        # Mod değiştirme butonları
        st.configure(
            "NavActive.TButton",
            background=THEME["accent"], foreground="#ffffff",
            font=ui_font(9, "bold"), padding=(14, 7), borderwidth=0, focusthickness=0
        )
        st.map("NavActive.TButton", background=[("active", THEME["accent_hover"])])

        st.configure(
            "NavIdle.TButton",
            background=THEME["surface_alt"], foreground=THEME["muted"],
            font=ui_font(9, "bold"), padding=(14, 7), borderwidth=0, focusthickness=0
        )
        st.map(
            "NavIdle.TButton",
            background=[("active", THEME["border"])],
            foreground=[("active", THEME["text"])]
        )

        # Notebook (Gelişmiş alt sekmeler)
        st.configure("Dark.TNotebook", background=THEME["bg"], borderwidth=0, tabmargins=[0, 0, 0, 0])
        st.configure(
            "Dark.TNotebook.Tab",
            background=THEME["surface"], foreground=THEME["muted"],
            font=ui_font(9, "bold"), padding=(14, 8), borderwidth=0
        )
        st.map(
            "Dark.TNotebook.Tab",
            background=[("selected", THEME["surface_alt"]), ("active", THEME["surface_alt"])],
            foreground=[("selected", THEME["text"]), ("active", THEME["text"])]
        )

        # Treeview (tablolar)
        st.configure(
            "Dark.Treeview",
            background=THEME["surface"], fieldbackground=THEME["surface"],
            foreground=THEME["text"], rowheight=ui_px(36), borderwidth=0, font=ui_font(9)
        )
        st.configure(
            "Dark.Treeview.Heading",
            background=THEME["surface_alt"], foreground=THEME["muted"],
            font=ui_font(9, "bold"), padding=(8, 6), relief="flat"
        )
        st.map(
            "Dark.Treeview",
            background=[("selected", THEME["accent_soft"])],
            foreground=[("selected", "#ffffff")]
        )
        st.map("Dark.Treeview.Heading", background=[("active", THEME["border"])])

        # Progressbar
        st.configure(
            "Modern.Horizontal.TProgressbar",
            troughcolor=THEME["surface_alt"], background=THEME["accent"],
            bordercolor=THEME["surface_alt"], lightcolor=THEME["accent"], darkcolor=THEME["accent"],
            thickness=8
        )

        # Checkbutton & Spinbox
        st.configure(
            "Dark.TCheckbutton",
            background=THEME["surface"], foreground=THEME["text"], font=ui_font(9)
        )
        st.map("Dark.TCheckbutton", background=[("active", THEME["surface"])])
        st.configure(
            "Dark.TSpinbox",
            fieldbackground=THEME["bg"], background=THEME["surface_alt"],
            foreground=THEME["text"], arrowcolor=THEME["text"], borderwidth=1
        )

    def _card(self, parent, pad=14):
        outer = tk.Frame(parent, bg=THEME["border"], padx=1, pady=1)
        inner = tk.Frame(outer, bg=THEME["surface"], padx=pad, pady=pad)
        inner.pack(fill="both", expand=True)
        return outer, inner

    def _register_btn(self, btn):
        self.action_buttons.append(btn)
        return btn

    # ------------------------------------------------------------ ÜST ŞERİT
    def _build_header(self):
        hdr = tk.Frame(self.root, bg=THEME["surface"], padx=18, pady=12)
        hdr.pack(fill="x")
        tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill="x")

        # Sol: Başlık + sistem/bağlantı özeti
        left = tk.Frame(hdr, bg=THEME["surface"])
        left.pack(side="left", fill="y")
        tk.Label(left, text="Ağ Testi", bg=THEME["surface"], fg=THEME["text"],
                 font=ui_font(15, "bold")).pack(anchor="w")
        self.env_badge = tk.Label(
            left, text=f"{self.os['pretty']} • Donanım taranıyor...",
            bg=THEME["surface"], fg=THEME["muted"], font=ui_font(9)
        )
        self.env_badge.pack(anchor="w", pady=(2, 0))

        # Sağ: ISS bilgisi + logo
        right = tk.Frame(hdr, bg=THEME["surface"])
        right.pack(side="right", fill="y")
        # ISP PNG'leri çoğunlukla şeffaf; açık zemin koyu header'da logoyu görünür kılar.
        self.logo_label = tk.Label(
            right, bg="#ffffff", padx=8, pady=4,
            relief="solid", bd=1, highlightthickness=1,
            highlightbackground="#cbd5e1", highlightcolor="#cbd5e1"
        )
        self.logo_label.pack(side="right", padx=(10, 0))
        isp_box = tk.Frame(right, bg=THEME["surface"])
        isp_box.pack(side="right")
        self.isp_title = tk.Label(isp_box, text="ISS bekleniyor", bg=THEME["surface"],
                                  fg=THEME["text"], font=ui_font(9, "bold"), anchor="e")
        self.isp_title.pack(anchor="e")
        self.isp_sub = tk.Label(isp_box, text="Test başlatıldığında tespit edilir",
                                bg=THEME["surface"], fg=THEME["muted"], font=ui_font(8), anchor="e")
        self.isp_sub.pack(anchor="e")

        # Orta: Mod anahtarı (Temel / Gelişmiş)
        nav = tk.Frame(hdr, bg=THEME["surface_alt"], padx=3, pady=3)
        nav.pack(side="right", padx=24)
        self.nav_basic = ttk.Button(nav, text="Temel Testler", style="NavActive.TButton",
                                    command=lambda: self.switch_mode("basic"))
        self.nav_basic.pack(side="left", padx=(0, 3))
        self.nav_adv = ttk.Button(nav, text="Gelişmiş Testler", style="NavIdle.TButton",
                                  command=lambda: self.switch_mode("advanced"))
        self.nav_adv.pack(side="left")

    def switch_mode(self, mode):
        self.mode = mode
        if mode == "basic":
            self.adv_frame.pack_forget()
            self.basic_frame.pack(fill="both", expand=True)
            self.nav_basic.configure(style="NavActive.TButton")
            self.nav_adv.configure(style="NavIdle.TButton")
        else:
            self.basic_frame.pack_forget()
            self.adv_frame.pack(fill="both", expand=True)
            self.nav_basic.configure(style="NavIdle.TButton")
            self.nav_adv.configure(style="NavActive.TButton")

    # ------------------------------------------------------- TEMEL TESTLER
    def _build_basic_view(self):
        # 1) Hero kartı: tek tuşla hızlı test
        hero_out, hero = self._card(self.basic_frame, pad=18)
        hero_out.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(hero, bg=THEME["surface"])
        top_row.pack(fill="x")
        txt_col = tk.Frame(top_row, bg=THEME["surface"])
        txt_col.pack(side="left", fill="x", expand=True)
        tk.Label(txt_col, text="Bağlantının oyun performansını tek tıkla ölç",
                 bg=THEME["surface"], fg=THEME["text"], font=ui_font(13, "bold")).pack(anchor="w")
        tk.Label(
            txt_col,
            text="Yakın oyun sunucularına ping, ağ engel kontrolü ve hız testi otomatik çalışır.",
            bg=THEME["surface"], fg=THEME["muted"], font=ui_font(9)
        ).pack(anchor="w", pady=(3, 0))

        self.btn_quick = self._register_btn(ttk.Button(
            top_row, text="▶  Hızlı Testi Başlat", style="Primary.TButton",
            command=lambda: self.start(self.job_quick)
        ))
        self.btn_quick.pack(side="right", padx=(12, 0))

        # İlerleme çubuğu
        self.progress = ttk.Progressbar(
            hero, orient="horizontal", mode="determinate", maximum=100,
            variable=self.progress_var, style="Modern.Horizontal.TProgressbar"
        )
        self.progress.pack(fill="x", pady=(14, 4))
        tk.Label(hero, textvariable=self.status_var, bg=THEME["surface"],
                 fg=THEME["muted"], font=ui_font(9)).pack(anchor="w")

        # 2) 4 özet metrik kartı
        cards_row = tk.Frame(self.basic_frame, bg=THEME["bg"])
        cards_row.pack(fill="x", pady=(0, 12))
        for i in range(4):
            cards_row.columnconfigure(i, weight=1, uniform="cards")

        self.card_ping = self._metric_card(cards_row, 0, "EN İYİ OYUN PİNGİ", "—", "Henüz ölçülmedi")
        self.card_dl = self._metric_card(cards_row, 1, "İNDİRME HIZI", "—", "Ookla Speedtest")
        self.card_ul = self._metric_card(cards_row, 2, "YÜKLEME HIZI", "—", "Jitter: —")
        self.card_verdict = self._metric_card(cards_row, 3, "GENEL DURUM", "Hazır", "Test bekleniyor")

        # 3) Öne çıkan oyun sunucuları tablosu
        hi_out, hi = self._card(self.basic_frame, pad=14)
        hi_out.pack(fill="both", expand=True)

        hi_hdr = tk.Frame(hi, bg=THEME["surface"])
        hi_hdr.pack(fill="x", pady=(0, 8))
        tk.Label(hi_hdr, text="Öne Çıkan Oyun Sunucuları", bg=THEME["surface"],
                 fg=THEME["text"], font=ui_font(11, "bold")).pack(side="left")
        tk.Label(hi_hdr, text="En düşük ping alan sunucular üstte sıralanır",
                 bg=THEME["surface"], fg=THEME["muted"], font=ui_font(8)).pack(side="right")

        cols = ("Sunucu", "Ortalama (ms)", "En İyi (ms)", "Kayıp", "Kalite")
        self.t_quick = ttk.Treeview(hi, columns=cols, show="tree headings", style="Dark.Treeview", height=8)
        self.t_quick.heading("#0", text="")
        self.t_quick.column("#0", width=ui_px(40), minwidth=ui_px(40), stretch=False)
        widths = tuple(ui_px(w) for w in (280, 110, 110, 80, 160))
        for c, w in zip(cols, widths):
            self.t_quick.heading(c, text=c)
            self.t_quick.column(c, width=w, anchor="w" if c in ("Sunucu", "Kalite") else "center")
        self._apply_tree_tags(self.t_quick)
        self.t_quick.pack(fill="both", expand=True)

        # Alt eylem şeridi
        bot = tk.Frame(self.basic_frame, bg=THEME["bg"])
        bot.pack(fill="x", pady=(10, 0))
        ttk.Button(bot, text="Özet Raporu Kopyala", style="Secondary.TButton",
                   command=self.copy_summary).pack(side="left")
        ttk.Button(bot, text="Tüm Detaylar (Gelişmiş) →", style="Secondary.TButton",
                   command=lambda: self.switch_mode("advanced")).pack(side="right")

    def _metric_card(self, parent, col, title, val, sub):
        out, inner = self._card(parent, pad=14)
        out.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0 if col == 3 else 6))
        tk.Label(inner, text=title, bg=THEME["surface"], fg=THEME["muted"],
                 font=ui_font(8, "bold")).pack(anchor="w")
        v_lbl = tk.Label(inner, text=val, bg=THEME["surface"], fg=THEME["text"],
                         font=ui_font(20, "bold"))
        v_lbl.pack(anchor="w", pady=(6, 2))
        s_lbl = tk.Label(inner, text=sub, bg=THEME["surface"], fg=THEME["muted"],
                         font=ui_font(8), wraplength=190, justify="left")
        s_lbl.pack(anchor="w")
        return (v_lbl, s_lbl)

    def _set_card(self, card, val, sub=None, color=None):
        v_lbl, s_lbl = card
        v_lbl.configure(text=val, fg=color or THEME["text"])
        if sub is not None:
            s_lbl.configure(text=sub)

    # ---------------------------------------------------- GELİŞMİŞ TESTLER
    def _build_advanced_view(self):
        # Üst araç çubuğu
        top = tk.Frame(self.adv_frame, bg=THEME["bg"])
        top.pack(fill="x", pady=(0, 8))
        self._register_btn(ttk.Button(
            top, text="▶ Tüm Gelişmiş Testleri Çalıştır", style="Primary.TButton",
            command=lambda: self.start(self.job_all)
        )).pack(side="left")
        ttk.Button(top, text="Tam Raporu Kopyala", style="Secondary.TButton",
                   command=self.copy_report).pack(side="right")
        ttk.Button(top, text="Paket Komutları", style="Secondary.TButton",
                   command=self.show_pkg).pack(side="right", padx=(0, 8))

        self.nb = ttk.Notebook(self.adv_frame, style="Dark.TNotebook")
        self.nb.pack(fill="both", expand=True)

        # --- Sekme 1: Ping & Yol Analizi
        tab_ping = tk.Frame(self.nb, bg=THEME["bg"], padx=2, pady=8)
        self.nb.add(tab_ping, text="  Ping & Yol Analizi  ")

        bar_out, bar = self._card(tab_ping, pad=10)
        bar_out.pack(fill="x", pady=(0, 8))
        self._register_btn(ttk.Button(
            bar, text="Ping Testini Başlat", style="Secondary.TButton",
            command=lambda: self.start(self.job_ping)
        )).pack(side="left")
        self._register_btn(ttk.Button(
            bar, text="Yol Analizi (Seçili Hedef)", style="Secondary.TButton",
            command=self.trace_selected
        )).pack(side="left", padx=(8, 0))

        ttk.Spinbox(bar, from_=500, to=20000, increment=500, width=6,
                    textvariable=self.limit, style="Dark.TSpinbox").pack(side="right")
        ttk.Checkbutton(
            bar, text="Mesafe filtresi (km):", variable=self.smart, style="Dark.TCheckbutton"
        ).pack(side="right", padx=(0, 6))

        ping_cols = ("Hedef", "Adres", "Mesafe", "Ort (ms)", "Min", "Max", "Kayıp", "Kalite")
        self.t_ping = self._make_tree(tab_ping, ping_cols, (220, 175, 75, 75, 65, 65, 65, 130), logos=True)
        self.t_ping.bind("<Double-1>", lambda _e: self.trace_selected())

        # --- Sekme 2: DNS Kıyaslama
        tab_dns = tk.Frame(self.nb, bg=THEME["bg"], padx=2, pady=8)
        self.nb.add(tab_dns, text="  DNS Kıyaslama  ")

        dbar_out, dbar = self._card(tab_dns, pad=10)
        dbar_out.pack(fill="x", pady=(0, 8))
        self._register_btn(ttk.Button(
            dbar, text="DNS Testini Başlat", style="Secondary.TButton",
            command=lambda: self.start(self.job_dns)
        )).pack(side="left")
        self.dns_best_lbl = tk.Label(
            dbar, text="Sistem DNS'i ve 7 genel DNS sunucusu karşılaştırılır",
            bg=THEME["surface"], fg=THEME["muted"], font=ui_font(9)
        )
        self.dns_best_lbl.pack(side="right")

        dns_cols = ("Sunucu", "Adres", "Ort (ms)", "En İyi (ms)", "Başarısız")
        self.t_dns = self._make_tree(tab_dns, dns_cols, (200, 160, 110, 110, 100), logos=True)

        # --- Sekme 3: Hız & Ağ Engelleri
        tab_net = tk.Frame(self.nb, bg=THEME["bg"], padx=2, pady=8)
        self.nb.add(tab_net, text="  Hız & Ağ Engelleri  ")
        tab_net.columnconfigure(0, weight=1, uniform="split")
        tab_net.columnconfigure(1, weight=1, uniform="split")
        tab_net.rowconfigure(0, weight=1)

        # Sol: Hız testi kartı
        sp_out, sp = self._card(tab_net, pad=12)
        sp_out.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        sp_top = tk.Frame(sp, bg=THEME["surface"])
        sp_top.pack(fill="x", pady=(0, 8))
        tk.Label(sp_top, text="Ookla Hız Testi", bg=THEME["surface"], fg=THEME["text"],
                 font=ui_font(10, "bold")).pack(side="left")
        self._register_btn(ttk.Button(
            sp_top, text="Hız Testini Başlat", style="Secondary.TButton",
            command=lambda: self.start(self.job_speed)
        )).pack(side="right")
        self.t_speed = self._make_tree(sp, ("Değer", "Sonuç"), (130, 260))

        # Sağ: Ağ engel tespiti kartı
        en_out, en = self._card(tab_net, pad=12)
        en_out.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        en_top = tk.Frame(en, bg=THEME["surface"])
        en_top.pack(fill="x", pady=(0, 8))
        tk.Label(en_top, text="Ağ Engel Tespiti", bg=THEME["surface"], fg=THEME["text"],
                 font=ui_font(10, "bold")).pack(side="left")
        self._register_btn(ttk.Button(
            en_top, text="Engel Tespiti Yap", style="Secondary.TButton",
            command=lambda: self.start(self.job_net)
        )).pack(side="right")
        self.t_net = self._make_tree(en, ("Durum", "Kontrol", "Detay"), (55, 165, 220))

        # --- Sekme 4: Sistem & Günlük
        tab_sys = tk.Frame(self.nb, bg=THEME["bg"], padx=2, pady=8)
        self.nb.add(tab_sys, text="  Sistem & Günlük  ")

        hw_out, hw = self._card(tab_sys, pad=12)
        hw_out.pack(fill="x", pady=(0, 8))
        hw_top = tk.Frame(hw, bg=THEME["surface"])
        hw_top.pack(fill="x", pady=(0, 6))
        tk.Label(hw_top, text="Bu Bilgisayar (Donanım)", bg=THEME["surface"], fg=THEME["text"],
                 font=ui_font(10, "bold")).pack(side="left")
        ttk.Button(hw_top, text="Donanımı Yenile", style="Secondary.TButton",
                   command=self.load_hw).pack(side="right")
        self.hw_box = tk.Text(
            hw, height=8, wrap="word", state="disabled",
            bg=THEME["bg"], fg=THEME["text"], insertbackground=THEME["text"],
            font=ui_font(9, mono=True), relief="flat", padx=10, pady=8
        )
        self.hw_box.pack(fill="x")
        self._set_text(self.hw_box, "Donanım bilgisi toplanıyor...")

        log_out, log_card = self._card(tab_sys, pad=12)
        log_out.pack(fill="both", expand=True)
        log_head = tk.Frame(log_card, bg=THEME["surface"])
        log_head.pack(fill="x", pady=(0, 6))
        tk.Label(log_head, text="İşlem Günlüğü & Yol Analizi Çıktısı", bg=THEME["surface"],
                 fg=THEME["text"], font=ui_font(10, "bold")).pack(side="left")
        ttk.Button(log_head, text="Temizlenmiş hata günlüğünü kopyala",
                   style="Secondary.TButton", command=self.copy_error_log).pack(side="right")
        self.log_box = tk.Text(
            log_card, height=10, wrap="word", state="disabled",
            bg=THEME["bg"], fg=THEME["muted"], insertbackground=THEME["text"],
            font=ui_font(9, mono=True), relief="flat", padx=10, pady=8
        )
        self.log_box.pack(fill="both", expand=True)

    def _make_tree(self, parent, cols, widths, logos=False):
        wrap = tk.Frame(parent, bg=THEME["surface"])
        wrap.pack(fill="both", expand=True)
        tv = ttk.Treeview(wrap, columns=cols, show="tree headings" if logos else "headings",
                          style="Dark.Treeview")
        if logos:
            tv.heading("#0", text="")
            tv.column("#0", width=ui_px(40), minwidth=ui_px(40), stretch=False)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        for c, w in zip(cols, widths):
            tv.heading(c, text=c)
            tv.column(c, width=ui_px(w), anchor="w")
        self._apply_tree_tags(tv)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tv

    def _apply_tree_tags(self, tv):
        tv.tag_configure("good", foreground=THEME["success"])
        tv.tag_configure("ok", foreground="#38bdf8")
        tv.tag_configure("mid", foreground=THEME["warn"])
        tv.tag_configure("bad", foreground=THEME["danger"])
        tv.tag_configure("skip", foreground=THEME["muted"])

    def _build_footer(self):
        tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill="x")
        ft = tk.Frame(self.root, bg=THEME["surface"], padx=18, pady=6)
        ft.pack(fill="x")
        tk.Label(ft, textvariable=self.status_var, bg=THEME["surface"],
                 fg=THEME["muted"], font=ui_font(8)).pack(side="left")
        tk.Label(ft, text="Veriler yalnızca bu cihazda işlenir", bg=THEME["surface"],
                 fg=THEME["muted"], font=ui_font(8)).pack(side="right")

    def _set_text(self, box, text):
        box.config(state="normal")
        box.delete("1.0", "end")
        box.insert("end", text)
        box.config(state="disabled")

    def load_hw(self):
        def work():
            rows, conn, wifi = get_hardware(self.os)
            txt = "\n".join(f"{k:<16}{v}" for k, v in rows)
            self.q.put(("hw", txt, conn, wifi))
            self.report.extend(f"HW {k}: {v}" for k, v in rows)
            for key, value in rows:
                if key == "Uyarı":
                    APP_LOGGER.warning("Donanım/ağ bilgisi okunamadı: %s", value)
        threading.Thread(target=work, daemon=True).start()

    # --------------------------------------------------- THREAD -> GUI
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
                    tv, iid, vals, tag = a
                    tags = (tag,) if tag else ()
                    service_image = self.service_logo_for_row(tv, vals)
                    if tv.exists(iid):
                        kwargs = {"values": vals, "tags": tags}
                        if service_image:
                            kwargs["image"] = service_image
                        tv.item(iid, **kwargs)
                    else:
                        tv.insert("", "end", iid=iid, text="", image=service_image or "",
                                  values=vals, tags=tags)
                elif kind == "service_logo":
                    key, aliases, payload = a
                    try:
                        photo = tk.PhotoImage(data=base64.b64encode(payload).decode("ascii"))
                        target = ui_px(32)
                        factor = max(1, (photo.width() + target - 1) // target)
                        if factor > 1:
                            photo = photo.subsample(factor, factor)
                        self.service_logo_photos[key] = photo
                        self.service_logo_aliases[key] = aliases
                        self.refresh_service_logo_rows()
                    except tk.TclError as exc:
                        APP_LOGGER.warning("Servis logo PNG gösterilemedi (%s): %s", key, type(exc).__name__)
                elif kind == "sortrows":
                    tv, order = a
                    for i, iid in enumerate(order):
                        if tv.exists(iid):
                            tv.move(iid, "", i)
                elif kind == "hw":
                    txt, conn, wifi = a
                    self._set_text(self.hw_box, txt)
                    if conn == "Wi-Fi":
                        self.env_badge.configure(
                            text=f"{self.os['pretty']} • Wi-Fi • {wifi_summary(wifi)}",
                            fg=THEME["warn"]
                        )
                    elif conn:
                        self.env_badge.configure(
                            text=f"{self.os['pretty']} • {conn}",
                            fg=THEME["success"]
                        )
                    else:
                        self.env_badge.configure(text=f"{self.os['pretty']} ({self.os['arch']})")
                elif kind == "isp":
                    isp, loc = a
                    self.isp_title.configure(text=short_isp_name(isp)[:34])
                    self.isp_sub.configure(text=loc)
                elif kind == "logo":
                    try:
                        photo = tk.PhotoImage(data=base64.b64encode(a[0]).decode("ascii"))
                        factor = max(1, (photo.width() + 159) // 160)
                        if factor > 1:
                            photo = photo.subsample(factor, factor)
                        self.logo_photo = photo
                        self.logo_label.configure(image=photo)
                    except tk.TclError as e:
                        self.log(f"ISS logosu gösterilemedi: {e}")
                elif kind == "card":
                    which, val, sub, color = a
                    self._set_card(getattr(self, which), val, sub, color)
                elif kind == "dns_best":
                    self.dns_best_lbl.configure(text=a[0], fg=THEME["success"])
                elif kind == "progress":
                    self.progress_var.set(a[0])
                elif kind == "clear":
                    a[0].delete(*a[0].get_children())
                elif kind == "status":
                    self.status_var.set(a[0])
                elif kind == "done":
                    self.busy = False
                    for b in self.action_buttons:
                        b.state(["!disabled"])
        except queue.Empty:
            pass
        self.root.after(100, self.pump)

    def log(self, msg):
        self.q.put(("log", msg))
        self.report.append(msg)
        lower = msg.casefold()
        if (msg.startswith(("HATA:", "Hata:")) or "✖" in msg or "⚠" in msg or any(word in lower for word in
                ("hata", "başarısız", "yanıt yok", "alınamadı", "kurulamadı", "atlandı", "engellendi"))):
            APP_LOGGER.warning("%s", msg)
        else:
            APP_LOGGER.info("%s", msg)

    def service_logo_for_row(self, tree, values):
        if not values:
            return None
        name = _norm_isp(values[0])
        matches = []
        for key, aliases in self.service_logo_aliases.items():
            for alias in aliases:
                needle = _norm_isp(alias)
                if needle and needle in name and key in self.service_logo_photos:
                    matches.append((len(needle), self.service_logo_photos[key]))
        return max(matches, key=lambda item: item[0])[1] if matches else None

    def refresh_service_logo_rows(self):
        for tree_name in ("t_ping", "t_quick", "t_dns"):
            tree = getattr(self, tree_name, None)
            if tree is None:
                continue
            for iid in tree.get_children(""):
                values = tree.item(iid, "values")
                image = self.service_logo_for_row(tree, values)
                if image:
                    tree.item(iid, image=image)

    def start(self, job):
        if self.busy:
            return
        self.busy = True
        for b in self.action_buttons:
            b.state(["disabled"])

        def run():
            try:
                job()
            except Exception as e:
                APP_LOGGER.exception("Test görevi başarısız: %s", getattr(job, "__name__", repr(job)))
                self.log(f"HATA: {e}")
                self.q.put(("status", f"Hata oluştu: {e}"))
            else:
                self.q.put(("status", "Test tamamlandı."))
            self.q.put(("done",))
        threading.Thread(target=run, daemon=True).start()

    def _startup_info(self):
        threading.Thread(target=preload_isp_logo_manifest, daemon=True).start()
        threading.Thread(target=self.job_info, daemon=True).start()

    # --------------------------------------------------------------- İŞLER
    def job_info(self):
        self.q.put(("status", "ISS ve konum tespit ediliyor..."))
        i = get_isp()
        if i:
            if i.get("lat") is not None and i.get("lon") is not None:
                self.me = (i["lat"], i["lon"])
            self.summary_data["isp"] = i["isp"]
            self.summary_data["loc"] = i["loc"]
            self.q.put(("isp", i["isp"], f"{i['loc']} • {i['ip']}"))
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
        self.q.put(("status", "ISS ve konum hazır — teste başlayabilirsin."))

    def job_ping(self, force_smart=None):
        self.q.put(("clear", self.t_ping))
        self.q.put(("clear", self.t_quick))
        try:
            smart = self.smart.get() if force_smart is None else force_smart
            limit = self.limit.get()
        except tk.TclError:
            smart, limit = True, SMART_LIMIT_KM
        if smart and self.me is None:
            self.job_info()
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
                self.q.put(("row", self.t_ping, h, (n, h, ds, "atlandı (uzak)", "", "", "", ""), "skip"))
                continue
            self.q.put(("row", self.t_ping, h, (n, h, ds, "...", "", "", "", ""), "skip"))
            todo.append((n, h, ds))
        if skipped:
            self.log(f"Akıllı filtre: {skipped} uzak hedef atlandı (sınır {limit} km).")

        mins = {}
        quick_rows = {}

        def one(t):
            n, h, ds = t
            self.q.put(("status", f"Ping ölçülüyor: {n}"))
            times, err = run_ping(self.os["family"], h)
            via = ""
            if not times:
                times = tcp_ping(h)
                via = " [TCP]" if times else ""
            if times:
                lp = round((PING_COUNT - len(times)) * 100 / PING_COUNT)
                mn, av = min(times), sum(times) / len(times)
                mins[h] = (mn, n, av, lp)
                q_str = quality(mn, av, lp) + via
                tag = quality_tag(mn, av, lp)
                vals = (n, h, ds, f"{av:.1f}", f"{mn:.1f}", f"{max(times):.1f}", f"%{lp}", q_str)
                if not n.startswith("DNS -"):
                    quick_rows[h] = (mn, (n, f"{av:.1f}", f"{mn:.1f}", f"%{lp}", q_str), tag)
            else:
                tag = "bad"
                vals = (n, h, ds, "yanıt yok", "-", "-", "%100", err or "ICMP ve TCP yanıtsız")
                APP_LOGGER.warning("Ping yanıtı yok: %s | %s", n, err or "ICMP ve TCP yanıtsız")
            self.q.put(("row", self.t_ping, h, vals, tag))
            self.report.append("PING " + " | ".join(map(str, vals)))

        with ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(one, todo))

        sorted_hosts = sorted(mins, key=lambda k: mins[k][0])
        self.q.put(("sortrows", self.t_ping, sorted_hosts))

        # Temel görünüm: en iyi oyun sunucuları
        game_sorted = sorted(quick_rows.items(), key=lambda kv: kv[1][0])
        for h, (_mn, qvals, tag) in game_sorted[:10]:
            self.q.put(("row", self.t_quick, h, qvals, tag))

        if game_sorted:
            best_h, (best_mn, best_qvals, best_tag) = game_sorted[0]
            best_name = best_qvals[0]
            self.summary_data["best_ping"] = best_mn
            self.summary_data["best_ping_name"] = best_name
            color = THEME["success"] if best_tag == "good" else (
                "#38bdf8" if best_tag == "ok" else (THEME["warn"] if best_tag == "mid" else THEME["danger"])
            )
            self.q.put(("card", "card_ping", f"{best_mn:.0f} ms", best_name, color))
        else:
            self.q.put(("card", "card_ping", "Yok", "Oyun sunucuları yanıtsız", THEME["danger"]))

    def trace_selected(self):
        sel = self.t_ping.selection()
        if not sel:
            messagebox.showinfo("Yol analizi", "Önce Ping tablosundan bir hedef seç.")
            return
        self.nb.select(3)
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
                     "yerel ağda (Wi-Fi sinyali, kalabalık ağ ya da yük/bufferbloat).")
        if best[1]:
            self.log(f"En büyük gecikme sıçraması: hop {best[1]} (+{best[0]:.0f} ms), "
                     "uzun mesafe/denizaşırı link veya sıkışık bir ISS çıkışı olabilir.")

    def job_dns(self):
        self.q.put(("clear", self.t_dns))
        servers = [("Sistem DNS", ip) for ip in get_system_dns()] + DNS_SERVERS
        best_dns = None
        for n, ip in servers:
            self.q.put(("status", f"DNS ölçülüyor: {n} ({ip})"))
            res = [dns_query_time(ip, d) for d in DNS_TEST_DOMAINS for _ in range(2)]
            ok = [x for x in res if x is not None]
            if ok:
                avg = sum(ok) / len(ok)
                mn = min(ok)
                tag = "good" if avg < 25 else ("ok" if avg < 60 else "mid")
                vals = (n, ip, f"{avg:.1f}", f"{mn:.1f}", f"{len(res) - len(ok)}/{len(res)}")
                if best_dns is None or avg < best_dns[0]:
                    best_dns = (avg, n, ip)
            else:
                tag = "bad"
                vals = (n, ip, "yanıt yok", "-", f"{len(res)}/{len(res)}")
                APP_LOGGER.warning("DNS testi başarısız: %s", n)
            self.q.put(("row", self.t_dns, ip + n, vals, tag))
            self.report.append("DNS " + " | ".join(vals))
        if best_dns:
            self.q.put(("dns_best", f"En hızlı DNS: {best_dns[1]} ({best_dns[2]}) — {best_dns[0]:.1f} ms"))

    def job_speed(self):
        self.q.put(("clear", self.t_speed))
        path = find_speedtest()
        if not path:
            self.q.put(("status", "Ookla Speedtest CLI kuruluyor..."))
            path = install_speedtest(self.os, self.log)
        if path:
            self.q.put(("status", "Ookla Speedtest resmi sürüm kontrolü..."))
            path = check_speedtest_update(path, self.os, self.log)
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

        dl_mbps = j["download"]["bandwidth"] * 8 / 1e6
        ul_mbps = j["upload"]["bandwidth"] * 8 / 1e6
        lat = j["ping"]["latency"]
        jit = j["ping"]["jitter"]
        loss = j.get("packetLoss", 0) or 0

        self.summary_data.update(download=dl_mbps, upload=ul_mbps, jitter=jit, loss=loss)
        self.q.put(("card", "card_dl", f"{dl_mbps:.1f} Mbps",
                    f"Sunucu: {j['server']['location']}", THEME["success"] if dl_mbps >= 25 else THEME["warn"]))
        self.q.put(("card", "card_ul", f"{ul_mbps:.1f} Mbps",
                    f"Jitter: {jit:.1f} ms • Ping: {lat:.0f} ms", THEME["text"]))

        rows = [
            ("İndirme", f"{dl_mbps:.1f} Mbps"), ("Yükleme", f"{ul_mbps:.1f} Mbps"),
            ("Ping", f"{lat:.1f} ms"), ("Jitter", f"{jit:.1f} ms"),
            ("Paket kaybı", f"%{loss}"), ("ISS", j.get("isp", "?")),
            ("Sunucu", f"{j['server']['name']} - {j['server']['location']}"),
            ("Sonuç linki", j.get("result", {}).get("url", "-")),
        ]
        for i, (k, v) in enumerate(rows):
            self.q.put(("row", self.t_speed, str(i), (k, v), ""))
            self.report.append(f"SPEED {k}: {v}")

    def job_net(self):
        self.q.put(("clear", self.t_net))
        self.q.put(("status", "Ağ engelleri kontrol ediliyor..."))
        icon = {"ok": "✔", "warn": "⚠", "fail": "✖"}
        tag_map = {"ok": "good", "warn": "mid", "fail": "bad"}
        fails = warns = 0
        self.log("--- Ağ engel tespiti ---")
        for i, (st, name, detail) in enumerate(check_network(self.os["family"])):
            if st == "fail":
                fails += 1
            elif st == "warn":
                warns += 1
            self.q.put(("row", self.t_net, str(i), (icon[st], name, detail), tag_map[st]))
            self.log(f" {icon[st]} {name}: {detail}")
        self.summary_data["net_fails"] = fails
        self.summary_data["net_warns"] = warns

    def _update_verdict(self):
        bp = self.summary_data["best_ping"]
        loss = self.summary_data["loss"] or 0
        fails = self.summary_data["net_fails"]
        warns = self.summary_data["net_warns"]

        if fails > 0:
            self.q.put(("card", "card_verdict", "Engel Var",
                        f"{fails} ağ engeli tespit edildi", THEME["danger"]))
        elif bp is not None and bp < 40 and loss == 0 and warns == 0:
            self.q.put(("card", "card_verdict", "Çok İyi",
                        "Oyun için sorunsuz bağlantı", THEME["success"]))
        elif bp is not None and bp < 80 and loss < 2:
            sub = f"{warns} uyarı var" if warns else f"Paket kaybı: %{loss}"
            self.q.put(("card", "card_verdict", "İyi", sub, "#38bdf8"))
        else:
            self.q.put(("card", "card_verdict", "Orta / Zayıf",
                        f"Paket kaybı: %{loss} • Uyarı: {warns}", THEME["warn"]))

    def job_quick(self):
        """Temel Testler: son kullanıcı için tek tık akışı."""
        self.q.put(("progress", 5))
        self.q.put(("card", "card_verdict", "Ölçülüyor...", "Testler çalışıyor", THEME["accent"]))
        self.job_info()
        self.q.put(("progress", 20))
        self.job_net()
        self.q.put(("progress", 40))
        self.job_ping(force_smart=True)
        self.q.put(("progress", 70))
        try:
            self.job_speed()
        except Exception as e:
            self.log(f"Hız testi atlandı: {e}")
        self.q.put(("progress", 100))
        self._update_verdict()

    def job_all(self):
        """Gelişmiş: DNS dahil tüm testleri çalıştırır."""
        self.q.put(("progress", 5))
        self.job_info()
        self.q.put(("progress", 20))
        self.job_net()
        self.q.put(("progress", 35))
        self.job_ping()
        self.q.put(("progress", 60))
        self.job_dns()
        self.q.put(("progress", 75))
        try:
            self.job_speed()
        except Exception as e:
            self.log(f"Hız testi atlandı: {e}")
        self.q.put(("progress", 100))
        self._update_verdict()

    # ------------------------------------------------------------ YARDIMCILAR
    def show_pkg(self):
        cmd = PKG_COMMANDS.get(self.os["family"], PKG_COMMANDS["linux"])
        if messagebox.askyesno("Resmi kurulum komutları",
                               f"{self.os['pretty']} için:\n\n{cmd}\n\nPanoya kopyalansın mı?"):
            self.root.clipboard_clear()
            self.root.clipboard_append(cmd)

    def copy_summary(self):
        d = self.summary_data
        bp = f"{d['best_ping']:.0f} ms ({d['best_ping_name']})" if d["best_ping"] is not None else "-"
        spd = f"{d['download']:.1f} / {d['upload']:.1f} Mbps" if d["download"] is not None else "-"
        jit = f"{d['jitter']:.1f} ms / %{d['loss']}" if d["jitter"] is not None else "-"
        lines = [
            f"Ağ Testi Özeti ({self.os['pretty']})",
            f"ISS: {d['isp'] or '-'} ({d['loc'] or '-'})",
            f"En İyi Oyun Pingi: {bp}",
            f"İndirme / Yükleme: {spd}",
            f"Jitter / Paket Kaybı: {jit}",
            f"Ağ Engelleri: {d['net_fails']} hata, {d['net_warns']} uyarı",
        ]
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.status_var.set("Özet rapor panoya kopyalandı.")

    def copy_report(self):
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(self.report))
        self.status_var.set("Tam rapor panoya kopyalandı.")

    def copy_error_log(self):
        try:
            contents = LOG_FILE.read_text(encoding="utf-8")
            self.root.clipboard_clear()
            self.root.clipboard_append(contents)
            self.status_var.set("Kişisel verileri temizlenmiş hata günlüğü panoya kopyalandı.")
        except OSError as exc:
            self.status_var.set(f"Hata günlüğü okunamadı: {exc}")


if __name__ == "__main__":
    configure_logging()
    root = tk.Tk()
    screen = configure_display(root)
    APP_LOGGER.info("Uygulama başlatılıyor | OS=%s | ekran=%sx%s | ölçek=%.2f",
                    detect_os()["pretty"], screen[0], screen[1], UI_SCALE)
    install_exception_logging()
    App(root)
    root.mainloop()
