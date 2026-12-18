"""İster 6: depolar ve kullanılan alanlar için Prim ile minimum yayılan orman."""
from dataclasses import dataclass

from atama import MinHeap, dijkstra, rotayi_bul
from senaryo import Depo


@dataclass(slots=True)
class Baglanti:
    bas: Depo
    son: Depo
    uzunluk: int
    rota: list


class DagitimAgi:
    # Depoları ve en az bir grubun yerleştiği toplanma alanlarını Prim algoritmasıyla bağlar.
    # Her adımda ağacı yeni bir noktaya bağlayan en kısa bağlantıyı seçer.
    def __init__(self, senaryo, plan):
        noktalar = [None] * (senaryo.depolar.sayi + senaryo.alanlar.sayi)
        adet = 0
        for depo in senaryo.depolar:
            noktalar[adet] = depo
            adet += 1
        for alan in senaryo.alanlar:
            if plan.kalan[senaryo.alanlar.konum(alan.kimlik)] < alan.kapasite:
                noktalar[adet] = alan
                adet += 1

        self.baglantilar = [None] * max(0, adet - 1)
        self.kenar_sayisi = 0
        self.agac_sayisi = 0
        self.toplam_uzunluk = 0
        secildi = [False] * adet
        en_iyi = [None] * adet
        aday = [None] * adet
        indis = senaryo.dugumler.konum
        # Kuyruk boşaldığında hâlâ erişilmemiş noktalar varsa ayrı bir ağaç başlatırız.
        for kok in range(adet):
            if secildi[kok]:
                continue
            self.agac_sayisi += 1
            kuyruk = MinHeap()
            kuyruk.ekle(0, kok)
            while kuyruk.adet:
                agirlik, i = kuyruk.en_kucugu_al()
                if secildi[i]:
                    continue
                secildi[i] = True
                if aday[i] is not None:
                    self.baglantilar[self.kenar_sayisi] = aday[i]
                    self.kenar_sayisi += 1
                    self.toplam_uzunluk += agirlik

                # Noktalar arası kenar ağırlığı, açık yollardaki en kısa mesafedir.
                mesafe, onceki = dijkstra(senaryo, noktalar[i].dugum, plan.kapali)
                for j in range(adet):
                    if secildi[j]:
                        continue
                    hedef = noktalar[j].dugum
                    uzunluk = mesafe[indis(hedef.kimlik)]
                    # Prim için adayın maliyeti, mevcut ağaçtan bu noktaya tek bağlantının uzunluğudur.
                    if uzunluk is None or (en_iyi[j] is not None and uzunluk >= en_iyi[j]):
                        continue
                    en_iyi[j] = uzunluk
                    rota = rotayi_bul(hedef, onceki, indis)
                    aday[j] = Baglanti(noktalar[i], noktalar[j], uzunluk, rota)
                    kuyruk.ekle(uzunluk, j)
