# İlk Hafta — Renk Takibi, Maskeleme ve Kontur ile Kutu Çizimi

Bu çalışma, bir **JPG**, **PNG** veya **WebP** görüntüsünü OpenCV ile okuyup **BGR** renk uzayından **HSV** renk uzayına dönüştürür; seçilen renk (`kirmizi`, `mavi`, `yesil`, `sari`) için maske üretir, maskedeki harici konturlardan alanı `500` piksel kare ve üzeri olanların en büyüğüne `cv2.boundingRect` ile kutu ve merkez noktası çizer, maskeyi ve işaretli sonucu ayrı PNG dosyaları olarak kaydeder.

## Klasör İçeriği

- `renk_takibi.py`: Görüntüyü okur, BGR → HSV dönüşümünü yapar, `--renk` seçeneğine göre maskeyi oluşturur, harici konturları (`>= 500 px²`) filtreleyip en büyüğünü kutular ve çıktıları `ciktilar/` klasörüne kaydeder.
- `requirements.txt`: Proje bağımlılıkları (`opencv-python`, `numpy`).
- `ornek_kirmizi_kutu.png`: Kırmızı kutu ile test etmek için örnek görsel.
- `ornek_kirmizisiz.png`: Kırmızı renk içermeyen görselle test etmek için örnek görsel.
- `ornek_renkler.jpg`: İlk haftanın renkli stüdyo örnek fotoğrafı.
- `ciktilar/`: Üretilen maske (`*_maske.png`) ve işaretli sonuç (`*_sonuc.png`) dosyaları.
- `README.md`: Kurulum ve çalıştırma talimatları.

## Kurulum (Sanal Ortam ile)

`first_week` klasörü içinde Python sanal ortamı oluşturup bağımlılıkları yüklemek için:

```powershell
cd first_week
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Örnek Fotoğraflarla Çalıştırma

Renkli stüdyo fotoğrafında her renk seçeneğiyle çalıştırmak için:

```powershell
.\.venv\Scripts\python.exe renk_takibi.py ornek_renkler.jpg --renk kirmizi
.\.venv\Scripts\python.exe renk_takibi.py ornek_renkler.jpg --renk mavi
.\.venv\Scripts\python.exe renk_takibi.py ornek_renkler.jpg --renk yesil
.\.venv\Scripts\python.exe renk_takibi.py ornek_renkler.jpg --renk sari
```

Kırmızı kutu içeren test görseliyle çalıştırmak için:

```powershell
.\.venv\Scripts\python.exe renk_takibi.py ornek_kirmizi_kutu.png --renk kirmizi
```

Kırmızı içermeyen test görseliyle çalıştırmak için:

```powershell
.\.venv\Scripts\python.exe renk_takibi.py ornek_kirmizisiz.png --renk kirmizi
```

Açılan pencereleri kapatmak için herhangi bir tuşa basabilirsiniz. İsterseniz pencerelerin belirli bir süre sonra otomatik kapanması için `--bekle <milisaniye>` parametresi verebilirsiniz (örneğin `--bekle 2000`).

## Renk Aralıkları ve Tek Sınır Değişikliği Karşılaştırması

- `kirmizi`: `H: 0–10` ve `170–179`, `S: 100–255`, `V: 60–255` (iki aralık `cv2.bitwise_or` ile birleştirilir).
- `mavi`: `H: 100–130`, `S: 95–255`, `V: 55–255`.
- `yesil`: `H: 35–80`, `S: 70–255`, `V: 35–255`.
- `sari`: Başlangıç `H: 19–35`, güncellenmiş `H: 19–28`, `S: 95–255`, `V: 55–255`.
- **Tek sınır değişikliği (`sari` üst H sınırı `35` → `28`):** `ornek_renkler.jpg` üzerinde başlangıç aralığıyla (`H: 19–35`) sarı maske `37.984` piksel ve `52` kontur (bunların `2` tanesi `>= 500 px²`, biri yeşil misket limonu bölgesinde) üretiyordu. Yalnızca sarı üst `H` eşiği `28` yapıldığında toplam kontur `22`'ye, `>= 500 px²` kontur sayısı `1`'e düştü; sarı limonun en büyük kontur alanı (`28.057,0 px²`) ve kutusu `(327, 397, 227x172)` bozulmadan korundu.
- **Seçilen renk veya uygun kontur yoksa:** Alanı `>= 500 px²` kontur bulunmazsa `sonuc` görüntüsüne kutu ve merkez nokta çizilmez (fotoğraf kutusuz kalır); renk hiç yoksa maske penceresi ve kaydedilen maske **tamamen siyah** (`0`) olur.

## Test Sonuçları

- `ornek_renkler.jpg --renk kirmizi`: `36.389 / 995.328` piksel, en büyük kontur alanı `38.372,0 px²`, kutu `(80, 346, 220x239)`, merkez `(190, 465)`.
- `ornek_renkler.jpg --renk mavi`: `40.413 / 995.328` piksel, en büyük kontur alanı `37.599,5 px²`, kutu `(810, 305, 209x274)`, merkez `(914, 442)`.
- `ornek_renkler.jpg --renk yesil`: `16.201 / 995.328` piksel, en büyük kontur alanı `15.181,0 px²`, kutu `(594, 411, 174x125)`, merkez `(681, 473)`.
- `ornek_renkler.jpg --renk sari`: `28.574 / 995.328` piksel, en büyük kontur alanı `28.057,0 px²`, kutu `(327, 397, 227x172)`, merkez `(440, 483)`.
- `ornek_kirmizi_kutu.png --renk kirmizi`: `72.541 / 480.000` piksel, en büyük kontur alanı `72.000,0 px²`, kutu `(250, 180, 301x241)`, merkez `(400, 300)`.
- `ornek_kirmizisiz.png --renk kirmizi`: `0 / 480.000` piksel, maske tamamen siyah, uygun kontur olmadığı için fotoğraf kutusuz bırakıldı.

## OpenCV'de H (Ton) Kanalı Neden 0–179 Aralığındadır?

Standart HSV renk çemberinde ton (Hue) açısı `0°–360°` arasındadır. OpenCV, görüntüyü 8-bit işaretsiz tam sayı (`uint8`, `0–255`) olarak sakladığı için `360` değeri tek bayta sığmaz. Bu nedenle OpenCV, ton açısını ikiye bölerek **0–179** aralığında tutar (yani her `1` birimlik H artışı renk çemberinde `2°` dönüşe karşılık gelir).
