"""İster 4: açık yollarla herhangi bir depoya erişebilen düğümleri bulur."""


class Kuyruk:
    """Her düğüm en fazla bir kez eklendiğinden düğüm sayısı kadar yer yeter."""
    # BFS kuyruğu için sabit kapasiteli bir dizi ve okuma ile yazma indislerini hazırlar.
    def __init__(self, kapasite):
        self.dugumler = [None] * kapasite
        self.bas = 0
        self.son = 0

    # Düğümü kuyruğun sonuna yerleştirir ve yazma indisini ilerletir.
    def ekle(self, dugum):
        self.dugumler[self.son] = dugum
        self.son += 1

    # İlk giren düğümü çıkarır. Baş indisini ilerletmek, diğer elemanları kaydırma maliyetini önler.
    def cikar(self):
        dugum = self.dugumler[self.bas]
        self.bas += 1
        return dugum

    # İşlenmeyi bekleyen en az bir düğüm olup olmadığını kontrol eder.
    def dolu_mu(self):
        return self.bas < self.son


class Izolasyon:
    # Genişlik öncelikli aramayı (BFS) tüm depolardan aynı anda başlatır.
    # Açık yollardan hiçbir depoya ulaşamayan mahalleleri ve bu mahallelerin tam nüfusunu bulur.
    def __init__(self, senaryo, kapali_yollar):
        erisildi = [False] * len(senaryo.dugumler.hucreler)
        kuyruk = Kuyruk(senaryo.dugumler.sayi)

        # Düğümü kuyruğa eklerken işaretler. Farklı yollardan bulunan aynı düğüm tekrar kuyruğa girmez.
        def ziyaret(dugum):
            indis = senaryo.dugumler.konum(dugum.kimlik)
            if not erisildi[indis]:
                erisildi[indis] = True
                kuyruk.ekle(dugum)

        for depo in senaryo.depolar:
            ziyaret(depo.dugum)
        while kuyruk.dolu_mu():
            komsu = kuyruk.cikar().ilk
            while komsu is not None:
                if not kapali_yollar[senaryo.yollar.konum(komsu.yol.kimlik)]:
                    ziyaret(komsu.dugum)
                komsu = komsu.sonraki

        self.mahalleler = [None] * senaryo.mahalleler.sayi
        self.adet = 0
        self.nufus = 0
        for mahalle in senaryo.mahalleler:
            if not erisildi[senaryo.dugumler.konum(mahalle.dugum.kimlik)]:
                self.mahalleler[self.adet] = mahalle
                self.adet += 1
                self.nufus += mahalle.nufus
