"""İster 8: her turda izole nüfusu en fazla azaltan yolu seç."""
from izolasyon import Kuyruk


# Bu depremde her kapalı yol tek başına açılsaydı kaç kişinin depoya erişeceğini hesaplar.
# Yolun sağladığı ek erişimi önceki depremlerden gelen toplam kazanca ekler.
def kazanclari_biriktir(s, kapali, secildi, kazanc):
    # Açık ve güçlendirilmiş yollar üzerinden bağlı bileşenleri numaralandır.
    indis = s.dugumler.konum
    bilesen = [-1] * len(s.dugumler.hucreler)
    adet = 0
    kuyruk = Kuyruk(s.dugumler.sayi)
    for kok in s.dugumler:
        bas = indis(kok.kimlik)
        if bilesen[bas] != -1:
            continue
        bilesen[bas] = adet
        kuyruk.ekle(kok)
        while kuyruk.dolu_mu():
            kenar = kuyruk.cikar().ilk
            while kenar is not None:
                yol = s.yollar.konum(kenar.yol.kimlik)
                hedef = indis(kenar.dugum.kimlik)
                if bilesen[hedef] == -1 and (not kapali[yol] or secildi[yol]):
                    bilesen[hedef] = adet
                    kuyruk.ekle(kenar.dugum)
                kenar = kenar.sonraki
        adet += 1

    depolu = [False] * adet
    nufus = [0] * adet
    for depo in s.depolar:
        depolu[bilesen[indis(depo.dugum.kimlik)]] = True
    for mahalle in s.mahalleler:
        nufus[bilesen[indis(mahalle.dugum.kimlik)]] += mahalle.nufus
    for yol in s.yollar:
        i = s.yollar.konum(yol.kimlik)
        if not kapali[i] or secildi[i]:
            continue
        a = bilesen[indis(yol.bas.kimlik)]
        b = bilesen[indis(yol.son.kimlik)]
        # Depoya erişen taraf yeni açılan yol ile diğer tarafın tamamına ulaşır.
        if depolu[a] != depolu[b]:
            kazanc[i] += nufus[b if depolu[a] else a]


class GuclendirmePlani:
    # Her turda en çok kişiye yeniden depo erişimi sağlayan yolu seçer. Eşitlikte küçük yol kodu kazanır.
    # Seçilen yol sonraki turlarda açık sayıldığı için aynı nüfusun kazancı iki kez sayılmaz.
    def __init__(self, s, sonuclar):
        sinir = min(s.butce, s.yollar.sayi)
        self.yollar = [None] * sinir
        self.adet = 0
        secildi = [False] * len(s.yollar.hucreler)
        for tur in range(sinir):
            kazanc = [0] * len(secildi)
            for sonuc in sonuclar:
                if sonuc.izolasyon.nufus:
                    kazanclari_biriktir(s, sonuc.plan.kapali, secildi, kazanc)
            en_iyi = None
            en_fazla = 0
            for yol in s.yollar:
                fayda = kazanc[s.yollar.konum(yol.kimlik)]
                if fayda > en_fazla or (fayda > 0 and fayda == en_fazla and yol.kimlik < en_iyi.kimlik):
                    en_iyi, en_fazla = yol, fayda
            # Hiçbir yol ek erişim sağlamıyorsa bütçe kalsa bile seçimi durdururuz.
            if en_iyi is None:
                break
            secildi[s.yollar.konum(en_iyi.kimlik)] = True
            self.yollar[tur] = en_iyi
            self.adet += 1

    # Seçilen yol kodlarını seçim sırasıyla birleştirir. Seçim yoksa tire döndürür.
    def kimlikler(self):
        return ",".join(self.yollar[i].kimlik for i in range(self.adet)) or "-"
