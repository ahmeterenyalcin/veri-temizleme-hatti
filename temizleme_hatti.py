"""Veri Temizleme Hattı: UCI Automobile veri setini okur ve temizler."""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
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
KIRPILMAYAN = "compression-ratio"

# Dosyada başlık satırı yok, sütun adlarını UCI sayfasındaki sırayla yazdık
SUTUNLAR = [
    "symboling", "normalized-losses", "make", "fuel-type", "aspiration",
    "num-of-doors", "body-style", "drive-wheels", "engine-location", "wheel-base",
    "length", "width", "height", "curb-weight", "engine-type",
    "num-of-cylinders", "engine-size", "fuel-system", "bore", "stroke",
    "compression-ratio", "horsepower", "peak-rpm", "city-mpg", "highway-mpg", "price",
]


def veriyi_oku():
    """Veriyi data/ klasöründen okur, dosya orada yoksa internetten okur."""
    if VERI_DOSYASI.exists():
        kaynak = VERI_DOSYASI
    else:
        kaynak = VERI_URL
    # Dosyada boş yerlere "?" yazılmış, na_values="?" onları boş sayar
    return pd.read_csv(kaynak, header=None, names=SUTUNLAR, na_values="?")


def sutunlari_ayir(tablo):
    """Sayı olan ve yazı olan sütunların adlarını iki ayrı liste yapar."""
    sayisal = tablo.select_dtypes(include="number").columns.tolist()
    kategorik = tablo.select_dtypes(exclude="number").columns.tolist()
    return sayisal, kategorik


class AykiriKirpici(TransformerMixin, BaseEstimator):
    """Aykırı değerleri IQR yöntemiyle bulur ve sınıra çeker."""

    def __init__(self, katsayi=1.5):
        self.katsayi = katsayi

    def fit(self, X, y=None):
        """Her sütunun alt ve üst sınırını öğrenir."""
        q1 = X.quantile(0.25)
        q3 = X.quantile(0.75)
        iqr = q3 - q1
        # round olmazsa 141.1 yerine 141.10000000000002 çıkıyor
        self.alt_ = (q1 - self.katsayi * iqr).round(6)
        self.ust_ = (q3 + self.katsayi * iqr).round(6)
        return self

    def aykiri_mi(self, X):
        """Sınırların dışında kalan hücrelere True yazar."""
        return (X < self.alt_) | (X > self.ust_)

    def transform(self, X):
        """Sınırı aşan değeri sınıra eşitler."""
        kirpilmis = X.clip(self.alt_, self.ust_, axis=1)
        # Kırpmak istemediğimiz sütunun eski halini geri koy
        kirpilmis[KIRPILMAYAN] = X[KIRPILMAYAN]
        return kirpilmis

    def get_feature_names_out(self, input_features=None):
        """Sütun adlarını değiştirmeden sonraki adıma verir."""
        return input_features


def hat_kur(sayisal, kategorik):
    """Bütün temizleme adımlarını tek bir Pipeline içinde birleştirir."""
    # Sayılar: önce kırp, sonra doldur, en son ölçekle
    sayisal_adimlar = Pipeline([
        ("kirp", AykiriKirpici()),
        ("doldur", SimpleImputer(strategy="median")),
        ("olcekle", StandardScaler()),
    ])
    # Yazılar: önce doldur, sonra 0/1 sütunlarına çevir
    # handle_unknown="ignore": hiç görmediği bir marka gelirse hata vermesin
    kategorik_adimlar = Pipeline([
        ("doldur", SimpleImputer(strategy="most_frequent")),
        ("kodla", OneHotEncoder(handle_unknown="ignore", sparse_output=False, dtype=int)),
    ])
    # Hangi adımlar hangi sütunlara uygulanacak
    sutunlar = ColumnTransformer([
        ("sayisal", sayisal_adimlar, sayisal),
        ("kategorik", kategorik_adimlar, kategorik),
    ], verbose_feature_names_out=False)
    return Pipeline([("sutunlar", sutunlar)])


def olceksiz_hali(hat, tablo, sayisal):
    """Sayıları kırpar ve doldurur ama ölçeklemez, böylece fiyat dolar olarak kalır."""
    adimlar = hat["sutunlar"]["sayisal"]
    kirpilmis = adimlar["kirp"].transform(tablo[sayisal])
    return adimlar["doldur"].transform(kirpilmis)


def grafik_ciz(once, sonra, eksen_adi, baslik, dosya_adi):
    """Bir sütunun önceki ve sonraki halini alt alta iki grafik olarak kaydeder."""
    sekil, (ustteki, alttaki) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, sharey=True)
    # İki grafik aynı aralığı kullansın ki karşılaştırabilelim
    aralik = (once.min(), once.max())

    ustteki.hist(once.dropna(), bins=20, range=aralik, color="#257de0", edgecolor="white")
    ustteki.set_title(f"Önce ({once.count()} dolu değer)", loc="left", fontsize=11)

    alttaki.hist(sonra.dropna(), bins=20, range=aralik, color="#f47230", edgecolor="white")
    alttaki.set_title(f"Sonra ({sonra.count()} dolu değer)", loc="left", fontsize=11)
    alttaki.set_xlabel(eksen_adi)

    for grafik in [ustteki, alttaki]:
        grafik.set_ylabel("Araba sayısı")
        grafik.spines[["top", "right"]].set_visible(False)

    sekil.suptitle(baslik, fontsize=13)
    sekil.tight_layout()
    sekil.savefig(CIKTI_KLASORU / dosya_adi, dpi=150)
    plt.close(sekil)


def yeni_arabalar():
    """Hattı denemek için uydurduğumuz 3 araba. Yazmadığımız özellikler boş kalır."""
    return pd.DataFrame([
        # Sıradan bir araba
        {"make": "toyota", "fuel-type": "gas", "horsepower": 92, "price": 9500},
        # Beygir gücü ve fiyatı bilinmiyor
        {"make": "mazda", "fuel-type": "diesel"},
        # Çok güçlü, çok pahalı ve markası veri setinde yok
        {"make": "ferrari", "fuel-type": "gas", "horsepower": 400, "price": 90000},
    ], columns=SUTUNLAR)


def durum_ozeti(tablo):
    """Tablonun satır, sütun ve eksik sayılarını bir liste olarak verir."""
    bos = tablo.isna()
    bos_hucre = bos.sum().sum()
    eksik_orani = round(100 * bos_hucre / tablo.size, 2)
    eksik_iceren_satir = bos.any(axis=1).sum()
    return [len(tablo), len(tablo.columns), bos_hucre, f"%{eksik_orani}", eksik_iceren_satir]


def genel_tablo(ham, temiz, aykiri_once, aykiri_sonra):
    """Bütün tablonun önceki ve sonraki halini yan yana koyar."""
    return pd.DataFrame({
        "Ölçüt": ["Satır sayısı", "Sütun sayısı", "Boş hücre", "Eksik değer oranı",
                  "Eksik içeren satır", "Aykırı değer"],
        "Önce": durum_ozeti(ham) + [aykiri_once.sum().sum()],
        "Sonra": durum_ozeti(temiz) + [aykiri_sonra.sum().sum()],
    })


def sutun_tablosu(ham, hat, sayisal, aykiri_once, aykiri_sonra):
    """Her sayısal sütunun eksiğini, aykırısını, medyanını ve sınırlarını gösterir."""
    adimlar = hat["sutunlar"]["sayisal"]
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
    return pd.DataFrame({
        "Marka": yeni["make"],
        "Gelen beygir": yeni["horsepower"],
        "Temiz beygir": yeni_olceksiz["horsepower"],
        "Gelen fiyat": yeni["price"],
        "Temiz fiyat": yeni_olceksiz["price"],
    })


def md_tablo(tablo):
    """Tabloyu Markdown yazısına çevirir, boş hücreye "boş" yazar."""
    satirlar = []
    satirlar.append("| " + " | ".join(tablo.columns) + " |")
    satirlar.append("| " + " | ".join(["---"] * len(tablo.columns)) + " |")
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
    yakit = ham[aykiri_once[KIRPILMAYAN]]["fuel-type"]
    dizel = (yakit == "diesel").sum()
    benzinli = (yakit == "gas").sum()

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
    hat = hat_kur(sayisal, kategorik)
    temiz = hat.fit_transform(ham)

    # 3. Bonus: yeni arabaları aynı hatla temizle (fit yok, yeniden öğrenmesin)
    yeni = yeni_arabalar()
    yeni_temiz = hat.transform(yeni)

    # 4. Temiz tabloları kaydet (Türkçe Excel'de düzgün açılsın diye ; ve virgül kullandım)
    CIKTI_KLASORU.mkdir(exist_ok=True)
    temiz.to_csv(CIKTI_KLASORU / "temiz_veri.csv", index=False, float_format="%.4f", sep=";", decimal=",")
    yeni_temiz.to_csv(CIKTI_KLASORU / "yeni_arabalar_temiz.csv", index=False, float_format="%.4f", sep=";", decimal=",")

    # 5. Grafikleri çiz
    olceksiz = olceksiz_hali(hat, ham, sayisal)
    grafik_ciz(ham["price"], olceksiz["price"], "Fiyat (dolar)",
               "Fiyat: aykırı değerler sınıra çekildi", "dagilim_price.png")
    grafik_ciz(ham["normalized-losses"], olceksiz["normalized-losses"], "Hasar puanı (normalized-losses)",
               "Hasar puanı: boşlar medyanla dolduruldu", "dagilim_normalized_losses.png")

    # 6. Raporu yaz, özeti ekranda göster
    genel = rapor_yaz(ham, temiz, yeni, hat, sayisal)
    print(genel.to_string(index=False))
    print("Dosyalar outputs klasörüne kaydedildi.")


if __name__ == "__main__":
    main()
