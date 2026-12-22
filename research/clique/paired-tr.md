# 24 ve 54 — aynı tablolarda bileşen incelemesi

[Arşiv](methods100.json) · [600 tablonun sonuçları](paired.json) · [Lean](../../lean/Dual.lean) · [Aksiyom raporu](dual.json)

## Yöntem

İki program [önceki koşudaki](methods-tr.md) 100 eğitim örneğinde aynı 100 alt sınırı verdi. Seçilen program 24 olduğu için önceki rapor yalnızca onu doğrulama kümesinde değerlendirmişti. Bu incelemede programlar değiştirilmedi. Arşivdeki 200 örneğe aynı üreticiden iki yeni 200'lük grup eklendi. Tohumlar 24054 ve 54024. Örnekler aynı dağılımdan, 3×3 ile 5×5 arasında. Ayrık izomorfizm sınıfları oldukları varsayılmıyor. Ölçülen şey tam yaprak sayısına ulaşma, çalışma hızı değil.

Bir alt tablodaki hücre i için N(i), kendisi dahil ortak geçerli cevap paylaştığı hücre sayısıdır. A(i) bu hücreyi içeren en büyük tek cevap dikdörtgeninin alanı, C(i) geçerli cevap sayısıdır. R(f) = 1 + max f − f, maksimum o anki alt tablo üzerinde alınır.

- 24 önceliği max(R(A), R(N)).
- 54 önceliği R(C) × R(N).

Her iki program büyük öncelikten başlar. Bir hücreye verilen her birim onun tüm cevaplarının 60 birimlik bütçesinden düşer. İlk geçişte pay öncelikle orantılı ve aşağı yuvarlanır, en az bir birim istenir. Her iki geçişte mevcut en küçük kalan kapasite aşılamaz. İkinci geçiş kısıtlar elverdikçe boşluğu doldurur. Bir cevabı daha az hücreyle paylaşan hücreye öncelik vermek diğer hücrelere ayrılabilecek bütçenin daha azını riske atabilir. Bu sezgidir, evrensel üstünlük teoremi değildir.

## Sonuç

| Tam değeri yakalayan tablo sayısı | Arşiv 200 | Yeni 400 |
|---|---:|---:|
| Önceki temel sınır | 146 | 293 |
| 24 | 176 | 344 |
| 54 | 177 | 344 |
| Yalnız R(N) ile iki geçiş ve ilk ayrım | 176 | 344 |
| Yalnız R(A) | 164 | 316 |
| Yalnız R(C) | 170 | 328 |
| 24 / 54 ilk ayrım olmadan | 165 / 166 | 328 / 327 |
| 24 / 54 ikinci geçiş olmadan | 172 / 163 | 340 / 317 |
| 24 / 54 öncelik sıralaması olmadan | 167 / 179 | 328 / 340 |
| 24 / 54 ilk geçişte orantı olmadan | 168 / 169 | 334 / 334 |

Yeni örneklerde temel sınırın üstüne toplam yaprak kazanımı 24 için 89, 54 için 88. 24 ve 54, 600 örneğin 594'ünde aynı sonucu verdi. Her biri üçünde diğerinden büyüktü. Eşit önceliklerde işlem sırasını ters çevirmek 24'te dört, 54'te iki sonucu değiştirdi. 24 ile yalnız R(N) alt sınırları tek tek 600 örnekte eşleşti. Bu, iç tahsislerin aynı olduğunu göstermez. 54'te sıralamayı kaldırmak arşivde iki fazla, yeni grupta dört az tam eşleşme verdi. Bu nedenle bileşen etkileri dağılımdan bağımsız kabul edilmemeli. 60 kapasitesinin özel veya en iyi olduğu test edilmedi.

## Literatür ve özgünlük

1. [Karchmer, Kushilevitz ve Nisan, Fractional Covers and Communication Complexity, PDF s. 10](https://web.vu.lt/mif/s.jukna/Knizka/KKN95.pdf#page=10). İkili doğrusal programda az sayıda tek renkli dikdörtgene katılan girişleri önceliklendirmeyi tartışıyorlar. Burada cevap sayısı ve ortak hücre sayısı ilişkili vekil ölçülerdir. Tüm tek renkli alt dikdörtgenlerin sayısını hesaplamıyoruz. Bizde ağırlıklar negatif olamaz.
2. [Ueno, MFCS 2010, özellikle bölüm 2–3](https://www.lab2.kuis.kyoto-u.ac.jp/~kenya/MFCS2010.pdf#page=4). Dikdörtgen temelli doğrusal program sınırları ve yarı toplamsal sınır daha genel bir bağlam sunuyor. Biz tüm doğrusal programın optimumunu bulmuyoruz. Geçerli bir ağırlık dağılımı kuruyoruz.
3. [A Relation between the Protocol Partition Number and the Quasi-Additive Bound, s. 2](https://arxiv.org/pdf/1012.5130#page=2). Özyinelemeli dikdörtgen ayrımları protokol tanımında zaten yer alıyor. Bizim ilk ayrım adımımız bu yapının bir seviyesini ele alıyor. Her olası bölmede alt sınırları toplayıp en küçüğünü almak bu tanımdan çıkar.

Aramalar fractional covers, protocol partition number, monotone formula size, rectangle LP dual, greedy weighting, quasi-additive measures ve dual fitting ifadelerini kapsadı. İki tam öncelik ifadesi ile 60 birimlik iki geçişin birebir yayımlanmış karşılığını doğrulayamadım. Yöntemin ana matematiksel dayanağı ve öncelik sezgisi biliniyor. Deney, tam bileşimlerin yeni bir teorem veya literatürde ilk olduğuna kanıt sağlamıyor.

## Lean denetimi

`python scripts/search_dual.py` gözden geçirilmiş [şablonu](../../lean/Dual.lean.in) kullanır. İndüksiyon yapısını, tanımları, ara hedefleri ve izin verilen lemma kümelerini insan kurdu. Lean solve_by_elim derinliği 1–13 aralığında tarar. Derinlik 10'da dört adım birlikte kapandı. Kaynak ve aksiyom raporu yalnızca tüm beklenen bildirimler geçtiğinde yazılır.

- capacity, izinli artışların bütçeyi koruduğunu aksiyomsuz kanıtlar.
- weighted, izinli tahsislerin bölgedeki toplam kütlesinin yaprak sayısı × kapasiteyi aşmadığını gösterir. propext kullanır.
- rounded, yukarı yuvarlamanın geçerliliğini ispatlar. firstSplit, ortak cevap olmadığında her yasal ilk ayrım için iki geçerli tahsisle belgelenen ortak alt sınırın geçerliliğini gösterir. Bu iki bildirim propext, Classical.choice ve Quot.sound kullanır.

Lean modeli hücreleri, cevapları ve yasal soruları soyut alır. Python'un bu modeli doğru kurması, tam tahsis izinin Legal olması, tüm ayrımların listelenmesi ve temel sınırın doğruluğu bu Lean dosyasında kanıtlanmadı. Formüllerin deneysel başarısı ve evrensel üstünlük bu teoremlerin kapsamı dışındadır. Depo durumu PROOF_CANDIDATE.

## Tekrar

Proje kökünde Lean 4.19.0 ile `python scripts/search_dual.py`, `python scripts/paired.py` ve `python -m pytest tests/test_paired.py` çalıştırılır. Tabloların satır sırası üretim sırasıdır. Her programın değiştirilmemiş dağıtımı ayrıca yeniden hesaplanıp paket uygulamasıyla karşılaştırılır.
