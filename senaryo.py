"""ProLab 3 senaryo modeli ve deprem hasar hesabı."""
from dataclasses import dataclass
from math import asin, cos, isqrt, log2, radians, sin, sqrt
from pathlib import Path


class KimlikTablosu:
    """Doğrusal yoklama ile kimlikten nesneye erişim."""
    # Kimlikleri saklamak için başlangıçta 53 hücreli boş bir karma tablosu oluşturur.
    def __init__(self):
        self.hucreler = [None] * 53
        self.sayi = 0

    # Karakterlerden bir hücre indisi hesaplar. Çakışmada sıradaki hücreleri doğrusal olarak tarar.
    # Kimliği bulursa kaydın yerini, bulamazsa ekleme yapılabilecek ilk boş hücreyi verir.
    def konum(self, kimlik):
        kapasite = len(self.hucreler)
        indis = 0
        for karakter in kimlik:
            indis = (31 * indis + ord(karakter)) % kapasite
        while self.hucreler[indis] is not None and self.hucreler[indis].kimlik != kimlik:
            indis = (indis + 1) % kapasite
        return indis

    # Tekrarlanan kimliği reddeder. Doluluk %70’i geçince daha büyük asal boyutlu bir tablo kurar.
    def ekle(self, nesne):
        indis = self.konum(nesne.kimlik)
        if self.hucreler[indis] is not None:
            raise ValueError(f"Tekrarlanan kimlik: {nesne.kimlik}")
        self.hucreler[indis] = nesne
        self.sayi += 1
        if self.sayi * 10 > len(self.hucreler) * 7:
            eski = self.hucreler
            boy = 2 * len(eski) + 1
            while any(boy % i == 0 for i in range(2, isqrt(boy) + 1)):
                boy += 2
            self.hucreler = [None] * boy
            # Tablonun boyutu değişince mod işleminin sonucu da değişebilir. Her anahtarın yerini yeniden buluruz.
            for kayit in eski:
                if kayit is not None:
                    self.hucreler[self.konum(kayit.kimlik)] = kayit

    # Kimliğin karşılığını döndürür. Boş hücreye ulaşılması, kaydın tabloda bulunmadığını gösterir.
    def bul(self, kimlik):
        nesne = self.hucreler[self.konum(kimlik)]
        if nesne is None:
            raise ValueError(f"Tanımsız kimlik: {kimlik}")
        return nesne

    # Tabloda for döngüsüyle gezinirken boş hücreleri atlayarak yalnızca kayıtları verir.
    def __iter__(self):
        return (nesne for nesne in self.hucreler if nesne is not None)


@dataclass(slots=True)
class Dugum:
    kimlik: str
    enlem: float
    boylam: float
    ilk: object = None


@dataclass(slots=True)
class Yol:
    kimlik: str
    bas: Dugum
    son: Dugum
    uzunluk: int
    dayaniklilik: float


@dataclass(slots=True)
class Komsu:
    dugum: Dugum
    yol: Yol
    sonraki: object


@dataclass(slots=True)
class Depo:
    kimlik: str
    ad: str
    dugum: Dugum


@dataclass(slots=True)
class Mahalle(Depo):
    nufus: int


@dataclass(slots=True)
class ToplanmaAlani(Depo):
    kapasite: int


# CSV başlığını ve boş satırları atlar. Noktalı virgülle ayrılan alanların çevresindeki boşlukları temizler.
def satirlar(klasor, dosya):
    with (klasor / dosya).open(encoding="utf-8-sig") as kaynak:
        next(kaynak)
        for satir in kaynak:
            if satir.strip():
                yield (alan.strip() for alan in satir.split(";"))


class Senaryo:
    # Ayarları ve beş CSV dosyasını okuyup yol ağını kurar. Diğer kayıtlar kavşaklara kimlikle bağlanır.
    def __init__(self, klasor):
        klasor = Path(klasor)
        with (klasor / "senaryo.txt").open(encoding="utf-8-sig") as kaynak:
            for satir in kaynak:
                anahtar, _, deger = satir.strip().partition("=")
                if anahtar.strip() == "senaryo_adi":
                    self.ad = deger.strip()
                elif anahtar.strip() == "izgara_boyutu":
                    self.n = int(deger)
                elif anahtar.strip() == "risk_buyuklukleri":
                    alanlar = deger.split(",")
                    self.buyuklukler = [None] * len(alanlar)
                    for i, alan in enumerate(alanlar):
                        self.buyuklukler[i] = float(alan)
                elif anahtar.strip() == "guclendirme_sayisi":
                    self.butce = int(deger)
        self.dugumler = KimlikTablosu()
        self.yollar = KimlikTablosu()
        self.mahalleler = KimlikTablosu()
        self.alanlar = KimlikTablosu()
        self.depolar = KimlikTablosu()
        for kod, en, boy in satirlar(klasor, "dugumler.csv"):
            self.dugumler.ekle(Dugum(kod, float(en), float(boy)))
        for kod, a, b, metre, esik in satirlar(klasor, "yollar.csv"):
            bas, son = self.dugumler.bul(a), self.dugumler.bul(b)
            yol = Yol(kod, bas, son, int(metre), float(esik))
            self.yollar.ekle(yol)
            # Çift yönlü yolu iki komşuluk listesine de ekleriz. İki kayıt aynı yol nesnesini paylaşır.
            bas.ilk = Komsu(son, yol, bas.ilk)
            son.ilk = Komsu(bas, yol, son.ilk)
        for kod, ad, nufus, d in satirlar(klasor, "mahalleler.csv"):
            self.mahalleler.ekle(Mahalle(kod, ad, self.dugumler.bul(d), int(nufus)))
        for kod, ad, kapasite, d in satirlar(klasor, "toplanma_alanlari.csv"):
            self.alanlar.ekle(ToplanmaAlani(kod, ad, self.dugumler.bul(d), int(kapasite)))
        for kod, ad, d in satirlar(klasor, "depolar.csv"):
            self.depolar.ekle(Depo(kod, ad, self.dugumler.bul(d)))
        self.guney = min(d.enlem for d in self.dugumler)
        self.kuzey = max(d.enlem for d in self.dugumler)
        self.bati = min(d.boylam for d in self.dugumler)
        self.dogu = max(d.boylam for d in self.dugumler)

    # Izgaradaki satır ve sütunu enlem ve boylama çevirir. İki uç da dahil olduğu için n nokta arasında n−1 aralık vardır.
    def merkez(self, i, j):
        return (self.guney + (self.kuzey-self.guney)*i/(self.n-1),
                self.bati + (self.dogu-self.bati)*j/(self.n-1))

    # Her ızgara noktasında tüm büyüklükleri sırayla üretir. Numaralar 1’den başlar.
    def depremler(self):
        no = 0
        for i in range(self.n):
            for j in range(self.n):
                en, boy = self.merkez(i, j)
                for buyukluk in self.buyuklukler:
                    no += 1
                    yield no, en, boy, buyukluk


# Haversine bağıntısıyla merkeze uzaklığı kilometre cinsinden bulur.
# Modelde 1 + uzaklık iki katına çıktığında yerel etki bir birim azalır.
def etki(en, boy, merkez_en, merkez_boy, buyukluk):
    a = sin(radians(en-merkez_en)/2)**2
    a += cos(radians(en))*cos(radians(merkez_en))*sin(radians(boy-merkez_boy)/2)**2
    km = 12742 * asin(sqrt(min(1, a)))
    return buyukluk - log2(1 + km)


# Yolun orta noktasındaki etki dayanıklılık eşiğine eşit veya daha büyükse yolu kapalı sayar.
def kapali(yol, en, boy, buyukluk):
    return etki((yol.bas.enlem+yol.son.enlem)/2, (yol.bas.boylam+yol.son.boylam)/2,
                en, boy, buyukluk) >= yol.dayaniklilik


# Mahallenin bulunduğu kavşaktaki etkiye göre tahliye yüzdesini belirler. Kesirli kişi sayısını aşağı yuvarlar.
def tahliye(mahalle, en, boy, buyukluk):
    siddet = etki(mahalle.dugum.enlem, mahalle.dugum.boylam, en, boy, buyukluk)
    yuzde = 100 if siddet >= 6 else 60 if siddet >= 5 else 30 if siddet >= 4 else 0
    return mahalle.nufus * yuzde // 100
