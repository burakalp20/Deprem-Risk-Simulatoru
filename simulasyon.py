"""İster 7: deprem sonuçlarının saklanması ve senaryo genelindeki risk sayaçları."""
from senaryo import KimlikTablosu
from atama import TahliyePlani
from kritik import KritikYollar
from dagitim import DagitimAgi
from izolasyon import Izolasyon
from guclendirme import GuclendirmePlani


class DepremSonucu:
    # Tek bir depremin tahliye, izolasyon, kritik yol ve dağıtım sonuçlarını aynı hasar durumuyla hesaplar.
    def __init__(self, senaryo, no, en, boy, buyukluk):
        self.kimlik = str(no)
        self.plan = TahliyePlani(senaryo, en, boy, buyukluk)
        self.izolasyon = Izolasyon(senaryo, self.plan.kapali)
        self.kritik = KritikYollar(senaryo, self.plan.kapali)
        self.dagitim = DagitimAgi(senaryo, self.plan)


# En yüksek pozitif sayaca sahip kaydın kodunu seçer. Eşitlikte küçük kodu, hiç olay yoksa tireyi döndürür.
def en_sik(tablo, sayac):
    kazanan = "-"
    en_yuksek = 0
    for kayit in tablo:
        adet = sayac[tablo.konum(kayit.kimlik)]
        if adet > en_yuksek or (adet and adet == en_yuksek and kayit.kimlik < kazanan):
            kazanan, en_yuksek = kayit.kimlik, adet
    return kazanan


class Simulasyon:
    # Her depremi bağımsız işler, sonuçları deprem numarasıyla saklar ve ortak risk sayaçlarını günceller.
    # Son adımda tüm depremlerin sonuçlarını kullanarak güçlendirme planını çıkarır.
    def __init__(self, s, ilerleme=None):
        self.sonuclar = KimlikTablosu()
        self.kapanma = [0] * len(s.yollar.hucreler)
        self.kritik = [0] * len(s.yollar.hucreler)
        self.izole = [0] * len(s.mahalleler.hucreler)
        self.yerlestirilemedi = [0] * len(s.mahalleler.hucreler)
        self.dolma = [0] * len(s.alanlar.hucreler)
        self.toplam_kapanma = 0
        self.toplam_tahliye = 0
        self.toplam_yerlestirilemeyen = 0
        self.toplam_izole = 0
        self.en_kotu = None
        en_fazla = 0
        for no, en, boy, buyukluk in s.depremler():
            sonuc = DepremSonucu(s, no, en, boy, buyukluk)
            # Arayüz deprem numarası değiştiğinde aynı hesapları tekrar yapmak yerine bu kaydı okur.
            self.sonuclar.ekle(sonuc)
            plan = sonuc.plan
            for yol in s.yollar:
                i = s.yollar.konum(yol.kimlik)
                self.kapanma[i] += plan.kapali[i]
                self.kritik[i] += sonuc.kritik.isaret[i]
            for i in range(sonuc.izolasyon.adet):
                mahalle = sonuc.izolasyon.mahalleler[i]
                self.izole[s.mahalleler.konum(mahalle.kimlik)] += 1
            for i in range(plan.adet):
                atama = plan.atamalar[i]
                if atama.alan is None:
                    self.yerlestirilemedi[s.mahalleler.konum(atama.mahalle.kimlik)] += 1
            for alan in s.alanlar:
                self.dolma[s.alanlar.konum(alan.kimlik)] += plan.doldu(s, alan)
            acikta = plan.toplam - plan.yerlesen
            self.toplam_tahliye += plan.toplam
            self.toplam_yerlestirilemeyen += acikta
            self.toplam_izole += sonuc.izolasyon.nufus
            # Yalnızca daha büyük bir değerde güncellendiği için eşitlikte ilk bulunan deprem korunur.
            if acikta > en_fazla:
                en_fazla = acikta
                self.en_kotu = no
            if ilerleme:
                ilerleme(no)
        self.toplam_kapanma = sum(self.kapanma)
        self.riskli_yol = en_sik(s.yollar, self.kapanma)
        self.riskli_mahalle = en_sik(s.mahalleler, self.izole)
        self.dolan_alan = en_sik(s.alanlar, self.dolma)
        self.guclendirme = GuclendirmePlani(s, self.sonuclar)
