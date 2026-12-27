# Veri Temizleme Hattı (Pipeline)

Hazırlayan: Ahmet Eren Yalçın

## Problem

Gerçek veriler çoğu zaman olduğu gibi kullanılamaz. Bu projedeki araba tablosunda boş hücreler, aşırı uç değerler, yazıyla girilmiş sütunlar ve ölçeği birbirinden çok farklı sayılar var. Bir makine öğrenmesi modeli bu tabloyla düzgün çalışamaz.

Proje bu dört sorunu tek bir scikit-learn `Pipeline` ile çözer. Ham tablo hattın bir ucundan girer, modele hazır tablo diğer ucundan çıkar.

## Veri kaynağı

- **Veri seti:** Automobile, UCI Machine Learning Repository
- **Bağlantı:** https://archive.ics.uci.edu/dataset/10/automobile
- **Erişim tarihi:** 25 Aralık 2026
- **Boyut:** 205 araba, 26 sütun (16 sayısal, 10 kategorik). UCI sayfasında 25 özellik yazar, 26. sütun hedef olarak ayrılan `risk_notu` (symboling)
- **Lisans:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Kaynak gösterimi:** Schlimmer, J. (1985). Automobile [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5B01C

Veri seti hesap açmadan indirilebilir ve kişi verisi içermez.

Dosyada başlık satırı yok, sütunlara Türkçe adlar verdik. Değerler değişmedi (`gas`, `diesel` gibi). UCI sayfasındaki karşılıkları:

| Projede | UCI'da | Projede | UCI'da |
|---|---|---|---|
| `risk_notu` | symboling | `yakit` | fuel-type |
| `hasar_puani` | normalized-losses | `besleme` | aspiration |
| `marka` | make | `kapi_sayisi` | num-of-doors |
| `uzunluk` | length | `kasa_tipi` | body-style |
| `genislik` | width | `cekis` | drive-wheels |
| `yukseklik` | height | `motor_yeri` | engine-location |
| `dingil_mesafesi` | wheel-base | `motor_tipi` | engine-type |
| `agirlik` | curb-weight | `silindir_sayisi` | num-of-cylinders |
| `motor_hacmi` | engine-size | `yakit_sistemi` | fuel-system |
| `silindir_capi` | bore | `piston_kursu` | stroke |
| `sikistirma_orani` | compression-ratio | `beygir` | horsepower |
| `devir` | peak-rpm | `fiyat` | price |
| `sehir_ici_mpg` | city-mpg | `sehir_disi_mpg` | highway-mpg |

## Çalıştırma

Python 3.12 veya üstü gerekir (3.15.2 ile denendi).

```
pip install -r requirements.txt
python temizleme_hatti.py
```

Program bütün çıktıları `outputs/` klasörüne yazar. `data/` klasörü yoksa veriyi UCI adresinden kendisi okur.

## Akış şeması

![Akış şeması](docs/akis_semasi.png)

## Adımlar ve nedenleri

| Adım | Ne yapıyor? | Neden gerekli? |
|---|---|---|
| Aykırı değerleri kırpma | IQR yöntemiyle alt ve üst sınır bulur, sınırı aşan değeri sınıra çeker | Birkaç uç değer ortalamayı ve ölçeklemeyi bozar. Satır silmediğimiz için araba kaybetmeyiz |
| Eksik değer doldurma | Sayısal sütunda medyanı, kategorik sütunda en sık geçen değeri yazar | Çoğu model boş hücreyle çalışmaz. Medyan, ortalamaya göre uç değerlerden daha az etkilenir |
| Kategorik kodlama | Her seçenek için 0/1 sütunu açar (one-hot) | Model yazıyla hesap yapamaz. Markalara 1, 2, 3 diye numara verseydik olmayan bir sıralama uydurmuş olurduk |
| Ölçekleme | Her sayısal sütunun ortalamasını 0, standart sapmasını 1 yapar | Ağırlık 2500, sıkıştırma oranı 10 civarında. Ölçeklemezsek birçok model büyük sayıyı daha önemli sanır |

**Neden önce kırpma, sonra doldurma?** Önce doldursaydık aynı medyan değeri bir sütuna onlarca kez eklenirdi. Dağılım yapay olarak daralır, normal değerler de aykırı görünürdü.

**Neden `sikistirma_orani` kırpılmıyor?** Bu sütundaki 28 aykırı arabanın 20'si dizel. Dizel motorlarda yüksek sıkıştırma oranı normaldir, yani bu arabalar hata değil, ayrı bir gruptur. Sınırı sayıca fazla olan benzinli arabalar belirliyor. Kırpsaydık dizellerin oranı 10.6'ya iner, iki motor türü arasındaki büyük fark kaybolurdu. Bu yüzden sütunun tamamını olduğu gibi bıraktık, kalan 8 benzinli araba da kırpılmadı.

## Sonuçlar

| Ölçüt | Önce | Sonra |
|---|---|---|
| Satır sayısı | 205 | 205 |
| Sütun sayısı | 26 | 76 |
| Boş hücre | 59 | 0 |
| Eksik değer oranı | %1.11 | %0.0 |
| Eksik içeren satır | 46 | 0 |
| Aykırı değer | 97 | 28 |

Sütun sayısı arttı, çünkü 10 kategorik sütun 60 tane 0/1 sütununa dönüştü. Kalan 28 aykırı değerin hepsi bilerek kırpmadığımız `sikistirma_orani` sütununda.

![Fiyat dağılımı](outputs/dagilim_price.png)

Sınırın üstündeki 14 arabanın fiyatı 29587.5 dolara çekildi.

![Hasar puanı dağılımı](outputs/dagilim_normalized_losses.png)

41 boş hücreye aynı medyan (115) yazıldığı için ortada yüksek bir çubuk oluştu.

Sütun sütun ayrıntılar: [önce/sonra raporu](outputs/once_sonra_raporu.md)

## Bonus: yeni gelen veri

Aynı hat, uydurulmuş 3 yeni arabaya uygulandı. Hat yeniden eğitilmedi, sadece `transform` çağrıldı. Arabaların birkaç özelliği yazıldı, kalanlar boş bırakıldı ve onları da hat doldurdu.

| Araba | Beygir gücü | Fiyat |
|---|---|---|
| Toyota (sıradan) | 92 → 92 | 9500 → 9500 |
| Mazda (bilgisi eksik) | boş → 95 | boş → 10295 |
| Ferrari (uç değerli, veri setinde olmayan marka) | 400 → 185 | 90000 → 29587.5 |

## Sınırlılıklar

1. **Kırpma gerçek bilgiyi de değiştirebilir.** 69 hücre sınıra çekildi. Pahalı arabaların fiyatı büyük ihtimalle doğruydu, ama kırpınca aralarındaki fark kayboldu.
2. **Medyanla doldurma dağılımı bozar.** `hasar_puani` sütununun beşte biri (205 hücrenin 41'i) aynı sayıyla dolduruldu.
3. **Veri küçük ve eski.** 205 araba var ve bilgiler 1985 yılından. Sonuçlar bugünün arabalarına genellenemez.
4. **Her sütuna tek başına bakılıyor.** IQR yöntemi sütunlar arasındaki ilişkiyi görmez. Tek tek normal ama birlikte tuhaf olan değerleri yakalayamaz.
5. **Hat bütün veriden öğrendi.** Bu projede model eğitilmedi. Model eklenirse önce tahmin edilecek sütun ayrılmalı, veri eğitim ve test diye bölünmeli, hat sadece eğitim verisiyle `fit` edilmeli.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `temizleme_hatti.py` | Bütün kod |
| `data/imports-85.data` | Ham veri |
| `outputs/temiz_veri.csv` | Temizlenmiş, modele hazır tablo |
| `outputs/once_sonra_raporu.md` | Kodun ürettiği önce/sonra raporu |
| `outputs/dagilim_price.png`, `outputs/dagilim_normalized_losses.png` | Dağılım grafikleri |
| `outputs/yeni_arabalar_temiz.csv` | Bonus: yeni arabaların temizlenmiş hali |
| `docs/akis_semasi.png` | Akış şeması |
| `docs/proje_raporu.pdf` | Proje raporu |
| `NOTLAR.md` | Ne denedim, ne yanlış gitti, nasıl düzelttim |

`outputs/` içindeki CSV'ler Türkçe Excel'de çift tıklayınca düzgün açılır: sütunlar `;` ile, ondalıklar virgülle ayrılır. pandas ile okumak için:

```python
pd.read_csv("outputs/temiz_veri.csv", sep=";", decimal=",")
```
