# Önce/Sonra Raporu

Bu dosyayı `temizleme_hatti.py` üretir, sayılar elle yazılmamıştır.

## Genel durum

| Ölçüt | Önce | Sonra |
| --- | --- | --- |
| Satır sayısı | 205 | 205 |
| Sütun sayısı | 26 | 76 |
| Boş hücre | 59 | 0 |
| Eksik değer oranı | %1.11 | %0.0 |
| Eksik içeren satır | 46 | 0 |
| Aykırı değer | 97 | 28 |

Bilerek kırpılmayan sütunlar: sikistirma_orani. Temizlikten sonra aykırı değer sadece bunlarda kalabilir.

`sikistirma_orani` sütunundaki aykırı arabaların yakıt türü: diesel 20, gas 8.

## Sayısal sütunlar

| Sütun | Eksik | Medyan (boşlara yazılan) | Aykırı (önce) | Aykırı (sonra) | Alt sınır | Üst sınır |
| --- | --- | --- | --- | --- | --- | --- |
| hasar_puani | 41 | 115.0 | 1 | 0 | 10.0 | 234.0 |
| dingil_mesafesi | 0 | 97.0 | 3 | 0 | 82.65 | 114.25 |
| genislik | 0 | 65.5 | 8 | 0 | 59.9 | 71.1 |
| motor_hacmi | 0 | 120.0 | 10 | 0 | 31.0 | 207.0 |
| silindir_capi | 4 | 3.31 | 0 | 0 | 2.49 | 4.25 |
| piston_kursu | 4 | 3.29 | 20 | 0 | 2.66 | 3.86 |
| sikistirma_orani | 0 | 9.0 | 28 | 28 | 7.4 | 10.6 |
| beygir | 2 | 95.0 | 6 | 0 | 1.0 | 185.0 |
| devir | 2 | 5200.0 | 2 | 0 | 3750.0 | 6550.0 |
| sehir_ici_mpg | 0 | 24.0 | 2 | 0 | 2.5 | 46.5 |
| sehir_disi_mpg | 0 | 30.0 | 3 | 0 | 11.5 | 47.5 |
| fiyat | 4 | 10295.0 | 14 | 0 | -5312.5 | 29587.5 |

## Dağılım grafikleri

![Fiyat dağılımı](dagilim_price.png)

![Hasar puanı dağılımı](dagilim_normalized_losses.png)

## Bonus: aynı hat yeni arabalarda

Arabalar uydurmadır. Hat yeniden eğitilmedi, sadece `transform` çağrıldı.

| Marka | Gelen beygir | Temiz beygir | Gelen fiyat | Temiz fiyat |
| --- | --- | --- | --- | --- |
| toyota | 92.0 | 92.0 | 9500.0 | 9500.0 |
| mazda | boş | 95.0 | boş | 10295.0 |
| ferrari | 400.0 | 185.0 | 90000.0 | 29587.5 |
