"""Bildirim altyapısı (K-024): kuyruk, e-posta (SMTP), Microsoft Teams kartı, günlük iş özeti.

- Uygulama istek sırasında dışarıya bağlanmaz: olaylar `enqueue` ile `tdr_notifications` kutusuna yazılır.
- Gönderim zamanlanmış görevle yapılır: `python -m tedarik.notify deliver` (10 dakikada bir) ve
  `python -m tedarik.notify digest` (her sabah: kişiye atanmış açık işlerin özeti, `İşlerim` ile aynı kaynak).
  Yönetici "Şimdi gönder" ile de tetikleyebilir.
- Hangi olayın hangi kanala gideceği `notify.events` politika parametresindedir (Bildirimler ekranından değişir).
- E-posta alıcısı kullanıcı kaydındaki e-posta adresidir (yoksa kullanıcı adı e-posta biçimindeyse o); adresi
  olmayan alıcı "atlandı" olarak işaretlenir. Teams kanala tek kart gönderir.
- Her ileti en çok 5 kez denenir; sonuç ve son hata kutuda görünür. Aynı `dedupe_key` ile ikinci ileti oluşmaz.
"""
import json
import smtplib
import ssl
import sys
from datetime import date
from email.message import EmailMessage
from email.utils import formataddr

from .db import IntegrityError, one, rows, utcnow

MAX_ATTEMPTS = 5
CHANNEL_CLOSED = "Kanal kapalı (olay anında entegrasyon etkin değildi)"
EVENTS = {   # olay: (Türkçe ad, varsayılan e-posta, varsayılan Teams)
    "digest": ("Günlük iş özeti", True, False),
    "evidence_request.assigned": ("Kanıt talebi atandı", True, False),
    "evidence_request.reviewed": ("Kanıt talebi incelendi (kabul / iade)", True, False),
    "evidence_request.overdue": ("Kanıt talebi gecikti", True, False),
    "control_task.assigned": ("Kontrol görevi açıldı / devredildi", True, False),
    "control_task.review": ("Kontrol icrası onay bekliyor / onaylandı / iade edildi", True, False),
    "control_task.overdue": ("Kontrol görevi gecikti", True, False),
    "document.review": ("Doküman kontrol / onay bekliyor, yayımlandı veya iade edildi", True, False),
    # K-070 (Bölüm 08)
    "document.overdue": ("Doküman kontrolde / onayda hedef süreyi aştı (bekleyen kişiye ve hazırlayana)", True, False),
    "document.disposal": ("Arşiv dokümanı imha / süre uzatma önerisi onay bekliyor veya karara bağlandı", True, False),
    "document.attestation_renewal": ("Yeni revizyon yayımlandı: okundu beyanı taslak kampanyası açıldı (Yöneticilere)",
                                     True, False),
    "cmdb.exposure": ("CMDB kuralı yeni risk açtı / riske yeni etkilenen CI eklendi (risk sahibine)", True, False),
    "cmdb.sync_stale": ("CMDB senkronu gecikti veya son çalıştırma sorunlu (Yöneticilere)", True, False),
    "finding.assigned": ("Bulgu sahibi atandı / değişti", True, False),
    "finding.response_requested": ("Bulguya yönetim yanıtı istendi", True, False),
    "finding.responded": ("Bulguya yönetim yanıtı verildi (denetçiye)", True, False),
    "action.assigned": ("Düzeltici faaliyet sahibi atandı / değişti", True, False),
    "workpaper.review_requested": ("Çalışma kâğıdı gözden geçirme bekliyor", True, False),
    "exception.requested": ("Politika istisnası onay bekliyor", True, False),
    "exception.expiring": ("Politika istisnası sona eriyor / sona erdi (sahip, onaylayan, risk sahibi)", True, True),
    "attestation.assigned": ("Politika okundu beyanı bekleniyor", True, False),
    "access_review.assigned": ("Erişim gözden geçirmesi atandı", True, False),
    # K-067 (Bölüm 05)
    "obligation.change_review": ("Mevzuat değişikliği incelemesi / yükümlülük gözden geçirme zamanı (sahibine) ve "
                                 "incelemenin etkilediği kontroller (kontrol sahibine)", True, False),
    "attestation.overdue": ("Okundu beyanı gecikti (kişiye, birim yöneticisine ve kampanyayı açana) veya kampanya "
                            "kendiliğinden kapandı", True, False),
    "access_review.due": ("Erişim gözden geçirmesinin son tarihi yaklaştı / geçti (gözden geçirene ve açana)", True, False),
    "platform_access.review": ("Platform erişim gözden geçirmesi atandı / gecikti / zamanı geldi", True, False),
    "platform_access.expiring": ("Süreli platform erişimi bitmek üzere (hesap sahibine ve Yöneticilere)", True, False),
    "policy.change_requested": ("Parametre değişikliği ikinci Yönetici onayı bekliyor (K-062)", True, False),
    "rcsa.assigned": ("Öz değerlendirme atandı", True, False),
    "certification.expiring": ("Sertifika süresi doluyor", True, True),
    # K-068 (Bölüm 06)
    "finding.response_overdue": ("Bulgu yönetim yanıtı gecikti (bulgu sahibine)", True, False),
    "finding.escalated": ("Bulguya katılınmadı, Yönetici kararı (Yöneticiye ve taraflara)", True, False),
    "action.returned": ("Düzeltici faaliyet doğrulamadan iade edildi (sahibine)", True, False),
    "audit.report_published": ("Denetim raporu yayımlandı (dağıtım listesine)", True, False),
    "contract.ending": ("Sözleşme bitişi / fesih ihbar süresi yaklaşıyor veya süresi doldu (sorumlulara, K-064)", True, False),
    "privacy_breach.detected": ("Kişisel veri ihlali kaydedildi (72 saat)", True, True),
    "privacy_breach.deadline": ("Kişisel veri ihlali bildirim süresi yaklaşıyor", True, True),
    "crisis.declared": ("Kriz ilan edildi", True, True),
    "crisis.closed": ("Kriz kapatıldı", True, True),
    "crisis.task_assigned": ("Kriz görevi size atandı (ilan, plan dışı görev, yeniden atama; K-069)", True, False),
    "crisis.task_overdue": ("Kriz görevi hedef süreyi aştı (sorumluya ve kriz liderine; K-069)", True, False),
    "bcm.approval": ("BİA / süreklilik planı onay bekliyor, onaylandı veya iade edildi (K-069)", True, False),
    "bcm.exercise_feedback": ("Tatbikat başarılı olmadı: plan gözden geçirilmeli (plan sahibine; K-069)", True, False),
    "glossary.review": ("Sözlük terimi onay bekliyor / iade edildi", True, False),
    "data_request.decided": ("Veri talebi onaylandı / reddedildi", True, False),
    "data_request.created": ("Başvurudan açılan silme / düzeltme görevi onay bekliyor (veri sahibine, K-072)", True, False),
    "data_request.access_expiring": ("Süreli veri erişimi sona eriyor / sona erdi; geri alınmalı (K-072)", True, False),
    "processing_activity.review_due": ("İşleme faaliyetinin gözden geçirme zamanı geldi / geçti (sahibine, K-072)", True, False),
    "subject_request.due": ("İlgili kişi başvurusunun süresi doluyor", True, True),
    "catalog.changed": ("Veri kaynağında şema değişikliği (sahip ve veri yöneticisine)", True, False),
    "collector.overdue": ("Toplayıcı beklenen sürede veri göndermedi", True, True),
    "collector.failed": ("Toplayıcı hata bildirdi veya gönderimi reddedildi", True, True),
    "catalog.impact": ("Planlanan veri değişikliği: aşağı akıştaki sahiplere etki bildirimi", True, False),
    "dq.failed": ("Veri kalitesi kuralı başarısız / çalışmadı", True, False),
    "dq.anomaly": ("Veri hacmi anomalisi", True, False),
    # K-071 (Bölüm 09)
    "dq.confirm": ("Elle girilen veri kalitesi sonucu teyit bekliyor / geri çevrildi (dört göz)", True, False),
    "catalog.impact_followup": ("Etki bildirimine itiraz geldi veya planlanan değişiklik tarihinde gözlenmedi", True, False),
    "collector.host_changed": ("Toplayıcı gönderimi beklenen sunucudan gelmedi", True, True),
    "datagov.kpi_bad": ("Veri yönetişimi göstergesi hedefin altına düştü (kötü)", True, False),
    "user.privileged_role": ("Ayrıcalıklı rol verildi (diğer Yöneticilere)", True, True),
    "ai.classification_review": ("Yapay zekâ sınıflandırması onay bekliyor / onaylandı / iade edildi", True, False),
    "ai.prohibited": ("Yapay zekâ sistemi yasaklı uygulama olarak sınıflandı (K-059)", True, True),
    "dpia.do_not_proceed": ("VKED 'İşleme yapılmamalı' kararı etkin faaliyette onaylandı (K-059)", True, False),
    "job.failed": ("Zamanlanmış iş hata verdi (Yöneticilere)", True, True),
    "risk.signal_recurred": ("Kapatılmış riskin sinyali yeniden oluştu, yeni risk açıldı (eski riskin sahibine)", True, False),
    "survey.closed": ("Anket kampanyası kapanış tarihi geçtiği için kendiliğinden kapandı (sahibine)", True, False),
    "survey.invited": ("Anket davetiniz var (kampanya açıldığında veya açık kampanyaya eklendiğinizde)", True, False),
    "survey.reminder": ("Yanıtlamadığınız anket kapanmak üzere (kapanıştan önce hatırlatma)", True, False),
    "sla.missed": ("SLA ölçümü hedefi tutmadı (iş sahibine ve tedarikçi sorumlusuna)", True, False),
    "review.approval": ("Performans değerlendirmesi onay bekliyor / onaylandı / iade edildi", True, False),
    "kri.red": ("KRİ kırmızı eşiği aştı; risk yeniden değerlendirilmeli (risk ve gösterge sahibine)", True, False),
    "risk.appetite_applied": ("Kategori iştah beyanı riske uygulandı; risk yeniden değerlendirilmeli (sahibine)", True, False),
    "risk_appetite.approval": ("Risk iştahı beyanı onay bekliyor / onaylandı / iade edildi (yöneticilere ve hazırlayana)",
                               True, False),
    "risk.reassessment_needed": ("Risk yeniden değerlendirilmeli: kontrol testi başarısız, kayıp olayı, öz değerlendirme "
                                 "sapması (risk sahibine)", True, False),
    "risk.review_due": ("Riskin gözden geçirme tarihi yaklaştı / geçti (risk sahibine)", True, False),
    "risk_action.assigned": ("Risk aksiyonu atandı (aksiyon sahibine)", True, False),
    "risk_action.overdue": ("Risk aksiyonunun hedef tarihi geçti (aksiyon ve risk sahibine)", True, False),
    "rcsa.due": ("Öz değerlendirme son tarihi yaklaştı / geçti (yanıtlamayan katılımcıya)", True, False),
    "loss.threshold": ("Önemli kayıp olayı: net kayıp bildirim eşiğini aştı (risk sahibine ve yöneticilere)", True, True),
}


class _Principal:
    username, auth_type = "system", "system"


# ------------------------------------------------------------------ olay → kanal tablosu

def event_table(db):
    from .modules.core import policy
    stored = policy(db, "notify.events", {}) or {}
    return [{"event": key, "label": label, "email": bool(stored.get(key, {}).get("email", email)),
             "teams": bool(stored.get(key, {}).get("teams", teams))} for key, (label, email, teams) in EVENTS.items()]


def save_event_table(db, principal, events):
    from . import audit, crud
    if not isinstance(events, list):
        raise crud.Invalid("events listesi gerekli")
    value = {}
    for item in events:
        if not isinstance(item, dict) or item.get("event") not in EVENTS:
            raise crud.Invalid("Tanımsız olay")
        value[item["event"]] = {"email": bool(item.get("email")), "teams": bool(item.get("teams"))}
    text = json.dumps(value, ensure_ascii=False)
    if one(db, "SELECT id FROM tdr_policies WHERE code='notify.events'"):
        db.execute("UPDATE tdr_policies SET value_json=? WHERE code='notify.events'", (text,))
    else:
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?)",
                   ("notify.events", text, "Hangi olayın hangi kanala (e-posta, Teams) bildirileceği."))
    audit.log(db, principal, "UPDATE", "policies", None, {"notify.events": value})
    return {"events": event_table(db)}


def _channels(db, event):
    for item in event_table(db):
        if item["event"] == event:
            return item
    return {"email": True, "teams": False}


# ------------------------------------------------------------------ kuyruğa yazma

def email_of(db, username):
    row = one(db, "SELECT email FROM users WHERE username=?", (username,))
    if row and row["email"]:
        return row["email"]
    return username if "@" in (username or "") else None


def _insert(db, values):
    cols = ", ".join(values)
    try:
        with db.savepoint():
            db.execute(f"INSERT INTO tdr_notifications ({cols}) VALUES ({','.join('?' * len(values))})",
                       tuple(values.values()))
        return True
    except IntegrityError:                     # aynı dedupe_key: ileti zaten kuyrukta
        return False


def enqueue(db, event, subject, body, *, users=(), link=None, object_type=None, object_id=None, dedupe=None,
            teams=None):
    """Olayı kanallara yazar. users: kullanıcı adları (e-posta). teams: Teams'e de gitsin mi (None: tabloya göre).
    Dönüş: kutuya yazılan ileti sayısı. Olay kanala yönlendirilmiş ama kanal (entegrasyon) kapalıysa ileti
    gönderilmez; "Atlandı — kanal kapalı" olarak kutuya yazılır (analiz PLT-AN-26), böylece kaçan bildirim görünür."""
    from .modules.integrations import enabled
    channels = _channels(db, event)
    now, count = utcnow(), 0
    base = {"event": event, "subject": subject[:300], "body": (body or "")[:8000], "link": link,
            "object_type": object_type, "object_id": object_id, "status": "queued", "attempts": 0, "created_at": now}

    def closed(row):        # ayrı tekrar anahtarı: kanal sonradan açılırsa aynı olay yine kuyruğa girebilir
        return {**row, "status": "skipped", "last_error": CHANNEL_CLOSED,
                "dedupe_key": row["dedupe_key"] + ":closed" if row["dedupe_key"] else None}
    if channels["email"]:
        email_on = enabled(db, "email")
        for username in dict.fromkeys(u for u in users if u):
            address = email_of(db, username)
            row = {**base, "channel": "email", "username": username, "recipient": address,
                   "dedupe_key": f"{dedupe}:email:{username}" if dedupe else None}
            if not email_on:
                row = closed(row)
            elif not address:
                row.update(status="skipped", last_error="Kullanıcının e-posta adresi yok")
            count += _insert(db, row)
    if channels["teams"] if teams is None else teams:
        row = {**base, "channel": "teams", "recipient": "kanal", "dedupe_key": f"{dedupe}:teams" if dedupe else None}
        count += _insert(db, row if enabled(db, "teams") else closed(row))
    return count


# ------------------------------------------------------------------ gönderim

def _absolute(app_or_config, link):
    config = getattr(app_or_config, "config", app_or_config)
    if not link:
        return None
    return (config.public_url + "/" + link.lstrip("/")) if config.public_url else None


def send_email(settings, password, to, subject, body, link, timeout=20):
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((settings.get("sender_name") or "GRC Platformu", settings["sender"]))
    message["To"] = to
    message.set_content(body + (f"\n\nAç: {link}" if link else "") +
                        "\n\n— Bu ileti GRC platformu tarafından otomatik gönderildi.")
    context = ssl.create_default_context()
    if settings.get("security") == "ssl":
        server = smtplib.SMTP_SSL(settings["host"], int(settings.get("port") or 465), timeout=timeout, context=context)
    else:
        server = smtplib.SMTP(settings["host"], int(settings.get("port") or 587), timeout=timeout)
    with server:
        if settings.get("security") != "ssl":
            server.starttls(context=context)
        if settings.get("username"):
            server.login(settings["username"], password or "")
        server.send_message(message)


def teams_card(subject, body, link):
    content = {"type": "AdaptiveCard", "version": "1.4",
               "body": [{"type": "TextBlock", "text": subject, "weight": "Bolder", "size": "Medium", "wrap": True},
                        {"type": "TextBlock", "text": body or "", "wrap": True}]}
    if link:
        content["actions"] = [{"type": "Action.OpenUrl", "title": "Platformda aç", "url": link}]
    return {"type": "message", "attachments": [{"contentType": "application/vnd.microsoft.card.adaptive",
                                                 "contentUrl": None, "content": content}]}


def requeue_failed(db, ids=None):
    """"Gönderilemedi" iletileri deneme sayısını sıfırlayıp yeniden kuyruğa alır (PLT-AN-25, K-060). ids verilmezse
    tümü. Gönderilmiş veya atlanmış ileti etkilenmez. Dönüş: yeniden kuyruğa alınan ileti kimlikleri."""
    if ids is not None:
        if not isinstance(ids, list) or not ids or len(ids) > 500 or any(type(i) is not int for i in ids):
            raise ValueError("ids: en çok 500 ileti kimliği listesi olmalı")
        found = [r["id"] for r in rows(db, f"SELECT id FROM tdr_notifications WHERE status='failed' AND id IN "
                                           f"({','.join('?' * len(ids))}) ORDER BY id", ids)]
    else:
        found = [r["id"] for r in rows(db, "SELECT id FROM tdr_notifications WHERE status='failed' ORDER BY id LIMIT 500")]
    for i in found:
        db.execute("UPDATE tdr_notifications SET status='queued', attempts=0 WHERE id=? AND status='failed'", (i,))
    return found


def deliver(db, app, limit=200, opener=None):
    """Kuyruktaki iletileri gönderir. Dönüş: {sent, failed, waiting}."""
    from .modules.integrations import enabled, post_json, secret, settings
    opener = opener or getattr(app, "integration_opener", None)
    db.lock("notify:deliver")
    pending = rows(db, "SELECT * FROM tdr_notifications WHERE status='queued' AND attempts<? ORDER BY id LIMIT ?",
                   (MAX_ATTEMPTS, limit))
    sent = failed = 0
    cache = {}

    def creds(kind):
        if kind not in cache:
            cache[kind] = (settings(db, kind), secret(db, app.config, kind, {"email": "password", "teams": "webhook_url"}[kind]))
        return cache[kind]

    for n in pending:
        if not enabled(db, n["channel"]):
            db.execute("UPDATE tdr_notifications SET status='skipped', last_error=? WHERE id=?",
                       ("Kanal kapalı (gönderim anında entegrasyon etkin değildi)", n["id"]))
            continue
        link = _absolute(app, n["link"])
        try:
            values, secret_value = creds(n["channel"])
            if n["channel"] == "email":
                send_email(values, secret_value, n["recipient"], n["subject"], n["body"] or "", link)
            else:
                post_json(secret_value, teams_card(n["subject"], n["body"], link), opener=opener)
            db.execute("UPDATE tdr_notifications SET status='sent', sent_at=?, attempts=attempts+1, last_error=NULL "
                       "WHERE id=?", (utcnow(), n["id"]))
            sent += 1
        except Exception as exc:                 # noqa: BLE001 - her ileti ayrı denenir, hata kayda yazılır
            attempts = n["attempts"] + 1
            db.execute("UPDATE tdr_notifications SET attempts=?, status=?, last_error=? WHERE id=?",
                       (attempts, "failed" if attempts >= MAX_ATTEMPTS else "queued",
                        f"{type(exc).__name__}: {str(exc)[:300]}", n["id"]))
            failed += 1
    waiting = one(db, "SELECT COUNT(*) AS n FROM tdr_notifications WHERE status='queued'")["n"]
    return {"sent": sent, "failed": failed, "waiting": waiting}


# ------------------------------------------------------------------ günlük özet

DIGEST_SECTIONS = (("control_tasks", "Kontrol görevleriniz (icra)"),
                   ("control_tasks_to_review", "Onayınızı bekleyen kontrol icraları"),
                   ("risks", "Gözden geçirilecek riskler"), ("risk_actions", "Risk faaliyetleri"),
                   ("capa", "Düzeltici faaliyetler (DÖF)"), ("capa_validation", "Doğrulama bekleyen DÖF"),
                   ("findings", "Bulgular"), ("evidence_requests", "Kanıt talepleri"),
                   ("documents_to_check", "Kontrolünüzü bekleyen dokümanlar"),
                   ("documents_to_approve", "Onayınızı bekleyen dokümanlar"),
                   ("documents_to_review", "Gözden geçirilecek dokümanlar"),
                   ("documents_to_dispose", "Onayınızı bekleyen imha / süre uzatma kararları"),
                   ("processes_to_review", "Gözden geçirilecek süreçler"), ("bias_to_approve", "Onay bekleyen BİA"),
                   ("plans_to_approve", "Onay bekleyen süreklilik planları"),
                   ("plans_after_exercise", "Tatbikat sonrası gözden geçirilecek planlar"),
                   ("crisis_tasks", "Kriz görevleriniz"), ("exercises", "Tatbikatlar"), ("attestations", "Okundu beyanları"),
                   ("access_reviews", "Erişim gözden geçirmeleri"), ("rcsa", "Öz değerlendirmeler"),
                   ("platform_access", "Platform erişim gözden geçirmeleri"),                         # KNT-AN-40
                   ("exceptions_to_confirm", "Kapanış teyidi bekleyen politika istisnaları"),          # KNT-AN-29
                   ("obligation_reviews", "Gözden geçirilecek yükümlülükler"),                       # KNT-AN-24
                   ("workpapers_to_review", "Gözden geçirilecek çalışma kâğıtları"),
                   ("exceptions_to_approve", "Onay bekleyen istisnalar"), ("surveys", "Anketler"),
                   ("reviews_to_approve", "Onayınızı bekleyen performans değerlendirmeleri"),
                   ("reviews_draft", "Taslak veya iade edilen performans değerlendirmeleriniz"),
                   ("reviews_due", "Vadesi gelen performans değerlendirmeleri (sorumlu olduğunuz tedarikçiler)"),
                   ("contracts", "Bitişi / ihbar süresi yaklaşan sözleşmeler"))


def digest(db, app, day=None):
    """Her etkin kullanıcıya açık işlerinin özeti (iş yoksa ileti yok). Aynı gün ikinci kez oluşmaz."""
    from .auth import principal_of, stored_role
    from .http import Ctx
    from .modules.insights import my_work
    day = day or date.today().isoformat()
    created = 0
    entra = app.config.auth_mode == "entra"
    for user in rows(db, "SELECT id, username, display_name FROM users WHERE is_active=1"):
        # oturumdaki kimlikle aynı hesap: rol (Entra'da son uygulama rolü), süre, birim ve dış denetçi kapsamı
        principal = principal_of(db, user, stored_role(db, user["id"], entra))
        if principal is None:
            continue
        work = my_work(Ctx(app, db, principal, {}, {}, {}))
        lines = []
        for key, title in DIGEST_SECTIONS:
            items = work.get(key) or []
            if items:
                lines.append(f"{title} ({len(items)}):")
                for it in items[:8]:
                    due = it.get("due_date") or it.get("review_date") or it.get("closes_on")
                    lines.append(f"  • {it.get('code') or ''} {it.get('title') or it.get('name') or ''}"
                                 + (f" — {str(due)[:10]}" if due else ""))
        if not lines:
            continue
        overdue = work.get("overdue", 0)
        subject = f"{app.config.app_name}: {work.get('total', 0)} açık işiniz var" + (f", {overdue} gecikmiş" if overdue else "")
        body = f"Merhaba {user['display_name'] or user['username']},\n\n" + "\n".join(lines)
        created += enqueue(db, "digest", subject, body, users=[user["username"]], link="#/my-work",
                           dedupe=f"digest:{day}")
    return created


def urgent(db, app):
    """Acil uyarılar (K-069): kriz görevi gecikmesi gibi dakikalar içinde gitmesi gereken bildirimler. Her iletim
    çalışmasında (10 dakikada bir) iletimden önce denetlenir; tekrar anahtarı aynı uyarıyı bir kez kuyruğa yazar."""
    from .modules import URGENT
    return sum(fn(db, app) or 0 for fn in URGENT)


def reminders(db, app):
    """Modüllerin süreli hatırlatmaları (istisna bitişi, sertifika, KVKK süresi, geciken talepler)."""
    total = 0
    from .modules import REMINDERS
    for fn in REMINDERS:
        total += fn(db, app) or 0
    return total


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    command = argv[0] if argv else "deliver"
    from . import jobs
    from .config import Config
    from .http import build
    app = build(Config())
    code = 0
    try:
        if command == "digest":                      # önce hatırlatmalar (dönem görevleri açılır), sonra özet
            def morning(db):
                sent = reminders(db, app)
                return f"Hatırlatma: {sent} ileti; özet: {digest(db, app)} ileti"
            code |= jobs.run(app, "notify.digest", morning)

        def send(db):
            urgent(db, app)
            result = deliver(db, app)
            summary = f"Gönderildi {result['sent']}, hata {result['failed']}, bekleyen {result['waiting']}"
            if result["failed"] and not result["sent"]:          # hiçbir ileti gitmiyorsa kanal bozuk: iş hatası
                last = one(db, "SELECT last_error FROM tdr_notifications WHERE last_error IS NOT NULL "
                               "AND status IN ('queued','failed') ORDER BY id DESC LIMIT 1")
                raise jobs.Failed(summary + (f"; son hata: {last['last_error']}" if last else ""))
            return summary
        code |= jobs.run(app, "notify.deliver", send)
    finally:
        app.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
