# Monoton CLIQUE için yöntem seçimi

[Deney kaydı](methods100.json) · [Kod](../../pnp/methods.py) · [Denetim](../../tests/test_methods.py) · [Önceki model ve temel sınır](report-tr.md)

## Kapsam

Soru, seçilmiş klikler ve boyamalardan oluşan küçük bir tablonun bütün hücrelerini doğru yanıtlamak için kaç protokol yaprağı gerektiğidir. Bir yaprak tek bir kenarı yanıtlar. Bu sayı, aynı girdileri ayıran monoton ikili VE/VEYA formülleri için bir alt sınır verir. Burada önceki 100 yanlış koşullu iddiayı tekrarlamadan, geçerli alt sınırları sıkılaştıran sayım yöntemleri arandı. Genel devreler, asimptotik büyüme ve P ile NP arasındaki ilişki için bir çıkarım yapılmaz.

## Geçerlilik

Her hücreye negatif olmayan bir tam sayı ağırlığı ver. Herhangi bir kenarla yanıtlanabilen hücrelerin toplam ağırlığı en fazla K ise bir yaprak en fazla K ağırlık taşır. Yapraklar girdileri böldüğü için toplam ağırlık bölü K yukarı yuvarlandığında bir alt sınır elde edilir. Üç temel yöntemin her birinde K pozitiftir.

- area doğrudan ağırlık kullanır ve en büyük kenar yükünü K seçer.
- packing ortak yanıtı olmayan hücrelere birer birim verir, K = 1.
- dual her kenara 60 birim kapasite ayırır. İlk geçiş ağırlıklarla orantılı tahsis yapar. İkinci geçiş kalan uygun kapasiteyi doldurur. İki geçiş de hiçbir kenarın kapasitesini aşamaz.

Ortak yanıt yoksa ilk soru satırları veya sütunları iki boş olmayan gruba böler. Her olası ilk ayrımda iki alt sınır toplanır ve bütün ayrımların en küçüğü alınır. Bu işlem isteğe bağlıdır. Sonuç önceki temel sınırla karşılaştırılıp büyük olan korunur. Dolayısıyla önceki sınırın altına düşmemek tasarımın sonucudur.

## Motor neyi seçti?

Üç temel kuralı, ilk ayrım seçeneğini ve ifade dilini insan belirledi. Motor altı aile arasında eğitimdeki toplam kazancı ve denenme sayısını kullanarak seçim yaptı. İfade dili hücreye ait cevap sayısı, en küçük ve en büyük cevap dikdörtgenleri, ortak cevap paylaşan hücrelerin sayısı, satır ve sütun cevap sayıları üzerinde çalışır. Eksi işareti, yerel maksimum + 1 − değer dönüşümüdür. Toplam, çarpım, minimum, maksimum ve 1 + mutlak fark işlemleriyle yeni ifadeler kurulur. Her ailenin en iyi dört ifadesinden alt ifadeler yeniden kullanılabilir. Bu, sınırlandırılmış yöntem sentezidir. Akademik özgünlük değerlendirilmedi.

Tohum 913740. Önceki 40 farklı tanık ve 60 yeni örnek eğitim kümesini oluşturdu. 100 farklı program eğitimde 66 farklı sonuç dizisi verdi. Deneme sayıları area 10, ayrımlı area 11, packing 16, ayrımlı packing 18, dual 24, ayrımlı dual 21. 24 ve 54 toplam 19 yapraklık eğitim farkının 14'ünü kapattı. İlk en yüksek skoru alan 24, değerlendirme tabloları üretilmeden seçildi. Bu yöntem ilk ayrımı kullanır, en büyük dikdörtgen büyüklüğünün ve ortak cevap paylaşan hücre sayısının ters yönlü dönüşümlerinin maksimumuna göre dual tahsis yapar.

## Ayrı değerlendirme

200 örnek 3×3 ile 5×5 boyutları arasında. Eski yöntem 146, seçilen yöntem 176 tabloda tam değeri verdi. 31 tabloda bir, altı tabloda iki yaprak kazancı var. Toplam fark 67'den 24'e düştü. Örneğin birinci tabloda temel sınır 4, seçilen alt sınır ve kayıtlı protokol 6. Bu sonuçlarda bütün girdiler üzerinde genelleme garantisi yoktur. Karşılaştırma çalışma hızını ölçmez.

Seçim sonrasında aynı tablolarda yapılan bileşen kontrolünde 24'ün ağırlıkları ilk ayrım olmadan 165, ilk ayrımlı dual doğrudan cevap sayısıyla 147, ilk ayrımlı area doğrudan cevap sayısıyla 146 tam sonuç verdi. Bu kontroller seçim için kullanılmadı.

## Tekrar

- `pnp clique-methods --replay` arşivdeki tüm kayıtları karşılaştırır.
- `python -m pytest tests/test_methods.py` ağırlık kapasitelerini, iki yönlü ilk ayrımları ve üst sınır ağaçlarını denetler. Lean doğrulaması yapılmadı.
- `pnp clique-methods --count 100` yeni bir koşu açar. Önceki program kimlikleri .pnp/novelty.sqlite içinde tutulur. Yeni koşu içinde seçim puanları yeniden öğrenilir. Arşiv değişmez.
