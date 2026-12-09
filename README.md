# GRC Platformu (kod adı "tedarik")

Kurumsal yönetişim, risk ve uyum platformu. Bölümleri:

- tedarikçi ve firma yönetimi (ilişki türleri, sözleşme, performans ve SLA, memnuniyet anketleri);
- kurumsal risk yönetimi (ISO 31000; KRİ, RCSA, kayıp olayları);
- uyum ve denetim (standart kütüphanesi, kontroller ve kontrol görevleri, denetim planı, bulgular, kanıt talepleri, SoA);
- iş sürekliliği (ISO 22301; BİA, planlar, tatbikatlar);
- doküman yönetimi (ISO 9001 7.5);
- süreç kataloğu (ISO/IEC 20000 ile paralel);
- CMDB bağlantısı (ServiceNow);
- veri yönetişimi ve KVKK.

Arayüz Türkçedir. Uygulama Python 3.12 ile yazılmıştır. Üretimde PostgreSQL kullanır; yerel geliştirme ve testte SQLite kullanır (ek paket gerektirmez).

| Belge | İçerik |
| --- | --- |
| [DURUM.md](DURUM.md) | Yapılanlar, bilinen eksikler, sıradaki adımlar |
| [KURULUM.md](KURULUM.md) | **Kurum sunucusuna adım adım kurulum** (teknik ekip için; demo verisiyle veya boş) |
| [docs/DAGITIM.md](docs/DAGITIM.md) | Kurulum ve işletimin ayrıntıları: erişim biçimleri, güncelleme, yedek, geri yükleme |
| [veri-dokumu/](veri-dokumu/README.md) | Test sunucusunun demo verisi (kurulumda `TEDARIK_LOAD_DUMP=1` ile yüklenir) |
| [docs/KIMLIK.md](docs/KIMLIK.md) | Yerel giriş ve Entra ID (MFA) |
| [docs/MIMARI.md](docs/MIMARI.md), [docs/VERI_MODELI.md](docs/VERI_MODELI.md) | Mimari ve veri modeli |
| [docs/KARARLAR.md](docs/KARARLAR.md) | Tasarım kararları (K-001 …) |
| [docs/analiz/](docs/analiz/) | Süreç analizi: akışlar, kabuller, varsayımlar, açık noktalar (Bölüm 11) |
| [docs/MCP_SOZLESMESI.md](docs/MCP_SOZLESMESI.md), [docs/TOPLAYICI.md](docs/TOPLAYICI.md) | Makine arayüzü ve veri toplayıcı |
| `tedarik/data/kilavuz/` | Uygulama içi kullanım kılavuzları (Yardım ekranı) |
| [CLAUDE.md](CLAUDE.md) | Kod kuralları (iki veritabanı motoru, yetki, denetim izi, değiştirilemez kayıtlar) |

## Yerel başlangıç

```bash
TEDARIK_AUTH_MODE=dev python app.py
```

Tarayıcıda `http://127.0.0.1:8090` açılır. `dev` modu yalnızca yerel adreste çalışır ve oturum açtırmaz. `TEDARIK_AUTH_MODE` verilmezse uygulama başlamaz; anonim erişim yoktur.

Örnek verili deneme için demo verisi yüklenir:

```bash
TEDARIK_AUTH_MODE=dev python -m tedarik.demo > /dev/null
```

Yalnızca sentetik veridir. Çıktıdaki demo kullanıcı parolaları terminale yazılır, bu yüzden çıktı atılır.

## Kimlik modları

| Mod | Kullanım | Giriş |
| --- | --- | --- |
| `dev` | Yalnızca geliştirici bilgisayarı | Yok. Kullanıcı ve rol `TEDARIK_DEV_USER`, `TEDARIK_DEV_ROLE`, `TEDARIK_DEV_UNITS` ile verilir. |
| `local` | Pilot ve kurum içi | Kullanıcı adı ve parola; ilk girişte parola değişimi; hatalı denemede hız sınırı; oturum süreleri politika parametresi |
| `entra` | Kurumsal | Microsoft Entra ID, MFA bağlamı zorunlu, rol Entra uygulama rolünden (`KS.TDR.*`) |

İlk yönetici (`local`):

```bash
umask 077; TEDARIK_AUTH_MODE=local python -m tedarik.bootstrap create tdradmin > .first-login
```

```bash
TEDARIK_AUTH_MODE=local python app.py
```

Geçici parola `.first-login` dosyasından okunur. İlk girişte parola değiştirilir ve dosya silinir. Diğer kullanıcılar Yönetim → Kullanıcılar ekranından açılır. Entra kurulumu [docs/KIMLIK.md](docs/KIMLIK.md) içindedir.

## API örneği

Kayıt kodları sunucuda üretilir (K-017); istekte kod gönderilmez.

```bash
curl -X POST http://127.0.0.1:8090/api/tdr/suppliers -H 'Content-Type: application/json' -d '{"name":"Örnek Bilişim A.Ş.","tier":"critical"}'
```

```bash
curl 'http://127.0.0.1:8090/api/tdr/suppliers?tier=critical'
```

```bash
curl http://127.0.0.1:8090/api/tdr/health-check
```

## PostgreSQL ile çalıştırma

```bash
python -m pip install --require-hashes --only-binary=:all: -r requirements.txt
```

```bash
TEDARIK_DATABASE_URL=postgresql://tedarik@127.0.0.1:5432/tedarik TEDARIK_AUTH_MODE=dev python app.py
```

Tablolar, dizinler ve tetikleyiciler açılışta kurulur (`tedarik/migrate.py`). Veritabanı kullanıcısının kendi şemasında tablo açma yetkisi yeterlidir; süper kullanıcı gerekmez. Üretimde bağlantı adresi parola içerdiği için `TEDARIK_DATABASE_URL_FILE` ile dosyadan okunur.

## Testler

```bash
python -m unittest discover -s tests -v
```

```bash
TEDARIK_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:5432/postgres python -m unittest discover -s tests -v
```

İlk komut testleri SQLite ile, ikincisi PostgreSQL ile çalıştırır. PostgreSQL testleri her test için ayrı bir şema açar ve test bitince siler. CI dört iş çalıştırır: SQLite, PostgreSQL, tarayıcı (`scripts/browser_smoke.py`) ve güvenlik taraması (bandit, pip-audit, sır taraması). Canlı adrese karşı uçtan uca kabul testi `scripts/acceptance.py` ile çalışır.

## Sunucuya kurulum

Docker Compose ile yalıtılmış kurulum `deploy/deploy.sh` betiğiyle yapılır: PostgreSQL 16, uygulama ve isteğe bağlı Caddy TLS vekili. Adım adım kurulum [KURULUM.md](KURULUM.md) içindedir; test sunucusundaki demo verisi depodaki dökümden tek ayarla gelir (`TEDARIK_LOAD_DUMP=1`, K-078). Kurum sertifikası, kurumsal ters vekil, çıkış vekili, yedek ve güncelleme ayrıntıları [docs/DAGITIM.md](docs/DAGITIM.md) içindedir.

## Yapılandırma (ortam değişkenleri)

Docker kurulumunda bu değişkenleri betik ayarlar. Kuruma özgü olanlar `/opt/tedarik/settings.env` dosyasına yazılır ([docs/DAGITIM.md](docs/DAGITIM.md) 3.5).

| Değişken | Anlamı | Varsayılan |
| --- | --- | --- |
| `TEDARIK_AUTH_MODE` | `dev`, `local`, `entra` | yok (zorunlu) |
| `TEDARIK_APP_NAME` | Görünen ad | `GRC Platformu` |
| `TEDARIK_MODULES` | Etkin modüller, virgülle; boşsa varsayılan | `core,performance,surveys,risks,documents,grc,cmdb,continuity,transfer,dashboard,insights,datagov` |
| `TEDARIK_DATABASE_URL` veya `TEDARIK_DATABASE_URL_FILE` | PostgreSQL bağlantı adresi; verilirse SQLite yerine kullanılır | yok |
| `TEDARIK_DB_SCHEMA` | PostgreSQL şeması; boşsa kullanıcının varsayılan şeması | yok |
| `TEDARIK_DB_POOL_SIZE` | PostgreSQL bağlantı havuzu üst sınırı | `10` |
| `TEDARIK_DB` | SQLite dosyası (PostgreSQL yoksa) | `tedarik.db` |
| `TEDARIK_HOST`, `PORT` | Dinlenen adres ve port | `127.0.0.1`, `8090` |
| `TEDARIK_PUBLIC_URL` | Uygulamanın HTTPS adresi (bildirim bağlantıları, Entra dönüşü) | yok |
| `TEDARIK_COOKIE_SECURE` | HTTPS arkasında `1` (Secure çerez, HSTS) | `0` |
| `TEDARIK_TRUST_PROXY` | `1`: giriş hız sınırı vekilin eklediği son `X-Forwarded-For` ile; yalnızca önde kendi vekilimiz varken | `0` |
| `TEDARIK_SECRET_KEY_FILE` | Arayüzden girilen entegrasyon sırlarını şifreleyen Fernet anahtarı dosyası | yok |
| `TEDARIK_API_KEY` veya `TEDARIK_API_KEY_FILE` | MCP anahtarı (en az 32 karakter) | yok |
| `TEDARIK_SN_INSTANCE`, `TEDARIK_SN_USER`, `TEDARIK_SN_PASSWORD_FILE` | ServiceNow Table API (salt okunur hizmet hesabı) | yok |
| `TEDARIK_SN_MCP_URL`, `TEDARIK_SN_MCP_TOKEN_FILE` veya `TEDARIK_SN_MCP_TOKEN_URL` + `TEDARIK_SN_MCP_CLIENT_ID` + `TEDARIK_SN_MCP_CLIENT_SECRET_FILE` | ServiceNow MCP sunucusu (K-021) | yok |
| `TEDARIK_SN_CA_FILE` | ServiceNow için kurum kök sertifikası | yok |
| `TEDARIK_ENTRA_TENANT_ID`, `TEDARIK_ENTRA_CLIENT_ID` | Entra kiracı ve uygulama kimliği (UUID) | yok |
| `TEDARIK_ENTRA_REDIRECT_URI` | Tam HTTPS dönüş adresi, `/auth/entra/callback` ile biter | yok |
| `TEDARIK_ENTRA_AUTH_CONTEXT` | MFA ilkesine bağlı kimlik doğrulama bağlamı (`c1`…`c99`) | yok |
| `TEDARIK_ENTRA_CLIENT_SECRET_FILE` | Entra istemci sırrı dosyası | yok |
| `HTTPS_PROXY`, `NO_PROXY` | Dış HTTPS istekleri için kurum vekili; Docker kurulumunda `TEDARIK_OUTBOUND_PROXY` ile | yok |
| `TEDARIK_DEV_USER`, `TEDARIK_DEV_ROLE`, `TEDARIK_DEV_UNITS` | `dev` modunda kullanıcı, rol ve birim kimlikleri | `dev`, `ADMIN`, yok |

Süreç eşikleri, oturum süreleri, KVKK süreleri ve bildirim kuralları ortam değişkeni değildir. Bunlar uygulamada Yönetim → Politika Parametreleri'nden değişir; her değişiklik gerekçe ister ve denetim izine yazılır.
