# Konu değiştiren motor — 100 deneme

[İlk kayıt](adaptive100.json) · [Ek kontrol](audit100.json) · [Motor](../../pnp/adaptive.py)

Önceki 200 çürütme nedeniyle gap üst sınırı yönü başlangıçta kapatıldı. Konu bir hedef ve eşitsizlik yönüdür. Seçim, başarılı denemelerin düzeltilmiş oranına az denenmiş yönlere öncelik veren bir terim ekler. Art arda altı çürütme yönü kapatır. Bu sayı bir mühendislik tercihidir. Aday tükenmesi ayrı kaydedilir. Konu seçimi daha önce aynı test havuzunda alınan sonuçlara uyarlanır. Başarı oranı bağımsız istatistiksel güven ölçüsü değildir.

## İfade dili

Sonlu basit bağlantılı, en az üç tepeli yönsüz graflarda her tepe için degree derece, two ve three tam iki ve üç uzaklıktaki tepelerin sayısıdır. boundary komşulardan kapalı komşuluk dışına giden kenar sayısı, wedges komşular arasındaki eksik kenar sayısı, gradient komşularla mutlak derece farkları toplamı, common ise bir komşuyla paylaşılan en yüksek ortak komşu sayısıdır.

[Toplama işlemi, ikili işlem, a, b] her tepede a ve b'ye ikili işlemi uygular ve sonuçları graf genelinde birleştirir. abs mutlak fark, range en büyük ile en küçük arasındaki fark, distinct farklı değer sayısı, positive pozitif değerli tepe sayısıdır. Örneğin 6. aday üçgen sayısının bir kenardaki en yüksek ortak komşu sayısından küçük olmadığını söyler. Bu doğrudan tanımdan çıkar. Bu nedenle deneyden geçen 50 adayın tümü akademik keşif olarak yorumlanamaz.

141 eğitim grafında aynı değer dizisini veren parametreler tekilleştirildi. İlk denetimde 853 yedi tepeli atlas grafı ve 220 ek örnek kullanıldı. 87. adımda başlangıç havuzu tükendi. İlk 87 kayıt birebir yeniden üretilerek koşu 100'e uzatıldı. Motor yerel ölçülerin toplamlarını ve farklı değer sayılarını yeni hedefler yaptı. Aynı temel ölçüyü sağ tarafta kullanmadı. Eşikler ve üretim dili elle tanımlıdır. Alan graf teorisiyle sınırlıdır.

## Sonuç

100 iddia, 82 farklı parametre ifadesi, 23 hedef-yön çifti, 89 konu geçişi. Merkez sayısı, çap ve yarıçap alt sınırları başarısızlık serisi nedeniyle kapandı. İlk denetimde 42 çürütme, 58 deneysel destek var. Ek denetimde 8–13 tepeli izomorfik olmayan 2263 ağaç ve 256 yapılandırılmış örnek kullanıldı. 37, 42, 56, 58, 61, 72, 75 ve 93 numaralı iddialar da çürütüldü. Son durumda 50 çürütme ve 50 deneysel destek var. Ek kayıt ilk kayda göre önceliklidir. Bu turda Lean veya yayın önceliği kontrolü yapılmadı.

## Yeniden üretim

Proje kökünde NetworkX 3.7 ile `python -m pnp.adaptive --replay` ilk kayıtla karşılaştırır. `python -m pnp.adaptive_audit` ek denetimi yeniden oluşturur. `python -m pnp.adaptive --count 10` arşiv ve yerel SQLite geçmişiyle yeni aramayı başlatır. Üst sınır 100, havuz tükenirse daha az sonuç dönebilir. Yeni çalışmanın çıktısı adaptive-latest.json dosyasındadır. Arşivlenmiş deneylerin tanıkları sonraki eğitim kümesine eklenir.
