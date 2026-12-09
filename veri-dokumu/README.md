# Veri dökümü (test sunucusu demo verisi)

`hetzner-demo.json.gz`, test sunucusundaki verinin motor bağımsız dökümüdür (biçim `tedarik.data.v1`, K-037). Veri sentetiktir: demo üreticisinin oluşturduğu kayıtlar ve kabul testlerinin (KABUL işaretli) kayıtları. Kanıt dosyaları ve doküman içerikleri dökümün içindedir.

Döküm GitHub Actions kurulum işinin `data_export` girdisiyle sunucudan alınır, denetlenir ve bu klasöre eklenir (`docs/DAGITIM.md` 10). Depo herkese açık olduğu için döküm `--public` kipindedir (K-078).

## Dökümde ne var, ne yok

**Var:** tedarikçiler ve angajmanlar, performans ve SLA ölçümleri, anketler, riskler ve kurumsal risk kaydı, kontroller ve standart kütüphanesi eşlemeleri, denetimler, bulgular ve kanıtlar (dosyalarıyla), dokümanlar, süreçler, CMDB, iş sürekliliği, veri yönetişimi kataloğu (kaynak, tablo, sütun, terim, soy ağacı, veri kalitesi), KVKK ve yapay zekâ envanteri, politika parametreleri, kurum yapısı (şirketler, birimler), denetim izi.

**Yok:**
- kullanıcı hesapları ve parolalar, oturumlar;
- kullanıcı rol, birim, erişim süresi ve dış denetçi atamaları;
- iki adımlı doğrulama sırları;
- tekrar koruma önbelleği;
- entegrasyon ayar ve sırları, toplayıcı anahtarları;
- bildirim kutusu;
- denetim izindeki hesap olayları: giriş, çıkış, parola ve iki adımlı doğrulama. Bu olaylar istemci IP adresi taşır (K-078).

Kayıtlardaki kişi alanları (sahip, sorumlu, oluşturan) kullanıcı adı olarak metin hâlinde kalır.

## Yeni sunucuya tek adımda yükleme (önerilen)

Kurulumdan önce `/opt/tedarik/settings.env` dosyasına şu satır yazılır ve kurulum çalıştırılır (`KURULUM.md` 5):

```
TEDARIK_LOAD_DUMP=1
```

Kurulum betiği (`deploy/deploy.sh`) şunları yapar:

1. Kapsayıcıları başlatır ve ilk yöneticiyi açar.
2. Bu dökümü yükler. Yükleme yalnızca iş verisi olmayan kuruluma yapılır. Kurulum doluysa döküm yüklenmez ve kurulum hata vermeden sürer; bu yüzden satır dosyada kalabilir.
3. Demo kişilerinin hesaplarını (`ayse.yilmaz`, `selin.aydin`, `can.ozturk` …) rolleri ve birimleriyle açar. Geçici parolaları yalnızca root'un okuyabildiği `/opt/tedarik/.demo-users` dosyasına yazar.
4. Standart kütüphanesini dökümün üzerine günceller.

Değer bir dosya yolu da olabilir (ör. `TEDARIK_LOAD_DUMP=/root/baska-dokum.json.gz`). Kurumsal girişte (Entra ID) demo hesabı açılmaz.

## Elle yükleme

Docker kurulumunda, depo klasöründe:

```bash
gunzip -c veri-dokumu/hetzner-demo.json.gz | sudo docker exec -i tedarik-app-1 python -m tedarik.dataio import -
```

```bash
sudo docker exec tedarik-app-1 python -m tedarik.demo accounts | sudo tee -a /opt/tedarik/.demo-users > /dev/null
```

İkinci komut demo hesaplarını açar ve geçici parolaları dosyaya ekler; çıktıyı ekrana basmayın. Docker olmadan (uygulamanın ortam değişkenleriyle) ilk komut `python -m tedarik.dataio import veri-dokumu/hetzner-demo.json.gz` olur.

Yükleme tek işlemdir: hata olursa hiçbir şey yazılmaz. Kimlikler ve kayıt bağlantıları korunur; yeni kayıtların kodları kaldığı yerden devam eder.

## Dökümü yenileme

Test sunucusu güncellendikten sonra GitHub Actions'ta "Deploy Tedarik (isolated)" işi `data_export` işaretli çalıştırılır. Kabul testi de işaretliyse döküm kabul bittikten sonra alınır. İş dökümü denetler (hesap olayı, parola özeti, gizli tablo ve sentetik olmayan e-posta adresi aranır) ve bu dala ekler.
