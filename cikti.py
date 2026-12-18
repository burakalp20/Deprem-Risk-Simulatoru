"""PDF'deki sıralama ve sayı biçimleriyle simülasyon çıktıları."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from atama import birlestirmeli_sirala
from senaryo import etki


class Satir:
    # Sıralama anahtarını dosyaya yazılacak metinden ayrı saklar.
    def __init__(self, anahtar, metin):
        self.anahtar = anahtar
        self.metin = metin

    # Birleştirmeli sıralamanın karşılaştıracağı anahtarı döndürür.
    def sira(self):
        return self.anahtar


# Kayıtları anahtara göre sıralar ve her satırın yalnızca metnini verir.
def sirali(kapasite, kayitlar):
    dizi = [None] * kapasite
    adet = 0
    for anahtar, metin in kayitlar:
        dizi[adet] = Satir(anahtar, metin)
        adet += 1
    birlestirmeli_sirala(dizi, adet)
    for i in range(adet):
        yield dizi[i].metin


# Önce geçici dosyaya yazar. Böylece yazma yarıda kalırsa önceki çıktı korunur.
# Boş sonuç için dosyaya tek bir tire koyar.
def yaz(klasor, isim, satirlar):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=klasor, delete=False) as f:
        gecici = Path(f.name)
    try:
        with gecici.open("w", encoding="utf-8") as f:
            bos = True
            for satir in satirlar:
                f.write(satir + "\n")
                bos = False
            if bos:
                f.write("-\n")
        gecici.replace(klasor / isim)
    finally:
        gecici.unlink(missing_ok=True)


# Başlıkları değerlerle eşleştirir. strict=True, iki listenin uzunluğu farklıysa hata verir.
def ozet(anahtarlar, degerler):
    return (f"{k};{v}" for k, v in zip(anahtarlar.split(), degerler, strict=True))


# Tek depremin dokuz ölçümünü deprem özeti dosyasındaki sırayla döndürür.
def degerler(r):
    p = r.plan
    return (sum(p.kapali), p.toplam, p.yerlesen, p.toplam-p.yerlesen, p.toplam_mesafe,
            r.izolasyon.adet, r.kritik.adet, r.dagitim.toplam_uzunluk, r.dagitim.agac_sayisi)


# Deprem numarasına göre kayıtlı sonuçları okur ve her olay için bir satır üretir.
def deprem_listesi(s, sim):
    for no, en, boy, m in s.depremler():
        kap, tah, _, kalan, _, iz, kr, met, ag = degerler(sim.sonuclar.bul(str(no)))
        yield f"{no};{en:.6f};{boy:.6f};{m:.1f};{kap};{tah};{kalan};{iz};{kr};{met};{ag}"


# Her mahalle için hedef alanı, mesafeyi ve rota üzerindeki kavşakları yazar. Atanamayanları ayrıca belirtir.
def atamalar(plan):
    for i in range(plan.adet):
        a = plan.atamalar[i]
        alan = "YERLESTIRILEMEDI;-;-"
        if a.alan:
            rota = ",".join(d.kimlik for d in a.rota)
            alan = f"{a.alan.kimlik};{a.mesafe};{rota}"
        yield f"{a.mahalle.kimlik};{a.nufus};{alan}"


# Bağlantılar çift yönlü olduğu için küçük kimliği başa alır. Böylece çıktı başlangıç yönüne bağlı kalmaz.
def baglantilar(ag):
    for i in range(ag.kenar_sayisi):
        kenar = ag.baglantilar[i]
        a, b = kenar.bas.kimlik, kenar.son.kimlik
        if a > b:
            a, b = b, a
        yield (a, b), f"{a};{b};{kenar.uzunluk}"


# Beş genel dosyayı oluşturur. Bir deprem seçilmişse alt klasöre altı ayrıntı dosyası daha yazar.
def kaydet(klasor, s, sim, no):
    if Path(s.ad).name != s.ad or not s.ad:
        raise ValueError("Geçersiz senaryo adı")
    cikti = Path(klasor).parent / (s.ad + "_cikti")
    cikti.mkdir(exist_ok=True)
    yaz(cikti, "simulasyon_ozeti.txt", ozet(
        "OLASI_DEPREM_SAYISI TOPLAM_KAPANMA TOPLAM_TAHLIYE_NUFUSU TOPLAM_YERLESTIRILEMEYEN_NUFUS TOPLAM_IZOLE_NUFUS EN_RISKLI_YOL EN_RISKLI_MAHALLE EN_COK_DOLAN_ALAN EN_KOTU_DEPREM GUCLENDIRILECEK_YOLLAR",
        (sim.sonuclar.sayi, sim.toplam_kapanma, sim.toplam_tahliye, sim.toplam_yerlestirilemeyen,
         sim.toplam_izole, sim.riskli_yol, sim.riskli_mahalle, sim.dolan_alan, sim.en_kotu or "-", sim.guclendirme.kimlikler())))
    yaz(cikti, "depremler.txt", deprem_listesi(s, sim))
    for isim, tablo, sayaclar in (
        ("risk_yollar.txt", s.yollar, (sim.kapanma, sim.kritik)),
        ("risk_mahalleler.txt", s.mahalleler, (sim.izole, sim.yerlestirilemedi)),
        ("risk_alanlar.txt", s.alanlar, (sim.dolma,))):
        yaz(cikti, isim, sirali(tablo.sayi, ((o.kimlik, o.kimlik + ";" + ";".join(
            str(a[tablo.konum(o.kimlik)]) for a in sayaclar)) for o in tablo)))
    if no is None:
        return cikti
    alt = cikti / f"deprem_{no}"
    alt.mkdir(exist_ok=True)
    r = sim.sonuclar.bul(str(no))
    # Numaralar 1’den başladığı için önce 1 çıkarırız. Bölüm merkez indisini, kalan büyüklük indisini verir.
    nokta, k = divmod(no-1, len(s.buyuklukler))
    en, boy = s.merkez(*divmod(nokta,s.n))
    # Yalnızca kapanan yolların orta noktasındaki etkiyi ve yolun dayanıklılık eşiğini raporlar.
    def hasar():
        for y in s.yollar:
            if r.plan.kapali[s.yollar.konum(y.kimlik)]:
                siddet = etki((y.bas.enlem+y.son.enlem)/2, (y.bas.boylam+y.son.boylam)/2, en,boy,s.buyuklukler[k])
                yield y.kimlik, f"{y.kimlik};{siddet:.2f};{y.dayaniklilik}"
    yaz(alt, "deprem_ozeti.txt", ozet(
        "KAPANAN_YOL_SAYISI TOPLAM_TAHLIYE_NUFUSU YERLESTIRILEN_NUFUS YERLESTIRILEMEYEN_NUFUS TOPLAM_ATAMA_MESAFESI_M IZOLE_MAHALLE_SAYISI KRITIK_YOL_SAYISI DAGITIM_TOPLAM_UZUNLUK_M DAGITIM_AGAC_SAYISI", degerler(r)))
    yaz(alt, "hasar_raporu.txt", sirali(s.yollar.sayi, hasar()))
    yaz(alt, "atamalar.txt", atamalar(r.plan))
    iz = r.izolasyon
    yaz(alt, "izole_mahalleler.txt", sirali(iz.adet, ((iz.mahalleler[i].kimlik, iz.mahalleler[i].kimlik) for i in range(iz.adet))))
    yaz(alt, "kritik_yollar.txt", sirali(r.kritik.adet, ((y.kimlik, y.kimlik) for y in s.yollar if r.kritik.isaret[s.yollar.konum(y.kimlik)])))
    yaz(alt, "dagitim_agi.txt", sirali(r.dagitim.kenar_sayisi, baglantilar(r.dagitim)))
    return cikti
