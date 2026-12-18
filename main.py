"""ProLab 3 masaüstü uygulaması."""
from math import cos, radians, pi
from pathlib import Path
import tkinter as tk
from cikti import kaydet
from tkinter import ttk, filedialog, messagebox
from senaryo import Senaryo
from threading import Thread
from simulasyon import Simulasyon


LACIVERT = "#11283f"
MAVI = "#1565dd"
GRI = "#526882"
ZEMIN = "#edf2f8"


# Arayüz genelinde aynı yazı tipi ve renk düzenini kullanan bir metin etiketi oluşturur.
def etiket(ust, yazi, boy=-14, renk=LACIVERT, kalin=False, **ayar):
    return tk.Label(ust, text=yazi, bg=ust["bg"], fg=renk, bd=0,
                    font=("Segoe UI", boy, "bold" if kalin else "normal"), **ayar)


# Düğmeyi verilen komuta bağlar ve başlangıçta etkin olup olmayacağını ayarlar.
def dugme(ust, yazi, komut, renk, yazi_renk="white", durum="normal"):
    return tk.Button(ust, text=yazi, command=komut, state=durum, bg=renk,
                     fg=yazi_renk, activebackground="#cadaec", activeforeground=LACIVERT,
                     disabledforeground="#98aac1", font=("Segoe UI", -14, "bold"),
                     relief="flat", borderwidth=0, padx=14, pady=7, cursor="hand2")


# Tam sayıları Türkçe binlik ayracıyla gösterir. Örneğin 47812 ekranda 47.812 olur.
def sayi(deger):
    if isinstance(deger, int):
        return f"{deger:,}".replace(",", ".")
    return str(deger)


class BilgiKarti:
    # Sağ panelde başlık ve değişken sayıda bilgi satırı için bir kart oluşturur.
    def __init__(self, ust):
        self.kutu = tk.Frame(ust, bg="white", padx=16, pady=12)
        self.kutu.pack(fill="x", pady=(0, 12))
        self.baslik = etiket(self.kutu, "", -17, kalin=True, anchor="w")
        self.baslik.pack(fill="x", pady=(0, 8))
        self.satirlar = tk.Frame(self.kutu, bg="white")
        self.satirlar.pack(fill="x")
        self.satirlar.columnconfigure(0, weight=1)

    # Önceki satırları temizler ve güncel başlık ile değerleri iki sütunda gösterir.
    def goster(self, baslik, satirlar):
        self.baslik.configure(text=baslik)
        for oge in self.satirlar.winfo_children():
            oge.destroy()
        for i, (ad, deger) in enumerate(satirlar):
            etiket(self.satirlar, ad, -13, GRI).grid(row=i, column=0, sticky="nw", pady=2)
            etiket(self.satirlar, sayi(deger), -13, kalin=True, wraplength=124,
                   justify="right").grid(row=i, column=1, sticky="e", pady=2)


class Uygulama:
    # Pencereyi, haritayı, bilgi kartlarını ve kullanıcı işlemlerini yöneten olay bağlantılarını hazırlar.
    def __init__(self, pencere):
        self.pencere = pencere
        pencere.title("Deprem Risk Simülatörü")
        pencere.geometry("1200x790")
        pencere.minsize(930, 570)
        pencere.configure(bg=ZEMIN)
        self.senaryo = None
        self.simulasyon = None
        self.calisan = None
        self.deprem_no = 1
        self.zoom = 1.0
        self.dx = self.dy = 0
        self.mahalle = self.yol = None
        self.secim = tk.IntVar(value=1)
        stil = ttk.Style(pencere)
        stil.theme_use("clam")
        stil.configure("TCheckbutton", background="white", foreground=LACIVERT,
                       font=("Segoe UI", -13), padding=4)
        stil.map("TCheckbutton", background=[("active", ZEMIN)])
        stil.configure("Horizontal.TProgressbar", background=MAVI, troughcolor="#dfe8f5",
                       borderwidth=0, thickness=6)
        for ad in ("TSpinbox", "TCombobox"):
            stil.configure(ad, padding=5, arrowsize=14, bordercolor="#cdd8e6")
        ust = tk.Frame(pencere, bg=LACIVERT, padx=20, pady=13)
        ust.pack(fill="x")
        simge = tk.Canvas(ust, width=40, height=40, bg=LACIVERT, highlightthickness=0)
        simge.pack(side="left", padx=(0,12))
        simge.create_oval(1,1,39,39,fill=MAVI,outline="")
        simge.create_line(5,21,12,21,16,10,21,31,25,16,28,21,35,21,fill="white",width=2)
        etiket(ust, "Deprem Risk Simülatörü", -21, "white", True).pack(side="left")
        self.kayit_dugme = dugme(ust, "Kaydet", self.kaydet, "#29435f", durum="disabled")
        self.kayit_dugme.pack(side="right")
        self.baslat = dugme(ust, "▶   Simülasyonu başlat", self.calistir, MAVI, durum="disabled")
        self.baslat.pack(side="right", padx=10)
        self.sec = dugme(ust, "Senaryo seç", self.ac, "#29435f")
        self.sec.pack(side="right")

        arac = tk.Frame(pencere, bg="white", padx=20, pady=10)
        arac.pack(fill="x")
        etiket(arac, "Büyüklük", -14, GRI).pack(side="left")
        self.buyukluk = ttk.Combobox(arac, state="readonly", width=7, values=("Tümü",))
        self.buyukluk.current(0)
        self.buyukluk.pack(side="left", padx=(8,20))
        self.buyukluk.bind("<<ComboboxSelected>>", self.filtrele)
        etiket(arac, "Deprem no", -14, GRI).pack(side="left")
        self.numara = ttk.Spinbox(arac, from_=1, to=1, width=6, textvariable=self.secim,
                                  command=self.numara_sec)
        self.numara.pack(side="left", padx=(8,16))
        self.numara.bind("<Return>", self.numara_sec)
        self.kotu_dugme = dugme(arac, "En kötü deprem", self.en_kotu, "#fff0eb", "#b13e22", "disabled")
        self.kotu_dugme.pack(side="left")
        self.sayac = etiket(arac, "", -13, GRI)
        self.sayac.pack(side="right")
        self.ilerleme = ttk.Progressbar(arac, length=160)
        self.ilerleme.pack(side="right", padx=12)
        self.durum = etiket(arac, "Senaryo bekleniyor", -13, GRI)
        self.durum.pack(side="right")

        govde = tk.Frame(pencere, bg=ZEMIN, padx=16, pady=16)
        govde.pack(fill="both", expand=True)
        panel = tk.Canvas(govde, width=318, bg=ZEMIN, highlightthickness=0)
        panel.pack(side="right", fill="y", padx=(14,0))
        kartlar = tk.Frame(panel, bg=ZEMIN)
        panel.create_window(0,0,window=kartlar,anchor="nw",width=318)
        # Kartların yüksekliği değişince sağ panelde kaydırılabilecek alanı yeniden hesaplar.
        def boyut(olay):
            panel.configure(scrollregion=(0,0,318,max(panel.winfo_height(),kartlar.winfo_reqheight())))
        kartlar.bind("<Configure>", boyut)
        panel.bind("<Configure>", boyut)
        # Fare sağ paneldeyken tekerleği bilgi kartlarını kaydırmak için kullanır.
        def kaydir(olay):
            if olay.widget is not self.harita and olay.x_root >= panel.winfo_rootx():
                panel.yview_scroll(-1 if olay.delta > 0 else 1, "units")
        pencere.bind("<MouseWheel>", kaydir)
        self.ozet = BilgiKarti(kartlar)
        self.ozet.goster("Senaryo", (("Başlamak için bir klasör seçin.", ""),))
        self.bilgi = BilgiKarti(kartlar)
        self.bilgi.kutu.pack_forget()
        alan = tk.Frame(govde, bg="white")
        alan.pack(fill="both", expand=True)
        katmanlar = tk.Frame(alan, bg="white", padx=12, pady=9)
        katmanlar.pack(fill="x")
        etiket(katmanlar, "Katmanlar", -14, kalin=True).pack(side="left", padx=(0,10))
        self.katman = [None] * 5
        for i, ad in enumerate(("Hasar","Atama","İzole","Kritik","Dağıtım")):
            self.katman[i] = tk.BooleanVar(value=True)
            ttk.Checkbutton(katmanlar, text=ad, variable=self.katman[i], command=self.ciz).pack(side="left")
        alt = tk.Frame(alan, bg="white", padx=12, pady=7)
        alt.pack(side="bottom", fill="x")
        dugme(alt,"Sığdır",self.sigdir,ZEMIN,LACIVERT).pack(side="right")
        self.detay = etiket(alt,"Tekerlekle yakınlaştırın, sürükleyerek kaydırın.",-13,GRI,
                            justify="left",anchor="w")
        self.detay.pack(fill="both", expand=True, side="left")
        alt.bind("<Configure>", lambda e:self.detay.configure(wraplength=max(200,e.width-115)))
        self.harita = tk.Canvas(alan, background="#f7fafd", highlightthickness=0)
        self.harita.pack(fill="both", expand=True, padx=1)
        self.son_panel = None
        self.lejant_olustur()
        self.harita.bind("<Configure>", self.ciz)
        self.harita.bind("<MouseWheel>", self.yakinlastir)
        self.harita.bind("<ButtonPress-1>", self.bas)
        self.harita.bind("<B1-Motion>", self.surukle)
        self.harita.bind("<ButtonRelease-1>", self.tikla)

    # Haritadaki simge, renk ve çizgi türlerinin anlamlarını gösteren açıklama kutusunu çizer.
    def lejant_olustur(self):
        kutu = tk.Frame(self.harita, bg="white", highlightthickness=1,
                        highlightbackground="#d9e3ee")
        kutu.place(x=12, rely=1, y=-12, anchor="sw")
        self.lejant_dugme = dugme(kutu, "Harita işaretleri    −", self.lejant_degistir,
                                  "white", LACIVERT)
        self.lejant_dugme.pack(fill="x")
        c = self.lejant = tk.Canvas(kutu, width=166, height=288, bg="white",
                                     highlightthickness=0)
        c.pack()
        c.create_oval(16,5,26,15,fill="#245db0")
        c.create_oval(16,25,26,35,fill="#ef86b0",outline="black")
        c.create_oval(14,43,28,57,outline="#245db0",width=2)
        c.create_rectangle(16,65,26,75,fill="#319451")
        c.create_polygon(21,83,15,95,27,95,fill="#8248a1")
        c.create_text(21,110,text="+",fill="#888",font=("Segoe UI",-17))
        c.create_text(21,130,text="★",fill="#b42d30",font=("Arial",-17))
        for i, ad in enumerate(("Mahalle", "İzole mahalle", "Seçili mahalle", "Toplanma alanı",
                                "Yardım deposu", "Olası merkez üssü", "Deprem merkezi")):
            c.create_text(42,10+i*20,text=ad,anchor="w",fill=LACIVERT,font=("Segoe UI",-13))
        c.create_line(12,145,154,145,fill=ZEMIN)
        for i, (ad, renk, kalinlik, kesik) in enumerate((
                ("Açık yol", "#939ba3", 1, ()), ("Kapalı yol", "#ca3434", 2, (5,3)),
                ("Kritik yol", "#e67e22", 4, ()), ("Tahliye rotası", "#245db0", 4, ()),
                ("Dağıtım ağı", "#218044", 4, ()))):
            y = 160 + i*20
            c.create_line(9,y,33,y,fill=renk,width=kalinlik,dash=kesik)
            c.create_text(42,y,text=ad,anchor="w",fill=LACIVERT,font=("Segoe UI",-13))
        c.create_text(10,263,anchor="w",text="Etki sınırları",fill=GRI,font=("Segoe UI",-12,"bold"))
        for i, kesik in enumerate(((), (6,4), (1,3))):
            x = 10 + i*51
            c.create_line(x,279,x+20,279,fill="#946438",dash=kesik)
            c.create_text(x+24,279,text=f"{6-i}.0",anchor="w",fill=GRI,font=("Segoe UI",-12))

    # Harita işaretlerinin açıklamasını açar veya kapatır.
    def lejant_degistir(self):
        if self.lejant.winfo_manager():
            self.lejant.pack_forget()
            self.lejant_dugme.configure(text="Harita işaretleri    +")
        else:
            self.lejant.pack()
            self.lejant_dugme.configure(text="Harita işaretleri    −")

    # Yakınlaştırmayı ve kaydırmayı sıfırlayarak tüm ağı yeniden görünür hale getirir.
    def sigdir(self):
        self.zoom = 1
        self.dx = self.dy = 0
        self.ciz()

    # Seçilen klasörden senaryoyu okur. Önceki sonuçları temizleyip olay sayısını ve haritayı günceller.
    def ac(self):
        klasor = filedialog.askdirectory()
        if klasor:
            try:
                veri = Senaryo(klasor)
                adet = veri.n ** 2 * len(veri.buyuklukler)
                self.numara.configure(to=adet)
                self.simulasyon = None
                self.baslat.configure(state="normal")
                self.ilerleme.configure(maximum=adet, value=0)
                self.sayac.configure(text=f"0/{adet}")
                self.son_panel = None
                self.durum.configure(text="Çalıştırmaya hazır")
                self.ozet.goster(veri.ad, (("Olası deprem",adet), ("Kavşak",veri.dugumler.sayi),
                    ("Yol",veri.yollar.sayi), ("Mahalle",veri.mahalleler.sayi),
                    ("Toplanma alanı",veri.alanlar.sayi), ("Yardım deposu",veri.depolar.sayi)))
                self.bilgi.kutu.pack(fill="x", pady=(0, 12))
                self.bilgi.goster("Simülasyon ayarları", (("Izgara",f"{veri.n} × {veri.n}"),
                    ("Büyüklükler"," · ".join(str(m) for m in veri.buyuklukler)),
                    ("Güçlendirme sınırı",f"{veri.butce} yol")))
                self.klasor = Path(klasor)
                self.mahalle = self.yol = None
                self.detay.configure(text="Tekerlekle yakınlaştırın, sürükleyerek kaydırın.")
                self.zoom = 1
                self.dx = self.dy = 0
                self.buyukluk.configure(values=("Tümü", *veri.buyuklukler))
                self.buyukluk.current(0)
                self.senaryo = veri
                self.deprem_no = 1
                self.kotu_dugme.configure(state="disabled")
                self.kayit_dugme.configure(state="disabled")
                self.secim.set(1)
                self.ciz()
            except (OSError, ValueError, AttributeError, StopIteration) as hata:
                messagebox.showerror("Senaryo okunamadı", str(hata))

    # Pencere hesaplama sırasında yanıt verebilsin diye simülasyonu ayrı bir iş parçacığında başlatır.
    def calistir(self):
        if self.calisan is not None or self.senaryo is None:
            return
        self.sec.configure(state="disabled")
        self.baslat.configure(state="disabled")
        self.durum.configure(text="Hesaplanıyor…")
        self.islenen = 0
        self.hata = None
        self.hazir = None
        self.calisan = Thread(target=self.hesapla, daemon=True)
        self.calisan.start()
        self.izle()

    # Arka planda simülasyonu çalıştırır. Sonucu veya hata mesajını ana pencerenin okuyabilmesi için saklar.
    def hesapla(self):
        try:
            self.hazir = Simulasyon(self.senaryo, self.ilerlet)
        except Exception as hata:
            self.hata = str(hata)

    # Her depremden sonra çağrılır. Arka planda yalnızca sayacı değiştirir, pencereyi ana iş parçacığı günceller.
    def ilerlet(self, no):
        self.islenen = no

    # Hesaplama sürerken 80 milisaniyede bir ilerlemeyi kontrol eder. İş bitince özeti veya hatayı gösterir.
    def izle(self):
        aktif = self.calisan.is_alive()
        self.ilerleme.configure(value=self.islenen)
        self.sayac.configure(text=f"{self.islenen}/{int(self.ilerleme['maximum'])}")
        if aktif:
            self.pencere.after(80, self.izle)
            return
        self.calisan = None
        self.sec.configure(state="normal")
        self.baslat.configure(state="normal")
        self.durum.configure(text="Hata" if self.hata is not None else "Tamamlandı")
        if self.hata is not None:
            messagebox.showerror("Simülasyon tamamlanamadı", self.hata)
            return
        self.simulasyon = sim = self.hazir
        self.kayit_dugme.configure(state="normal")
        self.kotu_dugme.configure(state="normal" if sim.en_kotu else "disabled")
        self.ozet.goster("Simülasyon Özeti", (
            ("Olası deprem",sim.sonuclar.sayi), ("Toplam kapanma",sim.toplam_kapanma),
            ("Tahliye nüfusu",sim.toplam_tahliye), ("Yerleşemeyen",sim.toplam_yerlestirilemeyen),
            ("İzole nüfus",sim.toplam_izole), ("En riskli yol",sim.riskli_yol),
            ("En riskli mahalle",sim.riskli_mahalle), ("En çok dolan alan",sim.dolan_alan),
            ("En kötü deprem",sim.en_kotu or "—"),
            ("Güçlendirilecek yollar",sim.guclendirme.kimlikler().replace(",", ", "))))
        self.ciz()

    # Girilen deprem numarasını doğrular ve etkin büyüklük seçimini bu numarayla uyumlu hale getirir.
    def numara_sec(self, olay=None):
        if self.senaryo is None:
            return
        try:
            no = self.secim.get()
        except tk.TclError:
            no = 0
        b = len(self.senaryo.buyuklukler)
        if not 1 <= no <= self.senaryo.n**2*b:
            self.secim.set(self.deprem_no)
            self.pencere.bell()
            return
        self.deprem_no = no
        if self.buyukluk.current():
            self.buyukluk.current(1+(no-1)%b)
        self.ciz()

    # Deprem merkezini koruyarak seçilen büyüklüğe karşılık gelen kayıtlı olaya geçer.
    def filtrele(self, olay=None):
        if self.senaryo is None:
            return
        b = len(self.senaryo.buyuklukler)
        k = self.buyukluk.current()
        if k:
            # Her merkez için b ardışık kayıt var. Tam bölme grubu, k ise gruptaki büyüklüğü seçer.
            self.deprem_no = (self.deprem_no-1)//b*b+k
        self.secim.set(self.deprem_no)
        self.ciz()

    # Yerleştirilemeyen kişi sayısı en yüksek olan depremin kayıtlı sonucunu açar.
    def en_kotu(self):
        if self.simulasyon and self.simulasyon.en_kotu:
            self.secim.set(self.simulasyon.en_kotu)
            self.numara_sec()

    # Genel sonuçlar ve ekranda seçili deprem için çıktı modülünü çağırır. Kayıt konumunu kullanıcıya bildirir.
    def kaydet(self):
        if not self.simulasyon:
            return
        try:
            hedef = kaydet(self.klasor, self.senaryo, self.simulasyon, self.deprem_no)
            messagebox.showinfo("Kaydedildi", str(hedef))
        except (OSError, ValueError) as hata:
            messagebox.showerror("Kayıt başarısız", str(hata))

    # Ölçeği değiştirirken fare imlecinin altındaki harita noktasını aynı ekran konumunda tutar.
    def yakinlastir(self, olay):
        yeni = max(0.25, min(32, self.zoom * (1.25 if olay.delta > 0 else 0.8)))
        oran = yeni / self.zoom
        x = olay.x - self.harita.winfo_width()/2
        y = olay.y - self.harita.winfo_height()/2
        self.dx = x + (self.dx-x)*oran
        self.dy = y + (self.dy-y)*oran
        self.zoom = yeni
        self.ciz()

    # Fareye basıldığı andaki imleç konumunu ve haritanın kayma miktarını saklar.
    def bas(self, olay):
        self.baslangic = olay.x, olay.y, self.dx, self.dy
        self.kaydi = False

    # Küçük el hareketlerini tıklamadan ayırmak için toplam hareket dört pikseli aşınca kaydırmayı başlatır.
    def surukle(self, olay):
        x,y,dx,dy = self.baslangic
        if self.kaydi or abs(olay.x-x)+abs(olay.y-y)>4:
            self.kaydi = True
            self.dx, self.dy = dx+olay.x-x, dy+olay.y-y
            self.ciz()

    # Tıklanan şeklin etiketinden mahalle, yol veya merkez kimliğini bulur ve seçimi günceller.
    def tikla(self, olay):
        if self.kaydi or not self.simulasyon:
            return
        s = self.senaryo
        for item in reversed(self.harita.find_overlapping(olay.x-2, olay.y-2, olay.x+2, olay.y+2)):
            for tag in self.harita.gettags(item):
                tur, _, kod = tag.partition(":")
                if tur == "mahalle":
                    self.mahalle, self.yol = s.mahalleler.bul(kod), None
                elif tur == "yol":
                    self.yol, self.mahalle = s.yollar.bul(kod), None
                elif tur == "merkez":
                    k = self.buyukluk.current()-1
                    # Tümü seçiliyken merkez tıklanırsa o merkezdeki en büyük deprem gösterilir.
                    if k < 0:
                        k = max(range(len(s.buyuklukler)), key=lambda i:s.buyuklukler[i])
                    self.deprem_no = int(kod)*len(s.buyuklukler)+k+1
                    self.secim.set(self.deprem_no)
                else:
                    continue
                self.ciz()
                return

    # Seçili depremin kayıtlı sonuçlarını ve etkin katmanları kullanarak haritayı yeniden çizer.
    def ciz(self, olay=None):
        s = self.senaryo
        if s is None:
            return
        no = self.deprem_no
        b = len(s.buyuklukler)
        nokta, k = divmod(no-1, b)
        en, boy = s.merkez(*divmod(nokta, s.n))
        m = s.buyuklukler[k]
        sonuc = self.simulasyon.sonuclar.bul(str(no)) if self.simulasyon else None
        c = self.harita
        c.delete("all")
        w,h = c.winfo_width(), c.winfo_height()
        orta_en, orta_boy = (s.kuzey+s.guney)/2, (s.dogu+s.bati)/2
        km = 6371*pi/180
        boy_km = km*cos(radians(orta_en))
        olcek = self.zoom * min(max(1,w-60)/max(0.001,(s.dogu-s.bati)*boy_km),
                                max(1,h-60)/max(0.001,(s.kuzey-s.guney)*km))
        # Coğrafi koordinatları ekran pikseline dönüştürür. Ekranda y aşağı doğru arttığından enlem farkı çıkarılır.
        def konum(y,x):
            return (w/2+self.dx+(x-orta_boy)*boy_km*olcek,
                    h/2+self.dy-(y-orta_en)*km*olcek)
        hasar_acik, atama_acik, izole_acik, kritik_acik, dagitim_acik = (v.get() for v in self.katman)
        if sonuc and hasar_acik:
            x,y = konum(en,boy)
            for esik, kesik in ((6,()),(5,(6,4)),(4,(1,3))):
                r = (2**(m-esik)-1)*olcek
                if r > 0:
                    c.create_oval(x-r,y-r,x+r,y+r,outline="#946438",dash=kesik)
        hasar = 0
        for yol in s.yollar:
            indis = s.yollar.konum(yol.kimlik)
            kapanir = sonuc is not None and sonuc.plan.kapali[indis]
            kritik = sonuc is not None and sonuc.kritik.isaret[indis]
            kritik = kritik and kritik_acik
            hasar += kapanir
            if kapanir and not hasar_acik:
                continue
            c.create_line(*konum(yol.bas.enlem,yol.bas.boylam), *konum(yol.son.enlem,yol.son.boylam),
                          tags=("yol:"+yol.kimlik,), width=4 if kritik else 1,
                          fill="#e67e22" if kritik else ("#ca3434" if kapanir else "#939ba3"), dash=(5,3) if kapanir else ())
        for i in range(sonuc.dagitim.kenar_sayisi if sonuc and dagitim_acik else 0):
            rota = sonuc.dagitim.baglantilar[i].rota
            for j in range(1, len(rota)):
                bas, son = rota[j - 1], rota[j]
                c.create_line(*konum(bas.enlem, bas.boylam), *konum(son.enlem, son.boylam),
                              fill="#218044", width=4, tags="dagitim")
        for i in range(s.n):
            for j in range(s.n):
                c.create_text(*konum(*s.merkez(i,j)), text="+", fill="#888", tags=(f"merkez:{i*s.n+j}",))
        if self.mahalle and sonuc:
            secili = self.mahalle
            atama = next((sonuc.plan.atamalar[i] for i in range(sonuc.plan.adet)
                          if sonuc.plan.atamalar[i].mahalle is secili), None)
            izole = any(sonuc.izolasyon.mahalleler[i] is secili for i in range(sonuc.izolasyon.adet))
            alan = atama.alan.kimlik if atama and atama.alan else "—"
            mesafe = f"{atama.mesafe} m" if atama and atama.alan else "—"
            self.detay.configure(text=f"{secili.kimlik} · {secili.ad}   |   Tahliye {atama.nufus if atama else 0}   |   Alan {alan}   |   Mesafe {mesafe}   |   İzole {'Evet' if izole else 'Hayır'}")
            if atama_acik:
                x,y = konum(secili.dugum.enlem,secili.dugum.boylam)
                c.create_oval(x-9,y-9,x+9,y+9,outline="#245db0",width=2)
                if atama and atama.rota:
                    for j in range(1,len(atama.rota)):
                        a,b = atama.rota[j-1],atama.rota[j]
                        c.create_line(*konum(a.enlem,a.boylam),*konum(b.enlem,b.boylam),
                                      fill="#245db0",width=4,tags="rota")
        elif self.yol and sonuc:
            i = s.yollar.konum(self.yol.kimlik)
            self.detay.configure(text=f"{self.yol.kimlik}   |   Kapanma {self.simulasyon.kapanma[i]}   |   Kritik olma {self.simulasyon.kritik[i]}")
        for mahalle in s.mahalleler:
            x,y = konum(mahalle.dugum.enlem, mahalle.dugum.boylam)
            c.create_oval(x-5,y-5,x+5,y+5,fill="#245db0", tags=("mahalle:"+mahalle.kimlik,))
        for i in range(sonuc.izolasyon.adet if sonuc and izole_acik else 0):
            mahalle = sonuc.izolasyon.mahalleler[i]
            x, y = konum(mahalle.dugum.enlem, mahalle.dugum.boylam)
            c.create_oval(x-5, y-5, x+5, y+5, fill="#ef86b0", outline="black",tags=("mahalle:"+mahalle.kimlik,))
        for alan in s.alanlar:
            x,y = konum(alan.dugum.enlem, alan.dugum.boylam)
            c.create_rectangle(x-5,y-5,x+5,y+5,fill="#319451")
        for depo in s.depolar:
            x,y = konum(depo.dugum.enlem, depo.dugum.boylam)
            c.create_polygon(x,y-7,x-6,y+5,x+6,y+5,fill="#8248a1")
        if sonuc is None:
            return
        if hasar_acik:
            c.create_text(*konum(en,boy), tags=(f"merkez:{nokta}",), text="★", fill="#b42d30", font=("Arial", 16))
        if self.son_panel is not sonuc:
            plan = sonuc.plan
            self.bilgi.goster(f"Deprem Özeti   ·   {no}   M {m:.1f}", (
                ("Kapanan yol",hasar), ("Tahliye nüfusu",plan.toplam),
                ("Yerleşen",plan.yerlesen), ("Yerleşemeyen",plan.toplam-plan.yerlesen),
                ("Atama mesafesi",sayi(plan.toplam_mesafe)+" m"),
                ("İzole mahalle",sonuc.izolasyon.adet), ("Kritik yol",sonuc.kritik.adet),
                ("Dağıtım ağı",sayi(sonuc.dagitim.toplam_uzunluk)+" m"),
                ("Ağaç sayısı",sonuc.dagitim.agac_sayisi)))
            self.son_panel = sonuc


if __name__ == "__main__":
    pencere = tk.Tk()
    Uygulama(pencere)
    pencere.mainloop()
