"""İki adımlı doğrulama (TOTP, K-073; analiz PLT-AN-06) ve QR kodu üretimi testleri.

Hesaplar, parolalar, TOTP sırları ve sır saklama anahtarı sentetiktir; anahtar dosyası testin geçici dizininde üretilir.
TOTP saati `mfa.clock` ile sabitlenir; kodlar testte RFC 6238 ile hesaplanır. QR kodu, standardın tablolarıyla
(biçim ve sürüm bilgisi, kapasite, hizalama, blok yapısı) ve testteki bağımsız küçük bir çözücüyle denetlenir.
"""
import base64
import contextlib
import io
import json
import os
import re
import unittest
from unittest import mock

from test_kimlik import LOCAL_HOST, LOCAL_ORIGIN, cookie_of
from test_tedarik import KEY, PG_URL, Base

from tedarik import bootstrap, dataio, mfa, qr
from tedarik.http import MFA_SETUP_MESSAGE
from tedarik.secretbox import generate_key

try:
    import cryptography  # noqa: F401
    HAS_CRYPTO = True
except ImportError:                     # SQLite CI işi yalnızca standart kütüphaneyle çalışır
    HAS_CRYPTO = False

RFC_SEED = b"12345678901234567890"                 # RFC 4226 / 6238 test sırrı
T0 = 1_900_000_005                                # bir 30 saniyelik adımın 5. saniyesi
REASON = "Telefon değişti; sentetik test gerekçesi"


def payload_of(reply):
    return getattr(reply, "payload", reply)


def html_of(reply):
    content = reply.payload.content
    return content.decode("utf-8") if isinstance(content, bytes) else content


# ------------------------------------------------------------------ algoritma

class Algoritma(unittest.TestCase):
    def test_rfc4226_hotp_vektorleri(self):
        expected = ["755224", "287082", "359152", "969429", "338314",
                    "254676", "287922", "162583", "399871", "520489"]
        self.assertEqual([mfa.hotp(RFC_SEED, i) for i in range(10)], expected)

    def test_rfc6238_totp_vektorleri(self):
        vectors = {59: "94287082", 1111111109: "07081804", 1111111111: "14050471", 1234567890: "89005924",
                   2000000000: "69279037", 20000000000: "65353130"}
        for at, code in vectors.items():
            self.assertEqual(mfa.totp(RFC_SEED, at, digits=8), code)
            self.assertEqual(mfa.totp(RFC_SEED, at), code[-6:])            # 6 hane: aynı değerin son 6 hanesi
        self.assertEqual(mfa.totp(b"12345678901234567890123456789012", 59, 8, "sha256"), "46119246")
        self.assertEqual(mfa.totp(b"1234567890" * 6 + b"1234", 59, 8, "sha512"), "90693936")

    def test_pencere_ve_tekrar_oynatma(self):
        at = 1111111111
        step = at // 30
        for offset in (-1, 0, 1):                                            # ±1 adım saat kayması
            self.assertEqual(mfa.match(RFC_SEED, mfa.hotp(RFC_SEED, step + offset), at), (step + offset, False))
        for offset in (-2, 2):
            self.assertEqual(mfa.match(RFC_SEED, mfa.hotp(RFC_SEED, step + offset), at), (None, False))
        self.assertEqual(mfa.match(RFC_SEED, mfa.hotp(RFC_SEED, step), at, last_step=step), (None, True))
        self.assertEqual(mfa.match(RFC_SEED, mfa.hotp(RFC_SEED, step - 1), at, last_step=step), (None, True))
        self.assertEqual(mfa.match(RFC_SEED, mfa.hotp(RFC_SEED, step + 1), at, last_step=step), (step + 1, False))
        with mock.patch.object(mfa, "clock", lambda: at):                   # zaman verilmezse saat okunur
            self.assertEqual(mfa.totp(RFC_SEED), "050471")

    def test_kod_bicimi(self):
        self.assertEqual(mfa.normalize(" 123 456\n"), "123456")
        for bad in ("12345", "1234567", "12345a", "", "١٢٣٤٥٦", 123456, None, "1" * 30):
            self.assertIsNone(mfa.normalize(bad), bad)

    def test_sir_ve_anahtar_uri(self):
        secret = mfa.new_secret()
        self.assertEqual(len(secret), 32)
        self.assertTrue(set(secret) <= set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"))
        self.assertEqual(len(mfa.secret_bytes(secret)), 20)
        self.assertNotEqual(secret, mfa.new_secret())
        self.assertEqual(mfa.grouped("ABCDEFGHIJKLMNOP"), "ABCD EFGH IJKL MNOP")
        self.assertEqual(mfa.otpauth_uri("JBSWY3DPEHPK3PXP", "zeynep.kaya", "Örnek GRC"),
                         "otpauth://totp/%C3%96rnek%20GRC:zeynep.kaya?secret=JBSWY3DPEHPK3PXP&issuer=%C3%96rnek%20GRC"
                         "&algorithm=SHA1&digits=6&period=30")

    def test_dis_denetci_kurulum_yollarini_kullanir(self):
        from tedarik.http import MFA_SETUP_ROUTES, external_allowed
        for method, path in (("GET", "/mfa"), ("GET", "/api/mfa"), ("POST", "/api/mfa/setup"),
                             ("POST", "/api/mfa/confirm"), ("POST", "/api/mfa/disable")):
            self.assertTrue(external_allowed(method, path), path)
        self.assertNotIn("/api/mfa/disable", MFA_SETUP_ROUTES)              # kapıdayken kapatma yok


# ------------------------------------------------------------------ QR kodu

# Standart (ISO/IEC 18004) tablolarından, M düzeyi: sürüm -> (toplam kod sözcüğü, kalan bit, blok sayısı,
# blok başına hata düzeltme kod sözcüğü, hizalama deseni merkezleri)
STANDARD = {1: (26, 0, 1, 10, []), 2: (44, 7, 1, 16, [6, 18]), 7: (196, 0, 4, 18, [6, 22, 38]),
            8: (242, 0, 4, 22, [6, 24, 42]), 9: (292, 0, 5, 22, [6, 26, 46]), 10: (346, 0, 5, 26, [6, 28, 50]),
            40: (3706, 0, 49, 28, [6, 30, 58, 86, 114, 142, 170])}
FORMAT_M = ["101010000010010", "101000100100101", "101111001111100", "101101101001011",
            "100010111111001", "100000011001110", "100111110010111", "100101010100000"]
VERSION_INFO = {7: 0x07C94, 8: 0x085BC, 9: 0x09A99, 10: 0x0A4D3, 40: 0x28C69}
CAPACITY_M = {1: 14, 2: 26, 5: 84, 7: 122, 8: 152, 10: 213, 20: 666, 40: 2331}
MASKS = [lambda i, j: (i + j) % 2 == 0, lambda i, j: i % 2 == 0, lambda i, j: j % 3 == 0,
         lambda i, j: (i + j) % 3 == 0, lambda i, j: (i // 2 + j // 3) % 2 == 0,
         lambda i, j: (i * j) % 2 + (i * j) % 3 == 0, lambda i, j: ((i * j) % 2 + (i * j) % 3) % 2 == 0,
         lambda i, j: ((i + j) % 2 + (i * j) % 3) % 2 == 0]           # i satır, j sütun


def _gf():
    exp, log, x = [0] * 512, [0] * 256, 1
    for i in range(255):
        exp[i], log[x] = x, i
        x = (x << 1) ^ (0x11D if x & 0x80 else 0)
    for i in range(255, 512):
        exp[i] = exp[i - 255]
    return exp, log


GF_EXP, GF_LOG = _gf()


def gf_mul(a, b):
    return 0 if not a or not b else GF_EXP[GF_LOG[a] + GF_LOG[b]]


def function_modules(version):
    n = 4 * version + 17
    fixed = {(x, y) for y in range(n) for x in range(n)
             if (x < 9 and y < 9) or (x >= n - 8 and y < 9) or (x < 9 and y >= n - 8) or x == 6 or y == 6
             or (version >= 7 and ((n - 11 <= x < n - 8 and y < 6) or (n - 11 <= y < n - 8 and x < 6)))}
    centers = STANDARD[version][4]
    last = len(centers) - 1
    for i, cy in enumerate(centers):
        for j, cx in enumerate(centers):
            if (i, j) not in ((0, 0), (0, last), (last, 0)):
                fixed |= {(cx + dx, cy + dy) for dx in range(-2, 3) for dy in range(-2, 3)}
    return fixed


def svg_matrix(data_uri):
    """Sayfadaki `<img>` SVG'sinden modül matrisi (4 modül sessiz bölge)."""
    svg = base64.b64decode(data_uri.split(",", 1)[1]).decode("ascii")
    size = int(re.search(r'viewBox="0 0 (\d+) \d+"', svg).group(1)) - 8
    m = [[False] * size for _ in range(size)]
    for x, y in re.findall(r"M(\d+),(\d+)h1v1h-1z", svg):
        m[int(y) - 4][int(x) - 4] = True
    return m


def decode(test, m):
    """Küçük bağımsız çözücü: biçim bilgisi → maske → zikzak okuma → bloklar → Reed–Solomon sendromları → bayt kipi."""
    n = len(m)
    version = (n - 17) // 4
    total, remainder, blocks, ecc, _ = STANDARD[version]
    bit = "".join
    first = bit("1" if m[8][x] else "0" for x in (0, 1, 2, 3, 4, 5, 7, 8)) + \
        bit("1" if m[y][8] else "0" for y in (7, 5, 4, 3, 2, 1, 0))
    second = bit("1" if m[y][8] else "0" for y in range(n - 1, n - 8, -1)) + \
        bit("1" if m[8][x] else "0" for x in range(n - 8, n))
    test.assertEqual(first, second)
    test.assertIn(first, FORMAT_M)                                          # M düzeyi, geçerli BCH kodu
    mask = MASKS[FORMAT_M.index(first)]
    test.assertTrue(m[n - 8][8])                                            # koyu modül
    if version >= 7:
        for a, b in ((0, 1), (1, 0)):
            bits = 0
            for i in range(18):
                pos = (n - 11 + i % 3, i // 3)
                x, y = pos[a], pos[b]
                bits |= int(m[y][x]) << i
            test.assertEqual(bits, VERSION_INFO[version])
    fixed = function_modules(version)
    stream, x, upward = [], n - 1, True
    while x > 0:
        if x == 6:
            x -= 1
        for y in (range(n - 1, -1, -1) if upward else range(n)):
            for col in (x, x - 1):
                if (col, y) not in fixed:
                    stream.append(int(m[y][col]) ^ int(mask(y, col)))
        upward, x = not upward, x - 2
    test.assertEqual(len(stream), total * 8 + remainder)
    words = [int(bit(map(str, stream[i:i + 8])), 2) for i in range(0, total * 8, 8)]
    data_total = total - blocks * ecc
    longs = data_total % blocks
    sizes = [data_total // blocks + (1 if b >= blocks - longs else 0) for b in range(blocks)]
    data, k = [[] for _ in range(blocks)], 0
    for i in range(max(sizes)):
        for b in range(blocks):
            if i < sizes[b]:
                data[b].append(words[k])
                k += 1
    parity = [[] for _ in range(blocks)]
    for i in range(ecc):
        for b in range(blocks):
            parity[b].append(words[k])
            k += 1
    for b in range(blocks):                                                 # geçerli RS kod sözcüğü: sendromlar 0
        for j in range(ecc):
            acc = 0
            for word in data[b] + parity[b]:
                acc = gf_mul(acc, GF_EXP[j]) ^ word
            test.assertEqual(acc, 0, (version, b, j))
    bits = bit(format(w, "08b") for block in data for w in block)
    test.assertEqual(bits[:4], "0100")                                     # bayt kipi
    count_bits = 8 if version < 10 else 16
    length = int(bits[4:4 + count_bits], 2)
    start = 4 + count_bits
    payload = bytes(int(bits[start + 8 * i:start + 8 * i + 8], 2) for i in range(length))
    rest = bits[start + 8 * length:]
    test.assertEqual(rest[:4], "0" * min(4, len(rest)))
    pad_from = (start + 8 * length + min(4, len(rest)) + 7) // 8
    flat = [w for block in data for w in block]
    test.assertEqual(flat[pad_from:], [0xEC, 0x11] * ((len(flat) - pad_from) // 2) + [0xEC] * ((len(flat) - pad_from) % 2))
    return version, payload


class QrKodu(unittest.TestCase):
    def test_reed_solomon_bilinen_vektor(self):
        # "HELLO WORLD", 1-M veri kod sözcükleri ve bilinen 10 hata düzeltme kod sözcüğü
        data = [32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17]
        self.assertEqual(qr.ec_codewords(data, 10), [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])

    def test_standart_tablolari(self):
        self.assertEqual([format(qr.format_bits(mask), "015b") for mask in range(8)], FORMAT_M)
        for version, bits in VERSION_INFO.items():
            self.assertEqual(qr.version_bits(version), bits)
        for version, capacity in CAPACITY_M.items():
            self.assertEqual(qr.capacity(version), capacity, version)
        for version, (total, remainder, blocks, ecc, centers) in STANDARD.items():
            self.assertEqual(qr.alignment_positions(version), centers)
            self.assertEqual((qr.raw_modules(version), qr.BLOCKS[version], qr.ECC_PER_BLOCK[version]),
                             (total * 8 + remainder, blocks, ecc))
        self.assertEqual(qr.alignment_positions(32), [6, 34, 60, 86, 112, 138])     # standardın istisnai satırı

    def test_uretilen_kodlar_cozulur(self):
        uri = mfa.otpauth_uri("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP", "zeynep.kaya", "GRC Platformu")
        cases = [("ORNEK-QR-14bay", 1), ("Örnek QR metni 2", 2), ("a" * 110, 7), (uri, 8),
                 ("İki adımlı doğrulama; şçğüöı " * 5, 10), ("z" * 2331, 40)]
        for text, version in cases:
            m = qr.matrix(text)
            self.assertEqual(len(m), 4 * version + 17)
            self.assertEqual(decode(self, m), (version, text.encode("utf-8")))
            finder = ["1111111", "1000001", "1011101", "1011101", "1011101", "1000001", "1111111"]
            n = len(m)
            for ox, oy in ((0, 0), (n - 7, 0), (0, n - 7)):
                self.assertEqual(["".join("1" if m[oy + y][ox + x] else "0" for x in range(7)) for y in range(7)],
                                 finder)
            self.assertEqual([m[6][x] for x in range(8, n - 8)], [x % 2 == 0 for x in range(8, n - 8)])

    def test_svg_veri_adresi(self):
        uri = qr.svg_data_uri("otpauth://totp/GRC:ali?secret=JBSWY3DPEHPK3PXP")
        self.assertTrue(uri.startswith("data:image/svg+xml;base64,"))
        svg = base64.b64decode(uri.split(",", 1)[1]).decode("ascii")
        self.assertTrue(svg.startswith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 41 41"'))  # 33 + 2x4
        self.assertNotIn("http://", svg.replace("http://www.w3.org/2000/svg", ""))           # dış kaynak yok
        self.assertIsNone(qr.svg_data_uri("x" * 2332))                     # sığmayan metin: yalnızca anahtar gösterilir


# ------------------------------------------------------------------ uygulama

@unittest.skipUnless(HAS_CRYPTO, "cryptography paketi gerekli (sır şifreli saklanır)")
class IkiAdim(Base):
    def setUp(self):
        super().setUp()
        self.keyfile = os.path.join(self.tmp.name, "sir-anahtari.key")
        with open(self.keyfile, "w", encoding="ascii") as fh:
            fh.write(generate_key())
        self.now = T0
        clock = mock.patch.object(mfa, "clock", lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)
        self.app = self.make(TEDARIK_AUTH_MODE="local")
        self.admin_password = bootstrap.run(self.app, "create", "tdradmin")
        self.admin = self.ready("tdradmin", self.admin_password)

    def make(self, role="ADMIN", user="dev", modules=None, units="", **env):
        env.setdefault("TEDARIK_SECRET_KEY_FILE", getattr(self, "keyfile", ""))
        return super().make(role, user, modules, units, **env)

    # -- yardımcılar

    def request(self, method, path, body=None, cookie="", client="10.0.0.1", app=None):
        headers = {"Host": LOCAL_HOST, "Content-Type": "application/json", "Origin": LOCAL_ORIGIN}
        if cookie:
            headers["Cookie"] = cookie
        raw = json.dumps(body).encode() if body is not None else b""
        return (app or self.app).dispatch(method, path, headers, raw, client)

    def send(self, method, path, body=None, cookie="", expect=200, **kw):
        status, reply = self.request(method, path, body, cookie, **kw)
        self.assertEqual(status, expect, payload_of(reply))
        return payload_of(reply)

    def ready(self, username, password):
        status, reply = self.request("POST", "/api/login", {"username": username, "password": password})
        self.assertEqual(status, 200, payload_of(reply))
        status, reply = self.request("POST", "/api/change-password", {
            "current_password": password, "new_password": password + "-yeni"}, cookie=cookie_of(reply))
        self.assertEqual(status, 200, payload_of(reply))
        return cookie_of(reply)

    def user(self, username, role="VIEWER"):
        created = self.send("POST", "/api/tdr/users", {"username": username, "role": role}, self.admin, expect=201)
        cookie = self.ready(username, created["temporary_password"])
        return created["id"], created["temporary_password"] + "-yeni", cookie

    def set_mode(self, value):
        with self.app.database.connect() as db:
            db.execute("UPDATE tdr_policies SET value_json=? WHERE code='auth.local_mfa'", (json.dumps(value),))

    def code(self, secret, steps=0):
        return mfa.totp(mfa.secret_bytes(secret), self.now + 30 * steps)

    def wrong(self, secret):
        """Penceredeki (±1 adım) hiçbir koda eşit olmayan 6 haneli kod."""
        window = {self.code(secret, k) for k in (-1, 0, 1)}
        return next(c for c in ("000000", "111111", "222222", "333333") if c not in window)

    def tick(self, steps=1):
        self.now += 30 * steps

    def enroll(self, cookie, password=None):
        setup = self.send("POST", "/api/mfa/setup", {"current_password": password} if password else {}, cookie)
        self.assertEqual(self.send("POST", "/api/mfa/confirm", {"code": self.code(setup["secret"])}, cookie),
                         {"enabled": True})
        self.tick()                                                         # onay kodunun adımı kullanıldı
        return setup["secret"]

    def password_step(self, username, password, client="10.0.0.1"):
        status, reply = self.request("POST", "/api/login", {"username": username, "password": password}, client=client)
        return status, reply

    def verify(self, username, challenge, code, client="10.0.0.1"):
        return self.request("POST", "/api/login/verify", {"username": username, "challenge": challenge, "code": code},
                            client=client)

    def full_login(self, username, password, secret):
        status, reply = self.password_step(username, password)
        self.assertEqual(status, 200)
        status, reply = self.verify(username, reply["challenge"], self.code(secret))
        self.assertEqual(status, 200, payload_of(reply))
        self.tick()
        return cookie_of(reply)

    def trail(self, method):
        with self.app.database.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM tdr_audit_log WHERE method=? ORDER BY id",
                                                (method,)).fetchall()]

    def everything_visible(self, cookie):
        """Sırrın sızmaması gereken her yer: uç noktalar, sayfalar, iz ve tekrar koruması önbelleği."""
        parts = [json.dumps(self.send("GET", "/api/mfa", cookie=cookie)),
                 json.dumps(self.send("GET", "/api/tdr/metadata", cookie=cookie)),
                 json.dumps(self.send("GET", "/api/me", cookie=cookie)),
                 json.dumps(self.send("GET", "/api/tdr/users", cookie=self.admin)),
                 json.dumps(self.send("GET", "/api/tdr/platform-access", cookie=self.admin)),
                 json.dumps(self.send("GET", "/api/tdr/audit_log?limit=500", cookie=self.admin)),
                 html_of(self.request("GET", "/mfa", cookie=cookie)[1])]
        with self.app.database.connect() as db:
            for table in ("tdr_audit_log", "tdr_idempotency"):
                parts.append(json.dumps([{k: str(v) for k, v in dict(r).items()}
                                         for r in db.execute(f"SELECT * FROM {table}").fetchall()]))
        return "\n".join(parts)

    # -- testler

    def test_kurulum_giris_ve_sir_bir_kez_gosterilir(self):
        user_id, password, cookie = self.user("zeynep")
        status = self.send("GET", "/api/mfa", cookie=cookie)
        self.assertEqual(status, {"mode": "optional", "enabled": False, "enabled_at": None, "pending": False,
                                  "setup_required": False, "can_disable": False, "key_configured": True})
        self.assertEqual(self.send("GET", "/api/tdr/metadata", cookie=cookie)["mfa"], {"mode": "optional",
                                                                                    "enabled": False})
        page = html_of(self.request("GET", "/mfa", cookie=cookie)[1])
        self.assertIn('id="start"', page)
        # isteğe bağlı kurulum mevcut parolayı ister
        self.send("POST", "/api/mfa/setup", {}, cookie, expect=403)
        self.send("POST", "/api/mfa/setup", {"current_password": "yanlis-parola"}, cookie, expect=403)
        setup = self.send("POST", "/api/mfa/setup", {"current_password": password, "idempotency_key": "mfa-kurulum-01"},
                          cookie)
        secret = setup["secret"]
        self.assertEqual(setup["secret_grouped"].replace(" ", ""), secret)
        self.assertEqual(len(setup["secret_grouped"].split(" ")), 8)
        self.assertEqual(setup["otpauth_uri"], mfa.otpauth_uri(secret, "zeynep", self.app.config.app_name))
        self.assertEqual(decode(self, svg_matrix(setup["qr_svg"]))[1], setup["otpauth_uri"].encode())  # gösterilen QR
        replay = self.send("POST", "/api/mfa/setup", {"current_password": password,
                                                      "idempotency_key": "mfa-kurulum-01"}, cookie)
        self.assertTrue(replay["secrets_withheld"])                         # tekrar yanıtında sır yok
        self.assertNotIn(secret, json.dumps(replay))
        self.assertTrue(self.send("GET", "/api/mfa", cookie=cookie)["pending"])
        # onay: yanlış kod açmaz, doğru kod açar
        self.assertIn("tutmadı", self.send("POST", "/api/mfa/confirm", {"code": self.wrong(secret)}, cookie,
                                           expect=400)["error"])
        self.send("POST", "/api/mfa/confirm", {"code": "12a456"}, cookie, expect=400)
        self.send("POST", "/api/mfa/confirm", {"code": self.code(secret, -1)}, cookie)   # ±1 adım kabul
        self.tick()
        self.send("POST", "/api/mfa/confirm", {"code": self.code(secret)}, cookie, expect=409)
        self.send("POST", "/api/mfa/setup", {"current_password": password}, cookie, expect=409)
        state = self.send("GET", "/api/mfa", cookie=cookie)
        self.assertEqual((state["enabled"], state["pending"], state["can_disable"]), (True, False, True))
        self.assertTrue(self.send("GET", "/api/tdr/metadata", cookie=cookie)["mfa"]["enabled"])
        self.assertEqual([e["object_id"] for e in self.trail("MFA_SETUP")], [str(user_id)])
        self.assertEqual([e["object_id"] for e in self.trail("MFA_ENABLE")], [str(user_id)])
        # şifreli saklanır; hiçbir uç nokta, sayfa veya iz sırrı geri vermez (Yönetici dahil)
        with self.app.database.connect() as db:
            sealed = db.execute("SELECT secret_sealed FROM tdr_user_totp WHERE user_id=?", (user_id,)).fetchone()[0]
        self.assertNotIn(secret, sealed)
        visible = self.everything_visible(cookie)
        for leaked in (secret, setup["secret_grouped"], setup["otpauth_uri"], sealed):
            self.assertNotIn(leaked, visible)
        users = {u["username"]: u for u in self.send("GET", "/api/tdr/users", cookie=self.admin)}
        self.assertEqual((users["zeynep"]["totp_status"], users["tdradmin"]["totp_status"]), ("active", None))
        self.assertIsNotNone(users["zeynep"]["totp_enabled_at"])
        # giriş: parola adımı oturum açmaz, son giriş zamanını değiştirmez
        with self.app.database.connect() as db:
            before = db.execute("SELECT last_login_at FROM users WHERE id=?", (user_id,)).fetchone()[0]
        status, reply = self.password_step("zeynep", password)
        self.assertEqual(status, 200)
        self.assertIsInstance(reply, dict)                                  # çerez yok
        self.assertEqual((reply["mfa_required"], reply["expires_in"]), (True, 300))
        with self.app.database.connect() as db:
            self.assertEqual(db.execute("SELECT last_login_at FROM users WHERE id=?", (user_id,)).fetchone()[0], before)
            stored = db.execute("SELECT token_hash FROM tdr_login_challenges WHERE user_id=?", (user_id,)).fetchone()[0]
        self.assertNotEqual(stored, reply["challenge"])                     # tabloda yalnızca özet
        status, wrong = self.verify("zeynep", reply["challenge"], self.wrong(secret))
        self.assertEqual((status, wrong["restart"]), (401, False))
        status, done = self.verify("zeynep", reply["challenge"], self.code(secret))
        self.assertEqual(status, 200, payload_of(done))
        self.assertEqual(done.payload["username"], "zeynep")
        fresh = cookie_of(done)
        self.assertEqual(self.send("GET", "/api/me", cookie=fresh)["username"], "zeynep")
        with self.app.database.connect() as db:
            self.assertNotEqual(db.execute("SELECT last_login_at FROM users WHERE id=?", (user_id,)).fetchone()[0],
                                before)
        # tek kullanımlık bekleyen giriş; aynı kod ikinci kez kabul edilmez (tekrar oynatma)
        status, again = self.verify("zeynep", reply["challenge"], self.code(secret))
        self.assertEqual((status, again["restart"]), (401, True))
        challenge = self.password_step("zeynep", password)[1]["challenge"]
        status, replayed = self.verify("zeynep", challenge, self.code(secret))
        self.assertEqual(status, 401)
        self.tick()
        self.assertEqual(self.verify("zeynep", challenge, self.code(secret))[0], 200)
        logins = [e["description"] for e in self.trail("LOGIN") if e["actor"] == "zeynep"]
        self.assertIn("TOTP", logins[-1])
        failures = [e["description"] for e in self.trail("LOGIN_FAILED") if e["actor"] == "zeynep"]
        self.assertTrue(any("doğrulama kodu yanlış" in d for d in failures), failures)
        self.assertTrue(any("daha önce kullanılmış" in d for d in failures), failures)
        self.assertTrue(any("belirteci geçersiz" in d for d in failures), failures)

    def test_bekleyen_giris_suresi_kullanicisi_ve_deneme_hakki(self):
        _, password, cookie = self.user("zeynep")
        secret = self.enroll(cookie, password)
        self.user("ali")
        challenge = self.password_step("zeynep", password)[1]["challenge"]
        # başka kullanıcı adıyla kullanılamaz
        status, reply = self.verify("ali", challenge, self.code(secret))
        self.assertEqual((status, reply["restart"]), (401, True))
        for bad in ("", "kisa", "x" * 300, "ğ" * 30):
            self.assertEqual(self.verify("zeynep", bad, self.code(secret))[0], 401)
        self.assertEqual(self.request("POST", "/api/login/verify", {"username": "zeynep", "challenge": 5,
                                                                    "code": "123456"})[0], 400)
        # süresi dolan bekleyen giriş silinir
        with self.app.database.connect() as db:
            db.execute("UPDATE tdr_login_challenges SET expires_at='2000-01-01T00:00:00+00:00'")
        status, reply = self.verify("zeynep", challenge, self.code(secret))
        self.assertEqual((status, reply["restart"]), (401, True))
        with self.app.database.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tdr_login_challenges").fetchone()[0], 0)
        # 5 yanlış kod: bekleyen giriş biter, doğru kod da artık işlemez
        challenge = self.password_step("zeynep", password, client="10.0.0.2")[1]["challenge"]
        for attempt in range(1, 6):
            status, reply = self.verify("zeynep", challenge, self.wrong(secret), client="10.0.0.2")
            self.assertEqual((status, reply["restart"]), (401, attempt == 5))
        self.assertEqual(self.verify("zeynep", challenge, self.code(secret), client="10.0.0.2")[0], 401)
        # yeni parola adımı eski bekleyen girişi geçersiz kılar
        old = self.password_step("zeynep", password, client="10.0.0.3")[1]["challenge"]
        new = self.password_step("zeynep", password, client="10.0.0.3")[1]["challenge"]
        self.assertEqual(self.verify("zeynep", old, self.code(secret), client="10.0.0.3")[0], 401)
        self.assertEqual(self.verify("zeynep", new, self.code(secret), client="10.0.0.3")[0], 200)

    def test_hiz_siniri_kod_denemelerini_sayar(self):
        _, password, cookie = self.user("zeynep")
        secret = self.enroll(cookie, password)
        wrong = self.wrong(secret)
        challenge = self.password_step("zeynep", password, client="10.9.9.9")[1]["challenge"]   # 1
        for _ in range(5):                                                                          # 2..6
            self.verify("zeynep", challenge, wrong, client="10.9.9.9")
        challenge = self.password_step("zeynep", password, client="10.9.9.9")[1]["challenge"]   # 7
        self.assertEqual(self.verify("zeynep", challenge, wrong, client="10.9.9.9")[0], 401)       # 8
        status, reply = self.verify("zeynep", challenge, self.code(secret), client="10.9.9.9")     # 9: sınır
        self.assertEqual(status, 429, reply)
        self.assertEqual(self.password_step("zeynep", password, client="10.9.9.9")[0], 429)
        # kurulum ve kapatma denemeleri de kişi başına sınırlı
        for _ in range(8):
            self.send("POST", "/api/mfa/disable", {"current_password": "yanlis", "code": "000000"}, cookie,
                      expect=403)
        self.send("POST", "/api/mfa/disable", {"current_password": password, "code": self.code(secret)}, cookie,
                  expect=409)

    def test_politika_degerleri_ve_dogrulayici(self):
        dev = self.make()
        policy = self.ok("GET", "/policies?code=auth.local_mfa", app=dev)[0]
        self.assertEqual(json.loads(policy["value_json"]), "optional")

        def patch(value, app):
            return self.call("PATCH", f"/policies/{policy['id']}", {"value_json": json.dumps(value),
                                                                     "change_reason": REASON}, app=app)
        self.assertEqual(patch("always", dev)[0], 400)
        self.assertEqual(patch(True, dev)[0], 400)
        self.assertEqual(patch("required", self.make(TEDARIK_SECRET_KEY_FILE=""))[0], 400)   # anahtarsız olmaz
        self.assertEqual(patch("required", self.make())[0], 200)
        self.assertEqual(patch("optional", dev)[0], 200)
        _, password, cookie = self.user("zeynep")
        secret = self.enroll(cookie, password)
        _, plain_password, plain = self.user("ali")
        # optional: TOTP'siz hesap yalnızca parolayla girer
        status, reply = self.password_step("ali", plain_password)
        self.assertEqual((status, payload_of(reply)["mfa_setup_required"]), (200, False))
        self.assertEqual(self.password_step("zeynep", password)[1]["mfa_required"], True)
        # off: kimse kod vermez, kurulum kapalı; kayıt durur, politika açılınca yeniden geçerli
        self.set_mode("off")
        status, reply = self.password_step("zeynep", password)
        self.assertEqual(status, 200)
        self.assertNotIn("mfa_required", payload_of(reply))
        self.assertIn("Set-Cookie", reply.headers)
        self.send("POST", "/api/mfa/setup", {"current_password": plain_password}, plain, expect=403)
        self.assertEqual(self.send("GET", "/api/tdr/metadata", cookie=plain)["mfa"]["mode"], "off")
        access = {u["username"]: u["second_factor"] for u in self.send("GET", "/api/tdr/platform-access",
                                                                         cookie=self.admin)["users"]}
        self.assertEqual(access["zeynep"], "none")
        self.set_mode("optional")
        self.assertTrue(self.password_step("zeynep", password)[1]["mfa_required"])
        self.full_login("zeynep", password, secret)
        # required: TOTP'siz hesap parola adımından sonra yalnızca kurulum yollarını kullanır
        self.set_mode("required")
        status, reply = self.password_step("ali", plain_password)
        self.assertEqual((status, reply.payload["mfa_setup_required"]), (200, True))
        gated = cookie_of(reply)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=gated)[1], {"error": MFA_SETUP_MESSAGE})
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=plain)[0], 403)   # açık oturum da
        status, reply = self.request("GET", "/", cookie=gated)
        self.assertEqual((status, reply.headers["Location"]), (303, "/mfa"))
        self.assertTrue(self.send("GET", "/api/me", cookie=gated)["mfa_setup_required"])
        page = html_of(self.request("GET", "/mfa", cookie=gated)[1])
        self.assertIn("Çıkış yap", page)
        self.assertNotIn("current_password", page)                         # zorunlu kurulumda parola sorulmaz
        self.send("POST", "/api/mfa/disable", {}, gated, expect=403)
        ali_secret = self.enroll(gated)                                     # parolasız (zorunlu kurulum)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=gated)[0], 200)   # kapı kalktı
        self.assertFalse(self.send("GET", "/api/mfa", cookie=gated)["can_disable"])
        self.send("POST", "/api/mfa/disable", {"current_password": plain_password, "code": self.code(ali_secret)},
                  gated, expect=403)                                        # zorunluyken kapatılamaz
        self.assertTrue(self.password_step("ali", plain_password)[1]["mfa_required"])
        self.assertTrue(self.password_step("zeynep", password)[1]["mfa_required"])

    def test_zorunlu_kurulum_parola_degisiminden_sonra_gelir(self):
        created = self.send("POST", "/api/tdr/users", {"username": "yeni.kisi", "role": "VIEWER"}, self.admin,
                            expect=201)
        self.set_mode("required")
        status, reply = self.password_step("yeni.kisi", created["temporary_password"])
        self.assertEqual(status, 200)
        self.assertEqual((reply.payload["must_change_password"], reply.payload["mfa_setup_required"]), (True, True))
        cookie = cookie_of(reply)
        self.assertEqual(self.request("GET", "/mfa", cookie=cookie)[1].headers["Location"], "/change-password")
        self.assertEqual(self.request("POST", "/api/mfa/setup", {}, cookie=cookie)[1],
                         {"error": "Parolanızı değiştirmeniz gerekiyor"})
        status, reply = self.request("POST", "/api/change-password", {
            "current_password": created["temporary_password"], "new_password": "Sentetik-Yeni-Parola-01"},
            cookie=cookie)
        self.assertEqual(status, 200)
        cookie = cookie_of(reply)
        self.assertEqual(self.request("GET", "/", cookie=cookie)[1].headers["Location"], "/mfa")
        self.enroll(cookie)
        self.assertEqual(self.request("GET", "/", cookie=cookie)[0], 200)
        # Yönetici de dahil: TOTP'siz yerel hesap kapıda kalır (tdradmin henüz kurmadı)
        self.assertEqual(self.request("GET", "/api/tdr/users", cookie=self.admin)[1], {"error": MFA_SETUP_MESSAGE})

    def test_dev_api_anahtari_ve_anahtarsiz_kurulum(self):
        self.set_mode("required")
        dev = self.make()
        self.assertEqual(self.call("GET", "/suppliers", app=dev)[0], 200)                     # dev modu etkilenmez
        self.assertEqual(self.call("GET", "/suppliers", headers={"X-API-Key": KEY})[0], 200)  # MCP anahtarı da
        self.assertEqual(dev.dispatch("GET", "/api/mfa", {}, b"")[0], 403)
        self.assertEqual(dev.dispatch("GET", "/mfa", {}, b"")[1].headers["Location"], "/")
        self.assertIsNone(self.ok("GET", "/metadata", app=dev)["mfa"])
        # anahtar yoksa kurulum açık hatayla durur; sayfa nedenini söyler
        self.set_mode("optional")
        bare = self.make(TEDARIK_AUTH_MODE="local", TEDARIK_SECRET_KEY_FILE="")
        _, password, cookie = self.user("zeynep")
        state = self.send("GET", "/api/mfa", cookie=cookie, app=bare)
        self.assertFalse(state["key_configured"])
        error = self.send("POST", "/api/mfa/setup", {"current_password": password}, cookie, expect=503,
                          app=bare)["error"]
        self.assertIn("TEDARIK_SECRET_KEY_FILE", error)
        self.assertIn("TEDARIK_SECRET_KEY_FILE", html_of(self.request("GET", "/mfa", cookie=cookie, app=bare)[1]))
        # anahtar değişirse kayıtlı sır çözülemez: giriş açık hatayla durur, Yönetici sıfırlar
        secret = self.enroll(cookie, password)
        other = os.path.join(self.tmp.name, "baska.key")
        with open(other, "w", encoding="ascii") as fh:
            fh.write(generate_key())
        rotated = self.make(TEDARIK_AUTH_MODE="local", TEDARIK_SECRET_KEY_FILE=other)
        challenge = self.password_step("zeynep", password)[1]["challenge"]
        with self.assertLogs("tedarik", "ERROR") as logs:
            status, reply = self.request("POST", "/api/login/verify", {"username": "zeynep", "challenge": challenge,
                                                                       "code": self.code(secret)}, app=rotated)
        self.assertNotIn(secret, "\n".join(logs.output))                   # sır günlüğe yazılmaz
        self.assertEqual(status, 503)
        self.assertIn("sıfırlamasını", reply["error"])

    def test_kendi_kapatma(self):
        user_id, password, cookie = self.user("zeynep")
        secret = self.enroll(cookie, password)
        self.send("POST", "/api/mfa/disable", {"code": self.code(secret)}, cookie, expect=403)       # parola yok
        self.send("POST", "/api/mfa/disable", {"current_password": password, "code": "12"}, cookie, expect=400)
        self.send("POST", "/api/mfa/disable", {"current_password": password, "code": self.code(secret, -1)}, cookie,
                  expect=400)                                               # onayda kullanılan adım: tekrar
        self.assertEqual(self.send("POST", "/api/mfa/disable", {"current_password": password,
                                                                "code": self.code(secret)}, cookie),
                         {"enabled": False})
        self.send("POST", "/api/mfa/disable", {"current_password": password, "code": self.code(secret)}, cookie,
                  expect=409)
        self.assertEqual([e["object_id"] for e in self.trail("MFA_DISABLE")], [str(user_id)])
        status, reply = self.password_step("zeynep", password)
        self.assertNotIn("mfa_required", payload_of(reply))
        self.assertEqual(self.send("GET", "/api/mfa", cookie=cookie)["enabled"], False)

    def test_yonetici_sifirlama(self):
        user_id, password, cookie = self.user("zeynep")
        self.enroll(cookie, password)
        _, viewer_password, viewer = self.user("izleyici")
        self.send("POST", f"/api/tdr/users/{user_id}/reset-mfa", {"reason": REASON}, viewer, expect=403)
        self.send("POST", f"/api/tdr/users/{user_id}/reset-mfa", {"reason": "kısa"}, self.admin, expect=400)
        self.send("POST", f"/api/tdr/users/{user_id}/reset-mfa", {}, self.admin, expect=400)
        admin_id = next(u["id"] for u in self.send("GET", "/api/tdr/users", cookie=self.admin)
                        if u["username"] == "tdradmin")
        self.send("POST", f"/api/tdr/users/{admin_id}/reset-mfa", {"reason": REASON}, self.admin, expect=400)
        self.password_step("zeynep", password)                              # bekleyen giriş de silinmeli
        result = self.send("POST", f"/api/tdr/users/{user_id}/reset-mfa", {"reason": REASON}, self.admin)
        self.assertIsNone(result["totp_status"])
        self.assertEqual(self.request("GET", "/api/me", cookie=cookie)[0], 401)    # açık oturum kapandı
        with self.app.database.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tdr_login_challenges").fetchone()[0], 0)
        event = self.trail("MFA_RESET")[-1]
        changes = json.loads(event["changes_json"])
        self.assertEqual((event["actor"], event["object_id"]), ("tdradmin", str(user_id)))
        self.assertIn(REASON, json.dumps(changes, ensure_ascii=False))
        self.assertIn("active", json.dumps(changes))
        self.send("POST", f"/api/tdr/users/{user_id}/reset-mfa", {"reason": REASON}, self.admin, expect=409)
        status, reply = self.password_step("zeynep", password)
        self.assertNotIn("mfa_required", payload_of(reply))                 # isteğe bağlı: yalnızca parola
        self.assertEqual(self.request("POST", "/api/tdr/users/999999/reset-mfa", {"reason": REASON},
                                      cookie=self.admin)[0], 404)

    def test_sunucu_komutu_ile_kurtarma(self):
        user_id, password, cookie = self.user("zeynep")
        self.enroll(cookie, password)
        self.assertTrue(bootstrap.run(self.app, "reset-mfa", "zeynep"))
        self.assertFalse(bootstrap.run(self.app, "reset-mfa", "zeynep"))
        self.assertEqual(self.request("GET", "/api/me", cookie=cookie)[0], 401)
        with self.assertRaises(SystemExit):
            bootstrap.run(self.app, "reset-mfa", "olmayan.kisi")
        env = {"TEDARIK_DB": self.path, "TEDARIK_AUTH_MODE": "local", "TEDARIK_API_KEY": KEY}
        if PG_URL:
            env.update({"TEDARIK_DATABASE_URL": PG_URL, "TEDARIK_DB_SCHEMA": self.schema})
        with mock.patch.dict(os.environ, env), self.assertRaises(SystemExit):
            bootstrap.main(["reset-mfa", "zeynep"])                         # --force zorunlu
        out = io.StringIO()
        with mock.patch.dict(os.environ, env), contextlib.redirect_stdout(out):
            bootstrap.main(["reset-mfa", "zeynep", "--force"])
        self.assertIn("kaydi yoktu", out.getvalue())
        self.assertEqual(self.trail("MFA_RESET")[0]["object_id"], str(user_id))

    def test_erisim_gozden_gecirmesi_ve_veri_tasima(self):
        _, password, cookie = self.user("zeynep", role="AUDITOR")
        self.enroll(cookie, password)
        overview = self.send("GET", "/api/tdr/platform-access", cookie=self.admin)
        factors = {u["username"]: u["second_factor"] for u in overview["users"]}
        self.assertEqual((factors["zeynep"], factors["tdradmin"]), ("totp", "none"))
        flags = {u["username"]: u["flags"] for u in overview["users"]}            # K-076: yerel girişte ikinci etken yok
        self.assertIn("no_second_factor", flags["tdradmin"])
        self.assertNotIn("no_second_factor", flags["zeynep"])
        self.assertEqual(overview["counts"]["no_second_factor"], sum("no_second_factor" in f for f in flags.values()))
        self.assertEqual(overview["second_factors"]["totp"], "TOTP")
        csv = self.request("GET", "/api/tdr/platform-access?format=csv", cookie=self.admin)[1].content
        csv = csv.decode("utf-8") if isinstance(csv, bytes) else csv
        self.assertIn("İkinci etken", csv)
        self.assertIn(";TOTP;", csv)
        review = self.send("POST", "/api/tdr/platform_access_reviews", {
            "title": "Sentetik dönem gözden geçirmesi", "scope": "all", "reviewer": "zeynep", "due_date": "2027-01-31"},
            self.admin, expect=201)
        self.send("POST", f"/api/tdr/platform_access_reviews/{review['id']}/launch", {}, self.admin)
        items = self.send("GET", f"/api/tdr/platform_access_items?review_id={review['id']}", cookie=self.admin)
        self.assertEqual({i["username"]: i["second_factor"] for i in items}["zeynep"], "totp")
        export = self.request("GET", f"/api/tdr/platform_access_reviews/{review['id']}/export",
                              cookie=self.admin)[1].content
        self.assertIn("İkinci etken", export.decode("utf-8") if isinstance(export, bytes) else export)
        self.assertTrue({"user_totp", "login_challenges"} <= set(dataio.EXCLUDE))


if __name__ == "__main__":
    unittest.main()
