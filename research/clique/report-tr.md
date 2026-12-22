# CLIQUE için 100 alt sınır denemesi

[İlk kayıt](run100.json) · [Ek kontrol](audit.json) · [Üretici](../../pnp/clique_study.py) · [Protokol denetimi](../../pnp/clique_game.py)

## Kapsam

Bu mod yalnızca CLIQUE için monoton ikili VE/VEYA formüllerinin yaprak sayısıyla ilgili iddiaları üretir. Diğer modlar korunur. n tepeden k tanesini seçen satır, yalnızca bu k tepe arasındaki kenarları içeren pozitif girdidir. Sütun, aynı rengi alan tepeler arasındaki kenarların silindiği en çok k−1 renkli negatif girdidir. Hücrede izin verilen cevaplar satırın içerdiği ve sütunun içermediği kenarlardır.

Her doğru monoton formül bir protokol verir. Kökten başlayarak VEYA düğümünde pozitif girdide doğru bir çocuk, VE düğümünde negatif girdide yanlış bir çocuk seçilir. Ayrım korunur. Yaprak geçerli bir kenar belirtir. Böylece herhangi bir alt tablonun en az protokol yaprağı sayısı L, tam monoton formülün yaprak sayısına alt sınır verir. [Karchmer–Wigderson arka planı](https://www.cs.toronto.edu/~toni/Courses/CommComplexity/Lectures/lecture7.pdf#page=2). Burada maliyet derinlik değil yaprak sayısıdır. Bu çalışma olumsuzlama içeren formüllere, paylaşımlı genel devrelere veya tüm polinom zamanlı hesaplamalara alt sınır vermez. Alt tablodaki küçük bir protokol tam CLIQUE için üst sınır da vermez.

## Aday dili ve denetim

Her kenarın geçerli olduğu hücreler bir dikdörtgendir. Aynı dikdörtgenler birleştirilir ve bir diğerinde içerilenler çıkarılır. Bu güvenlidir çünkü her alt etiket onu kapsayan bir etiketle değiştirilebilir. Tek bir kalan etikete sahip hücreler bu etiketleri zorlar. Zorunlu etiket sayısı F olsun. Hiçbir zorunlu etiketin erişemediği U hücre ve bunlardan tek etiketin kapsayabildiği en büyük sayı M ise base = F + ⌈U/M⌉. U sıfırsa ek terim sıfırdır. Bir yaprak tek cevap verdiği için L ≥ base.

Her aday iki istatistik karşılaştırması birlikte doğru olduğunda L ≥ base + 1 der. conditions_lt içindeki her [a,b], a < b anlamındadır. row/col istatistikleri bir satırda/sütunda görülebilen farklı etiket sayıları üzerindedir. Types farklı satır veya sütun sayısı, Spread en büyük ve en küçük arasındaki farktır. fullRows/fullCols tek bir etiketle örtülebilen satır ve sütunları sayar. ambiguous birden çok seçeneği olan hücreleri, choices bir hücredeki en yüksek seçenek sayısını, residual U değerini, forced F değerini, overlap hücre başına ilk etiket dışındaki seçeneklerin toplamını, area en büyük etiket dikdörtgeninin alanını verir.

Tohum 91373. Eğitim 100 sıkı ve 100 iyileştirilebilir örnekten dengeli seçildi. Her koşul tek başına eğitimde başarısız olmalı. Birlikte en az üç örnekte uygulanmalı ve ihlal vermemeli. Aynı eğitim örüntüleri tekilleştirildi. 412 aday arasından istatistik çeşitliliği ve kapsam kullanılarak 100 tanesi test öncesinde sabitlendi. Bu sayısal tekilleştirme yayın özgünlüğü veya mantıksal bağımsızlık kanıtı değildir.

Bir tabloda tüm hücrelerin ortak cevabı varsa tek yaprak yeterlidir. Aksi halde iki tarafın olası ikili bölmeleri taranır ve alt maliyetler toplanır. Sadece küçük tablolar denenir. Her karşı örnek için ayrıca protokol ağacı denetlenir. [0,altküme,sol,sağ] satır, 1 sütun ayrımıdır. ["edge",x,y] tüm kalan hücrelerde geçerli olmalıdır. Her iddiayı çürütmek için tanığın verdiği üst sınır yeterlidir.

## Sonuç ve tekrar

800 doğrulama örneğinde 91 çürütme, en az beş uygun örnekte geçen 2 ve yeterli kapsamı olmayan 7 aday vardı. Kalan dokuzuna yönelik 12.000 ek örnekte tamamı çürüdü. Bu ek havuzda her aday için ilk tanıktan sonra yeni ihlaller sayılmadı. 100 iddia için 40 farklı girdi tanığı var. Örneğin 93'te colTypes=5 < rowMin=7 ve forced=2 < rowSpread=4. base=5. Altı yaprak iddiasını beş yapraklı protokol çürütüyor. Son durum için audit.json önceliklidir.

- `pnp clique-study --replay` ilk koşuyu arşivle karşılaştırır.
- `python -m pnp.clique_audit` arşivdeki dokuz adayı yeniden denetler.
- `python -m pytest tests/test_clique_study.py` tanıkları ve iki koşunun tekrarını sınar.
- `pnp clique-study --count 100` sonraki yeni koşuyu başlatır. SQLite geçmişi ve arşivdeki tanıklar kullanılır. Yeterli yeni aday yoksa tekrarlarla doldurulmaz. latest.json son koşuya ayrılmıştır.
