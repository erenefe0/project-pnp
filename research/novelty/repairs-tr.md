# İkinci 100 deneme — karşı örnekten türetme

[Önceki deney](report-tr.md) · [100 kayıt](repairs100.json) · [Üretici](../../pnp/repairs.py) · [Kural karşılaştırma](../../pnp/structure.py)

Depo kökünde proje ortamıyla `python -m pnp.repairs` sabit tohumlu deneyi tekrarlar. Yerel .pnp/novelty.sqlite içinde repairs tablosuna ve bu dizinde repairs100.json dosyasına yazar. Aynı kimlik ikinci kez sayılmaz. `python -m pytest tests/test_repairs.py` ilk tanığın giderildiğini ve yeni tanıklardaki gap değerini altküme sayımıyla kontrol eder.

## Yöntem

Her önceki iddianın sağ tarafını ifade ağacına çevir. Önceki tanıklardaki ihlalleri gidermek için ya uygulanabilirliği sınırla ya da sağ tarafa iç içe toplam, çarpım, maksimum veya ikinci dereceden bir düzeltme ekle. 411 atlas grafı, yedi eski ilk tanık ve 120 üretilmiş örnekte aynı davranış gösteren adayları ayıkla. Kapsam içinde en az 60 pozitif gap örneği ve en az bir örnekte sıkılaştırılmış üst sınırdan daha küçük değer iste. Bunlar yalnızca örnek filtresidir.

Sıkılaştırılmış karşılaştırma sınırı single + peak × (live − bad). Tek elemanlı katkıları tam olarak say. Geriye live − bad pozitif katkı kalır ve her biri peak değerini geçmez. Tanımlar önceki rapordadır.

## Teorem kayıtları

- SV07, [Sagan ve Vatter, Önerme 1.7(2)](https://arxiv.org/pdf/math/0505048#page=5). Burada 07 bir kayıt kodudur. Yaprak kenarında m(G) = m(G − N[l]) + m(G − N[s]). Karşılaştırmada eşitliğin üst sınır yönü kullanılır.
- STW1, [Shi, Tu ve Wang, Lemma 1](https://arxiv.org/pdf/2412.15950#page=3). Bağlantılı graf için m(G) ≤ 3^ν(G). Daha sıkı özel durum karşılaştırmaya alınmadı.
- SV07+STW2 ve refined, ilk bağıntı ve [indüklenmiş altgraf monotonluğu, Lemma 2](https://arxiv.org/pdf/2412.15950#page=5) kullanılarak projede türetilen iki sınır. Doğrudan makalelerden alınmadılar.

Kaynaklar elle kodlandı. Genel PDF okuma yok. Motor önkoşulları kontrol eder, gap üst sınırını m(G) üst sınırına dönüştürür ve Z3 ile iki sağ tarafın sırasını sınar. Soyut tam sayı modelinde 400 karşılaştırma da unresolved kaldı. Bu sonuç özgünlük göstermez. Ayrıca gerçek graf örneklerinde sağ taraflar değerlendirilir. order_examples içindeki üçlü sırasıyla graf indeksi, aday sağ tarafı ve referans sağ tarafıdır. Karşılıklı sıralama değişimi SV07 ve türetilmiş iki sınır için 100'er, STW1 için 22 adayda görüldü. Bir adayın daha küçük değer vermesi yanlış bir sınırı iyileştirme yapmaz.

## Sonuç

100 ayrı ebeveynden 92 ifade düzeltmesi ve 8 koşullu önerme seçildi. İlk 620 örnekte 99 aday çürüdü. İlk aşamadan sonra tasarlanan sekiz ek graf aynı adaylar üzerinde denendi. Bunlar kör test değildir. 42 dahil tüm adaylarda karşı örnek bulundu. İkinci aşama yeni 100 iterasyon sayılmaz.

42 için k ≥ 1 destek bir klik oluştursun. Her birine bir özel yaprak bağla. Bir üçgen ekle, tek bir köşesini bütün desteklerle birleştir. Desteklerde bağımsız çift yoktur. Çekirdek üçgen olduğundan önerilen sağ taraf 3 × (2^1 − 1) = 3. Boş olmayan bağımsız destek seçimleri k tekilden ibarettir. Her seçimden sonra üçgenin bir kenarı kalır ve izole tepeler sayımı değiştirmez. Her katkı 2 − 1 = 1 olduğundan gap = k. Böylece k ≥ 4 için önerme yanlıştır. Bu aileye ilişkin çıkarım elle yapıldı. Özgünlük veya Lean ispatı iddiası yoktur.
