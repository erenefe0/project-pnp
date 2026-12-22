# 63 grafik eşitsizliğinin incelenmesi

`python scripts/proof_study.py` ilk deneyin tablosunu okur. [Sonuçlar](followup.json) her adayın numarasını, formülünü, Z3 bağımlılıklarını ve varsa somut grafı içerir. İlk deney kaydı değişmez. Hiçbir yeni sonuç otomatik olarak Lean onaylı sayılmaz.

## Bilinen sonuçlarla ilişkiler

**8.** D, maksimal bağımsız kümelerin sayısına eşittir. Yaprak komşusu olan k düğümün indüklediği H grafını ve her birinden bir yaprağı seçelim. Bağlı graf en az dört düğümlü olduğundan seçilen yapraklar destek düğümlerinden ayrıdır. İndüklenen graf H ⊙ K₁ olur. [Ortiz ve Villanueva, Teorem 4.1](https://mc.sbm.org.br/wp-content/uploads/sites/9/sites/9/2022/01/Article-06-vol-48.pdf#page=6) uyarınca bunun maksimal bağımsız kümelerinin sayısı H'nin tüm bağımsız kümelerinin sayısıdır. Boş küme ve tekiller en az k+1 verir. Her maksimal bağımsız küme ana grafa genişletilebilir ve başlangıçtaki alt grafla kesişimi değişmez. Böylece D ≥ k+1. Makalede aynı cümleyi bulmak gerekmiyor, sonuç bilinen formülden çıkıyor. Önceki [Lean ispatı](../../lean/GraphDNF.lean) ayrı bir türetimdir.

**1.** [Dainiak, bölüm 2](https://www.dainiak.com/research/thesis-en.pdf#page=40) çapı sabit graflardaki daha güçlü sınırı inceliyor. Çapı d olan graf d+1 düğümlü indüklenmiş yol içerir. Yolun maksimal bağımsız küme sayıları ilk üç pozitif boyutta 1,2,2 ve sonra a(t)=a(t−2)+a(t−3) olur. İlk düğüm ya seçilir ya da ikinci düğüm seçilmek zorundadır. İlk vakalar ve tümevarımla a(t) ≥ t−1. Dolayısıyla D ≥ d.

## Genel çürütme

**3, 12, 30, 33, 38, 59, 62, 65, 67, 96, 100.** [Bova ve Slivovsky, bölüm 4](https://doi.org/10.1007/s00224-016-9715-z) tarafından kullanılan sınırlı dereceli genişleyici graf ailesi ve eşleşme argümanını dengeli kesite uyguluyoruz. Her yarım kesiti doğrusal sayıda kenar geçer. Bir kenar seçip uçlarına veya komşularına değen kenarları silmek sabit derecede sabit sayıda kenar siler. Böylece doğrusal boyutta indüklenmiş çapraz eşleşme kalır. Ön uçların her alt kümesini sıfır, diğer ön değişkenleri bir yapalım. Farklı seçimler, eşleşmedeki bir karşı ucu sıfır ve diğer son değişkenleri bir yaparak ayrılır. W bu nedenle üstel büyür. P ≥ W. İlgili üst sınırların kalan tarafı en fazla polinom büyür, çünkü L ≤ n ve graf ölçüleri polinomla sınırlıdır. Bu çıkarım makaledeki yöntemin burada uygulanmasıdır. Lean denetimi yoktur.

## Koşullu ispat adayları

Z3 yalnızca aşağıdaki matematiksel öncüllerden aritmetik sonucu çıkarır. Bir karşı modelin bulunamaması tek başına graf teoremi değildir.

* **31 ve 60.** Boş olmayan öz ön ek ile kalan kısım arasında bir kenar vardır. Tüm ön değişkenler birken ve bir sınır düğümü sıfırken iki farklı, sıfır olmayan artık fonksiyon oluşur. Ön ek iç kenar içerirse sabit yanlış da oluşur. İç kenar yoksa farklı komşuluklu iki ön düğüm üçüncü bir fonksiyon verir. Dolayısıyla iki durumlu öz katmanların sayısı en çok open olur. Kök ve iki çıktı dahil toplama B ≥ 3n − open verir. Aynı açık komşuluğu paylaşan düğümler ortak bir komşunun derecesini aşamaz. Böylece 31 de çıkar.
* **48.** En büyük kapalı ikiz sınıfı tekilse 8'i kullan. Aksi halde bu sınıf bir kliktir ve yaprak komşusu olamaz. Tüm seçili yapraklarla birlikte klikten bir düğüm seçerek closed farklı maksimal bağımsız kümeye genişlet. Her destek düğümü için kendi yaprağı dışındaki seçili yapraklarla o düğümü seçip genişlet. Yaprakların üyeliği bu ikinci grubu ayırt eder. Böylece D ≥ closed + support.
* **49 ve 95.** Bir tepe örtüsü dışındaki düğümler bağımsızdır. Maksimal bağımsız kümenin örtüyle kesişimi kalan üyeleri belirler. O halde L her örtünün boyutuyla üstten sınırlıdır. En yüksek dereceli düğüm ve ona değmeyen her kenardan bir uç seçmek 49'u verir. Yaprak olmayan düğümler 95 için örtüdür.

## Kapsam

79, 86 ve 93 için somut tanıklar JSON içindedir. Kalan 42 madde OPEN olarak listelenmiştir. Bu etiket yalnızca bu incelemenin sonuçsuz kaldığını belirtir. Tarama aile bazında maksimal bağımsız kümeler, yapraklar, çap, kesme düğümleri, ikizler, tepe örtüleri ve grafik CNF'lerinin OBDD genişliği terimlerini kullandı. [İkizsiz graflar çalışması](https://www.combinatorics.org/ojs/index.php/eljc/article/view/v31i4p71) gibi komşu sonuçların varsayımları bütün graflara taşınmadı. Her eşitsizliğin tüm eşdeğer yazımları taranmadı. Beş adayın da özgünlüğü belirsizdir.
