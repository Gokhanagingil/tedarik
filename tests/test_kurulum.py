"""Kurum sunucusuna kurulum (K-063): deploy/deploy.sh erişim biçimlerini doğru seçer.

Betik gerçek Docker olmadan, PATH'e konan sahte docker/chown/ss komutlarıyla uçtan uca çalıştırılır; sahte docker
"compose up" anındaki ortamı ve sağlık denetiminin adresini dosyaya yazar. Böylece compose'a giden ayarlar (dinleme
adresi, TLS profili, Caddyfile seçimi, açık adres, çerez ve vekil ayarları) Docker'sız sınanır.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tedarik.config import DEFAULT_MODULES, Config

ROOT = Path(__file__).resolve().parent.parent
DEPLOY = ROOT / "deploy" / "deploy.sh"

FAKE_DOCKER = r"""#!/bin/sh
if [ "$1" = compose ]; then
  shift
  while [ $# -gt 0 ]; do case "$1" in -p|-f) shift 2;; *) break;; esac; done
  printf '%s\n' "$*" >> "$FAKE_LOG.compose"
  case "$1" in
    version) echo "Docker Compose version v2 (sahte)";;
    up) env | grep -E '^(TEDARIK_|COMPOSE_PROFILES=)' | sort > "$FAKE_LOG.up";;
    exec) case "$*" in
            *bootstrap*) echo ACCOUNT_ALREADY_EXISTS;;
            *tedarik.dataio*) cat > "$FAKE_LOG.import"
              case "${FAKE_IMPORT:-}" in
                present) echo 'DATA_PRESENT: kurulumda iş verisi var (suppliers); döküm yüklenmedi';;
                fail) echo 'Traceback (most recent call last):' >&2; echo 'SystemExit: sentetik iz' >&2; exit 1;;
                *) echo 'Yüklendi: 3 tablo, 12 satır';;
              esac;;
            *"tedarik.demo accounts"*) printf 'ayse.yilmaz\tAyşe Yılmaz\tSUPPLIER_MANAGER\tSENTETIK-HESAP\n';;
            *tedarik.demo*) case "${FAKE_DEMO:-}" in
                fail) echo 'Traceback (most recent call last):' >&2; echo 'tedarik.crud.Forbidden: sentetik iz' >&2; exit 1;;
                added) printf 'DEMO_SECTIONS_ADDED a,b\nyeni.kisi\tYeni Kişi\tVIEWER\tSENTETIK-GECICI\n';;
                *) echo DEMO_ALREADY_LOADED;;
              esac;;
          esac;;
  esac
  exit 0
fi
case "$1" in
  run) printf '%s\n' "$*" > "$FAKE_LOG.run"; echo 401;;
esac
exit 0
"""


@unittest.skipUnless(shutil.which("sh") and os.name == "posix", "POSIX kabuğu gerekli")
class DeployScript(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tdr-kurulum-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.base = self.tmp / "opt"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for name, body in (("docker", FAKE_DOCKER), ("chown", "#!/bin/sh\nexit 0\n"), ("ss", "#!/bin/sh\nexit 0\n")):
            path = self.bin / name
            path.write_text(body)
            path.chmod(0o755)
        self.log = self.tmp / "log"

    def settings(self, text):
        self.base.mkdir(parents=True, exist_ok=True)
        (self.base / "settings.env").write_text(text)

    def run_deploy(self, **extra):
        env = {"PATH": f"{self.bin}:{os.environ.get('PATH', '/usr/bin:/bin')}", "HOME": str(self.tmp),
               "TEDARIK_BASE": str(self.base), "TEDARIK_RELEASE": "sinama", "FAKE_LOG": str(self.log),
               "TEDARIK_BACKUP_CRON": "0", **extra}
        return subprocess.run(["sh", str(DEPLOY)], env=env, capture_output=True, text=True, timeout=60)

    def up_env(self):
        lines = (Path(str(self.log) + ".up")).read_text().splitlines()
        return dict(line.split("=", 1) for line in lines)

    def test_demo_hatasi_ve_parolalar_gunluge_basilmaz(self):
        self.settings("")
        result = self.run_deploy(TEDARIK_SEED_DEMO="1", FAKE_DEMO="fail")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stdout + result.stderr)          # iz CI günlüğüne gitmez
        self.assertIn("Demo verisi yüklenemedi", result.stderr)
        err = self.base / ".demo-seed.err"
        self.assertIn("Traceback", err.read_text())
        self.assertEqual(err.stat().st_mode & 0o077, 0)                      # yalnızca sahibi okur
        for secret in (self.base / "secrets").iterdir():                   # sunucuda root 0400 dosyayı yeniden yazar;
            secret.chmod(0o600)                                              # root olmayan CI'da bunu taklit ederiz
        result = self.run_deploy(TEDARIK_SEED_DEMO="1", FAKE_DEMO="added")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("SENTETIK-GECICI", result.stdout + result.stderr)    # geçici parola günlüğe gitmez
        self.assertIn("yeni bölümler eklendi (a,b)", result.stdout)
        self.assertIn("SENTETIK-GECICI", (self.base / ".demo-users").read_text())
        self.assertFalse(err.exists())                                       # başarılı yüklemede eski hata dosyası kalkar

    def test_depodaki_dokum_bos_kuruluma_tek_adimda_yuklenir(self):
        """K-078: TEDARIK_LOAD_DUMP=1 depodaki dökümü yükler ve demo hesaplarını açar; parola ve iz günlüğe gitmez."""
        self.settings("TEDARIK_LOAD_DUMP=1\n")
        result = self.run_deploy()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Veri dökümü yüklendi: 3 tablo, 12 satır", result.stdout)
        dump = ROOT / "veri-dokumu" / "hetzner-demo.json.gz"
        self.assertEqual(Path(str(self.log) + ".import").read_bytes(), dump.read_bytes())   # depodaki döküm stdin'den
        self.assertNotIn("SENTETIK-HESAP", result.stdout + result.stderr)
        users = self.base / ".demo-users"
        self.assertIn("SENTETIK-HESAP", users.read_text())
        self.assertEqual(users.stat().st_mode & 0o077, 0)
        calls = Path(str(self.log) + ".compose").read_text()
        self.assertLess(calls.index("tedarik.dataio import --if-empty -"), calls.index("tedarik.standards_cli install"))
        self.assertIn("tedarik.demo accounts", calls)

        def writable():                       # betik sırları 0400 yapar; root olmayan test kullanıcısı yeniden yazabilsin
            for secret in (self.base / "secrets").iterdir():
                secret.chmod(0o600)

        writable()
        Path(str(self.log) + ".compose").unlink()
        result = self.run_deploy(FAKE_IMPORT="present")                    # dolu kurulum: dokunulmaz, kurulum sürer
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("veri dökümü yüklenmedi", result.stdout)
        self.assertNotIn("tedarik.demo accounts", Path(str(self.log) + ".compose").read_text())
        writable()
        result = self.run_deploy(FAKE_IMPORT="fail")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stdout + result.stderr)
        self.assertIn("Veri dökümü yüklenemedi", result.stderr)
        err = self.base / ".data-import.err"
        self.assertIn("Traceback", err.read_text())
        self.assertEqual(err.stat().st_mode & 0o077, 0)
        self.settings(f"TEDARIK_LOAD_DUMP={self.tmp / 'yok.json.gz'}\n")       # dosya yolu da verilebilir
        writable()
        result = self.run_deploy()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Veri dökümü bulunamadı", result.stderr)

    def test_default_listens_only_on_loopback(self):
        out = self.run_deploy()
        self.assertEqual(out.returncode, 0, out.stderr)
        env = self.up_env()
        self.assertEqual(env["TEDARIK_BIND"], "127.0.0.1")
        self.assertEqual(env["TEDARIK_CADDYFILE"], "Caddyfile")
        self.assertNotIn("COMPOSE_PROFILES", env)
        self.assertNotIn("TEDARIK_PUBLIC_URL", env)
        self.assertIn("http://127.0.0.1:18090/api/health", Path(str(self.log) + ".run").read_text())
        self.assertIn("tedarik-app:sinama", Path(str(self.log) + ".run").read_text())   # ek imaj çekilmez
        self.assertIn("http://127.0.0.1:18090", out.stdout)
        for slot in ("tls_cert.pem", "tls_key.pem"):              # compose her komutta arar; boş yuva açılır
            self.assertEqual((self.base / "secrets" / slot).read_text(), "")

    def test_domain_input_keeps_other_settings(self):
        self.settings("TEDARIK_APP_NAME='Kurum GRC'\nTEDARIK_DOMAIN=eski.example.test\n")
        out = self.run_deploy(TEDARIK_DOMAIN="grc.example.test,eski.example.test")
        self.assertEqual(out.returncode, 0, out.stderr)
        saved = (self.base / "settings.env").read_text()
        self.assertIn("TEDARIK_APP_NAME='Kurum GRC'", saved)
        self.assertEqual(saved.count("TEDARIK_DOMAIN="), 1)
        self.assertIn("TEDARIK_DOMAIN=grc.example.test,eski.example.test", saved)
        env = self.up_env()
        self.assertEqual(env["COMPOSE_PROFILES"], "tls")
        self.assertEqual(env["TEDARIK_CADDYFILE"], "Caddyfile")          # sertifika yok: Let's Encrypt
        self.assertEqual(env["TEDARIK_PUBLIC_URL"], "https://grc.example.test")
        self.assertEqual(env["TEDARIK_APP_NAME"], "Kurum GRC")
        self.assertEqual((env["TEDARIK_COOKIE_SECURE"], env["TEDARIK_TRUST_PROXY"]), ("1", "1"))
        self.assertNotIn("rm -sf proxy", Path(str(self.log) + ".compose").read_text())

    def test_corporate_certificate_selects_cert_caddyfile(self):
        self.settings("TEDARIK_DOMAIN=grc.kurum.test\n")
        (self.base / "secrets").mkdir(parents=True)
        (self.base / "secrets" / "tls_cert.pem").write_text("sentetik sertifika\n")
        (self.base / "secrets" / "tls_key.pem").write_text("sentetik anahtar\n")
        out = self.run_deploy()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(self.up_env()["TEDARIK_CADDYFILE"], "Caddyfile.cert")
        self.assertIn("kurum sertifikasıyla", out.stdout)
        if shutil.which("openssl"):                       # okunamayan sertifika süre uyarısı verir
            self.assertIn("14 gün", out.stderr)
        self.assertIn("/run/secrets/tls_cert /run/secrets/tls_key", (ROOT / "deploy" / "Caddyfile.cert").read_text())

    def test_builtin_proxy_compresses_responses(self):
        for name in ("Caddyfile", "Caddyfile.cert"):               # uzak istemcide büyük JSON listeleri (K-063)
            with self.subTest(name=name):
                self.assertRegex((ROOT / "deploy" / name).read_text(), r"\n\tencode zstd gzip\n")
        self.assertIn("gzip on;", (ROOT / "deploy" / "nginx-kurum.conf.example").read_text())

    def test_certificate_without_key_stops(self):
        self.settings("TEDARIK_DOMAIN=grc.kurum.test\n")
        (self.base / "secrets").mkdir(parents=True)
        (self.base / "secrets" / "tls_cert.pem").write_text("sentetik sertifika\n")
        out = self.run_deploy()
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("birlikte gerekli", out.stderr)
        self.assertFalse(Path(str(self.log) + ".up").exists())

    def test_corporate_reverse_proxy(self):
        self.settings("TEDARIK_PUBLIC_URL=https://grc.kurum.test/\nTEDARIK_BIND=10.1.2.3\nTEDARIK_PORT=18091\n"
                      "TEDARIK_OUTBOUND_PROXY=http://vekil.kurum.test:8080\nTEDARIK_NO_PROXY=.kurum.test\n")
        out = self.run_deploy()
        self.assertEqual(out.returncode, 0, out.stderr)
        env = self.up_env()
        self.assertNotIn("COMPOSE_PROFILES", env)                         # Caddy başlatılmaz
        self.assertEqual(env["TEDARIK_PUBLIC_URL"], "https://grc.kurum.test")
        self.assertEqual((env["TEDARIK_BIND"], env["TEDARIK_PORT"]), ("10.1.2.3", "18091"))
        self.assertEqual((env["TEDARIK_COOKIE_SECURE"], env["TEDARIK_TRUST_PROXY"]), ("1", "1"))
        self.assertEqual(env["TEDARIK_NO_PROXY_ALL"], "db,localhost,127.0.0.1,.kurum.test")
        self.assertIn("http://10.1.2.3:18091/api/health", Path(str(self.log) + ".run").read_text())
        self.assertIn("güvenlik duvarında", out.stderr)
        self.assertIn("https://grc.kurum.test (kurum ters vekili", out.stdout)
        self.assertIn("--profile tls rm -sf proxy", Path(str(self.log) + ".compose").read_text())   # eski Caddy kalkar

    def test_invalid_settings_stop_before_compose(self):
        cases = (("TEDARIK_BIND=10.1.2.3\n", "yalnızca kurumsal ters vekille"),
                 ("TEDARIK_BIND=sunucu.kurum\nTEDARIK_PUBLIC_URL=https://grc.kurum.test\n", "IPv4"),
                 ("TEDARIK_PUBLIC_URL=http://grc.kurum.test\n", "https://"),
                 ("TEDARIK_PUBLIC_URL=https://grc.kurum.test\nTEDARIK_OUTBOUND_PROXY=vekil:8080\n", "TEDARIK_OUTBOUND_PROXY"),
                 ("TEDARIK_DOMAIN=GRC_Kurum\n", "Geçersiz alan adı"),
                 ("TEDARIK_PORT=443x\n", "port numarası"))
        for text, message in cases:
            with self.subTest(text=text):
                self.settings(text)
                out = self.run_deploy()
                self.assertNotEqual(out.returncode, 0)
                self.assertIn(message, out.stderr)
                self.assertFalse(Path(str(self.log) + ".up").exists())

    def test_compose_defaults(self):
        compose = (ROOT / "deploy" / "compose.yaml").read_text()
        self.assertIn('"${TEDARIK_BIND:-127.0.0.1}:${TEDARIK_PORT:-18090}:8090"', compose)
        self.assertIn("./${TEDARIK_CADDYFILE:-Caddyfile}:/etc/caddy/Caddyfile:ro", compose)
        self.assertIn("HTTPS_PROXY: ${TEDARIK_OUTBOUND_PROXY:-}", compose)
        db = compose.split("  db:", 1)[1].split("  app:", 1)[0]
        self.assertNotIn("ports:", db)                                      # veritabanı portu hiç yayımlanmaz


class ModulesSetting(unittest.TestCase):
    def test_empty_modules_means_default(self):
        base = {"TEDARIK_DB": ":memory:", "TEDARIK_AUTH_MODE": "dev"}
        default = Config(base).modules
        self.assertEqual(Config({**base, "TEDARIK_MODULES": ""}).modules, default)
        self.assertEqual(default, DEFAULT_MODULES.split(","))
        self.assertEqual(Config({**base, "TEDARIK_MODULES": "core,risks"}).modules, ["core", "risks"])


if __name__ == "__main__":
    unittest.main()
