# Deprem Risk Simülatörü

Deprem sonrasında hangi yollar açık kalır? Mahalleler hangi toplanma alanlarına ulaşabilir? Bu Python ve Tkinter uygulaması, farklı merkez ve büyüklüklerdeki depremleri aynı yol ağı üzerinde karşılaştırır.

## Çalıştırma

Python 3.10 veya üzeri ve Tkinter gerekir. Ek bir Python paketi kurulmaz.

```bash
python main.py
```

1. **Senaryo seç** ile bu depodaki `ornek` klasörünü açın.
2. **Simülasyonu başlat** düğmesine basın. Örnek ağda 9 merkez ve 3 büyüklük için toplam 27 deprem hesaplanır.
3. **En kötü deprem** ile en fazla kişinin yerleştirilemediği olayı görüntüleyin. Örnekte bu olay 15 numaralı depremdir.
4. Haritada bir mahalleye tıklayarak varsa tahliye rotasını inceleyin. Fare tekerleğiyle yakınlaştırabilir, sürükleyerek haritayı kaydırabilirsiniz.
5. **Kaydet** ile genel sonuçları `ornek_cikti/` klasörüne, seçili olayın ayrıntılarını `deprem_<no>/` alt klasörüne yazın.

## Hesaplama yöntemi

| Aşama | Yöntem |
| --- | --- |
| Yol hasarı | Yolun orta noktasındaki etki dayanıklılık eşiğine ulaştığında yol kapanır. |
| Tahliye | Mahalleler tahliye nüfusuna göre büyükten küçüğe işlenir. Dijkstra ile grubun tamamını alabilecek en yakın alana ulaşan rota bulunur. |
| İzolasyon | Tüm depolardan başlayan BFS, açık yollarla yardım ulaştırılamayan mahalleleri belirler. |
| Kritik yollar | DFS, kaldırıldığında ağın bağlı bileşen sayısını artıracak yolları bulur. |
| Yardım dağıtımı | Prim, depoları ve kullanılan toplanma alanlarını en kısa yol mesafelerine göre bağlar. |
| Güçlendirme | Her turda en çok kişiye yeniden depo erişimi sağlayan yol seçilir. |

## Kendi senaryonuzu oluşturma

`ornek` klasörünü kopyalayın. `senaryo.txt` içinde senaryo adını, ızgara boyutunu, büyüklükleri ve güçlendirilecek yol sayısını ayarlayın. Beş CSV dosyasında başlıkları ve noktalı virgül ayracını koruyun. Yollar, mahalleler, depolar ve toplanma alanları `dugumler.csv` içindeki kavşak kimliklerine bağlanır.

Örnek veriler kurgusaldır. Uygulama, eğitim amaçlı bir ağ simülasyonudur. Gerçek deprem tahmini veya acil durum yönlendirmesi için kullanılmamalıdır.
