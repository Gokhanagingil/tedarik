"""CI test parçalayıcısı (`scripts/run_tests.py`): parçalar bütün modülleri bir kez kapsar ve dengelidir."""
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("run_tests", os.path.join(ROOT, "scripts", "run_tests.py"))
run_tests = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_tests)


class Parcalar(unittest.TestCase):
    def test_parcalar_butun_modulleri_bir_kez_kapsar(self):
        items = run_tests.modules()
        names = [n for n, _ in items]
        self.assertIn("test_ci_parcalar", names)
        self.assertEqual(names, sorted(n[:-3] for n in os.listdir(os.path.join(ROOT, "tests"))
                                       if n.startswith("test") and n.endswith(".py")))
        for count in (1, 2, 3, 4):
            parts = run_tests.shards(items, count)
            self.assertEqual(len(parts), count)
            flat = [n for p in parts for n in p]
            self.assertEqual(sorted(flat), names)                 # eksiksiz ve tekrarsız
            self.assertEqual(parts, run_tests.shards(items, count))   # belirlenimci

    def test_dengeli_dagilim(self):
        items = [("a", 30), ("b", 20), ("c", 10), ("d", 10), ("e", 10), ("f", 5), ("g", 5)]
        parts = run_tests.shards(items, 3)
        weight = dict(items)
        loads = sorted(sum(weight[n] for n in p) for p in parts)
        self.assertEqual(loads, [30, 30, 30])
        self.assertLessEqual(max(loads) - min(loads), max(weight.values()))

    def test_parca_bicimi(self):
        self.assertEqual(run_tests.parse_shard("2/3"), (2, 3))
        for bad in ("0/3", "4/3", "x", "", "1-3"):
            with self.assertRaises(Exception):
                run_tests.parse_shard(bad)

    def test_liste_kipi_calistirmaz(self):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(run_tests.main(["--shard", "1/2", "--list"]), 0)
        listed = out.getvalue().split()
        self.assertEqual(listed, run_tests.shards(run_tests.modules(), 2)[0])
