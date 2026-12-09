"""QR kodu üretimi (ISO/IEC 18004), yalnızca standart kütüphane: bayt kipi, M düzeyi hata düzeltme, sürüm 1–40.

TOTP kurulumunda `otpauth://` adresini telefona aktarmak içindir (K-073). Çıktı SVG veri adresidir; içerik güvenlik
politikası `img-src data:` izin verir, dış kaynak yoktur. Algoritma: veri bitleri → Reed–Solomon (GF(256), 0x11D) →
blokların harmanlanması → işlev desenleri → zikzak yerleşim → en düşük cezalı maske → biçim ve sürüm bilgisi (BCH).
Doğrulama `tests/test_mfa.py` içinde standardın bilinen vektörleriyle yapılır.
"""
import base64

# M düzeyi: sürüm başına blok başına hata düzeltme kod sözcüğü ve blok sayısı (standart Tablo 9)
ECC_PER_BLOCK = (None, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26,
                 26, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28)
BLOCKS = (None, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16,
          17, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 33, 35, 37, 38, 40, 43, 45, 47, 49)
LEVEL_BITS = 0          # biçim bilgisindeki düzey kodu: L=1, M=0, Q=3, H=2

EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i], LOG[_x] = _x, _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


class TooLong(ValueError):
    pass


def _mul(a, b):
    return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]


def generator(degree):
    """(x - α^0)(x - α^1)...(x - α^(degree-1)); katsayılar en yüksek dereceden başlar."""
    poly = [1]
    for i in range(degree):
        poly = [a ^ _mul(b, EXP[i]) for a, b in zip(poly + [0], [0] + poly)]
    return poly


def ec_codewords(data, degree):
    """Reed–Solomon hata düzeltme kod sözcükleri: veri polinomunun üreteçle bölümünden kalan."""
    gen, rem = generator(degree), [0] * degree
    for byte in data:
        factor = byte ^ rem[0]
        rem = rem[1:] + [0]
        for i in range(degree):
            rem[i] ^= _mul(gen[i + 1], factor)
    return rem


def raw_modules(version):
    """İşlev desenleri dışında kalan modül sayısı (veri + hata düzeltme bitleri)."""
    result = (16 * version + 128) * version + 64
    if version >= 2:
        align = version // 7 + 2
        result -= (25 * align - 10) * align - 55
        if version >= 7:
            result -= 36
    return result


def data_codewords(version):
    return raw_modules(version) // 8 - ECC_PER_BLOCK[version] * BLOCKS[version]


def capacity(version):
    """Bayt kipinde taşınabilecek en çok bayt."""
    return (data_codewords(version) * 8 - 4 - (8 if version < 10 else 16)) // 8


def format_bits(mask):
    data = LEVEL_BITS << 3 | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return (data << 10 | rem) ^ 0x5412


def version_bits(version):
    rem = version
    for _ in range(12):
        rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
    return version << 12 | rem


def _bit(value, i):
    return (value >> i) & 1 != 0


def alignment_positions(version):
    if version == 1:
        return []
    count = version // 7 + 2
    step = 26 if version == 32 else (version * 4 + count * 2 + 1) // (count * 2 - 2) * 2
    return [6] + sorted(version * 4 + 17 - 7 - i * step for i in range(count - 1))


def _codewords(payload):
    """Sürüm seçimi, bit dizisi, dolgu, bloklar, hata düzeltme ve harmanlama."""
    version = next((v for v in range(1, 41) if len(payload) <= capacity(v)), None)
    if version is None:
        raise TooLong("QR koduna sığmayacak kadar uzun veri")
    bits = [0, 1, 0, 0]                                                   # bayt kipi
    count_bits = 8 if version < 10 else 16
    bits += [(len(payload) >> i) & 1 for i in range(count_bits - 1, -1, -1)]
    for byte in payload:
        bits += [(byte >> i) & 1 for i in range(7, -1, -1)]
    limit = data_codewords(version) * 8
    bits += [0] * min(4, limit - len(bits))                               # sonlandırıcı
    bits += [0] * (-len(bits) % 8)
    data = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(data) < limit // 8:
        data.append(pad)
        pad ^= 0xEC ^ 0x11
    blocks, total, degree = BLOCKS[version], raw_modules(version) // 8, ECC_PER_BLOCK[version]
    short = total // blocks - degree                                      # kısa bloğun veri uzunluğu
    long_from = blocks - total % blocks                                   # bu sıradan sonra bloklar bir uzun
    split, k = [], 0
    for b in range(blocks):
        size = short + (1 if b >= long_from else 0)
        split.append(data[k:k + size])
        k += size
    ecc = [ec_codewords(block, degree) for block in split]
    out = [block[i] for i in range(short + 1) for block in split if i < len(block)]
    out += [block[i] for i in range(degree) for block in ecc]
    return version, out


def _penalty(m):
    size, score = len(m), 0
    lines = m + [list(col) for col in zip(*m)]
    for line in lines:                                                    # 5 ve üstü aynı renk dizisi
        run, last = 0, None
        for value in line:
            run = run + 1 if value == last else 1
            last = value
            if run == 5:
                score += 3
            elif run > 5:
                score += 1
        text = "".join("1" if v else "0" for v in line)                  # bulucuya benzeyen 1:1:3:1:1 desen
        score += 40 * (text.count("10111010000") + text.count("00001011101"))
    for y in range(size - 1):                                             # 2x2 aynı renk blok
        for x in range(size - 1):
            if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                score += 3
    dark = sum(sum(row) for row in m)
    total = size * size
    score += 10 * ((abs(dark * 20 - total * 10) + total - 1) // total - 1)
    return score


def matrix(text):
    """Metnin QR modül matrisi (True: koyu). Sessiz bölge eklenmez."""
    payload = text.encode("utf-8")
    version, codewords = _codewords(payload)
    size = version * 4 + 17
    grid = [[False] * size for _ in range(size)]
    fixed = [[False] * size for _ in range(size)]

    def put(x, y, dark):
        grid[y][x], fixed[y][x] = dark, True

    for i in range(size):                                                 # zamanlama desenleri
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):                 # bulucular ve ayırıcılar
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    put(x, y, max(abs(dx), abs(dy)) not in (2, 4))
    positions = alignment_positions(version)
    last = len(positions) - 1
    for i, ay in enumerate(positions):                                    # hizalama desenleri
        for j, ax in enumerate(positions):
            if (i, j) in ((0, 0), (0, last), (last, 0)):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    put(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)

    def draw_format(mask):
        bits = format_bits(mask)
        for i in range(6):
            put(8, i, _bit(bits, i))
        put(8, 7, _bit(bits, 6))
        put(8, 8, _bit(bits, 7))
        put(7, 8, _bit(bits, 8))
        for i in range(9, 15):
            put(14 - i, 8, _bit(bits, i))
        for i in range(8):
            put(size - 1 - i, 8, _bit(bits, i))
        for i in range(8, 15):
            put(8, size - 15 + i, _bit(bits, i))
        put(8, size - 8, True)                                            # koyu modül

    draw_format(0)                                                        # alanı ayır; maske seçilince yeniden yazılır
    if version >= 7:
        bits = version_bits(version)
        for i in range(18):
            a, b = size - 11 + i % 3, i // 3
            put(a, b, _bit(bits, i))
            put(b, a, _bit(bits, i))
    i = 0                                                                 # zikzak yerleşim, sağ alttan
    for right in range(size - 1, 0, -2):
        if right <= 6:
            right -= 1
        upward = ((right + 1) & 2) == 0
        for vert in range(size):
            y = size - 1 - vert if upward else vert
            for x in (right, right - 1):
                if not fixed[y][x] and i < len(codewords) * 8:
                    grid[y][x] = _bit(codewords[i >> 3], 7 - (i & 7))
                    i += 1
    masks = (lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0,
             lambda x, y: (x + y) % 3 == 0, lambda x, y: (x // 3 + y // 2) % 2 == 0,
             lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
             lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0)
    base = [row[:] for row in grid]
    best = None
    for number, rule in enumerate(masks):
        for y in range(size):
            for x in range(size):
                grid[y][x] = base[y][x] ^ (not fixed[y][x] and rule(x, y))
        draw_format(number)
        score = _penalty(grid)
        if best is None or score < best[0]:
            best = (score, [row[:] for row in grid])
    return best[1]


def svg(text, border=4):
    m = matrix(text)
    size = len(m) + border * 2
    path = "".join(f"M{x + border},{y + border}h1v1h-1z" for y, row in enumerate(m) for x, dark in enumerate(row) if dark)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">'
            f'<rect width="{size}" height="{size}" fill="#fff"/><path d="{path}" fill="#000"/></svg>')


def svg_data_uri(text):
    """`<img src>` için SVG veri adresi. Çok uzun metinde None (sayfa yalnızca anahtarı gösterir)."""
    try:
        return "data:image/svg+xml;base64," + base64.b64encode(svg(text).encode("ascii")).decode("ascii")
    except TooLong:
        return None
