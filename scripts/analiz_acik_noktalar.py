"""docs/analiz/11-acik-noktalar.md üretir: bölümlerdeki açık noktaları toplar, dağılımı ve öncelikleri verir.

Kullanım: python scripts/analiz_acik_noktalar.py   (bölümlerde açık nokta değişince yeniden çalıştırın)"""
import glob
import os
import re
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "analiz")
CHAPTERS = sorted(f for f in glob.glob(os.path.join(ROOT, "[01][0-9]-*.md"))
                  if not os.path.basename(f).startswith(("00-", "11-")))
TAGS = ["Risk", "Eksik", "Çelişki", "Karar bekliyor"]
ITEM = re.compile(r"^- `([A-Z]+-AN-\d+)` \*\*\[([^\]]+)\]\*\* (.*?)(?=\n- |\n\n|\n#|\Z)", re.S | re.M)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ\"`(])")

PRIORITIES = [
    ("Ö1", "Yetki ve veri görünürlüğü",
     "Rol, birim kapsamı veya dış denetçi sınırının dışına veri çıkıyor ya da yetki denetimi atlanıyor. Kurumda "
     "gerçek veriyle kullanılmadan önce kapatılmalı.",
     ["PLT-AN-15", "PLT-AN-40", "PLT-AN-35", "DNT-AN-45", "DNT-AN-47", "PRF-AN-30", "PRF-AN-29", "SDV-AN-28",
      "KVY-AN-15", "KVY-AN-32", "RSK-AN-41", "RSK-AN-37", "FRM-AN-02", "DNT-AN-39", "PLT-AN-28"]),
    ("Ö2", "Görev ayrılığı ve onay",
     "Onay, dört göz veya hat bağımsızlığı tek kişi tarafından aşılabiliyor. Denetimde kontrol tasarımının "
     "etkinliği sorgulanır.",
     ["DNT-AN-01", "DNT-AN-02", "RSK-AN-22", "RSK-AN-23", "KNT-AN-09", "KNT-AN-10", "KNT-AN-17", "VY-AN-13",
      "VY-AN-14", "PLT-AN-08", "PLT-AN-09", "KVY-AN-29", "KVY-AN-37", "DNT-AN-16"]),
    ("Ö3", "Kayıt bütünlüğü ve göstergelerin güvenilirliği",
     "Sonuçlanmış kayıt değişebiliyor, iz eksik kalıyor veya bir gösterge kurala aykırı biçimde iyileştirilebiliyor. "
     "Raporların kanıt değeri bu kalemlere bağlı.",
     ["PLT-AN-01", "PLT-AN-17", "DNT-AN-08", "DNT-AN-35", "DNT-AN-24", "KNT-AN-11", "KNT-AN-12", "BCM-AN-20",
      "KVY-AN-12", "KVY-AN-20", "KVY-AN-25", "PRF-AN-11", "SDV-AN-14", "RSK-AN-13", "SDV-AN-38", "RSK-AN-19"]),
    ("Ö4", "İşletim ve süreklilik",
     "Arka plan işleri, bildirimler ve yedek izlenmiyor; sessiz hata riski var.",
     ["PLT-AN-45", "PLT-AN-47", "PLT-AN-26", "DNT-AN-13", "PLT-AN-04"]),
    ("Ö5", "Yapısal tema: kişi alanlarının kullanıcıya bağlanması",
     "Sahip, sorumlu ve onaylayıcı alanlarının çoğu serbest metin. İşlerim, bildirim ve görev ayrılığı kuralları "
     "ad eşleşmesine dayanıyor. Tek bir ortak değişiklikle birçok açık nokta birlikte kapanır.",
     ["PLT-AN-42", "RSK-AN-08", "VY-AN-07", "FRM-AN-27"]),
]


def first_sentence(text):
    return SENTENCE.split(text.strip(), 1)[0]


def upper_first(text):
    if not text:
        return text
    head = {"i": "İ", "ı": "I"}.get(text[0], text[0].upper())
    return head + text[1:]


def cell(text):
    return text.replace("|", "\\|")


def load():
    items, titles = [], {}
    for path in CHAPTERS:
        name = os.path.basename(path)
        body = open(path, encoding="utf-8").read()
        titles[name] = body.split("\n", 1)[0].lstrip("# ").strip()
        for ident, tag, text in ITEM.findall(body):
            text = " ".join(text.split())
            marks = re.findall(r"\*\*(Kısmen giderildi|Giderildi|Karar verildi) \(", text)
            state = marks[-1] if marks else "Açık"          # en son not geçerlidir (önce kısmen, sonra tamamen)
            main = re.split(r"\*\*(?:Kısmen giderildi|Giderildi|Karar verildi) \(", text)[0].strip()
            problem, _, advice = main.partition(" Öneri:")
            items.append({"id": ident, "tag": tag, "file": name, "problem": problem.strip(),
                          "advice": advice.strip(), "state": state})
    return items, titles


def main():
    items, titles = load()
    by_id = {i["id"]: i for i in items}
    missing = [x for _, _, _, ids in PRIORITIES for x in ids if x not in by_id]
    if missing:
        sys.exit("Öncelik listesinde bulunamayan kimlik: " + ", ".join(missing))
    out = []
    w = out.append
    total = len(items)
    open_items = [i for i in items if i["state"] != "Giderildi"]
    w("# 11. Açık noktalar özeti ve öncelikler")
    w("")
    partial = sum(1 for i in items if i["state"] == "Kısmen giderildi")
    waiting = sum(1 for i in open_items if i["state"] == "Açık" and i["tag"] == "Karar bekliyor")
    decided = sum(1 for i in open_items if i["state"] == "Karar verildi")   # karar var, dış girdi bekleniyor
    left = len(open_items) - partial - waiting - decided
    done = f"{total - len(open_items)} tanesi tamamen" + (f", {partial} tanesi kısmen" if partial else "") + " giderildi"
    rest = "; ".join(x for x in (f"{waiting} tanesi kurumun kararını bekliyor" if waiting else "",
                                  f"{decided} tanesi karara bağlandı ve dış bir girdiyi bekliyor" if decided else "",
                                  f"{left} tanesi açık" if left else "") if x)
    w(f"> Özet: Bölüm 01–10'da {total} açık nokta kayıtlıdır; {done} (giderme tarihi kalemin notundadır)"
      f"{'; ' + rest if rest else ''}. Bu bölüm açık noktaları türe ve bölüme göre sayar, giderilmesi önerilen "
      "sırayı verir ve tam listeyi tek tabloda toplar. Ayrıntı, kabul ve öneri metni ilgili bölümdedir.")
    w("")
    w("## 11.1 Dağılım")
    w("")
    w("| Bölüm | " + " | ".join(TAGS) + " | Toplam | Giderildi |")
    w("| --- | " + " | ".join("---:" for _ in TAGS) + " | ---: | ---: |")
    sums = {t: 0 for t in TAGS}
    fixed_total = 0
    for path in CHAPTERS:
        name = os.path.basename(path)
        rows = [i for i in items if i["file"] == name]
        counts = {t: sum(1 for i in rows if i["tag"] == t) for t in TAGS}
        fixed = sum(1 for i in rows if i["state"] in ("Giderildi", "Kısmen giderildi"))
        fixed_total += fixed
        for t in TAGS:
            sums[t] += counts[t]
        w(f"| [{titles[name]}]({name}) | " + " | ".join(str(counts[t]) for t in TAGS)
          + f" | {len(rows)} | {fixed} |")
    w("| **Toplam** | " + " | ".join(f"**{sums[t]}**" for t in TAGS) + f" | **{total}** | **{fixed_total}** |")
    w("")
    w("Türler: **Risk** kuralın aşılabildiği veya verinin yanlış kişiye ulaşabildiği durum; **Eksik** iyi pratiğe "
      "göre bulunması beklenen ama olmayan işlev; **Çelişki** kılavuz, karar metni veya ekran ile kodun farklı "
      "söylediği yer (kod esastır); **Karar bekliyor** kurumun seçmesi gereken tasarım konusu. \"Giderildi\" "
      "sütunu tamamen veya kısmen giderilenleri sayar.")
    w("")
    w("## 11.2 Önerilen giderme sırası")
    w("")
    w("Sıra, etkinin büyüklüğüne ve giderme maliyetine göre önerilmiştir. Gruplar art arda ele alınabilir; her grup "
      "testleri, kılavuz güncellemesi ve dağıtımla birlikte tek adımda kapatılacak büyüklüktedir. Listede olmayan "
      "açık noktalar bölüm sırasıyla, kullanıcı geri bildirimine göre ele alınır.")
    w("")
    for code, title, why, ids in PRIORITIES:
        w(f"### {code}. {title}")
        w("")
        w(why)
        w("")
        done = sum(1 for ident in ids if by_id[ident]["state"] == "Giderildi")
        w(f"Durum: {len(ids)} kalemden {done} tanesi giderildi." if done else f"Durum: {len(ids)} kalemin tamamı açık.")
        w("")
        w("| Kimlik | Tür | Konu | Öneri | Durum |")
        w("| --- | --- | --- | --- | --- |")
        for ident in ids:
            it = by_id[ident]
            advice = upper_first(first_sentence(it["advice"])) if it["advice"] else "Bkz. bölüm."
            w(f"| [{ident}]({it['file']}) | {it['tag']} | {cell(first_sentence(it['problem']))} | {cell(advice)} | {it['state']} |")
        w("")
    w("## 11.3 Kurumun karar vermesi gereken konular")
    w("")
    w("Aşağıdaki konular kod değişikliğinden önce kurum kararı ister. Karar verildiğinde `docs/KARARLAR.md` içine "
      "yeni bir K-0xx kaydı yazılır.")
    w("")
    pending = [i for i in items if i["tag"] == "Karar bekliyor" and i["state"] == "Açık"]
    if pending:
        w("| Kimlik | Konu | Öneri |")
        w("| --- | --- | --- |")
        for it in pending:
            advice = upper_first(first_sentence(it["advice"])) if it["advice"] else ""
            w(f"| [{it['id']}]({it['file']}) | {cell(first_sentence(it['problem']))} | {cell(advice)} |")
    else:
        w("Kurum kararı bekleyen konu kalmadı.")
    w("")
    decided_items = [i for i in items if i["state"] == "Karar verildi"]
    if decided_items:
        w("Aşağıdaki konular karara bağlandı ama karar dış bir girdiye (ör. lisanslı standart metni) bağlıdır; girdi "
          "geldiğinde giderilir. Karar notu ilgili kalemdedir.")
        w("")
        w("| Kimlik | Konu |")
        w("| --- | --- |")
        for it in decided_items:
            w(f"| [{it['id']}]({it['file']}) | {cell(first_sentence(it['problem']))} |")
        w("")
    w("## 11.4 Tam liste")
    w("")
    w("Konu sütunu açık noktanın ilk cümlesidir; öneri ve ayrıntı bölümdedir.")
    for path in CHAPTERS:
        name = os.path.basename(path)
        w("")
        w(f"### {titles[name]}")
        w("")
        w("| Kimlik | Tür | Konu | Durum |")
        w("| --- | --- | --- | --- |")
        for it in (i for i in items if i["file"] == name):
            w(f"| [{it['id']}]({name}) | {it['tag']} | {cell(first_sentence(it['problem']))} | {it['state']} |")
    w("")
    open(os.path.join(ROOT, "11-acik-noktalar.md"), "w", encoding="utf-8").write("\n".join(out))
    print(f"{total} açık nokta, {fixed_total} giderildi; {len(out)} satır")


main()
