"""Test takımını parçalara bölerek çalıştırır (CI'da PostgreSQL turu paralel parçalarla koşar).

    python scripts/run_tests.py                # bütün testler (python -m unittest discover -s tests -v ile aynı)
    python scripts/run_tests.py --shard 2/3    # üç parçadan ikincisi
    python scripts/run_tests.py --shard 2/3 --list    # parçadaki modülleri yazar, çalıştırmaz

Modüller test yöntemi sayısına göre dengelenir (en kalabalık modül en hafif parçaya); dağılım belirlenimcidir ve
parçaların birleşimi `tests/test_*.py` modüllerinin tamamıdır. Yalnızca standart kütüphane kullanır.
"""
import argparse
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(ROOT, "tests")
TEST_DEF = re.compile(r"^\s+def test_", re.M)


def modules(directory=TESTS):
    """Test modülleri ve test yöntemi sayıları (ad sırasıyla)."""
    out = []
    for name in sorted(os.listdir(directory)):
        if name.startswith("test") and name.endswith(".py"):
            with open(os.path.join(directory, name), encoding="utf-8") as fh:
                out.append((name[:-3], max(1, len(TEST_DEF.findall(fh.read())))))
    return out


def shards(items, count):
    """Ağırlıklı modülleri `count` parçaya böler: ağırdan hafife, her modül o an en hafif parçaya."""
    loads = [[0, i, []] for i in range(count)]
    for name, weight in sorted(items, key=lambda x: (-x[1], x[0])):
        target = min(loads, key=lambda x: (x[0], x[1]))
        target[0] += weight
        target[2].append(name)
    return [sorted(names) for _, _, names in loads]


def _flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten(item)
        else:
            yield item


def parse_shard(text):
    match = re.fullmatch(r"(\d+)/(\d+)", text or "")
    if not match or not 1 <= int(match.group(1)) <= int(match.group(2)):
        raise argparse.ArgumentTypeError("parça N/M biçiminde olmalı (1 ≤ N ≤ M), ör. 2/3")
    return int(match.group(1)), int(match.group(2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--shard", type=parse_shard, default=(1, 1), help="N/M: M parçadan N'incisi (varsayılan 1/1)")
    parser.add_argument("--list", action="store_true", help="parçadaki modülleri yaz, çalıştırma")
    args = parser.parse_args(argv)
    index, count = args.shard
    names = shards(modules(), count)[index - 1]
    if args.list:
        print("\n".join(names))
        return 0
    # `python -m unittest discover -s tests` ile aynı içe aktarma yolu: depo kökü (`tedarik` paketi) ve tests/
    # (testler birbirini içe aktarır). Betik doğrudan çalıştırılınca sys.path[0] scripts/ olur, kök değil.
    for path in (ROOT, TESTS):
        if path not in sys.path:
            sys.path.insert(0, path)
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    print(f"Parça {index}/{count}: {len(names)} modül, {suite.countTestCases()} test", flush=True)
    broken = [t.id() for t in _flatten(suite) if t.__class__.__name__ == "_FailedTest"]
    if broken:                                    # içe aktarılamayan modül: hızlı ve açık hata
        print("İçe aktarılamayan test modülleri: " + ", ".join(broken), file=sys.stderr)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
