"""İster 5: açık yol ağında yinelemeli DFS ile köprü kenarları bulur."""
from dataclasses import dataclass
from senaryo import Komsu, Yol


@dataclass(slots=True)
class Cerceve:
    indis: int
    gelen_yol: Yol | None
    siradaki: Komsu | None


class KritikYollar:
    # Açık yol ağında kaldırıldığında bağlantıyı koparan yolları (köprüleri) bulur.
    # Derinlik öncelikli aramada (DFS) her düğümün keşif zamanını ve ulaşabildiği en erken zamanı tutar.
    def __init__(self, senaryo, kapali):
        self.adet = 0
        self.isaret = [False] * len(senaryo.yollar.hucreler)
        boyut = len(senaryo.dugumler.hucreler)
        kesif = [0] * boyut
        en_erken = [0] * boyut
        yigit = [None] * senaryo.dugumler.sayi
        zaman = 0

        # Deprem ağı parçalamış olabilir. Ziyaret edilmemiş her bileşende yeni bir DFS başlatırız.
        for kok in senaryo.dugumler:
            indis = senaryo.dugumler.konum(kok.kimlik)
            if kesif[indis]:
                continue
            zaman += 1
            kesif[indis] = en_erken[indis] = zaman
            yigit[0] = Cerceve(indis, None, kok.ilk)
            derinlik = 1
            while derinlik:
                aktif = yigit[derinlik - 1]
                kenar = aktif.siradaki
                if kenar is None:
                    derinlik -= 1
                    if derinlik:
                        ust = yigit[derinlik - 1].indis
                        alt = en_erken[aktif.indis]
                        # Alt ağaç üst düğüme veya atasına başka yoldan dönemiyor.
                        if alt > kesif[ust]:
                            self.isaret[senaryo.yollar.konum(aktif.gelen_yol.kimlik)] = True
                            self.adet += 1
                        en_erken[ust] = min(en_erken[ust], alt)
                    continue
                # Alt düğümden döndüğümüzde kaldığımız yerden devam etmek için sıradaki kenarı saklarız.
                aktif.siradaki = kenar.sonraki
                # Aynı iki kavşak arasında başka bir yol varsa o yol alternatif dönüş sağlayabilir.
                # Bu yüzden ebeveyn düğümün tamamını değil, yalnızca geldiğimiz yolu atlarız.
                if kenar.yol is aktif.gelen_yol or kapali[senaryo.yollar.konum(kenar.yol.kimlik)]:
                    continue
                hedef = senaryo.dugumler.konum(kenar.dugum.kimlik)
                if kesif[hedef]:
                    en_erken[aktif.indis] = min(en_erken[aktif.indis], kesif[hedef])
                else:
                    zaman += 1
                    kesif[hedef] = en_erken[hedef] = zaman
                    yigit[derinlik] = Cerceve(hedef, kenar.yol, kenar.dugum.ilk)
                    derinlik += 1
