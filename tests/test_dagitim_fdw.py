"""Kurulumun FDW ağı (K-038): veritabanı Evren'e ulaşabilen ağa yalnızca isteğe bağlı olarak bağlanır.

Ek paket gerektirmez (YAML okunmaz); dosyaların metni ve kabuk sözdizimi denetlenir. Docker gerekmez.
"""
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as handle:
        return handle.read()


class FdwAgi(unittest.TestCase):
    def test_ana_compose_degismedi_veritabani_ic_agda(self):
        base = read("deploy", "compose.yaml")
        self.assertIn("internal: true", base)
        self.assertNotIn("fdw", base)                       # FDW yalnızca ek dosyada; varsayılan kurulum aynı

    def test_ek_dosya_yalnizca_veritabanini_baglar(self):
        text = read("deploy", "compose.fdw.yaml")
        body = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        services = [line.strip() for line in body if line.startswith("  ") and not line.startswith("    ")
                    and line.strip().endswith(":") and body.index(line) < body.index("networks:")]
        self.assertEqual(services, ["db:"])                 # uygulama konteyneri bu ağa bağlanmaz
        self.assertIn("internal: {}", text)                 # iç ağ korunur
        self.assertIn("/etc/esm-fdw:ro", text)              # sertifika klasörü salt okunur
        self.assertNotIn("ports:", text)                    # veritabanı dışarıya açılmaz

    def test_kurulum_betigi_yalnizca_istenince_ekler(self):
        script = read("deploy", "deploy.sh")
        self.assertIn('if [ "${TEDARIK_FDW:-0}" = 1 ]; then', script)
        self.assertIn('COMPOSE="$COMPOSE -f $SRC/deploy/compose.fdw.yaml"', script)
        self.assertNotIn("docker network create $TEDARIK_FDW_NETWORK\n", script.replace('echo "', ""))  # ortak ağı açmaz
        enable = script.index('if [ "${TEDARIK_FDW:-0}" = 1 ]; then')
        first_use = script.index("$COMPOSE ps")
        self.assertLess(enable, first_use)                  # ek dosya ilk compose çağrısından önce eklenir

    @unittest.skipUnless(shutil.which("sh"), "sh yok")
    def test_kabuk_sozdizimi(self):
        result = subprocess.run(["sh", "-n", os.path.join(ROOT, "deploy", "deploy.sh")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
