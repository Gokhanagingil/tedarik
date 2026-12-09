"""Canlı kabul testi: çalışan bir kuruluma (HTTPS) gerçek kullanıcı gibi bağlanır.

    TDR_BASE=https://... TDR_ADMIN_USER=kabul.yonetici TDR_ADMIN_PASS=<geçici> TDR_MCP_KEY=<anahtar> \
        python scripts/acceptance.py cikti/

- Yönetici geçici parolayla giriş sayfasından girer, parolasını değiştirir (tarayıcıda).
- Yönetici Denetçi, Birim Kullanıcısı ve Görüntüleyici hesaplarını açar (veya geçici parola verir); her biri
  ilk girişte parolasını değiştirir. Parolalar yalnızca bellekte tutulur, hiçbir yere yazılmaz.
- Senaryolar: güvenlik başlıkları ve TLS, yetki sınırları, birim kapsamı, denetim → test → bulgu → DÖF →
  doğrulama → kapanış, iç otomatik kontrol, kanıt yükleme ve bütünlük, risk değerlendirme, MCP en az yetki ve
  tekrar koruması, CSRF ve boyut sınırı, XSS, tüm ekranların tarayıcıda hatasız açılması, dar ekran, yanıt süreleri.
- Yazılan kayıtlar "KABUL" ile işaretlidir. Test sonunda açılan test hesapları devre dışı bırakılır.
Çıktı: <klasör>/sonuc.json, <klasör>/ozet.md ve ekran görüntüleri (yalnızca sentetik demo verisi).
"""
import base64
import gzip
import json
import os
import secrets
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse, quote

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["TDR_BASE"].rstrip("/")
RUN = os.environ.get("GITHUB_RUN_ID") or str(int(time.time()))
RESULTS, TIMINGS = [], []
STATE = {"page": None, "out": None}
HTTPS = BASE.startswith("https://")      # yerel prova HTTP ile yapılabilir; TLS'e özgü denetimler atlanır


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


class Client:
    def __init__(self, cookie=None, key=None):
        self.cookie, self.key = cookie, key

    def request(self, method, path, body=None, origin=BASE, raw=None, timed=None, headers=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        headers = {"Accept": "application/json", "Accept-Encoding": "gzip", **(headers or {})}   # tarayıcı gibi
        if data is not None:
            headers["Content-Type"] = "application/json"
        if origin and method != "GET":
            headers["Origin"] = origin
        if self.cookie:
            headers["Cookie"] = self.cookie
        if self.key:
            headers["X-API-Key"] = self.key
        url = BASE + (path if path.startswith("/") else "/api/tdr/" + path)
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        started = time.perf_counter()
        try:
            with OPENER.open(req, timeout=60) as r:
                status, raw_body, response_headers = r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            status, raw_body, response_headers = e.code, e.read(), e.headers
        if raw_body and (response_headers.get("Content-Encoding") or "").lower() == "gzip":
            raw_body = gzip.decompress(raw_body)          # yerleşik vekil JSON'u sıkıştırır (K-063)
        elapsed = (time.perf_counter() - started) * 1000
        if timed:
            TIMINGS.append({"name": timed, "ms": round(elapsed)})
        cookie = response_headers.get("Set-Cookie")
        if cookie:
            jar = SimpleCookie()
            jar.load(cookie)
            for morsel in jar.values():
                self.cookie = f"{morsel.key}={morsel.value}" if morsel.value else None
        try:
            payload = json.loads(raw_body) if raw_body and "json" in (response_headers.get("Content-Type") or "") else raw_body
        except ValueError:
            payload = raw_body
        return status, payload, response_headers

    def ok(self, method, path, body=None, expect_status=None, **kw):
        status, payload, _ = self.request(method, path, body, **kw)
        if (expect_status and status != expect_status) or (not expect_status and status >= 300):
            raise AssertionError(f"{method} {path} -> {status}: {str(payload)[:300]}")
        return payload


def check(name, fn):
    started = time.perf_counter()
    try:
        detail = fn()
        RESULTS.append({"name": name, "ok": True, "detail": detail or "", "ms": round((time.perf_counter() - started) * 1000)})
        print(f"GEÇTİ  {name}" + (f" — {detail}" if detail else ""))
    except Exception as exc:   # noqa: BLE001 — her senaryo bağımsız raporlanır
        seen = ""
        if STATE["page"] is not None:
            try:
                STATE["page"].screenshot(path=str(STATE["out"] / f"hata-{len(RESULTS) + 1:02d}.png"), full_page=True)
                seen = " | ekranda: " + " ".join(STATE["page"].locator("#main").inner_text(timeout=3000).split())[:400]
            except Exception:   # noqa: BLE001
                pass
        RESULTS.append({"name": name, "ok": False, "detail": f"{type(exc).__name__}: {exc}"[:600] + seen})
        print(f"KALDI  {name} — {RESULTS[-1]['detail'][:900]}")


def expect_status(client, method, path, status, body=None, **kw):
    got = client.request(method, path, body, **kw)[0]
    if got != status:
        raise AssertionError(f"{method} {path}: beklenen {status}, gelen {got}")


def login(username, password):
    """API ile giriş + zorunlu parola değişimi. Yeni parola yalnızca bellekte."""
    client = Client()
    status, payload, _ = client.request("POST", "/api/login", {"username": username, "password": password})
    if status != 200:
        raise AssertionError(f"{username} girişi başarısız: {status} {payload}")
    if payload.get("must_change_password"):
        new = secrets.token_urlsafe(18)
        client.ok("POST", "/api/change-password", {"current_password": password, "new_password": new})
    return client


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "kabul")
    out.mkdir(parents=True, exist_ok=True)
    host = urlparse(BASE).hostname
    anon = Client()
    ctx = {}

    # ------------------------------------------------------------ platform
    def tls():
        if not HTTPS:
            return "HTTP (yerel prova): atlandı"
        context = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=15) as sock, context.wrap_socket(sock, server_hostname=host) as s:
            cert = s.getpeercert()
            version = s.version()
        issuer = dict(x[0] for x in cert["issuer"])
        expires = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days = (expires - datetime.now(timezone.utc)).days
        assert days > 14, f"sertifika {days} gün içinde bitiyor"
        assert version in ("TLSv1.2", "TLSv1.3"), version
        return f"{issuer.get('organizationName')} {issuer.get('commonName')}, {version}, {days} gün geçerli"
    check("TLS sertifikası ve protokol", tls)

    def headers():
        status, _, h = anon.request("GET", "/login")
        assert status == 200
        need = {"Strict-Transport-Security": "max-age=", "Content-Security-Policy": "default-src 'none'",
                "X-Content-Type-Options": "nosniff", "Referrer-Policy": ""}
        if not HTTPS:
            need.pop("Strict-Transport-Security")
        missing = [k for k, v in need.items() if v not in (h.get(k) or "") or h.get(k) is None]
        assert not missing, "eksik başlık: " + ", ".join(missing)
        assert "frame-ancestors 'none'" in h["Content-Security-Policy"]
        assert "Server" not in h or "Tedarik" in h.get("Server", "") or "Caddy" in h.get("Server", ""), h.get("Server")
        return "HSTS, CSP (frame-ancestors none), nosniff, Referrer-Policy"
    check("Güvenlik başlıkları", headers)

    def anonymous():
        expect_status(anon, "GET", "suppliers", 401)
        expect_status(anon, "GET", "/api/health", 401)
        status, _, h = anon.request("GET", "/")
        assert status in (302, 303) and h.get("Location") == "/login", (status, h.get("Location"))
        expect_status(anon, "GET", "/api/tdr/evidence/1/files/1", 401)
        status, _, _ = anon.request("POST", "/api/login", {"username": "kabul.yok", "password": "x"}, origin="https://kotu.example")
        assert status == 403, status
        return "API 401, sayfa /login'e yönlenir, yabancı kökenden giriş 403"
    check("Anonim erişim kapalı", anonymous)

    # ------------------------------------------------------------ tarayıcı: yönetici girişi ve ekran turu
    pw = sync_playwright().start()
    browser = pw.chromium.launch(**({"executable_path": os.environ["PLAYWRIGHT_CHROMIUM"]} if os.environ.get("PLAYWRIGHT_CHROMIUM") else {}))
    page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="tr-TR")
    STATE.update(page=page, out=out)
    if os.environ.get("TDR_LATENCY_MS"):           # yerel prova: uzak ağ gecikmesini taklit et
        cdp = page.context.new_cdp_session(page)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": int(os.environ["TDR_LATENCY_MS"]),
                                                     "downloadThroughput": -1, "uploadThroughput": -1})
    console = []
    dialogs = []
    page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console.append(str(e)))
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))

    def admin_login():
        page.goto(BASE + "/")
        expect(page).to_have_url(BASE + "/login")
        page.fill('input[name="username"]', os.environ["TDR_ADMIN_USER"])
        page.fill('input[name="password"]', "yanlis-parola-" + RUN)
        page.click("#submit")
        expect(page.locator("#message")).to_contain_text("yanlış")
        page.fill('input[name="password"]', os.environ["TDR_ADMIN_PASS"])
        page.click("#submit")
        page.wait_for_url("**/change-password")
        ctx["admin_password"] = secrets.token_urlsafe(18)
        page.fill('input[name="current_password"]', os.environ["TDR_ADMIN_PASS"])
        page.fill('input[name="new_password"]', ctx["admin_password"])
        page.click("button[type=submit]")
        expect(page.locator("#pageTitle")).to_have_text("Genel Bakış", timeout=20000)
        expect(page.locator(".metric").first).to_be_visible()
        cookie = next(c for c in page.context.cookies() if "session" in c["name"])
        assert (cookie["secure"] or not HTTPS) and cookie["httpOnly"] and cookie["sameSite"] in ("Lax", "Strict"), cookie
        ctx["admin"] = Client(f"{cookie['name']}={cookie['value']}")
        page.screenshot(path=str(out / "01-genel-bakis.png"), full_page=True)
        console.clear()                     # hatalı parola denemesinin 401'i tarayıcı konsoluna düşer (beklenen)
        return f"çerez {cookie['name']}: Secure, HttpOnly, SameSite={cookie['sameSite']}"
    check("Yönetici: hatalı parola, giriş, zorunlu parola değişimi (tarayıcı)", admin_login)
    if "admin" not in ctx:
        return finish(out, browser, pw)
    admin = ctx["admin"]

    def tour():
        slow, pages = [], 0
        keys = [b.get_attribute("data-nav") for b in page.locator("[data-nav]").all()]
        for key in keys:
            started = time.perf_counter()
            page.locator(f'[data-nav="{key}"]').click()
            expect(page.locator("#pageTitle")).not_to_have_text("Yükleniyor…")
            expect(page.locator("#content .empty", has_text="Yükleniyor")).to_have_count(0, timeout=20000)
            expect(page.locator("#pageTitle")).not_to_have_text("Bir sorun oluştu")
            expect(page.locator("#content .notice.bad")).to_have_count(0)
            ms = round((time.perf_counter() - started) * 1000)
            TIMINGS.append({"name": "ekran:" + key, "ms": ms})
            if ms > 3000:
                slow.append(f"{key} {ms} ms")
            pages += 1
        assert not console, "konsol hatası: " + "; ".join(console[:3])
        return f"{pages} ekran açıldı" + (f"; yavaş: {', '.join(slow)}" if slow else "")
    check("Tüm menü ekranları hatasız açılıyor (tarayıcı)", tour)

    def open_list(route, title):
        page.goto(BASE + "/#/" + route)
        expect(page.locator("#pageTitle")).to_have_text(title, timeout=20000)
        expect(page.locator("#content .empty", has_text="Yükleniyor")).to_have_count(0, timeout=20000)
        expect(page.locator("[data-row]").first).to_be_visible(timeout=20000)

    def ui_journeys():
        open_list("r/suppliers", "Firmalar")
        critical = admin.ok("GET", "suppliers?relation=supplier&tier=critical&status=active&limit=1")[0]   # kodlar sürüme göre değişir; adla ara
        page.locator("#tableSearch").fill(critical["name"])
        expect(page.locator("[data-row]")).to_have_count(1, timeout=15000)
        page.locator("[data-row]").first.click()
        expect(page.locator("#detailKicker")).to_contain_text("Firma 360")
        for tab in ("Angajmanlar", "Riskler", "Anketler", "Sözleşmeler", "Özet"):
            page.locator("#detail .tab", has_text=tab).click()
        page.screenshot(path=str(out / "02-tedarikci-360.png"), full_page=True)
        page.keyboard.press("Escape")
        page.goto(BASE + "/#/compliance")
        expect(page.locator("#content")).to_contain_text("Standartlara göre", timeout=20000)
        page.screenshot(path=str(out / "03-uyum-panosu.png"), full_page=True)
        open_list("r/audits", "Denetimler")
        page.locator("[data-row]", has_text="20000-1:2018").first.click()          # sürmekte olan iç denetim
        expect(page.locator("#content .tab", has_text="Test planı")).to_be_visible(timeout=20000)
        page.locator("#content .tab", has_text="Test planı").click()             # entegre test planı: kontrol başına tek test
        expect(page.locator("#content .test-card").first).to_be_visible(timeout=20000)
        page.screenshot(path=str(out / "04-denetim.png"), full_page=True)
        open_list("r/controls", "Kontroller")
        page.locator("[data-row]", has_text="Kritik tedarikçi performans değerlendirmeleri zamanında").click()
        expect(page.locator("#detailKicker")).to_have_text("Kontrol")
        page.locator("#detail .tab", has_text="Test sonuçları").click()
        page.locator("#detail tbody tr").first.click()
        expect(page.locator("#modal")).to_contain_text("Kaynak bilgisi")
        page.screenshot(path=str(out / "05-kontrol-sonucu.png"), full_page=True)
        page.keyboard.press("Escape")
        open_list("r/survey_campaigns", "Anket Kampanyaları")
        page.locator("[data-row]", has_text="2026 ilk yarı tedarikçi memnuniyeti").first.click()   # yanıtları olan demo kampanyası
        expect(page.locator("#content")).to_contain_text("Genel puan", timeout=20000)
        page.screenshot(path=str(out / "06-anket-sonuc.png"), full_page=True)
        # GRC platformu: risk panosu, süreklilik, CMDB, takvim, sağlık, süreç ve ilişki haritası, komut paleti
        page.goto(BASE + "/#/risk")
        expect(page.locator("#content .heat")).to_be_visible(timeout=20000)
        page.screenshot(path=str(out / "06b-risk-panosu.png"), full_page=True)
        open_list("r/bias", "İş Etki Analizleri")
        page.locator("[data-row]").first.click()
        page.locator("#detail .tab", has_text="Etki matrisi").click()
        expect(page.locator("#detail .matrix")).to_be_visible()
        page.screenshot(path=str(out / "06c-bia.png"), full_page=True)
        page.keyboard.press("Escape")
        page.goto(BASE + "/#/cmdb")
        expect(page.locator("#content .rule-row").first).to_be_visible(timeout=20000)
        page.goto(BASE + "/#/process-map")
        expect(page.locator(".band.core .proc").first).to_be_visible(timeout=20000)
        page.screenshot(path=str(out / "06d-surec-haritasi.png"), full_page=True)
        page.goto(BASE + "/#/calendar")
        expect(page.locator(".cal .ev").first).to_be_visible(timeout=20000)
        page.goto(BASE + "/#/archive?q=A.5.19")                    # denetim arşivi: madde koduyla geçmiş denetim ve kanıt
        expect(page.locator(".archive-audit").first).to_be_visible(timeout=20000)
        page.screenshot(path=str(out / "06e-denetim-arsivi.png"), full_page=True)
        page.goto(BASE + "/#/home")
        expect(page.locator(".hero")).to_be_visible(timeout=20000)
        page.keyboard.press("Control+k")
        page.locator("#palette .pal-input").fill("risk")
        expect(page.locator(".pal-list li[role=option]").first).to_be_visible()
        page.keyboard.press("Escape")
        assert not console, "; ".join(console[:3])
        return "firma 360, uyum panosu, denetim, kontrol sonucu, anket sonucu, risk panosu, BİA, CMDB, süreç haritası, takvim, arşiv, palet"
    check("Ana ekran akışları (tarayıcı)", ui_journeys)

    # ------------------------------------------------------------ hesaplar
    def accounts():
        names = {"BTA": "BT Altyapı ve Operasyon", "OPS": "Operasyon"}          # birimler adla bulunur (kodlar sunucuda üretilir)
        by_name = {u["name"]: u["id"] for u in admin.ok("GET", "org_units?limit=100")}
        units = {key: by_name[name] for key, name in names.items()}
        ctx["units"] = units
        users = {u["username"]: u for u in admin.ok("GET", "users")}
        for name, role, unit in (("kabul.denetci", "AUDITOR", None), ("kabul.birim", "UNIT_USER", "BTA"),
                                 ("kabul.izleyici", "VIEWER", None)):
            if name in users:
                admin.ok("PATCH", f"users/{users[name]['id']}", {"is_active": 1, "role": role,
                                                                 "reason": f"Kabul testi {RUN} için yeniden açıldı",
                                                                 "org_unit_ids": [units[unit]] if unit else []})
                reply = admin.ok("POST", f"users/{users[name]['id']}/reset-password", {})
            else:
                reply = admin.ok("POST", "users", {"username": name, "display_name": f"Kabul {role.title()}", "role": role,
                                                   "org_unit_ids": [units[unit]] if unit else []})
            ctx[name] = login(name, reply["temporary_password"])
            ctx[name + ".id"] = reply["id"]
            status, _, _ = Client().request("POST", "/api/login", {"username": name, "password": reply["temporary_password"] + "x"})
            assert status == 401
        return "Denetçi, Birim Kullanıcısı (BTA), Görüntüleyici: açıldı/sıfırlandı, ilk girişte parola değişti"
    check("Yönetici kullanıcı açar; geçici parola ve zorunlu değişim", accounts)
    auditor, unit_user, viewer = ctx.get("kabul.denetci"), ctx.get("kabul.birim"), ctx.get("kabul.izleyici")

    def must_change_enforced():
        temp = admin.ok("POST", f"users/{ctx['kabul.izleyici.id']}/reset-password", {})
        fresh = Client()
        fresh.ok("POST", "/api/login", {"username": "kabul.izleyici", "password": temp["temporary_password"]})
        expect_status(fresh, "GET", "suppliers", 403)
        expect_status(viewer, "GET", "suppliers", 401)              # sıfırlama açık oturumu kapattı
        ctx["kabul.izleyici"] = login("kabul.izleyici", temp["temporary_password"])
        return "parola değişmeden veri erişimi 403; sıfırlama eski oturumu kapatır"
    check("Zorunlu parola değişimi ve oturum iptali", must_change_enforced)
    viewer = ctx.get("kabul.izleyici")

    def viewer_limits():
        assert len(viewer.ok("GET", "suppliers?limit=1000")) >= 45
        expect_status(viewer, "POST", "suppliers", 403, {"name": "KABUL-X"})
        expect_status(viewer, "POST", "executions", 403, {"control_id": 1, "status": "pass"})
        expect_status(viewer, "GET", "users", 403)
        expect_status(viewer, "GET", "audit_log", 403)
        meta = viewer.ok("GET", "metadata")
        assert not meta["resources"]["suppliers"]["can_write"] and not meta["permissions"]["write"]
        restricted = [e for e in admin.ok("GET", "evidence?confidentiality=restricted&limit=200")]
        assert not viewer.ok("GET", "evidence?confidentiality=restricted&limit=200")       # kısıtlı kanıt görünmez
        for e in restricted[:2]:
            expect_status(viewer, "GET", f"evidence/{e['id']}", 404)
            expect_status(viewer, "GET", f"evidence/{e['id']}/files/1", 404)
        return f"okur; tedarikçi, sonuç, kullanıcı ve iz yazamaz/göremez; {len(restricted)} kısıtlı kanıtı göremez"
    check("Görüntüleyici yetki sınırları", viewer_limits)

    def unit_scope():
        bta, ops = ctx["units"]["BTA"], ctx["units"]["OPS"]
        own = unit_user.ok("GET", f"engagements?org_unit_id={bta}&limit=1")[0]
        other = unit_user.ok("GET", f"engagements?org_unit_id={ops}&limit=1")[0]
        unit_user.ok("PATCH", f"engagements/{own['id']}", {"description": (own["description"] or "") [:200] + " [KABUL]"})
        expect_status(unit_user, "PATCH", f"engagements/{other['id']}", 403, {"description": "KABUL"})
        expect_status(unit_user, "PATCH", f"engagements/{own['id']}", 403, {"org_unit_id": ops})
        body = {"title": f"KABUL erişim listesi {RUN}", "file_name": "erisim.csv", "content_base64": base64.b64encode(b"kullanici,yetki\nkabul,okur\n").decode()}
        expect_status(unit_user, "POST", "evidence/upload", 403, {**body, "org_unit_id": ops})
        created = unit_user.ok("POST", "evidence/upload", {**body, "org_unit_id": bta})
        ctx["evidence"] = created
        expect_status(unit_user, "POST", "controls", 403, {"name": "KABUL-C"})
        return f"kendi birimine yazar, başka birime 403; kanıt {created['code'] if 'code' in created else created['id']} yüklendi"
    check("Birim kullanıcısı kapsamı (angajman, kanıt)", unit_scope)

    def evidence_integrity():
        ev = ctx["evidence"]
        status, raw, h = admin.request("GET", f"evidence/{ev['id']}/files/1")
        assert status == 200 and raw == b"kullanici,yetki\nkabul,okur\n", status
        assert "attachment" in (h.get("Content-Disposition") or "")
        assert h.get("Content-Type", "").startswith("application/octet-stream")
        bad = {"title": "KABUL sahte pdf", "file_name": "x.pdf", "content_base64": base64.b64encode(b"MZ-not-pdf").decode(),
               "org_unit_id": ctx["units"]["BTA"]}
        expect_status(unit_user, "POST", "evidence/upload", 400, bad)
        return "indirilen içerik birebir, ek olarak iner (octet-stream); imzası tutmayan PDF reddedilir"
    check("Kanıt dosyası bütünlüğü ve dosya türü denetimi", evidence_integrity)

    # ------------------------------------------------------------ denetim → test → bulgu → DÖF → doğrulama
    def audit_flow():
        audits = auditor.ok("GET", "audits?limit=100")
        for audit in (a for a in audits if a["status"] == "in_progress"):     # süreç denetimlerinde kontrol planı olmayabilir
            context = auditor.ok("GET", f"audits/{audit['id']}/context", timed="denetim bağlamı")
            manual = [c for c in context["controls"] if c["planned"] and c["execution_mode"] == "manual" and c["active"] and not c["automation"]]
            if manual:
                break
        else:
            raise AssertionError("Planlı manuel kontrolü olan sürmekte denetim yok")
        control = next((c for c in manual if c["result"] == "untested"), manual[0])
        expect_status(auditor, "POST", "executions", 400, {"control_id": control["id"], "audit_id": audit["id"], "status": "fail"})
        result = auditor.ok("POST", "executions", {"control_id": control["id"], "audit_id": audit["id"], "status": "fail",
                                                   "details": f"KABUL {RUN}: 25 kayıtlık örneklemde 2 istisna",
                                                   "sample_size": 25, "exceptions": 2, "severity": "high",
                                                   "evidence_ids": [ctx["evidence"]["id"]]})
        assert result["finding_id"], result
        run = auditor.ok("GET", f"executions/{result['execution_id']}/context")
        assert run["definition"]["code"] == control["code"] and run["evidence"][0]["sha256"] == ctx["evidence"]["sha256"]
        ctx["finding"], ctx["control"] = result["finding_id"], control
        after = auditor.ok("GET", f"audits/{audit['id']}/context")
        assert any(f["id"] == result["finding_id"] for f in after["findings"])
        expect_status(auditor, "POST", "controls", 403, {"name": "KABUL-C"})
        return f"{audit['code']} / {control['code']}: başarısız sonuç → bulgu {result['finding_id']}; tanım ve kanıt özeti donduruldu"
    check("Denetçi: denetimde test, bulgu, dondurulmuş tanım", audit_flow)

    def capa_flow():
        finding = ctx["finding"]
        action = auditor.ok("POST", "grc_actions", {"title": f"KABUL düzeltici faaliyet {RUN}", "finding_id": finding,
                                                    "owner": "kabul.birim", "org_unit_id": ctx["units"]["BTA"],
                                                    "due_date": date.today().replace(day=28).isoformat()})["id"]
        expect_status(auditor, "PATCH", f"findings/{finding}", 409, {"status": "closed", "closure_note": "erken"})
        expect_status(unit_user, "PATCH", f"grc_actions/{action}", 409, {"status": "completed"})
        unit_user.ok("PATCH", f"grc_actions/{action}", {"status": "validation", "resolution": "Örneklemdeki 2 kayıt düzeltildi"})
        expect_status(unit_user, "PATCH", f"grc_actions/{action}", 403, {"status": "completed", "verification_note": "kendim"})
        done = auditor.ok("PATCH", f"grc_actions/{action}", {"status": "completed", "verification_note": "Yeniden test: istisna yok"})
        assert done["verified_by"] == "kabul.denetci"
        expect_status(auditor, "PATCH", f"findings/{finding}", 400, {"status": "closed", "closure_note": "kök nedensiz"})   # K-068
        closed = auditor.ok("PATCH", f"findings/{finding}", {"status": "closed", "closure_note": "DÖF etkinliği doğrulandı (kabul testi)",
                                                             "root_cause": "Örneklem kontrolünde ikinci göz adımı atlanmış"})
        assert closed["status"] == "closed" and closed["closed_at"]
        expect_status(auditor, "PATCH", f"findings/{finding}", 403, {"status": "accepted", "closure_note": "x"})
        return ("açık DÖF ile kapanmaz → sahibi doğrulamaya gönderir → kendisi doğrulayamaz → denetçi doğrular → "
                "kök nedensiz kapanmaz → bulgu kapanır")
    check("DÖF: görevler ayrılığı ve bulgu kapanışı", capa_flow)

    def audit_closure_rules():
        """Veri yazmayan denetimler (K-055): test edilmeme gerekçesi raporda; sonuçlanan denetimde açık talep kalmaz ve
        kanıt bağı değişmez; kabul edilen sürüm talepte; gerekçesiz yeniden açma ve sahibi olmayanın DÖF geçişi reddedilir."""
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        needs = json.loads(policies["audit.untested_requires_reason"]["value_json"])
        concluded = {a["id"]: a for a in admin.ok("GET", "audits?limit=1000")
                     if a["status"] in ("completed", "closed", "cancelled")}
        limited = [a for a in concluded.values() if a.get("untested_reason")]
        if limited:
            report = admin.ok("GET", f"audits/{limited[0]['id']}/report")
            assert report["audit"]["untested_reason"] and report["summary"]["untested"] >= 1, report["summary"]
        requests = admin.ok("GET", "evidence_requests?limit=1000")
        stale = [r["code"] for r in requests if r["audit_id"] in concluded and r["status"] in ("requested", "rejected", "submitted")]
        assert not stale, stale
        frozen = sum(1 for r in requests if r["status"] == "accepted" and r.get("accepted_version"))
        if concluded:       # sonuçlanmış denetime bağ eklenemez (409: kayıt değişmez)
            expect_status(admin, "POST", f"evidence/{ctx['evidence']['id']}/links", 409, {"audits": [next(iter(concluded))]})
        expect_status(auditor, "PATCH", f"findings/{ctx['finding']}", 400, {"status": "in_progress"})
        history = auditor.ok("GET", f"findings/{ctx['finding']}/context")["history"]
        assert history and history[0]["to_status"] == "closed" and history[0]["changed_by"] == "kabul.denetci", history
        moving = next((a for a in admin.ok("GET", "grc_actions?limit=1000")
                       if a["status"] in ("open", "in_progress") and a["owner"] != "kabul.izleyici"), None)
        if moving:
            expect_status(viewer, "POST", f"grc_actions/{moving['id']}/progress", 403,
                          {"status": "validation", "resolution": "Kabul testi (yazılmaz)"})
        return (f"test edilmeme gerekçesi {'zorunlu' if needs is not False else 'kapalı'}, kapsam sınırlamalı denetim "
                f"{len(limited)}; sonuçlanmış {len(concluded)} denetimde açık talep yok, bağ eklenemedi; kabul edilen sürümü "
                f"dondurulmuş talep {frozen}; gerekçesiz yeniden açma reddedildi, kapanış geçmişi kayıtlı; sahibi olmayan "
                f"{'DÖF geçişi reddedildi' if moving else 'DÖF yok, denenmedi'}")
    check("Test edilmeyen kontrol, kabul edilen sürüm, sonuçlanan denetim, kapanış geçmişi, DÖF sahibi (K-055)",
          audit_closure_rules)

    def bcm_rules():
        """Veri yazmayan denetimler (K-056): gözden geçirme tarihi formdan gelmez, kalkmış plan kilitli, kapanmış her
        krizde devreye alınan her plan bir gerçek olay tatbikatına bağlı, kapanmış krizin günlüğü kilitli, kriz el
        kitabını yalnızca kriz ekibi indirir, pano gözden geçirme ve çevrimdışı kopya göstergelerini verir."""
        overview = viewer.ok("GET", "bcm/overview")
        copy = overview["offline_copy"]
        plans = admin.ok("GET", "bc_plans?limit=500")
        approved = [p for p in plans if p["status"] == "approved"]
        retired = [p for p in plans if p["status"] == "retired"]
        if approved:
            expect_status(admin, "PATCH", f"bc_plans/{approved[0]['id']}", 400, {"review_date": "2040-01-01"})
        if retired:
            expect_status(admin, "PATCH", f"bc_plans/{retired[0]['id']}", 409, {"document_id": None})
        closed = admin.ok("GET", "bc_incidents?status=closed&order=-declared_at&limit=30")
        linked = 0
        for k in closed:
            plan_rows = viewer.ok("GET", f"bc_incidents/{k['id']}/context")["plans"]
            missing = [p["code"] for p in plan_rows if not p["exercise_id"]]
            assert not missing, (k["code"], missing)
            linked += len(plan_rows)
        if closed:
            expect_status(admin, "POST", f"bc_incidents/{closed[0]['id']}/log", 409,
                          {"kind": "update", "text": "Kabul testi (yazılmaz)"})
        expect_status(unit_user, "GET", "bc_plans/offline", 403)
        viewer.ok("GET", "bc_incidents/active")
        return (f"onaylı {len(approved)}, kalkmış {len(retired)} plan (tarih formdan reddedildi, kalkmış plan kilitli); "
                f"kapanmış {len(closed)} krizde {linked} plan tatbikata bağlı, günlük kilitli; gözden geçirmesi geciken "
                f"BİA {overview['bia_review_overdue']}, plan {overview['plan_review_overdue']}; el kitabı "
                f"{(copy['last_at'] or 'hiç alınmadı')[:10]}{' (yenilenmeli)' if copy['stale'] else ''}")
    check("Süreklilik gözden geçirmesi, kalkmış plan, plan bazında gerçek olay tatbikatı, kriz günlüğü, el kitabı (K-056)",
          bcm_rules)

    def doc_cmdb_rules():
        """Veri yazmayan denetimler (K-057): süreç döngüsü reddedilir, kodlama kuralları tek işlemde (geçersiz değer
        hiçbirini yazmaz), yeni revizyonu sahip veya yönetim başlatır, CMDB panosu tam senkron aralığını verir, MCP
        itmesinde complete ile removed birlikte gönderilemez, bozuk cmdb.rules kaydedilmez."""
        processes = admin.ok("GET", "processes?limit=500")
        child = next((p for p in processes if p.get("parent_id")), None)
        target, parent = (child["parent_id"], child["id"]) if child else (processes[0]["id"], processes[0]["id"])
        expect_status(admin, "PATCH", f"processes/{target}", 400, {"parent_id": parent})
        before = admin.ok("GET", "documents-library")["rules"]["archive_retention_years"]
        expect_status(admin, "POST", "documents-rules", 400, {"values": {"documents.archive_retention_years": before,
                                                                        "documents.check_step": "evet"}})
        expect_status(unit_user, "POST", "documents-rules", 403, {"values": {"documents.archive_retention_years": before}})
        assert admin.ok("GET", "documents-library")["rules"]["archive_retention_years"] == before
        published = [d for d in admin.ok("GET", "documents?status=published&limit=500") if d["owner"] != "kabul.birim"]
        status, reply, _ = unit_user.request("POST", f"documents/{published[0]['id']}/transition",
                                             {"action": "revise", "reason": "periodic_review"})
        assert status == 403, (status, reply)
        status_now = admin.ok("GET", f"documents/{published[0]['id']}")["status"]
        assert status_now == "published", status_now
        board = viewer.ok("GET", "cmdb/status")
        assert board["full_sync_days"] >= 1 and "last_full" in board, board.keys()
        expect_status(admin, "POST", "cmdb/cis/bulk", 400, {"items": [], "complete": True, "removed": ["kabul-yok"]})
        rules = next(p for p in admin.ok("GET", "policies?limit=500") if p["code"] == "cmdb.rules")
        expect_status(admin, "PATCH", f"policies/{rules['id']}", 400, {"value_json": '{"patch": {"enabled": "evet"}}'})
        stale = admin.ok("GET", "cmdb_cis?stale=1&limit=1000")
        return (f"süreç döngüsü reddedildi; kodlama kuralı tek işlemde (geçersizde değişmedi: {before} yıl); birim "
                f"kullanıcısı başkasının dokümanında revizyon başlatamadı; tam senkron aralığı {board['full_sync_days']} "
                f"gün, son tam senkron {(board['last_full'] or 'yok')[:10]}; eski CI {len(stale)}; bozuk kural ve "
                f"çelişkili itme reddedildi")
    check("Süreç döngüsü, kodlama kuralları tek işlemde, revizyon yetkisi, CMDB tam senkron ve kaldırma (K-057)",
          doc_cmdb_rules)

    def datagov_rules():
        """Veri yazmayan denetimler (K-058): tablo ve kolon genel uçtan oluşturulamaz; kullanımda terimi olan seviyede
        CDE/kalite zorunluluğu/sıklık doğrudan değişmez, öneri gerekçe ister, karar yetkisi yönetimdedir; etkin sahip
        tek tanımdır (pano kapsaması = süzgeç = sağlık kontrolü)."""
        for name in ("data_tables", "data_columns"):
            status = admin.request("POST", name, {"name": "kabul_yazilmaz"})[0]
            assert status in (404, 405), (name, status)
        levels = admin.ok("GET", "datagov/definitions")["levels"]
        used = [lv for lv in levels if lv["terms"]]
        pending = [lv for lv in levels if lv["pending"]]
        free = [lv for lv in used if not lv["pending"]]
        if free:
            lv = free[0]
            expect_status(admin, "PATCH", f"data_criticality_levels/{lv['id']}", 400, {"cde": 0 if lv["cde"] else 1})
            expect_status(admin, "POST", f"data_criticality_levels/{lv['id']}/propose", 400, {"cde": 0 if lv["cde"] else 1})
            expect_status(admin, "POST", f"data_criticality_levels/{lv['id']}/decide", 409, {"decision": "reject"})
        if pending:
            lv = pending[0]
            expect_status(admin, "PATCH", f"data_criticality_levels/{lv['id']}", 409,
                          {"review_months": (lv["review_months"] or 12) + 1})
            expect_status(admin, "POST", f"data_criticality_levels/{lv['id']}/decide", 400, {"decision": "kabul"})
        if used:
            expect_status(unit_user, "POST", f"data_criticality_levels/{used[0]['id']}/propose", 403,
                          {"review_months": 6, "note": "Kabul testi (yazılmaz)"})
        mine = admin.ok("GET", "my-work").get("levels_to_approve", [])
        cov = admin.ok("GET", "datagov/overview")["coverage"]
        unowned = admin.ok("GET", "datagov/tables?filter=unowned&limit=1")["total"]
        assert cov["tables"] - cov["owned"] == unowned, (cov["tables"], cov["owned"], unowned)
        health = {c["key"]: c for c in admin.ok("GET", "health-check")["checks"]}
        no_owner = health.get("data_tables_no_owner", {}).get("count", 0)
        assert no_owner == min(unowned, 200), (no_owner, unowned)
        return (f"tablo/kolon elle oluşturma kapalı; {len(used)} seviyede terim var, {len(pending)} seviyede bekleyen "
                f"öneri ({len(mine)} tanesi bu hesabın onayında); yönetilen alan doğrudan değişmedi, gerekçesiz öneri "
                f"ve birim kullanıcısı önerisi reddedildi; sahipsiz tablo pano = süzgeç = sağlık kontrolü = {unowned}")
    check("Katalog yalnızca içe aktarımla, kritiklik seviyesi dört gözle, etkin sahip tek tanım (K-058)", datagov_rules)

    def privacy_rules():
        """Veri yazmayan denetimler (K-059): politika sınırları; başvuru metninde kimlik numarası; saklama süresi;
        faaliyet durum akışı ve "İşleme yapılmamalı" kararı; etkin olmayan faaliyetle veri talebi; yasaklı yapay zekâ
        sistemi ileri aşamaya alınamaz; boşluk analizinde yeniden değerlendirme işareti ve değerlendirme geçmişi."""
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        for code, bad in (("privacy.disposal_interval_months", 7), ("privacy.disposal_failed_action_days", 0),
                          ("privacy.subject_text_checks", ["kabul"]), ("regulation.reassess_months", 0)):
            expect_status(admin, "PATCH", f"policies/{policies[code]['id']}", 400, {"value_json": json.dumps(bad)})
        expect_status(admin, "POST", "subject_requests", 400, {
            "received_on": time.strftime("%Y-%m-%d"), "request_type": "access", "owner": "selin.aydin",
            "description": "Kabul testi: kimlik numaram 10000000146 (sentetik, yazılmaz)"})
        expect_status(admin, "POST", "retention_rules", 400, {"name": "Kabul (yazılmaz)", "period_value": 0, "period_unit": "year",
                                                               "trigger_event": "Kabul", "disposal_method": "deletion"})
        acts = admin.ok("GET", "processing_activities?limit=500")
        by_status = {s: [a for a in acts if a["status"] == s] for s in ("draft", "active", "retired")}
        blocked = [a for a in by_status["draft"] if a["name"] == "Saha ekiplerinde sürekli konum takibi"]
        for a in blocked:
            status, reply, _ = admin.request("PATCH", f"processing_activities/{a['id']}", {"status": "active"})
            assert status == 400 and "etkinleştirilemez" in reply.get("error", ""), status
        if by_status["active"]:
            expect_status(admin, "PATCH", f"processing_activities/{by_status['active'][0]['id']}", 400, {"legal_basis": None})
            expect_status(admin, "PATCH", f"processing_activities/{by_status['active'][0]['id']}", 400, {"status": "draft"})
        if by_status["retired"]:
            expect_status(admin, "PATCH", f"processing_activities/{by_status['retired'][0]['id']}", 400, {"status": "active"})
        personal = admin.ok("GET", "datagov/tables?filter=personal&limit=1")["items"]
        if personal and by_status["draft"]:
            expect_status(admin, "POST", "data_requests", 400, {
                "kind": "extract", "table_id": personal[0]["id"], "purpose": "Kabul testi (yazılmaz)",
                "activity_id": by_status["draft"][0]["id"]})
        banned = [s for s in admin.ok("GET", "ai_systems?limit=500") if s["risk_class"] == "prohibited"
                  and s["lifecycle"] in ("idea", "retired")]
        for s in banned[:1]:
            expect_status(admin, "PATCH", f"ai_systems/{s['id']}", 400, {"lifecycle": "pilot"})
        reclassify = [s for s in admin.ok("GET", "ai_systems?limit=500") if s.get("reclassify_reason")]
        kvkk = admin.ok("GET", "datagov/regulation?code=KVKK")
        reassess = kvkk.get("reassess", 0) if kvkk.get("installed") else 0
        history = 0
        if kvkk.get("installed"):
            assessed = [a for a in kvkk["articles"] if a["assessment"]]
            if assessed:
                history = len(admin.ok("GET", f"datagov/regulation/clauses/{assessed[0]['id']}/history"))
            for a in kvkk["articles"]:
                if a["assessment"] and a["assessment"]["status"] == "compliant" and a["auto_status"] == "non_compliant":
                    assert a["status"] == "non_compliant" and a["reassess"], a["code"]
        return (f"politika sınırları ve başvuru metnindeki kimlik numarası reddedildi; faaliyet akışı korundu "
                f"({len(blocked)} faaliyet 'İşleme yapılmamalı' kararıyla etkinleştirilemedi); {len(banned)} yasaklı, "
                f"{len(reclassify)} yeniden sınıflandırma bekleyen yapay zekâ sistemi; KVKK'da {reassess} madde yeniden "
                f"değerlendirilmeli, ilk değerlendirilen maddenin geçmişinde {history} kayıt")
    check("KVKK ve yapay zekâ kuralları: faaliyet akışı, VKED kararı, imha ve başvuru sınırları, yeniden değerlendirme (K-059)",
          privacy_rules)

    def conflict_rules():
        """Veri yazmayan denetimler (K-060): benzer ad uyarısı; şablon kodu istekten alınmaz; gönderilemeyen bildirimi
        yalnızca Yönetici geçerli kimliklerle yeniden dener; Risk Panosu süzgeci her göstergede; "İştah üstü" tek tanım;
        resmî ilişki gerekçesiz pasifleşmez; test tamamlanma zamanında testi sayar; kırmızı KRİ bildirimi."""
        firm = admin.ok("GET", "suppliers?limit=1&order=id")[0]
        similar = admin.ok("GET", "suppliers/similar?name=" + quote(firm["name"] + " Ltd. Şti."))["items"]
        assert any(i["id"] == firm["id"] for i in similar), firm["code"]
        expect_status(viewer, "GET", "suppliers/similar?name=kabul", 403)
        templates = admin.ok("GET", "survey_templates?limit=1")
        if templates:
            expect_status(admin, "POST", f"survey_templates/{templates[0]['id']}/copy", 400, {"code": "SAB-KABUL"})
        expect_status(admin, "POST", "notifications/retry", 400, {"ids": "kabul"})
        expect_status(viewer, "POST", "notifications/retry", 403, {})
        expect_status(admin, "GET", "risks/overview?company_id=kabul", 400)
        whole = admin.ok("GET", "risks/overview")
        above = admin.ok("GET", "dashboard/summary")["risks"]["above_appetite"]
        health = {c["key"]: c for c in admin.ok("GET", "health-check")["checks"]}
        assert whole["above_appetite"] == above == health["appetite_breach"]["count"], \
            (whole["above_appetite"], above, health["appetite_breach"]["count"])
        scoped = None
        if whole["by_company"]:
            company = whole["by_company"][-1]
            scoped = admin.ok("GET", f"risks/overview?company_id={company['id']}")
            assert scoped["filtered"] and scoped["total"] == company["count"], (scoped["total"], company["count"])
            assert scoped["actions_overdue"] <= whole["actions_overdue"]
            assert sum(k["count"] for k in scoped["kri"]) <= sum(k["count"] for k in whole["kri"])
        official = admin.ok("GET", "clause_links?source=official&active=1&limit=1")
        if official:
            expect_status(admin, "PATCH", f"clause_links/{official[0]['id']}", 400, {"active": 0})
        comp = admin.ok("GET", "grc/compliance")
        assert comp["completed"] <= comp["tested"], (comp["completed"], comp["tested"])
        red = admin.ok("GET", "notifications?event=kri.red&limit=500")
        flagged = admin.ok("GET", "supplier_risks?needs_reassessment=1&limit=500")
        return (f"benzer ad uyarısı {len(similar)} firma; şablon kodu ve geçersiz bildirim kimliği reddedildi; iştah üstü "
                f"pano = Risk Panosu = sağlık kontrolü = {above}; şirket süzgecinde {scoped['total'] if scoped else 0} risk, "
                f"{scoped['actions_overdue'] if scoped else 0} geciken faaliyet; test tamamlanma {comp['completed']}/"
                f"{comp['total_controls']} (test edilen {comp['tested']}); {len(red)} kırmızı KRİ bildirimi, "
                f"{len(flagged)} risk yeniden değerlendirilmeli")
    check("Kod–kılavuz eşitlemesi: benzer ad, şablon kodu, bildirim yeniden deneme, pano süzgeci, iştah üstü, resmî "
          "ilişki, test tamamlanma, kırmızı KRİ (K-060)", conflict_rules)

    def conflict_rules_b():
        """Veri yazmayan denetimler (K-061): sözleşmesiz kritik BİA tedarikçisi kuralı ve sertifika uyarı süresi
        politikası; Rol ve Yetki Matrisi'nde CMDB itmesi; tarihsiz yüksek bulgu reddedilir; tamamlanan denetimin test
        planı dondurulmuş plandan; resmî tatil politikası tarih listesidir."""
        health = {c["key"]: c for c in admin.ok("GET", "health-check")["checks"]}
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        warn = json.loads(policies["certification.warning_days"]["value_json"])
        certs = health.get("certifications_expiring")
        if certs:
            assert f"{warn} gün" in certs["title"], certs["title"]
        bia_dep = health.get("bia_suppliers_no_contract")
        holidays = json.loads(policies["privacy.holidays"]["value_json"]) if "privacy.holidays" in policies else []
        assert isinstance(holidays, list)
        matrix = {r["name"]: r for r in admin.ok("GET", "roles/matrix")["resources"]}
        if "cmdb_cis" in matrix:
            assert "toplu itme" in (matrix["cmdb_cis"]["machine_note"] or ""), matrix["cmdb_cis"]
        expect_status(auditor, "POST", "findings", 400, {"title": "Kabul: tarihsiz yüksek bulgu", "severity": "high"})
        frozen = 0
        for a in admin.ok("GET", "audits?status=completed&limit=5"):
            plan = admin.ok("GET", f"audits/{a['id']}/integrated")
            assert plan["audit"]["frozen"] == bool(a.get("plan_captured_at")), a["code"]
            frozen += 1 if plan["audit"]["frozen"] else 0
        return (f"sözleşmesiz kritik BİA tedarikçisi {bia_dep['count'] if bia_dep else '—'}; sertifika uyarısı {warn} gün "
                f"({certs['count'] if certs else '—'} sertifika); {len(holidays)} resmî tatil; tarihsiz yüksek "
                f"bulgu reddedildi; {frozen} tamamlanmış denetimin test planı dondurulmuş plandan")
    check("Kod–kılavuz eşitlemesi (Bölüm 06–10): kritik BİA tedarikçisi, sertifika uyarısı, CMDB itmesi, hedef tarih, "
          "dondurulmuş plan, resmî tatil (K-061)", conflict_rules_b)

    def platform_gaps():
        """Veri yazmayan denetimler (K-062): giriş sayfası uygulama adını ve süresi dolan oturum iletisini taşır;
        gerekçesiz veya yanlış türde parametre değişikliği reddedilir; eski sürümle güncelleme 409 (yanıt doğrulamadan
        önce döner); ikinci onay listesi; sağlık ağırlıkları ve geçmişi; /ai/status kimlik ister; parti etiketleri."""
        status, page, _ = Client().request("GET", "/login?expired=1")
        html = page.decode("utf-8", "replace") if isinstance(page, bytes) else str(page)
        assert status == 200 and "Oturumunuz" in html and "Tedarik • Giriş" not in html, status
        meta = admin.ok("GET", "metadata")
        assert meta["app_name"] in html, meta["app_name"]
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        for code in ("session.idle_minutes", "session.max_hours", "platform_access.flag_days", "health.thresholds",
                     "health.weights", "policy.dual_control"):
            assert code in policies, code
        warn = policies["schedule.warning_days"]
        changed = json.dumps(json.loads(warn["value_json"]) + 1)
        expect_status(admin, "PATCH", f"policies/{warn['id']}", 400, {"value_json": changed})
        idle = policies["session.idle_minutes"]
        expect_status(admin, "PATCH", f"policies/{idle['id']}", 400,
                      {"value_json": "\"kabul\"", "change_reason": "Kabul testi: yanlış türde değer denemesi"})
        expect_status(admin, "PATCH", f"policies/{warn['id']}", 409, {"value_json": "geçersiz"},
                      headers={"If-Match": "2000-01-01T00:00:00+00:00"})
        dual = json.loads(policies["policy.dual_control"]["value_json"])
        pending = [c for c, p in policies.items() if p.get("pending_value_json")]
        health = admin.ok("GET", "health-check")
        assert set(health["weights"]) == {"critical", "high", "medium", "low"}, health["weights"]
        assert isinstance(health.get("history"), list)
        expect_status(Client(), "GET", "ai/status", 401)
        viewer.ok("GET", "ai/status")
        batch_labels = {o["value"]: o["label"] for f in meta["resources"].get("import_batches", {}).get("fields", [])
                        if f["name"] == "status" for o in f.get("options", [])}
        if batch_labels:
            assert batch_labels.get("dry_run") == "Deneme (yazılmadı)", batch_labels
        return (f"giriş sayfası '{meta['app_name']}'; gerekçesiz ve yanlış türde değişiklik reddedildi; eski sürüm 409; "
                f"ikinci onay listesinde {len(dual)} parametre, {len(pending)} bekleyen öneri; sağlık ağırlıkları "
                f"{health['weights']}, geçmişte {len(health['history'])} gün")
    check("Platform ortak işleyişi: oturum süreleri, parametre gerekçesi ve ikinci onay, eşzamanlı düzenleme, sağlık "
          "geçmişi (K-062)", platform_gaps)

    def automation():
        control = next(c for c in auditor.ok("GET", "controls?limit=200") if c["automation"] == "supplier.owner")
        result = auditor.ok("POST", f"controls/{control['id']}/run", {})
        run = auditor.ok("GET", f"executions/{result['execution_id']}/context")
        assert run["source"] == "system" and run["provenance"]["collection_status"] == "complete"
        assert len(run["provenance"]["result_sha256"]) == 64
        return f"{run['status']}; {run['provenance']['checked']} kayıt denetlendi, {run['provenance']['exceptions']} istisna"
    check("İç otomatik kontrol portal verisinden çalışır", automation)

    def scheduled_jobs():
        jobs = admin.ok("GET", "jobs/status")["jobs"]
        assert len(jobs) == 7, [j["job"] for j in jobs]
        failed = [f"{j['job']}: {j['last_error']}" for j in jobs if j["state"] == "failed"]
        assert not failed, failed
        expect_status(viewer, "GET", "jobs/status", 403)
        return ", ".join(f"{j['job']}={j['state']}" for j in jobs)
    check("Zamanlanmış işlerin son durumu kayıtlı, hata veren iş yok (K-049)", scheduled_jobs)

    def people_fields():
        directory = {p["username"]: p for p in admin.ok("GET", "people")}
        assert directory["ayla.cetin"]["active"] and not directory["eski.personel"]["active"], "demo kişileri"
        checks = {c["key"]: c for c in admin.ok("GET", "health-check", timed="sağlık kontrolü")["checks"]}
        unlinked, inactive = checks["people_unlinked"], checks["people_inactive"]
        assert inactive["count"] >= 1 and all(i.get("resource") for i in unlinked["items"] + inactive["items"])
        viewer_checks = {c["key"] for c in viewer.ok("GET", "health-check")["checks"]}
        assert not {"people_unlinked", "people_inactive"} & viewer_checks
        assert admin.ok("GET", "metadata")["resources"]["engagements"]["people"] == ["business_owner"]
        expect_status(admin, "POST", "org_units", 400, {"name": "Kabul birimi", "manager": "Kabul Ekibi (kullanıcı değil)"})
        return (f"{len(directory)} kişi; kullanıcıya bağlı olmayan {unlinked['count']}, pasif kullanıcıya atanmış "
                f"{inactive['count']} açık kayıt; eşleşmeyen ad reddedildi")
    check("Kişi alanları kullanıcıya bağlı, eşleşmeyen ad reddedilir (K-050)", people_fields)

    def platform_rules():
        """Veri yazmayan denetimler: reddedilen istekler kayıt açmaz (K-051)."""
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        expect_status(admin, "PATCH", f"policies/{policies['schedule.warning_days']['id']}", 400,
                      {"code": "schedule.warning_days_kabul"})
        expect_status(admin, "POST", "policies", 400, {"code": "kabul.uydurma", "value_json": "1"})
        expect_status(admin, "PATCH", f"policies/{policies['core.default_company']['id']}", 400,
                      {"value_json": json.dumps("SRK-KABUL-YOK")})
        statuses = json.loads(policies["engagement.supplier_statuses"]["value_json"])
        assert "terminated" not in statuses, statuses
        ended = [s for s in admin.ok("GET", "suppliers?limit=1000") if s["status"] == "terminated"]
        if ended:       # var olmayan hizmet kimliği: kural çalışmasa bile kayıt açılmaz (yabancı anahtar)
            status, reply = admin.request("POST", "engagements", {"supplier_id": ended[0]["id"],
                                                                  "catalog_item_id": 999999999, "org_unit_id": 999999999})[:2]
            assert status == 400 and "engagement.supplier_statuses" in reply.get("error", ""), (status, reply)
        matrix = admin.ok("GET", "roles/matrix")
        assert any("değiştirilsin" in r["rule"] for r in matrix["segregation"])
        return (f"parametre kodu kilitli, bilinmeyen kod ve geçersiz varsayılan şirket reddedildi; "
                f"yeni angajman yalnızca {', '.join(statuses)} tedarikçiye" + (f"; {len(ended)} sona ermiş tedarikçi" if ended else ""))
    check("Parametre kodu kilitli, sona ermiş tedarikçiye angajman açılmaz (K-051)", platform_rules)

    def performance_rules():
        """Veri yazmayan denetimler (K-052): reddedilen istekler kayıt açmaz; düzeltme izi ve anket yaşam döngüsü okunur."""
        fixes = admin.ok("GET", "sla_measurement_corrections?limit=500", timed="SLA ölçüm düzeltmeleri")
        assert fixes, "düzeltme kaydı yok"
        last = fixes[0]
        measurement = admin.ok("GET", f"sla_measurements/{last['measurement_id']}")
        assert measurement["corrected_by"] and len(last["reason"]) >= 20, (measurement, last)
        status = admin.request("PATCH", f"sla_measurements/{measurement['id']}", {"note": "kabul"})[0]
        assert status in (404, 405), status                           # ölçüm genel güncellemeyle değişmez
        expect_status(admin, "POST", f"sla_measurements/{measurement['id']}/correct", 400,
                      {"actual_value": 1, "reason": "kısa"})
        status, reply = admin.request("POST", "sla_measurements", {"sla_id": 999999999, "period_start": "2099-01-01",
                                                                   "actual_value": 1, "source": "mcp"})[:2]
        assert status == 400 and "Elle" in reply.get("error", ""), (status, reply)   # kişi MCP kaynağı yazamaz
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        expect_status(admin, "PATCH", f"policies/{policies['review.cadence_months']['id']}", 400,
                      {"value_json": json.dumps({"gold": 3})})
        minimum = json.loads(policies["survey.signal_min_responses"]["value_json"])
        templates = admin.ok("GET", "survey_templates?limit=200")
        retired = [t for t in templates if t["status"] == "retired"]
        if retired:
            expect_status(admin, "POST", f"survey_templates/{retired[0]['id']}/retire", 409, {})
        campaigns = admin.ok("GET", "survey_campaigns?status=open&limit=500")
        today = time.strftime("%Y-%m-%d")
        expired = [k for k in campaigns if k.get("closes_on") and str(k["closes_on"])[:10] < today]
        interim = []
        for k in campaigns[:5]:
            result = admin.ok("GET", f"survey_campaigns/{k['id']}/results")
            if not result.get("hidden"):
                assert result["interim"] and result["signal_min_responses"] >= minimum, result.get("signal_min_responses")
                interim.append(result["signal_short_targets"])
        return (f"{len(fixes)} SLA düzeltmesi (izli, gerekçeli); ölçümde genel güncelleme kapalı; kişi MCP kaynağı "
                f"yazamaz; geçersiz takvim parametresi reddedildi; {len(retired)} kaldırılmış şablon; süresi geçmiş açık "
                f"kampanya {len(expired)}; sinyal için en az {minimum} yanıt, açık kampanyalarda eşik altı tedarikçi "
                f"{sum(interim)}")
    check("SLA düzeltmesi izli, kaynak sunucuda, anket yaşam döngüsü (K-052)", performance_rules)

    def risk_rules():
        """Veri yazmayan denetimler (K-053): geçersiz politika, kursuz dövizli kayıp, ikinci RCSA bulgusu reddedilir;
        iştah farkları, dövizli kayıpların TL karşılığı ve portföy kapsamı okunur."""
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        expect_status(admin, "PATCH", f"policies/{policies['risk.levels']['id']}", 400,
                      {"value_json": json.dumps({"low": 9, "medium": 4, "high": 16, "critical": 25})})
        expect_status(admin, "PATCH", f"policies/{policies['quant.iterations']['id']}", 400, {"value_json": "0"})
        expect_status(admin, "PATCH", f"policies/{policies['risk.max_mitigation_pct']['id']}", 400,
                      {"value_json": "0"})
        statements = [a for a in admin.ok("GET", "risk_appetites?limit=200") if a["active"]]
        gaps = 0
        for a in statements:
            affected = admin.ok("GET", f"risk_appetites/{a['id']}/affected")
            assert all(r["appetite"] != a["appetite"] for r in affected["risks"]), a["code"]
            gaps += len(affected["risks"])
        if statements:
            expect_status(admin, "POST", f"risk_appetites/{statements[0]['id']}/apply", 400, {"risk_ids": [999999999]})
        status, reply = admin.request("POST", "loss_events", {"title": "Kabul testi (yazılmaz)", "occurred_on": "2099-01-01",
                                                              "currency": "USD", "gross_loss": 1, "risk_id": 999999999})[:2]
        assert status == 400 and "kur" in reply.get("error", ""), (status, reply)     # kursuz dövizli kayıp yazılmaz
        losses = admin.ok("GET", "loss_events?limit=1000", timed="Kayıp olayları")
        foreign = [x for x in losses if x["currency"] != "TRY"]
        for x in foreign:
            assert x["net_loss_try"] is not None and abs(float(x["net_loss_try"]) - round(float(x["net_loss"])
                                                          * float(x["fx_rate"]), 2)) < 0.01, x["code"]
        linked = [i for i in admin.ok("GET", "rcsa_items?limit=1000") if i.get("finding_id")]
        if linked:
            expect_status(admin, "POST", f"rcsa_items/{linked[0]['id']}/finding", 409, {})
        quant = admin.ok("GET", "risks/quant-summary", timed="Nicel risk özeti")
        cov = quant["coverage"]
        assert cov["included"] <= cov["limit"] and cov["included"] + cov["excluded_quantified"] == cov["quantified"], cov
        common = (quant.get("portfolio") or {}).get("common_cause") or {}
        return (f"geçersiz seviye sınırı, benzetim sayısı ve katkı sınırı reddedildi; {len(statements)} iştah beyanında "
                f"{gaps} farklı eşikli risk; kursuz dövizli kayıp reddedildi, {len(foreign)} dövizli kayıp TL karşılığıyla; "
                f"{len(linked)} RCSA kaleminde ikinci bulgu reddedildi; portföy {cov['included']}/{cov['quantified']} nicel "
                f"risk, {cov['unquantified']} nicelleştirilmemiş, ortak neden grubu {common.get('groups', 0)}")
    check("İştah beyanı, seviye sınırı, dövizli kayıp, tek bulgu, portföy kapsamı (K-053)", risk_rules)

    def second_line_rules():
        """Veri yazmayan denetimler (K-054): istemciden resmî ilişki kaynağı, düzey farkı kabul edilmeden onay ve
        gerekçesiz vekâleten karar reddedilir; ikinci hat rolü, politikalar ve test sıklığı okunur."""
        clauses = admin.ok("GET", "clauses?limit=2")
        if len(clauses) == 2:
            status, reply = admin.request("POST", "clause_links", {"from_clause_id": clauses[0]["id"],
                                                                   "to_clause_id": clauses[1]["id"], "source": "official"})[:2]
            assert status == 400 and "kütüphane kurulumu" in reply.get("error", ""), (status, reply)
        policies = {p["code"]: p for p in admin.ok("GET", "policies?limit=500")}
        second = json.loads(policies["roles.auditor_second_line"]["value_json"])
        separation = json.loads(policies["platform_access.apply_separation"]["value_json"])
        expect_status(admin, "PATCH", f"policies/{policies['roles.auditor_second_line']['id']}", 400,
                      {"value_json": json.dumps("evet")})
        matrix = admin.ok("GET", "roles/matrix")
        roles = {r["code"]: r for r in matrix["roles"]}
        assert roles["COMPLIANCE"]["entra_role"] == "KS.TDR.Compliance", roles.get("COMPLIANCE")
        obligations = next(r for r in matrix["resources"] if r["name"] == "obligations")
        assert obligations["policy_guarded"] and obligations["roles"]["COMPLIANCE"]["write"] == "full", obligations
        assert (obligations["roles"]["AUDITOR"]["write"] == "none") == (second is not True), obligations["roles"]["AUDITOR"]
        summary = admin.ok("GET", "policy_exceptions/summary")
        gaps = summary["level_gap"]
        requested = [e for e in gaps if e["status"] == "requested"]
        if requested:       # kabul edilmeden onaylanmaz (409: kayıt değişmez)
            status, reply = admin.request("POST", f"policy_exceptions/{requested[0]['id']}/decide",
                                          {"decision": "approve", "note": "Kabul testi (yazılmaz)"})[:2]
            assert status in (403, 409), (status, reply)
        me = admin.ok("GET", "metadata")["user"]["username"]
        behalf = proxy = 0
        for review in admin.ok("GET", "platform_access_reviews?status=open&limit=50"):
            ctx_ = admin.ok("GET", f"platform_access_reviews/{review['id']}/context")
            behalf += ctx_["on_behalf"]
            if review["reviewer"] != me and not proxy:
                item = next((i for i in ctx_["items"] if i["username"] != me and not i["applied"]), None)
                if item:
                    status, reply = admin.request("POST", f"platform_access_items/{item['id']}/decide", {"decision": "keep"})[:2]
                    assert status == 400 and "gerekçe" in reply.get("error", ""), (status, reply)
                    proxy = 1
        controls = admin.ok("GET", "controls?limit=1000")
        separate = sum(1 for k in controls if k.get("test_frequency") and k["test_frequency"] != k["frequency"])
        return (f"istemciden resmî ilişki kaynağı reddedildi; Uyum Sorumlusu rolü (KS.TDR.Compliance) matriste, "
                f"Denetçinin ikinci hat yazması {'açık' if second is True else 'kapalı'}; düzey farklı istisna "
                f"{len(gaps)} ({len(requested)} karar bekliyor, kabulsüz onay reddedildi); vekâleten karar "
                f"{behalf}, gerekçesiz vekâleten karar {'reddedildi' if proxy else 'denenmedi'}; uygulamada görev "
                f"ayrılığı {'açık' if separation is not False else 'kapalı'}; ayrı test sıklıklı kontrol {separate}")
    check("İlişki kaynağı, ikinci hat rolü, düzey farkı, vekâleten karar, test sıklığı (K-054)", second_line_rules)

    def compliance():
        data = admin.ok("GET", "grc/overview", timed="GRC genel bakış")
        assert len(data["standards"]) >= 3 and data["controls"]["total_controls"] >= 30
        iso = next(s for s in data["standards"] if s["code"] == "ISO/IEC 27001")
        detail = admin.ok("GET", f"grc/compliance?standard_id={iso['id']}", timed="uyum göstergesi")
        assert detail["framework_coverage_pct"] is not None and "sertifikasyon" in detail["disclaimer"]
        expect_status(admin, "GET", "grc/compliance?standard_id=abc", 400)
        return (f"{data['controls']['total_controls']} kontrol, başarı %{data['controls']['pass_pct']}, "
                f"ISO 27001 madde kapsaması %{detail['framework_coverage_pct']}")
    check("Uyum göstergesi", compliance)

    def regulation_ai_roles():
        kvkk = admin.ok("GET", "datagov/regulation?code=KVKK", timed="KVKK boşluk analizi")
        assert kvkk["installed"] and kvkk["applicable"] == 12 and len(kvkk["articles"]) == 36
        assert sum(1 for a in kvkk["articles"] if a["indicators"]) >= 8
        gdpr = admin.ok("GET", "datagov/regulation?code=GDPR")
        assert gdpr["installed"] and gdpr["crosswalk"]["links"] >= 26
        ai = admin.ok("GET", "datagov/ai", timed="yapay zekâ envanteri")
        assert ai["active"] >= 6 and ai["by_class"]["high"] >= 1
        sid = next(s["id"] for s in ai["systems"] if s["risk_class"] == "unassessed")
        expect_status(viewer, "POST", f"ai_systems/{sid}/classify", 403, {"answers": {}})
        expect_status(viewer, "GET", "roles/matrix", 403)
        matrix = admin.ok("GET", "roles/matrix", timed="rol ve yetki matrisi")
        roles = {r["code"]: r for r in matrix["roles"]}
        assert roles["ADMIN"]["writable"] > roles["AUDITOR"]["writable"] > 0 and roles["VIEWER"]["writable"] == 0
        assert auditor.ok("GET", "roles/matrix")["resources"]
        return (f"KVKK skoru {kvkk['score']}, {kvkk['counts'].get('non_compliant', 0)} uyumsuz madde; {ai['active']} yapay zekâ sistemi; "
                f"matriste {len(matrix['resources'])} kaynak")
    check("KVKK/GDPR boşluk analizi, yapay zekâ envanteri, rol matrisi", regulation_ai_roles)

    def guides():
        idx = viewer.ok("GET", "help", timed="kullanım kılavuzu")
        assert len(idx["guides"]) >= 15 and any(g["key"] == "goruntuleyici" and g["recommended"] for g in idx["guides"])
        g = viewer.ok("GET", "help/guide?key=kvkk")
        assert g["sections"] and g["blocks"]
        hits = viewer.ok("GET", "help/search?q=" + quote("geçici parola"))["results"]
        assert hits
        return f"{len(idx['guides'])} kılavuz, {len(idx['context'])} ekranda bağlama duyarlı yardım; arama {len(hits)} sonuç"
    check("Kullanım kılavuzu (görüntüleyici)", guides)

    def risk():
        units = admin.ok("GET", "risk_catalog?limit=50")
        template = units[0]
        risk_id = admin.ok("POST", "supplier_risks", {
            "title": f"KABUL <img src=x onerror=alert(1)> {template['title']}", "category": template["category"],
            "entity_name": "Kabul testi hizmeti", "catalog_id": template["id"], "cause": template["cause"],
            "risk_event": template["risk_event"], "consequence": template["consequence"], "likelihood": 4, "impact": 4,
            "appetite": 8, "owner": "kabul.denetci", "review_date": date.today().replace(year=date.today().year + 1).isoformat()})["id"]
        result = admin.ok("POST", f"supplier_risks/{risk_id}/assessments", {"rationale": "Kabul testi değerlendirmesi",
                          "mitigations": [{"title": "Kontrol", "weight": "high"}, {"title": "Prosedür", "weight": "low", "effectiveness": "partial"}]})
        assert abs(result["residual"] - 16 * (1 - 0.7)) < 0.01, result
        ctx["risk_id"] = risk_id
        return f"katalogdan kurumsal risk; içsel 16 → artık {result['residual']:.1f} (iştah 8)"
    check("Risk kaydı: katalogdan kurumsal risk ve değerlendirme", risk)

    def xss():
        page.goto(BASE + f"/#/r/supplier_risks/{ctx['risk_id']}")
        expect(page.locator("#detailTitle")).to_contain_text("<img src=x onerror=alert(1)>", timeout=20000)
        page.wait_for_timeout(800)
        assert not dialogs, dialogs
        assert page.locator("#detail img").count() == 0
        return "HTML olarak yorumlanmadı, betik çalışmadı"
    check("XSS: kullanıcı verisi metin olarak gösterilir (tarayıcı)", xss)

    def firms():
        """K-044: bir tüzel kişi bir kez; tedarikçi ve müşteri ilişkisi aynı kayıtta, müşteri şirketi firmaya bağlı."""
        both = [f for f in admin.ok("GET", "suppliers?relation=customer&limit=1000")
                if "supplier" in (f["relation_kinds"] or "").split(",")]
        assert both, "hem tedarikçi hem müşteri olan firma yok"
        kinds = {k for f in admin.ok("GET", "suppliers?limit=1000") for k in (f["relation_kinds"] or "").split(",") if k}
        assert {"supplier", "customer", "partner", "certification_body"} <= kinds, kinds
        firm = both[0]
        context = admin.ok("GET", f"suppliers/{firm['id']}/context")
        assert {"supplier", "customer"} <= {r["relation"] for r in context["relations"]}, context["relations"]
        expect_status(admin, "POST", "suppliers", 400, {"name": firm["name"].upper(), "relation_kinds": "customer"})
        expect_status(admin, "POST", "engagements", 400, {"supplier_id": admin.ok(
            "GET", "suppliers?relation=certification_body&limit=1")[0]["id"], "catalog_item_id": 1, "org_unit_id": 1})
        page.goto(BASE + f"/#/r/suppliers/{firm['id']}")
        expect(page.locator("#detailKicker")).to_contain_text("Firma 360", timeout=20000)
        expect(page.locator("#detail .rel-row")).to_have_count(len(context["relations"]), timeout=20000)
        page.locator("#detail").screenshot(path=str(out / "10-firma-360.png"))
        page.keyboard.press("Escape")
        return (f"{len(both)} firma hem tedarikçi hem müşteri; {len(kinds)} ilişki türü kullanımda; "
                "mükerrer firma ve tedarikçi olmayana angajman reddedildi")
    check("Firma: tek kayıt, birden çok ilişki türü (K-044)", firms)

    # ------------------------------------------------------------ istek güvenliği
    def request_security():
        expect_status(admin, "POST", "org_units", 403, {"name": "KABUL"}, origin="https://kotu.example")
        expect_status(admin, "POST", "org_units", 403, {"name": "KABUL"}, origin=None)
        expect_status(admin, "POST", "supplier_risks", 400, {"idempotency_key": "kisa", "code": "x"})
        status = admin.request("POST", "org_units", raw=b'{"name":"' + b"A" * (3 * 1024 * 1024) + b'"}')[0]
        assert status == 413, status
        status, payload, _ = admin.request("GET", "suppliers?limit=abc")
        assert status in (200, 400), status
        status, payload, _ = admin.request("GET", "/api/tdr/../../etc/passwd")
        assert status in (400, 404), status
        return "yabancı veya eksik Origin 403, hatalı işlem anahtarı 400, 3 MB gövde 413, yol geçişi yok"
    check("CSRF, işlem anahtarı, gövde sınırı", request_security)

    def rate_limit():
        probe = Client()
        codes = [probe.request("POST", "/api/login", {"username": f"kabul.yok.{RUN}", "password": "x"})[0] for _ in range(9)]
        assert codes[:8] == [401] * 8 and codes[8] == 429, codes
        status = Client().request("POST", "/api/login", {"username": "kabul.denetci", "password": "yanlis"})[0]
        assert status == 401, status       # başka kullanıcı etkilenmez
        return "8 hatalı denemeden sonra 429; diğer hesaplar etkilenmez"
    check("Giriş hız sınırı (vekil arkasında istemci adresiyle)", rate_limit)

    # ------------------------------------------------------------ MCP
    def mcp():
        key = os.environ.get("TDR_MCP_KEY")
        if not key:
            return "MCP anahtarı verilmedi; atlandı"
        m = Client(key=key)
        expect_status(m, "GET", "/api/health", 200)
        expect_status(m, "GET", "users", 403)
        expect_status(m, "POST", "suppliers", 403, {"name": "KABUL-M"})
        expect_status(m, "GET", "export/suppliers?format=xlsx", 403)
        expect_status(m, "GET", "bc_incidents/active", 403)                 # K-056: etkin kriz listesi rol ister
        expect_status(Client(key="yanlis" * 8), "GET", "suppliers", 401)
        # bu ay ölçümü olmayan bir SLA seçilir; önceki kabul çalıştırmaları ve tekrar önbelleğinin süresi (24 saat) sonucu
        # etkilemez. Hepsi ölçülmüşse aynı dönemin ikinci ölçümünün reddedildiği denetlenir.
        period = date.today().replace(day=1).isoformat()
        measured = {r["sla_id"] for r in m.ok("GET", f"sla_measurements?period_start={period}&limit=5000")}
        slas = m.ok("GET", "sla_definitions?active=1&limit=1000")
        sla = next((s for s in slas if s["id"] not in measured), slas[0])
        body = {"sla_id": sla["id"], "period_start": period, "actual_value": 99.71, "source": "mcp",
                "note": "kabul testi", "idempotency_key": f"kabul-sla-{sla['id']}-{period}-{RUN}"}
        status, first, _ = m.request("POST", "sla_measurements", body)
        if sla["id"] in measured:
            assert status == 409, (status, first)
            sla_note = "bu ay tüm SLA'lar ölçülmüş; aynı dönemin ikinci ölçümü reddedildi"
        else:
            assert status in (200, 201), (status, first)
            status, again, _ = m.request("POST", "sla_measurements", body)
            assert status == 200 and again.get("replayed"), (status, again)
            assert m.request("POST", "sla_measurements", {**body, "actual_value": 50})[0] == 409
            sla_note = "SLA ölçümü tekrar korumalı"
        controls = m.ok("GET", "controls?execution_mode=automatic&limit=200")
        auto = next(c for c in controls if not c["automation"] and c["active"])     # dış (MCP) otomatik kontrol
        manual = next(c for c in m.ok("GET", "controls?execution_mode=manual&limit=200"))
        assert m.request("POST", "executions", {"control_id": manual["id"], "status": "pass", "source": "mcp"})[0] == 403
        assert m.request("POST", "executions", {"control_id": auto["id"], "status": "pass", "source": "mcp",
                                                "provenance": {"collection_status": "partial"}})[0] == 400
        result = m.ok("POST", "executions", {"control_id": auto["id"], "status": "pass", "source": "mcp",
                                            "details": "kabul testi", "provenance": {"collection_status": "complete", "query": "kabul:v1"},
                                            "idempotency_key": f"kabul-exec-{RUN}"})
        replay = m.ok("POST", "executions", {"control_id": auto["id"], "status": "pass", "source": "mcp",
                                            "details": "kabul testi", "provenance": {"collection_status": "complete", "query": "kabul:v1"},
                                            "idempotency_key": f"kabul-exec-{RUN}"})
        assert replay["execution_id"] == result["execution_id"] and replay["replayed"]
        assert m.request("GET", f"evidence/{ctx['evidence']['id']}/files/1")[0] == 403
        return f"en az yetki; {sla_note}; otomatik kontrol sonucu tekrar korumalı; manuel kontrole ve dosyaya erişemez"
    check("MCP anahtarı: en az yetki ve tekrar koruması", mcp)

    # ------------------------------------------------------------ yanıt süreleri ve dar ekran
    def performance():
        for name, path in (("genel bakış özeti", "dashboard/summary"), ("takvim", "schedule"),
                           ("tedarikçi listesi", "suppliers?limit=1000"), ("tedarikçi 360", "suppliers/1/context"),
                           ("SLA ölçümleri", "sla_measurements?limit=1000"), ("risk kaydı", "supplier_risks?limit=1000"),
                           ("bulgular", "findings?limit=1000"), ("kontroller", "controls?limit=1000")):
            for _ in range(3):
                admin.ok("GET", path, timed=name)
        worst = {}
        for t in TIMINGS:
            if not t["name"].startswith("ekran:"):
                worst[t["name"]] = max(worst.get(t["name"], 0), t["ms"])
        slow = {k: v for k, v in worst.items() if v > 1500}
        assert not slow, slow
        return "en yavaş: " + ", ".join(f"{k} {v} ms" for k, v in sorted(worst.items(), key=lambda x: -x[1])[:4])
    check("Yanıt süreleri (uzak istemciden, 1,5 sn sınırı)", performance)

    def mobile():
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(BASE + "/#/compliance")
        expect(page.locator("#content")).to_contain_text("Standartlara göre", timeout=20000)
        page.wait_for_timeout(800)
        width = page.evaluate("document.documentElement.scrollWidth")
        page.screenshot(path=str(out / "07-mobil-uyum.png"), full_page=True)
        open_list("r/suppliers", "Firmalar")
        page.locator("[data-row]").first.click()
        page.wait_for_timeout(500)
        page.screenshot(path=str(out / "08-mobil-tedarikci.png"), full_page=True)
        if width > 400:
            page.goto(BASE + "/#/compliance")
            page.wait_for_timeout(1500)
            offenders = page.evaluate("""() => [...document.querySelectorAll('#main *')].filter(el => {
                const r = el.getBoundingClientRect(), p = el.parentElement && el.parentElement.getBoundingClientRect();
                return r.width > 0 && r.right > 392 && (!p || p.right <= 392); }).slice(0, 6).map(el =>
                el.tagName + '.' + el.className + ' ' + Math.round(el.getBoundingClientRect().right))""")
            raise AssertionError(f"yatay taşma: {width}px; {offenders}")
        return f"390 px genişlikte yatay taşma yok ({width}px)"
    check("Dar ekran (telefon)", mobile)

    def cleanup():
        for name in ("kabul.denetci", "kabul.birim", "kabul.izleyici"):
            if ctx.get(name + ".id"):
                admin.ok("PATCH", f"users/{ctx[name + '.id']}", {"is_active": 0})
        expect_status(ctx["kabul.denetci"], "GET", "suppliers", 401)
        return "test hesapları devre dışı; oturumları kapandı"
    check("Temizlik: test hesapları devre dışı", cleanup)
    finish(out, browser, pw)


def finish(out, browser, pw):
    browser.close()
    pw.stop()
    passed = sum(r["ok"] for r in RESULTS)
    summary = {"base": BASE, "run": RUN, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "passed": passed, "failed": len(RESULTS) - passed, "results": RESULTS, "timings": TIMINGS}
    (out / "sonuc.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# Kabul testi — {BASE}", "", f"{passed}/{len(RESULTS)} senaryo geçti ({summary['at']})", "",
             "| Sonuç | Senaryo | Ayrıntı |", "| --- | --- | --- |"]
    lines += [f"| {'✅' if r['ok'] else '❌'} | {r['name']} | {str(r['detail']).replace('|', '/')} |" for r in RESULTS]
    (out / "ozet.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print(f"\n{passed}/{len(RESULTS)} senaryo geçti")
    sys.exit(0 if passed == len(RESULTS) else 1)


if __name__ == "__main__":
    main()
