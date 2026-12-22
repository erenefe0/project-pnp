# 48 için tam sayım ve eşitlik

Sonlu, basit, bağlantılı ve en az üç tepeli G üzerinde S yaprak komşularının kümesi, H = G − S olsun. m maksimal bağımsız kümeleri, i tüm bağımsız kümeleri sayar. Boş graf için ikisi de 1. [Önceki nottaki](48-tr.md) graf formülünün minimum DNF terim sayısı D = m(G).

## Tam sayım

A, S içinde bağımsız bir küme olsun. N(A) komşularının birleşimidir. R(A) = H − N(A) yazalım.

**D = ∑₍A bağımsız, A ⊆ S₎ m(R(A)).**

M maksimal bağımsızsa A = M ∩ S ve T = M − S alınır. T, R(A) içinde bağımsızdır. Orada eklenebilecek bir tepe M'ye de eklenebileceği için maksimaldir. Ters yönde R(A)'nın her maksimal bağımsız kümesi T için A ∪ T bağımsızdır. A dışında kalan her destek düğümünün yaprağı R(A) içinde izoledir ve T'ye zorunlu girer. Böylece seçilmeyen destekler, N(A) ve R(A) içindeki seçilmeyen tepeler birer seçili komşuya sahiptir. Birleşim maksimaldir. İki işlem birbirinin tersidir.

## Eşitlik ancak ve ancak

Boş A terimi m(H). Dolayısıyla D − m(H) − i(G[S]) + 1 tam olarak boş olmayan A'lar için m(R(A)) − 1 toplamıdır. Her terim negatife düşmez. Bir grafın tek maksimal bağımsız kümesi olması kenarsızlığına denktir. Kenar varsa iki ucu ayrı ayrı maksimal kümelere genişler ve aynı kümede olamaz.

**D = m(H) + i(G[S]) − 1 ancak ve ancak her s ∈ S için N(s) ∩ V(H), H'nin bir tepe örtüsüyse geçerlidir.** Gereklilik A = {s} seçiminden gelir. Yeterlilik her boş olmayan A için R(A)'nın R({s}) içinde kalmasından gelir, burada s ∈ A. Dolayısıyla test için tüm bağımsız kümeleri saymak gerekmez. Bu ölçüt daha zayıf ilk 48 eşitsizliğinde eşitlik garantisi vermez.

## Aileler

- Yapraksız bağlantılı graflarda S boştur. Eşitlik özdeştir. Çevrimler ve en az üç tepeli tam graflar buna dahildir.
- H kenarsızsa eşitlik vardır. Yıldızlar, çift yıldızlar ve en az iki tepeli bağlantılı bir grafın her tepesine en az bir yaprak eklenerek elde edilen graflar örnektir.
- Pₙ yollarında n ≥ 3 için tam olarak n ≤ 6 olduğunda eşitlik vardır. P₃ ile P₅ arasında H kenarsızdır. P₆ için tek kalan kenarı iki destek de örter. n ≥ 7 için 2 numaralı destek 4–5 kenarını örtmez (numaralar 1'den başlar).
- Ağaçlarda H kenarsız değilse eşitlik için H'de tam bir kenar bulunmalı ve her destek o kenarın bir ucuna komşu olmalıdır. Gerçekten H'nin kenarlı bir bileşeninde her destek en fazla bir tepeye bağlanabilir, aksi halde çevrim oluşur. Bu tepe tüm kenarları örtmelidir. İki veya daha çok kenarlı bileşen bu yüzden merkezine tüm desteklerin bağlandığı bir yıldız olurdu. Uçları G'de yaprak olacağından merkez S'de olurdu, çelişki. Tek kenarlı bileşenin iki ucunun da G'de yaprak olmaması için iki ayrı destek gerekir. İki ayrı tek kenarlı bileşen de aynı iki destek arasında iki ayrı yol vererek çevrim oluşturur. Yeterlilik doğrudan ölçütten gelir.

## Deney ve sınırlar

`python scripts/equality.py` ile [kayıt](equality.json) üretilir. NetworkX atlasında 3–6 tepeli 141 graf aday seçiminde, 7 tepeli 853 graf son kontrolde kullanıldı. Destek içeren 411 grafın 226'sı eşitlik, 185'i sıkı eşitsizlik verdi. Diğer 583 graf özdeşlik durumudur. İlk sıkı örnek atlas 36, bir üçgene ucundan eklenmiş iki kenarlı yol. Fark 1.

Motor bölünecek tepe sınıfını, bağımsızlık türünü ve kalandan hangi tepelerin silineceğini arar. İki yönlü eşlemeyi doğrudan sayılan kümelerle karşılaştırır. Z3 seçilen eşleme için iki ters örnek sorgusuna da unsat verdi. Eşitlik ölçütü için ayrıca kapsam ve kalan graf özelliği seçilir. Dil ve arama sırası elle tasarlandı. Tekil küme ve kenarsızlık seçenekleri geliştirici tarafından sağlandı. Bu nedenle kör keşif deneyi değildir. Genel sayım ve ailelerin yukarıdaki ispatı elle yazıldı. Z3 kontrolü bu metnin tamamını kapsamaz. Sonraki Lean denetiminin kapsamı aşağıdadır.

## Lean 4.19.0 denetimi ve yayın önceliği

[Lean kaynağı](../../lean/Fibers.lean) için depo kökünde `python scripts/check_fibers.py` çalıştırılır. Denetleyici içeriğin SHA-256 değerini, çıkış kodunu ve üç aksiyom bildirimini kontrol eder. Motorun önceki deneyde seçtiği parçalamayı kullandım. Genel ispatı elle kurdum. Lean taktikleri yerel hedefleri çözüyor.

- Fibers.formula, maksimal bağımsız kümelerin sayısını kalan graflardaki sayıların toplamına eşitler. Fibers.equalFiber iki yöndeki dönüşümlerin sayımı koruduğunu gösterir.
- Fibers.equality alt sınırı ve eşitliğin gerekli ve yeterli koşulunu birlikte verir. Fibers.single kenarsızlık ile maksimal bağımsız kümenin tekliğini bağlar. Eşitlikten yerel ölçüte geçerken tek elemanlı bağımsız kümeler yeterlidir.
- UniverseV sonlu tepe listesinin bütün tepeleri, tekrarsız altküme listesinin de tüm altkümeleri içerdiğine dair kanıt taşır. Bu listelerin belirli bir program tarafından üretildiği varsayılmaz. E simetriktir. Eşitlik için ayrıca döngüsüzlük gerekir. Her seçilen desteğin S dışında özel bir yaprağı bulunmalıdır. Fibers.supportLeaves bağlantılı, en az üç tepeli durumda doğal destek kümesi için bu son özelliği aksiyomsuz çıkarır.
- İki ana teorem propext, Classical.choice ve Quot.sound kullanır. Lean kabul etti, depo politikası uyarınca etiket PROOF_CANDIDATE. DNF minimumuyla bağlantı, yol ve ağaç sınıflandırmaları bu dosyanın dışındadır.

### Kaynak karşılaştırması

1. [Sagan ve Vatter, Önerme 1.7(2), s. 5](https://arxiv.org/pdf/math/0505048#page=5). Yaprak l ve destek s için iki tepeli kliğe uygulayınca m(G) = m(G − N[l]) + m(G − N[s]) elde edilir. İlk dalda l seçilir ve s dışlanır. İkinci dalda s seçilir ve komşuları dışlanır. Sırası gelen, hâlâ mevcut her desteğin özel yaprağı da kalır. Daha önce silinen destekler seçilmiş bir desteğin komşusudur. Sabit bir sırada her bağımsız A tam bir dal belirler. S dışında kalan fazladan silinmiş yapraklar H − N(A) içinde izoledir ve sayıyı değiştirmez. Dolayısıyla tam toplam bilinen özyinelemenin açılımıdır.
2. [Biermann, Francisco, Hà ve Van Tuyl, Teorem 4.6 ve ispatı, s. 10](https://arxiv.org/pdf/1209.3008#page=10). Her desteğin bir özel yaprağını kaldırıp geriye kalan grafı taban alırsak kısmi yaprak ekleme modeline geçeriz. Aynı bağımsız altkümeler ve komşuluk silmeleri ortaya çıkar. Burada incelenen özellik tepe ayrıştırılabilirliğidir. Sayım eşitliği bu teoremin ifadesi değildir.
3. [Shi, Tu ve Wang, Lemma 2](https://arxiv.org/pdf/2412.15950#page=5) indüklenmiş altgraf için monotonluk verir. Bu tek başına parçaların tam sayımını vermez. [Yaprak sayısı sabit ağaçlar çalışmasının özeti](https://www.sciencedirect.com/science/article/pii/S0166218X2200083X) sabit tepe ve yaprak sayılarında uç değerleri inceler. Bu karşılaştırma yalnızca erişilen özetle sınırlıdır.

Arama terimleri arasında maximal independent sets, m-recursion, endblock, supported vertices, pendant vertex, partial whiskering, minimal vertex covers, facets ve lower bound equality yer aldı. Tam toplamın aynı gösterimle basıldığını veya eşitlik ölçütünün aynen yayımlandığını doğrulayamadım. Sayım eski bir kuraldan çıkar. Yerel ölçüt de toplamın her pozitif teriminin alt sınırına ulaşmasına ve tek elemanlı seçimlere dayanır. İkisinin de ilk kez burada bulunduğunu ileri sürmek için yeterli kanıt yoktur.
