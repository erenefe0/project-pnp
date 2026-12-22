# Beş hipotezin Lean denetimi ve literatür incelemesi

19 Aralık 2026 · [Bağımsız Lean dosyası](Five.lean) · [Denetim çıktısı](five.json) · [Önceki inceleme](inceleme.md)

İlk deneyin durumları korunuyor. Beş yeni bildirim Lean 4.19.0 çekirdeğinden ek aksiyom olmadan geçti. İspat stratejileri elle kuruldu. Her bildirimde bir ara adım çıkarılarak yerel taktik aramasıyla yeniden üretiliyor. Bu, açık uçlu otonom teorem keşfi veya Python kodunun biçimsel doğrulaması anlamına gelmiyor.

## 48 · D ≥ closed + support

**Lean kapsamı.** Bağlı, simetrik, döngüsüz ve en az üç düğümlü bir grafın kenar formülünü temsil eden her n terimli DNF için, k farklı yaprak komşusu sahibi ve aynı kapalı komşuluğa sahip q farklı düğüm verildiğinde k + q ≤ n. Negatif literaller serbest. En büyük sınıfı ve tüm destek düğümlerini seçmek deneydeki eşitsizliği verir.

**Neden geçerli?** q ≤ 1 durumunda 8 yeterli. Aksi halde sınıf bir kliktir. Bu sınıftan bir düğümün yaprak komşusu olsaydı, o yaprak tüm sınıfa komşu olmak ya da iki düğümlü izole bir bileşende kalmak zorunda olurdu. Her destek düğümünden bir yaprak seçelim. Sıfır yapılan düğümleri iki yolla seçebiliriz.

1. Bütün seçili yaprakları ve klikten bir düğümü sıfırla. Bu q atama verir.
2. Bir destek düğümünü ve diğer desteklerin seçili yapraklarını sıfırla. Bu k atama verir.

Diğer bitler bir. Her atama kenar formülünü sağlar. İki farklı atamayı karşılayan bir DNF terimi, bu atamaların ortak birlerinde de doğru kalırdı. Oysa bu kesişim bir klik kenarını veya bir yaprak kenarını örtmez. Dolayısıyla k + q terim gerekir.

**Özgünlük.** [Ortiz ve Villanueva, Teorem 4.1](https://mc.sbm.org.br/wp-content/uploads/sites/9/sites/9/2022/01/Article-06-vol-48.pdf#page=6) korona graflarındaki maksimal bağımsız kümeleri sayıyor. Bu, 8 için yeterli, 48'deki ek klik katkısını doğrudan vermiyor. [İkizsiz graflardaki minimum sayıyla ilgili çalışma](https://www.combinatorics.org/ojs/index.php/eljc/article/view/v31i4p71) farklı varsayımlar kullanıyor. Taranan kaynaklarda aynı toplamsal ifadeyi bulamadım. Ancak yukarıdaki argüman q ≥ 2 iken yaprak komşusu olmayan herhangi bir kliğe de uygulanır. Tam formülün yayımlanmış olup olmadığı açık.

## 60 ve 31 · B + open ≥ 3n ve B + Δ ≥ 3n

**Model.** n değişkenli tam katmanlı sabit sıralı bir programda kök ve iki çıktı sayılır. Erken çıkış yoktur. Lean kodunda n, matematikteki değişken sayısının bir eksiğidir. Her boş olmayan öz ön ek için Cut yapısı, bir kesen kenar ve farklı ön ek düğümleri ister. Ayrıca tüm bitler birken, bir veya iki ön bit sıfırken ve bir son bit sıfırlanırken doğru karar veren durum gözlemlerini ister. Bağlı bir grafın doğru çalışan programında bunlar kenar formülünün anlamından gelir. Programdan Cut nesnelerinin otomatik üretilmesi Lean ispatına dahil değildir.

**İspat.** Kesen kenar en az iki durumu zorlar. Ön ek iç kenar içerirse iki ucunu sıfırlamak üçüncü, sürekli reddeden durumu verir. İç kenar yoksa ön ek düğümlerinin bütün komşuları dışarıdadır. İki düğümün açık komşulukları farklıysa, farklılığı gösteren son biti sıfırlamak durumları ayırır. İki durumlu katmanın ön eki bu yüzden tek bir açık ikiz sınıfına sığar. Böyle katman sayısı en çok open olur. Kök ve iki çıktı ile toplam en az 3n − open olur. Her açık ikiz sınıfının ortak komşusu olduğundan open ≤ Δ, bu da 31'i verir.

**Özgünlük.** [Razgon, IPEC 2021, Tanım 4 ve Lemma 6](https://drops.dagstuhl.de/storage/00lipics/lipics-vol214-ipec2021/LIPIcs.IPEC.2021.25/LIPIcs.IPEC.2021.25.pdf#page=4) tamamlanabilir atamalardan gelen farklı artık fonksiyonların sayısını bağımsız kümelerin dış komşuluk izleriyle eşliyor. İç kenar varsa bizim modelde ayrıca sabit yanlış durumu var. İz lemmasına bu düzeltmeyi eklemek yukarıdaki iki durum ölçütünü veriyor. [Bova ve Slivovsky](https://doi.org/10.1007/s00224-016-9715-z) farklı alt fonksiyonlarla OBDD alt sınırlarını inceliyor. Tam 3n − open ifadesine rastlamadım. Bilinen iz argümanının kısa bir sonucu olduğundan yöntem özgünlüğü iddia etmiyorum. 31 daha zayıf.

## 49 ve 95 · Tepe örtüsüyle kodlama

Her minimal örtünün, sabit bir tepe örtüsü üzerindeki bitleri onu belirler. İki minimal örtü bu bitlerde uyuşuyorsa kesişimleri her kenarı örter. Minimal olmaları nedeniyle eşittirler. t elemanlık bir örtü için en çok 2^t minimal örtü vardır. Bu kodlama Lean'de doğrudan ispatlandı.

* **49.** Derecesi Δ olan düğümü seçip ona değmeyen m − Δ kenarın her birinden bir uç listele. Lean, bu uzunlukta ve bu kenarları örten liste verildiğinde D ≤ 2^(m − Δ + 1) sınırını doğruluyor. Listeyi grafın kenarlarından çıkarma işlemi dışarıda.
* **95.** Yaprak olmayan düğümleri listele. Bağlı ve en az üç düğümlü bir grafta iki yaprak bitişik olamaz. Lean, listenin dışındaki her düğümün en fazla bir komşusu olması koşulundan örtü özelliğini ve D ≤ 2^t sınırını çıkarıyor. Listeyi tekrarsız seçince t = n − leaf.

Her iki bildirimde D için farklı minimal örtülerden herhangi bir sonlu aile kullanılabilir. Tümünü almak ve L = ⌈log₂ D⌉ dönüşümü dışarıdaki matematiksel yorumdur. [İkizsiz graflar makalesindeki](https://uu.diva-portal.org/smash/get/diva2%3A1926761/FULLTEXT01.pdf) klik ve bağımsız küme ayrımında aynı belirlenme fikri görülüyor. [Yaprak sayısı sabit ağaçlarla ilgili yayın](https://www.sciencedirect.com/science/article/pii/S0166218X2200083X) ağaçlarla sınırlı. 49 ve 95 için aynı yazımı bulamasam da ikisini ayrı yöntemsel yenilik saymak için gerekçe yok.

## Tarama ve tekrar

Arama terimleri maximal independent sets, minimal vertex covers, support vertices, pendant edges, closed twins, corona, clique, neighborhood traces, subterm width, monotone 2-CNF, complete OBDD ve QOBDD idi. Açık metinler, arama dizini alıntıları ve yayın özetleri incelendi. Tam metni bulunamayan yayınlar ve farklı terminolojiler nedeniyle bir öncelik belgesi değildir.

Proje kökünde `python scripts/check_five.py` çalıştırılır. Betik sabit kaynak özetlerini denetler ve yalnızca incelenmiş taktikleri kullanır. Bir taktik başarısız olursa gözden geçirilmiş adımı korur ve bunu kaydeder. `lean research/bounds/Five.lean` bağımsız denetimi çalıştırır.
