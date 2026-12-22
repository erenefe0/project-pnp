# 48 sonrası 100 hipotez

[Kayıtlar](run100.json) · [OpenAlex sorguları ve künyeler](openalex.json) · [Önceki eşitlik](../bounds/equality-tr.md)

Bağlantılı, basit, en az üç tepeli ve yapraklı graflar için önceki alt sınırın **fazlası** incelendi. S destekler, H = G − S, C yaprakları da silinmiş H. gap = m(G) − m(H) − i(G[S]) + 1. Bir bağımsız boş olmayan A ⊆ S için katkı m(H − N(A)) − 1. Önceki formüle göre gap bu katkıların toplamı.

Tek elemanlı katkıların toplamı single, en büyüğü peak, pozitif olanlarının sayısı bad. Tüm pozitif katkıların sayısı live. Her pozitif katkı en az 1. A büyüdükçe kalan graf indüklenmiş altgraf olduğundan katkı artmaz. Bu yüzden single + live − bad ≤ gap ≤ live × peak. Eğitim örneklerinde bu sınırları hiçbir noktada iyileştirmeyen yönler elendi. Bu sayısal filtre mantıksal eşdeğerlik testi değildir.

## Koşu

411 yapraklı atlas grafında iki özellikli 5.220 yönlü ifade tarandı. 4.397 eğitim karşı örneği, 383 alt ve 277 üst sınırda iyileşme göstermeyen ifade, 40 aynı değer dizisi ve 2 dejenere aday elendi. Kalan 121 adaydan özellik ve eşitlik örüntüsü çeşitliliği gözetilerek 100 seçildi. Tamamı üst sınırdı. Ön denemeden sonra özellikler ve doğrulama tohumu değiştirildi. Tohum 48773. Doğrulama havuzunda 900 üretilen örnek ile 33 yol, yıldız ve yel değirmeni türevi var. Her hipotez ilk ihlalde durur.

100 adayın tamamı çürütüldü. Yedi farklı ilk tanık kaydedildi. 17 indeksli graf 63 adayı eledi. 52. aday gap ≤ choices + disjoint iddiasıydı. choices = i(G[S]) − 1 ve disjoint = 2 üzeri C'nin maksimum eşleme boyutu eksi 1. Örnek 477 için 13 ≤ 11 yanlış. Tanık kenarları JSON içinde. Bağımsız altküme sayımı tanıklardaki gap değerlerini doğruladı. Sağ taraflar aynı özellik koduyla yeniden hesaplandı.

## Literatür taramasının sınırı

OpenAlex'te 12 konu sorgusu, 411 kayıt ve OpenAlex kimliğine göre 251 farklı çalışma. Başlık ve özet dizinindeki sınırlı terimlerle her adaya en çok dört kaynak bağlandı. 79 adayda konu gruplarının tümüyle, 21 adayda bir kısmıyla sözcük örtüşmesi bulundu. Bunlar teorem eşleşmesi değildir. Tam metin okunmadı. Özgünlük doğrulanmadı. Terim önceliği, bilinen iki sınır ve sayısal tekilleştirme dışında otomatik matematiksel öncelik denetimi yoktur.

## Tekrar

- `python -m pnp.novelty --replay` arşivle karşılaştırır, veritabanını değiştirmez.
- `python -m pnp.novelty --online --count 10` OpenAlex taramasını yeniler. Çevrimdışı kullanım için --online seçeneğini kaldırın. Ağ kapalıyken arşiv kullanılır. Veritabanı .pnp/novelty.sqlite, son rapor latest.json. Yeni çalışma geçmişte çürütülen tanıkları eğitime ekler. Arama alanı tükenirse eski iddiaları yeni diye sunmaz. Arşivlenmiş ilk çalışmanın yeniden üretimi için NetworkX 3.7 kullanıldı.
