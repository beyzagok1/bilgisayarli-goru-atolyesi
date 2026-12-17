from pathlib import Path
import argparse
import sys

import cv2
import numpy as np

DESTEKLENEN_UZANTILAR = {".jpg", ".jpeg", ".png", ".webp"}

RENK_ARALIKLARI = {
    "kirmizi": [
        (np.array([0, 100, 60], dtype=np.uint8), np.array([10, 255, 255], dtype=np.uint8)),
        (np.array([170, 100, 60], dtype=np.uint8), np.array([179, 255, 255], dtype=np.uint8)),
    ],
    "mavi": [
        (np.array([100, 95, 55], dtype=np.uint8), np.array([130, 255, 255], dtype=np.uint8)),
    ],
    "yesil": [
        (np.array([35, 70, 35], dtype=np.uint8), np.array([80, 255, 255], dtype=np.uint8)),
    ],
    "sari": [
        (np.array([19, 95, 55], dtype=np.uint8), np.array([28, 255, 255], dtype=np.uint8)),
    ],
}


def renk_adini_normallestir(renk: str) -> str:
    ceviri = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return renk.strip().translate(ceviri).lower()


def argumanlari_cozumle() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Görüntüyü BGR'den HSV'ye çevirir, seçilen renk için maske oluşturur ve gösterir."
    )
    parser.add_argument(
        "dosya_yolu",
        nargs="?",
        help="JPG, PNG veya WebP formatındaki görüntü dosyasının yolu",
    )
    parser.add_argument(
        "--renk",
        default="kirmizi",
        help="Maskelenecek renk: kirmizi, mavi, yesil veya sari (varsayılan: kirmizi)",
    )
    parser.add_argument(
        "--bekle",
        type=int,
        default=0,
        help="Pencerelerin açık kalma süresi (milisaniye; 0 = tuşa basılana kadar bekler)",
    )
    return parser.parse_args()


def goruntu_oku(yol: Path) -> np.ndarray:
    if not yol.is_file():
        raise FileNotFoundError(f"Hata: '{yol}' dosyası bulunamadı veya bir dosya değil.")

    if yol.suffix.lower() not in DESTEKLENEN_UZANTILAR:
        raise ValueError(
            f"Hata: '{yol.suffix}' uzantısı desteklenmiyor. "
            "Lütfen JPG, PNG veya WebP uzantılı bir dosya verin."
        )

    try:
        bayt_verisi = np.fromfile(str(yol), dtype=np.uint8)
    except OSError as hata:
        raise OSError(f"Hata: '{yol}' dosyası diskten okunamadı ({hata}).") from hata

    if bayt_verisi.size == 0:
        raise ValueError(f"Hata: '{yol}' dosyası boş olduğu için görüntü okunamadı.")

    goruntu = cv2.imdecode(bayt_verisi, cv2.IMREAD_COLOR)
    if goruntu is None:
        raise ValueError(
            f"Hata: '{yol}' geçerli bir JPG, PNG veya WebP görüntüsü olarak çözümlenemedi."
        )
    return goruntu


def goruntu_kaydet(yol: Path, goruntu: np.ndarray) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    basarili, tampon = cv2.imencode(".png", goruntu)
    if not basarili:
        raise ValueError(f"Hata: '{yol}' dosyası PNG olarak kodlanamadı.")
    tampon.tofile(str(yol))


def main() -> int:
    args = argumanlari_cozumle()
    if not args.dosya_yolu:
        print("Hata: Lütfen bir görüntü dosya yolu belirtin.", file=sys.stderr)
        print("Örnek kullanım: python renk_takibi.py ornek_renkler.jpg --renk mavi", file=sys.stderr)
        return 1

    renk_adi = renk_adini_normallestir(args.renk)
    if renk_adi not in RENK_ARALIKLARI:
        desteklenen = ", ".join(RENK_ARALIKLARI.keys())
        print(
            f"Hata: '{args.renk}' geçerli bir renk seçeneği değil. "
            f"Desteklenen renkler: {desteklenen}.",
            file=sys.stderr,
        )
        return 1

    yol = Path(args.dosya_yolu)
    try:
        bgr_goruntu = goruntu_oku(yol)
    except (FileNotFoundError, ValueError, OSError) as hata:
        print(hata, file=sys.stderr)
        return 1

    hsv_goruntu = cv2.cvtColor(bgr_goruntu, cv2.COLOR_BGR2HSV)

    # H kanalını çıkar
    h = hsv_goruntu[:, :, 0]

    # H kanalını 0-255 aralığına dönüştür
    h_goruntu = (h.astype(np.float32) * 255 / 179).astype(np.uint8)

    araliklar = RENK_ARALIKLARI[renk_adi]
    maske = np.zeros(hsv_goruntu.shape[:2], dtype=np.uint8)
    for alt_sinir, ust_sinir in araliklar:
        parca_maske = cv2.inRange(hsv_goruntu, alt_sinir, ust_sinir)
        maske = cv2.bitwise_or(maske, parca_maske)

    secilen_piksel = cv2.countNonZero(maske)
    toplam_piksel = maske.shape[0] * maske.shape[1]

    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    buyuk_konturlar = [k for k in konturlar if cv2.contourArea(k) >= 500]
    sonuc_goruntu = bgr_goruntu.copy()

    print(f"Dosya okundu: {yol}")
    print(f"Seçilen renk: {renk_adi}")
    print(f"Görüntü boyutu (yükseklik x genişlik x kanal): {bgr_goruntu.shape}")
    print(f"Maske piksel sayısı ({renk_adi}): {secilen_piksel} / {toplam_piksel}")
    if secilen_piksel == 0:
        print(f"'{renk_adi}' rengi bulunamadı; maske penceresi tamamen siyah (0) görünür.")

    if buyuk_konturlar:
        en_buyuk_kontur = max(buyuk_konturlar, key=cv2.contourArea)
        alan = cv2.contourArea(en_buyuk_kontur)
        x, y, genislik, yukseklik = cv2.boundingRect(en_buyuk_kontur)
        merkez_x = x + genislik // 2
        merkez_y = y + yukseklik // 2

        cv2.rectangle(sonuc_goruntu, (x, y), (x + genislik, y + yukseklik), (0, 255, 0), 3)
        cv2.circle(sonuc_goruntu, (merkez_x, merkez_y), 6, (0, 0, 255), -1)
        print(
            f"En büyük kontur bulundu: alan={alan:.1f} px², "
            f"kutu=({x}, {y}, {genislik}x{yukseklik}), merkez=({merkez_x}, {merkez_y})"
        )
    else:
        print("Alanı >= 500 piksel kare olan kontur bulunamadı; fotoğraf kutusuz bırakıldı.")

    cikti_klasoru = Path(__file__).resolve().parent / "ciktilar"
    maske_yolu = cikti_klasoru / f"{yol.stem}_{renk_adi}_maske.png"
    sonuc_yolu = cikti_klasoru / f"{yol.stem}_{renk_adi}_sonuc.png"
    goruntu_kaydet(maske_yolu, maske)
    goruntu_kaydet(sonuc_yolu, sonuc_goruntu)
    print(f"Maske kaydedildi: {maske_yolu}")
    print(f"İşaretli sonuç kaydedildi: {sonuc_yolu}")

    cv2.imshow("Isaretli Sonuc", sonuc_goruntu)
    cv2.imshow("H Kanali", h_goruntu)
    cv2.imshow(f"Maske ({renk_adi})", maske)

    cv2.waitKey(args.bekle)
    cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    sys.exit(main())
