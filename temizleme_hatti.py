"""Veri Temizleme Hattı: UCI Automobile veri setini okur ve temizler."""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
# sklearn (scikit-learn): hazır temizleme adımları buradan geliyor
from sklearn import set_config
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# scikit-learn sonucu sütun adları olan bir pandas tablosu olarak versin
set_config(transform_output="pandas")
# Grafikler pencere açmasın, doğrudan dosyaya çizilsin
matplotlib.use("Agg")

KLASOR = Path(__file__).parent
VERI_DOSYASI = KLASOR / "data" / "imports-85.data"
CIKTI_KLASORU = KLASOR / "outputs"
VERI_URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/autos/imports-85.data"

# Bu sütunun aykırıları gerçek değer (çoğu dizel araba), o yüzden kırpmıyoruz
# Mesela dizel Mercedes'lerin oranı 21.5, bu hata değil, dizelin normali
KIRPILMAYAN = "sikistirma_orani"

# Dosyada başlık satırı yok, UCI sayfasındaki sırayla Türkçe adlar verdik
SUTUNLAR = [
    "risk_notu", "hasar_puani", "marka", "yakit", "besleme",
    "kapi_sayisi", "kasa_tipi", "cekis", "motor_yeri", "dingil_mesafesi",
    "uzunluk", "genislik", "yukseklik", "agirlik", "motor_tipi",
    "silindir_sayisi", "motor_hacmi", "yakit_sistemi", "silindir_capi", "piston_kursu",
    "sikistirma_orani", "beygir", "devir", "sehir_ici_mpg", "sehir_disi_mpg", "fiyat",
]


def veriyi_oku():
    """Veriyi data/ klasöründen okur, dosya orada yoksa internetten okur."""
    if VERI_DOSYASI.exists():  # dosya bilgisayarda varsa onu kullan
        kaynak = VERI_DOSYASI
    else:
        kaynak = VERI_URL
    # Dosyada boş yerlere "?" yazılmış, na_values="?" onları boş sayar
    # header=None: dosyada başlık yok. names=SUTUNLAR: başlıkları biz veriyoruz
    # Sonuç 205 satır, 26 sütunluk bir tablo
    return pd.read_csv(kaynak, header=None, names=SUTUNLAR, na_values="?")


def sutunlari_ayir(tablo):
    """Sayı olan ve yazı olan sütunların adlarını iki ayrı liste yapar."""
    # Neden ayırıyoruz? Fiyatın ortancası olur ama markanın olmaz, ikisi farklı temizlenir
    # Burada 16 sayı sütunu, 10 yazı sütunu çıkıyor
    sayisal = tablo.select_dtypes(include="number").columns.tolist()  # fiyat, beygir gibi
    kategorik = tablo.select_dtypes(exclude="number").columns.tolist()  # marka, yakıt gibi
    return sayisal, kategorik


# Bu adımı kendimiz yazdık. Parantezin içindeki iki isim onu Pipeline'a uyumlu yapıyor
class AykiriKirpici(TransformerMixin, BaseEstimator):
    """Aykırı değerleri IQR yöntemiyle bulur ve sınıra çeker."""

    # AYAR BURADA: 1.5 normali. 3 yaparsan sınırlar genişler, daha az araba aykırı sayılır
    def __init__(self, katsayi=1.5):
        self.katsayi = katsayi  # büyürse daha az, küçülürse daha çok aykırı bulunur

    def fit(self, X, y=None):
        """Her sütunun alt ve üst sınırını öğrenir."""
        # Arabaları ucuzdan pahalıya dizdiğini düşün:
        # Q1 ilk çeyreğin bittiği fiyat (7775), Q3 son çeyreğin başladığı fiyat (16500)
        q1 = X.quantile(0.25)  # değerlerin %25'i bunun altında
        q3 = X.quantile(0.75)  # değerlerin %75'i bunun altında
        iqr = q3 - q1  # ortadaki %50'nin genişliği
        # round olmazsa 141.1 yerine 141.10000000000002 çıkıyor
        # Katsayı 1.5 iken fiyatın üst sınırı 29587.5, beygirin üst sınırı 185 çıkıyor
        # Sondaki _ işareti "bunu veriden öğrendim" demek
        self.alt_ = (q1 - self.katsayi * iqr).round(6)  # alt sınır
        self.ust_ = (q3 + self.katsayi * iqr).round(6)  # üst sınır
        return self  # scikit-learn'ün kuralı, fit hep kendini döndürür

    def aykiri_mi(self, X):
        """Sınırların dışında kalan hücrelere True yazar."""
        # Ferrari 90000 dolar, üst sınırı aşıyor, o yüzden True olur
        return (X < self.alt_) | (X > self.ust_)  # | işareti "veya" demek

    def transform(self, X):
        """Sınırı aşan değeri sınıra eşitler."""
        # Araba silinmiyor, sadece değeri iniyor. Katsayı 1.5 iken Ferrari 90000'den 29587.5'e iner
        kirpilmis = X.clip(self.alt_, self.ust_, axis=1)  # clip: sınırın dışına çıkanı sınıra eşitler
        # Kırpmak istemediğimiz sütunun eski halini geri koy
        kirpilmis[KIRPILMAYAN] = X[KIRPILMAYAN]
        return kirpilmis

    def get_feature_names_out(self, input_features=None):
        """Sütun adlarını değiştirmeden sonraki adıma verir."""
        # Bu olmazsa fiyat, beygir gibi adlar kaybolur, yerine anlamsız adlar gelir
        return input_features


def hat_kur(sayisal, kategorik):
    """Bütün temizleme adımlarını tek bir Pipeline içinde birleştirir."""
    # Sayılar: önce kırp, sonra doldur, en son ölçekle
    sayisal_adimlar = Pipeline([
        # 1) Önce kırp: sınırları gerçek değerlerden bulmak istiyoruz, doldurduklarımızdan değil
        ("kirp", AykiriKirpici()),  # yukarıda kendi yazdığımız adım
        # 2) Sonra doldur: Mazda'nın fiyatı boştu, bu satır yüzünden 10295 oldu
        # "median" yerine "mean" yazarsan ortanca yerine ortalama yazar
        ("doldur", SimpleImputer(strategy="median")),  # boşlara medyanı (ortanca değeri) yaz
        # 3) En son ölçekle: fiyat binlerle, beygir yüzlerle ölçülüyor
        # Aynı boyuta getirmezsek birçok model fiyatı daha önemli sanır
        ("olcekle", StandardScaler()),  # ortalama 0, standart sapma 1 olsun
    ])
    # Yazılar: önce doldur, sonra 0/1 sütunlarına çevir
    # handle_unknown="ignore": hiç görmediği bir marka gelirse hata vermesin
    kategorik_adimlar = Pipeline([
        # 1) 2 arabanın kapı sayısı boş, onlara en çok görülen "four" (4 kapı) yazılıyor
        ("doldur", SimpleImputer(strategy="most_frequent")),  # boşlara en sık geçen değeri yaz
        # 2) marka_bmw sütununda BMW'lere 1, diğerlerine 0 yazar. 10 yazı sütunu böyle 60 sütun olur
        # Ferrari veride yok, o yüzden bütün marka sütunları 0 kalır
        ("kodla", OneHotEncoder(handle_unknown="ignore", sparse_output=False, dtype=int)),  # marka_bmw gibi sütunlar açar
    ])
    # Hangi adımlar hangi sütunlara uygulanacak
    # Sayılar bir koldan, yazılar öbür koldan geçer, sonda birleşir: 16 + 60 = 76 sütun
    sutunlar = ColumnTransformer([
        ("sayisal", sayisal_adimlar, sayisal),  # sayı sütunlarına sayı adımları
        ("kategorik", kategorik_adimlar, kategorik),  # yazı sütunlarına yazı adımları
    ], verbose_feature_names_out=False)  # sütun adlarının başına ek koyma
    # Hepsi tek hat oldu. Sonuna model eklemek istersek listeye bir adım daha yazarız
    return Pipeline([("sutunlar", sutunlar)])


def olceksiz_hali(hat, tablo, sayisal):
    """Sayıları kırpar ve doldurur ama ölçeklemez, böylece fiyat dolar olarak kalır."""
    # Temiz dosyada fiyat 13495 yerine 0.12 gibi görünüyor, raporda dolar görmek için ölçeklemeyi atlıyoruz
    adimlar = hat["sutunlar"]["sayisal"]  # hattın içindeki sayı adımlarını al
    kirpilmis = adimlar["kirp"].transform(tablo[sayisal])
    return adimlar["doldur"].transform(kirpilmis)


def grafik_ciz(once, sonra, eksen_adi, baslik, dosya_adi):
    """Bir sütunun önceki ve sonraki halini alt alta iki grafik olarak kaydeder."""
    # 2 satır, 1 sütun: üstte önceki hali, altta sonraki hali
    # sharex ve sharey: iki grafiğin eksenleri aynı olsun
    sekil, (ustteki, alttaki) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, sharey=True)
    # İki grafik aynı aralığı kullansın ki karşılaştırabilelim
    aralik = (once.min(), once.max())

    # Üstteki mavi grafik. dropna: boş hücreleri atla
    ustteki.hist(once.dropna(), bins=20, range=aralik, color="#257de0", edgecolor="white")  # bins: çubuk sayısı
    ustteki.set_title(f"Önce ({once.count()} dolu değer)", loc="left", fontsize=11)

    # Alttaki turuncu grafik
    alttaki.hist(sonra.dropna(), bins=20, range=aralik, color="#f47230", edgecolor="white")
    alttaki.set_title(f"Sonra ({sonra.count()} dolu değer)", loc="left", fontsize=11)
    alttaki.set_xlabel(eksen_adi)

    for grafik in [ustteki, alttaki]:
        grafik.set_ylabel("Araba sayısı")
        grafik.spines[["top", "right"]].set_visible(False)  # üst ve sağ çizgiyi gizle

    sekil.suptitle(baslik, fontsize=13)
    sekil.tight_layout()
    # dpi: resmin netliği
    sekil.savefig(CIKTI_KLASORU / dosya_adi, dpi=150)  # grafiği dosyaya kaydet
    # Grafikle işimiz bitti, kapat
    plt.close(sekil)


def yeni_arabalar():
    """Hattı denemek için uydurduğumuz 3 araba. Yazmadığımız özellikler boş kalır."""
    # ARABA EKLEMEK İSTERSEN buraya bir satır daha yaz
    # Sütun adları Türkçe olmalı: marka, yakit, beygir, fiyat. "price" yazarsan fiyat boş kalır
    return pd.DataFrame([
        # Sıradan bir araba
        {"marka": "toyota", "yakit": "gas", "beygir": 92, "fiyat": 9500},
        # Beygir gücü ve fiyatı bilinmiyor
        {"marka": "mazda", "yakit": "diesel"},
        # Çok güçlü, çok pahalı ve markası veri setinde yok
        {"marka": "ferrari", "yakit": "gas", "beygir": 400, "fiyat": 90000},
    ], columns=SUTUNLAR)


def durum_ozeti(tablo):
    """Tablonun satır, sütun ve eksik sayılarını bir liste olarak verir."""
    bos = tablo.isna()  # boş hücreler True, dolular False olur
    # İlk sum her sütunu ayrı sayar, ikinci sum hepsini toplar: 59
    bos_hucre = bos.sum().sum()  # True olanları say
    # 59 / (205 x 26) = yüzde 1.11
    eksik_orani = round(100 * bos_hucre / tablo.size, 2)  # hücrelerin yüzde kaçı boş
    eksik_iceren_satir = bos.any(axis=1).sum()  # en az bir boşu olan araba sayısı
    return [len(tablo), len(tablo.columns), bos_hucre, f"%{eksik_orani}", eksik_iceren_satir]


def genel_tablo(ham, temiz, aykiri_once, aykiri_sonra):
    """Bütün tablonun önceki ve sonraki halini yan yana koyar."""
    # Programı çalıştırınca ekranda çıkan tablo bu
    return pd.DataFrame({
        "Ölçüt": ["Satır sayısı", "Sütun sayısı", "Boş hücre", "Eksik değer oranı",
                  "Eksik içeren satır", "Aykırı değer"],
        "Önce": durum_ozeti(ham) + [aykiri_once.sum().sum()],
        "Sonra": durum_ozeti(temiz) + [aykiri_sonra.sum().sum()],
    })


def sutun_tablosu(ham, hat, sayisal, aykiri_once, aykiri_sonra):
    """Her sayısal sütunun eksiğini, aykırısını, medyanını ve sınırlarını gösterir."""
    adimlar = hat["sutunlar"]["sayisal"]
    # statistics_: öğrenilen medyanlar. alt_ ve ust_: öğrenilen sınırlar
    tablo = pd.DataFrame({
        "Sütun": sayisal,
        "Eksik": ham[sayisal].isna().sum(),
        "Medyan (boşlara yazılan)": adimlar["doldur"].statistics_.round(2),
        "Aykırı (önce)": aykiri_once.sum(),
        "Aykırı (sonra)": aykiri_sonra.sum(),
        "Alt sınır": adimlar["kirp"].alt_.round(2),
        "Üst sınır": adimlar["kirp"].ust_.round(2),
    })
    # Eksiği de aykırısı da olmayan sütunları gösterme
    return tablo[(tablo["Eksik"] > 0) | (tablo["Aykırı (önce)"] > 0)]


def yeni_araba_tablosu(yeni, hat, sayisal):
    """Yeni arabaların beygir gücünü ve fiyatını önce ve sonra olarak gösterir."""
    yeni_olceksiz = olceksiz_hali(hat, yeni, sayisal).round(2)
    # Gelen: bizim yazdığımız değer. Temiz: hattan geçtikten sonraki hali
    return pd.DataFrame({
        "Marka": yeni["marka"],
        "Gelen beygir": yeni["beygir"],
        "Temiz beygir": yeni_olceksiz["beygir"],
        "Gelen fiyat": yeni["fiyat"],
        "Temiz fiyat": yeni_olceksiz["fiyat"],
    })


def md_tablo(tablo):
    """Tabloyu Markdown yazısına çevirir, boş hücreye "boş" yazar."""
    satirlar = []
    satirlar.append("| " + " | ".join(tablo.columns) + " |")
    satirlar.append("| " + " | ".join(["---"] * len(tablo.columns)) + " |")
    # Tabloyu satır satır gez, hücrelerin arasına | koy. GitHub bunu tablo olarak gösterir
    for satir in tablo.values.tolist():
        hucreler = []
        for hucre in satir:
            if pd.isna(hucre):
                hucreler.append("boş")
            else:
                hucreler.append(str(hucre))
        satirlar.append("| " + " | ".join(hucreler) + " |")
    return "\n".join(satirlar)


def rapor_yaz(ham, temiz, yeni, hat, sayisal):
    """Önce/sonra raporunu dosyaya yazar ve genel tabloyu geri verir."""
    # Aykırıları temizlikten önce ve sonra aynı sınırlarla say
    kirpici = hat["sutunlar"]["sayisal"]["kirp"]
    aykiri_once = kirpici.aykiri_mi(ham[sayisal])
    aykiri_sonra = kirpici.aykiri_mi(olceksiz_hali(hat, ham, sayisal))

    genel = genel_tablo(ham, temiz, aykiri_once, aykiri_sonra)
    sutunlar = sutun_tablosu(ham, hat, sayisal, aykiri_once, aykiri_sonra)
    deneme = yeni_araba_tablosu(yeni, hat, sayisal)

    # Kırpmadığımız sütundaki aykırı arabaların kaçı dizel, kaçı benzinli?
    yakit = ham[aykiri_once[KIRPILMAYAN]]["yakit"]
    dizel = (yakit == "diesel").sum()
    benzinli = (yakit == "gas").sum()

    # Başındaki f: süslü parantezlerin yerine değerler kendiliğinden yazılır
    metin = f"""# Önce/Sonra Raporu

Bu dosyayı `temizleme_hatti.py` üretir, sayılar elle yazılmamıştır.

## Genel durum

{md_tablo(genel)}

Bilerek kırpılmayan sütunlar: {KIRPILMAYAN}. Temizlikten sonra aykırı değer sadece bunlarda kalabilir.

`{KIRPILMAYAN}` sütunundaki aykırı arabaların yakıt türü: diesel {dizel}, gas {benzinli}.

## Sayısal sütunlar

{md_tablo(sutunlar)}

## Dağılım grafikleri

![Fiyat dağılımı](dagilim_price.png)

![Hasar puanı dağılımı](dagilim_normalized_losses.png)

## Bonus: aynı hat yeni arabalarda

Arabalar uydurmadır. Hat yeniden eğitilmedi, sadece `transform` çağrıldı.

{md_tablo(deneme)}
"""
    (CIKTI_KLASORU / "once_sonra_raporu.md").write_text(metin, encoding="utf-8")
    return genel


def main():
    # 1. Veriyi oku, sütunları ayır
    ham = veriyi_oku()
    sayisal, kategorik = sutunlari_ayir(ham)

    # 2. Hattı kur, veriden öğren ve veriyi temizle
    # ham: temizlenmemiş tablo. temiz: temizlenmiş tablo
    hat = hat_kur(sayisal, kategorik)
    temiz = hat.fit_transform(ham)  # fit: kuralları öğren, transform: uygula

    # 3. Bonus: yeni arabaları aynı hatla temizle (fit yok, yeniden öğrenmesin)
    yeni = yeni_arabalar()
    yeni_temiz = hat.transform(yeni)

    # 4. Temiz tabloları kaydet (Türkçe Excel'de düzgün açılsın diye ; ve virgül kullandım)
    CIKTI_KLASORU.mkdir(exist_ok=True)  # klasör yoksa aç
    temiz.to_csv(CIKTI_KLASORU / "temiz_veri.csv", index=False, float_format="%.4f", sep=";", decimal=",")
    yeni_temiz.to_csv(CIKTI_KLASORU / "yeni_arabalar_temiz.csv", index=False, float_format="%.4f", sep=";", decimal=",")

    # 5. Grafikleri çiz
    olceksiz = olceksiz_hali(hat, ham, sayisal)
    grafik_ciz(ham["fiyat"], olceksiz["fiyat"], "Fiyat (dolar)",
               "Fiyat: aykırı değerler sınıra çekildi", "dagilim_price.png")
    grafik_ciz(ham["hasar_puani"], olceksiz["hasar_puani"], "Hasar puanı",
               "Hasar puanı: boşlar medyanla dolduruldu", "dagilim_normalized_losses.png")

    # 6. Raporu yaz, özeti ekranda göster
    genel = rapor_yaz(ham, temiz, yeni, hat, sayisal)
    print(genel.to_string(index=False))  # önce/sonra tablosunu ekrana yaz
    print("Dosyalar outputs klasörüne kaydedildi.")


# Dosyayı çalıştırınca main'i başlatan yer burası
if __name__ == "__main__":
    main()
