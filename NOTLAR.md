# Notlar

## Ne denedim

İlk önce Palmer Penguins veri setine baktık. İçinde penguenlerin ölçüleri var ama IQR ile bakınca hiç aykırı değer çıkmadı. Konuda aykırı değer de istendiği için onu bıraktık, UCI'daki Automobile veri setine geçtik. Onda 59 boş hücre var, marka ve yakıt türü gibi yazılı sütunlar var, aykırı değer de çok.

## Ne yanlış gitti, nasıl düzelttim

Sorunların çoğu kodu çalıştırıp test ederken çıktı.

Dosyada boş yerlere "?" yazmışlar. Program bunu boş saymadı ve eksik sayısını 0 buldu. Fiyat ve beygir gücü gibi 6 sayısal sütunu da yazı sandı. Dosyayı okurken `na_values="?"` ekleyince düzeldi.

Adımların sırası da yanlıştı. Önce boşları doldurunca `hasar_puani` sütununa 41 kere aynı sayı yazılıyor, sınırlar daralıyor ve aykırı sayısı 1'den 8'e çıkıyordu. Sırayı değiştirdik, şimdi önce kırpıyoruz sonra dolduruyoruz.

En tuhafı aykırı sayısının 97 yerine 98 çıkmasıydı. `uzunluk` sütununun alt sınırı 141.1, en kısa araba da tam 141.1. Bilgisayar sınırı 141.10000000000002 hesapladığı için o arabayı da aykırı saymış. Sınırları `round(6)` ile yuvarlayınca 97 oldu.

`sikistirma_orani` sütununda 28 aykırı değer çıktı ama onları kırpmadık. 20 tanesi dizel araba ve dizelde bu oran zaten yüksek oluyor, kırpsaydık doğru sayıları bozacaktık.

## Zorlandığım yerler

Temiz tabloyu Excel'de ilk açtığımda hiçbir şey anlamadım, ilk arabanın fiyatında 13495 yerine 0.12 gibi bir sayı yazıyordu. Ölçekleme yüzündenmiş. 0 ortalama demek, eksi olanlar ortalamanın altında kalıyor.

`fit` ile `transform` farkını da ilk seferde anlamadım. Aklımda şöyle kaldı: `fit` tablodan öğreniyor, `transform` öğrendiğini uyguluyor. Yeni 3 arabada sadece `transform` çağırdık, çünkü sınırların eski 205 arabadan gelmesi lazım.
