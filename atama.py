"""Açık yol ağı üzerinde tahliye atamaları (İster 3)."""
from dataclasses import dataclass
from senaryo import kapali, tahliye, Mahalle, ToplanmaAlani


class MinHeap:
    # Dijkstra ve Prim için en küçük ağırlığı kökte tutan ikili min-yığını oluşturur.
    def __init__(self):
        self.veri = [None] * 8
        self.adet = 0

    # Yeni kaydı sondan yukarı taşır. Ebeveyn daha küçük veya eşitse yığının düzeni sağlanmıştır.
    def ekle(self, mesafe, dugum):
        if self.adet == len(self.veri):
            yeni = [None] * (2 * self.adet)
            for i in range(self.adet):
                yeni[i] = self.veri[i]
            self.veri = yeni
        i = self.adet
        self.adet += 1
        while i > 0:
            ust = (i - 1) // 2
            if self.veri[ust][0] <= mesafe:
                break
            self.veri[i] = self.veri[ust]
            i = ust
        self.veri[i] = mesafe, dugum

    # En küçük kaydı kökten alır. Son kaydı küçük olan çocuk yönünde aşağı indirerek düzeni korur.
    def en_kucugu_al(self):
        kok = self.veri[0]
        self.adet -= 1
        son = self.veri[self.adet]
        self.veri[self.adet] = None
        i = 0
        while 2 * i + 1 < self.adet:
            alt = 2 * i + 1
            if alt + 1 < self.adet and self.veri[alt + 1][0] < self.veri[alt][0]:
                alt += 1
            if son[0] <= self.veri[alt][0]:
                break
            self.veri[i] = self.veri[alt]
            i = alt
        if self.adet:
            self.veri[i] = son
        return kok


@dataclass(slots=True)
class Atama:
    mahalle: Mahalle
    nufus: int
    alan: ToplanmaAlani | None = None
    mesafe: int | None = None
    rota: list | None = None

    # Nüfusun negatifini kullanarak büyük gruplara öncelik verir. Eşitlikte küçük mahalle kodu önce gelir.
    def sira(self):
        return -self.nufus, self.mahalle.kimlik


# Dizinin dolu kısmını O(n log n) zamanda sıralar. Tüm alt çağrılar aynı yardımcı diziyi kullanır.
def birlestirmeli_sirala(dizi, adet):
    yardimci = [None] * adet

    # [bas, son) aralığını ikiye böler. Sıralı yarıların başındaki küçük kaydı alarak onları birleştirir.
    def sirala(bas, son):
        if son - bas < 2:
            return
        orta = (bas + son) // 2
        sirala(bas, orta)
        sirala(orta, son)
        sol, sag = bas, orta
        for i in range(bas, son):
            if sag == son or (sol < orta and dizi[sol].sira() <= dizi[sag].sira()):
                yardimci[i] = dizi[sol]
                sol += 1
            else:
                yardimci[i] = dizi[sag]
                sag += 1
        for i in range(bas, son):
            dizi[i] = yardimci[i]

    sirala(0, adet)


# Açık yollarda başlangıçtan her kavşağa en kısa mesafeyi ve rotadaki önceki kavşağı bulur.
# Yol uzunlukları negatif olmadığı için en yakın geçerli düğümün mesafesi artık kısalamaz.
def dijkstra(senaryo, baslangic, kapali_yollar):
    # Senaryo okunduktan sonra tablolar sabittir; hücre no dizi indisi olarak kullanılır.
    indis = senaryo.dugumler.konum
    boy = len(senaryo.dugumler.hucreler)
    mesafeler = [None] * boy
    onceki = [None] * boy
    mesafeler[indis(baslangic.kimlik)] = 0
    kuyruk = MinHeap()
    kuyruk.ekle(0, baslangic)
    while kuyruk.adet:
        mesafe, dugum = kuyruk.en_kucugu_al()
        # Aynı düğüme daha kısa yol bulunduysa yığındaki eski kayıt artık geçersizdir.
        if mesafe != mesafeler[indis(dugum.kimlik)]:
            continue
        kenar = dugum.ilk
        while kenar:
            if not kapali_yollar[senaryo.yollar.konum(kenar.yol.kimlik)]:
                hedef = indis(kenar.dugum.kimlik)
                yeni = mesafe + kenar.yol.uzunluk
                # Daha kısa bir rota bulduğumuzda hem maliyeti hem de hangi düğümden geldiğimizi güncelleriz.
                if mesafeler[hedef] is None or yeni < mesafeler[hedef]:
                    mesafeler[hedef] = yeni
                    onceki[hedef] = dugum
                    kuyruk.ekle(yeni, kenar.dugum)
            kenar = kenar.sonraki
    return mesafeler, onceki


# Hedeften başlayıp önceki düğümleri izler. Diziyi sondan doldurarak rotayı gidiş yönünde verir.
def rotayi_bul(hedef, onceki, indis):
    adet = 0
    dugum = hedef
    while dugum is not None:
        adet += 1
        dugum = onceki[indis(dugum.kimlik)]
    rota = [None] * adet
    dugum = hedef
    for i in range(adet - 1, -1, -1):
        rota[i] = dugum
        dugum = onceki[indis(dugum.kimlik)]
    return rota


class TahliyePlani:
    # Önce kapalı yolları belirler, sonra tahliye talebi olan mahalleleri öncelik sırasıyla işler.
    # Her grup için açık yoldan ulaşılabilen ve grubun tamamını alabilen en yakın alanı seçer.
    def __init__(self, s, en, boy, buyukluk):
        self.kapali = [False] * len(s.yollar.hucreler)
        for yol in s.yollar:
            self.kapali[s.yollar.konum(yol.kimlik)] = kapali(yol, en, boy, buyukluk)
        self.kalan = [0] * len(s.alanlar.hucreler)
        for alan in s.alanlar:
            self.kalan[s.alanlar.konum(alan.kimlik)] = alan.kapasite
        self.atamalar = [None] * s.mahalleler.sayi
        self.adet = 0
        self.toplam = 0
        self.yerlesen = 0
        self.toplam_mesafe = 0
        for mahalle in s.mahalleler:
            kisi = tahliye(mahalle, en, boy, buyukluk)
            if kisi:
                self.atamalar[self.adet] = Atama(mahalle, kisi)
                self.adet += 1
                self.toplam += kisi
        birlestirmeli_sirala(self.atamalar, self.adet)
        for i in range(self.adet):
            atama = self.atamalar[i]
            mesafeler, onceki = dijkstra(s, atama.mahalle.dugum, self.kapali)
            for alan in s.alanlar:
                uzaklik = mesafeler[s.dugumler.konum(alan.dugum.kimlik)]
                if uzaklik is None or self.kalan[s.alanlar.konum(alan.kimlik)] < atama.nufus:
                    continue
                # Mesafeler eşitse ikilinin ikinci elemanı olan alan kimliği kararı belirler.
                if atama.alan is None or (uzaklik, alan.kimlik) < (atama.mesafe, atama.alan.kimlik):
                    atama.alan, atama.mesafe = alan, uzaklik
            if atama.alan is not None:
                # Sonraki mahalleler yalnızca bu atamadan sonra kalan kapasiteyi kullanabilir.
                self.kalan[s.alanlar.konum(atama.alan.kimlik)] -= atama.nufus
                atama.rota = rotayi_bul(atama.alan.dugum, onceki, s.dugumler.konum)
                self.yerlesen += atama.nufus
                self.toplam_mesafe += atama.mesafe

    # Risk sayacında en az %90 doluluğu esas alır. Çapraz çarpım ondalıklı bölme gerektirmez.
    def doldu(self, senaryo, alan):
        kalan = self.kalan[senaryo.alanlar.konum(alan.kimlik)]
        return (alan.kapasite - kalan) * 10 >= alan.kapasite * 9
