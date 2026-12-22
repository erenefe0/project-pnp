# 50 adayın incelenmesi

[Kayıt ve puanlar](triage50.json) · [Parametreler](adaptive-tr.md) · [Arama çıktısı](DistanceSearch.lean)

Buradaki numaralar adaptif koşuya aittir. Basit, bağlantılı, sonlu ve en az üç tepeli graflar ele alındı. Önem ve zorluk 0 (çürütüldü), 1 (doğrudan yerel gözlem), 2 (kısa sayım veya dönüşüm), 3 (birden fazla yerel istatistiği birleştiren eşleme) olarak kodlandı. Önem bu deney içindeki inceleme önceliğidir. Puanları ve grupları insan belirledi. Betik karşı örnekleri sınar ve grupları kayıtlara uygular. Bunlar literatürden öğrenilmiş puanlar değildir.

## Altı yanlış önerme

47, 51, 60 ve 71 için yüksekliği 4 olan tam ikili ağaçta 16 yaprak varken önerilen üst sınırlar sırasıyla 12, 12, 9, 9. 64 için yükseklik 3 iken 8 > 7. Sabit dereceli bu ailede yaprak sayısı sınırsız büyür.

83 için iki eş 11 tepeli parçayı bir köprüyle birleştirdik. Altı kesme tepesi olmasına rağmen uzaklığı iki olan farklı tepelerin sayısıyla merkezli açık üçlü sayısının mutlak farkları toplamı 4. Birden çok yol aynı uçta bitebilir. 57 ile fark burada görülür. [Tanık kenarları](triage50.json) kayıt içinde. 83 için köklü parça yerel arama ile bulundu, kayıtlı tanık bağımsız biçimde tekrar denetlendi.

## 42 kısa çıkarım

Aşağıda W(x) komşuları arasındaki eksik kenar sayısı, B(x) birinci ve ikinci uzaklık katmanları arasındaki kenar sayısı, Dᵢ(x) tam i uzaklıktaki tepe sayısıdır. C(x) bir komşuyla en çok paylaşılan komşu sayısı, F(x) komşularla mutlak derece farkları toplamıdır.

- 6, 13, 21, 23, 27, 29, 36, 39, 43, 48. C(x) tek kenardan geçen üçgenleri sayar. Minimum almak değeri büyütmez. Negatif olmayan dizide açıklık en büyük terimi geçmez.
- 2, 11, 20, 22, 44, 59, 85, 86. Kesme tepesinin komşuluk grafı kopuktur. En büyük bileşenin boyutu k ise C ≤ k−1 ve W ≥ k çünkü bu bileşenle dışındaki tek bir komşu arasında bile k eksik kenar vardır. Her kesme tepesi ilgili sağ tarafa en az bir katkı yapar.
- 3, 25, 35, 45. Derece en az iki ise ya üçgen ya açık üçlü vardır. Yaprak merkez olamaz. Yarıçap da yaprak olmayan tepe sayısını geçmez. Bir yaprak varsa onun komşusunun her hedefe en kısa yolunda son tepe hariç tüm tepeler yaprak değildir. Yaprak yoksa sonuç açıktır.
- 16, 28, 38, 46, 84. Her tepede derece pozitif ve C < derece. Evrensel olmayan tepede B pozitif. Evrensel tepede C sıfırsa graf yıldızdır. Bu son istisnada B veya C pozitif olan n−1 yaprak merkezi, köprüleri ve yaprakları saymaya yeter. Köprüler orman oluşturur.
- 30, 40, 50. B ve D₂ tam olarak evrensel olmayan tepelerde pozitiftir. Köprü varsa en fazla bir evrensel tepe vardır, çünkü iki evrensel tepe varsa her kenar bir üçgendendir.
- 31, 52, 62, 70, 76, 81, 82. Her yaprakta W = C = 0, B = D₂ = F ≥ 1.
- 80. Bir desteğin k yaprağı varsa F ≥ k ve W ≥ 1. Destekler üzerinden topla.
- 57. Her açık üçlü iki uçta B'ye birer kez katkı yapar. Dolayısıyla ∑|B−W| ≥ ∑W ve her kesme tepesinde W ≥ 1.
- 95 ve 96. Her x için D₂(x) ≤ B(x) ≤ derece(x) D₂(x).
- 94. xy kenarında a komşu y'nin x'in kapalı komşuluğu dışındaki komşu sayısı, b ise x'in y'nin kapalı komşuluğu dışındaki komşu sayısı olsun. x sabitken ∑a = B, ∑b = 2W, ∑|a−b| = F. Böylece |B−F| ≤ 2W. x'in komşuları arasındaki her eksik kenar, uzaklığı iki olan ayrı bir sırasız çifttir. Bu yüzden 2W(x) ≤ ∑D₂.

## 98 ve 100 için kaynak karşılaştırması

Aranan terimler arasında Wiener polarity index, Zagreb indices, induced P3/P4, open wedges, distance layers, common neighbors, paths of length three ve graphlet orbit equations yer aldı. Bu tarama öncelik kanıtı değildir.

**98.** ∑W ≥ maxₓ(B(x)+D₃(x)). Sabit x için katman 1–2 kenarı bir ucu x olan bir açık üçlü verir. Üçüncü katmandaki her tepeye giden seçili en kısa yolun son üç tepesi x'i içermeyen ayrı bir açık üçlü verir. Aslında uzaklığı en az üç olan her tepe için aynı işlem geçerli. En uzak uç o tepeyi belirler. Bu daha güçlü çıkarım elle yapıldı. Birebir yayın eşleşmesi doğrulanamadı. Katman sayımı kısa olduğundan özgünlük iddiası zayıf.

**100.** ∑D₃ ≤ ∑ B W. Sol taraf Wiener polarite indeksinin iki katıdır. [M. Liu ve B. Liu, Teorem 2.1 ve ispatı](https://match.pmf.kg.ac.rs/electronic_versions/Match66/n1/match66n1_293-304.pdf#page=3) uzaklığı üç olan çiftleri orta kenar üzerinden sayar. Onların çarpanları d(x)−1 ve d(y)−1. Üçgenlerin olmadığı durumda aşağıdaki ilk üst sınır onların sayımına döner. [Wiener Polarity Index and Its Generalization](https://cfc.nankai.edu.cn/_upload/article/files/df/40/efc64af04e259f995bd362023756/597fc583-40ed-464e-a208-39cba8f3a0dc.pdf) özellikle sabit derece dizili ağaçlar üzerindeki uç değerleri inceler. Bunlar 100'ün birebir metni olarak gösterilmemiştir.

Yönlü xy kenarı için a(x,y) = |N(x) ∖ N[y]| olsun. En kısa üç adımlı yolun uçları orta kenarın ortak komşusu olamaz. Dolayısıyla ∑D₃ ≤ ∑₍ₓ,ᵧ₎ a(x,y)a(y,x) ≤ ∑ₓ W(x)B(x). İkinci adımda a(x,y) ≤ W(x) ve ∑ᵧ a(y,x) = B(x) kullanılır. Bu uyarlama ilk ara sınırı doğrudan makaleye atfetmez. 100 için güçlü bir yenilik iddiasında bulunmuyoruz.

## Lean kapsamı

`python scripts/triage.py` kaynak özetini doğrular ve iki ispatın son tekillik adımını çıkarıp dört taktik dizisi dener. Seçilen kod yeniden derlenir. Ana eşlemeler ve yardımcı lemmalar elle yazılmıştır. [Şablon](../../lean/Distance.lean) ve [üretilen sürüm](DistanceSearch.lean) standart Lean 4.19.0 ile ek aksiyomsuz kabul edildi.

bound98 sabit kök için sınır kenarları ve uzaklığı üç olan tepelerin ayrık birleşimini açık üçlü yuvalarına yerleştirir. bound100 sıralı uzaklık üç çiftlerini, aynı merkezde bir açık üçlü ve bir sınır kenarı seçimine yerleştirir. Fin m girişleri farklı olmalı ve Fin n yuvaları gereken seçimleri kapsamalıdır. Bunlar teoremlerde açık varsayımlardır. Fin listelerinin sayılarının Python toplamlarına eşitliği veya NetworkX uygulaması Lean'de doğrulanmadı. Ana hipotezler PROOF_CANDIDATE olarak tutulmalıdır. Öncelik ve P ile NP ilişkisi hakkında sonuç çıkarılmadı.
