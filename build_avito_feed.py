import os
import random
import xml.etree.ElementTree as ET
from xml.dom import minidom
from datetime import datetime, timedelta, timezone
import pandas as pd
from PIL import Image, ImageEnhance

# --- НАСТРОЙКИ (ОБЯЗАТЕЛЬНО ИЗМЕНИ ЭТИ 2 СТРОКИ) ---
BASE_IMAGE_URL = "https://kirichalex121-glitch.github.io/avito-feed"
CONTACT_PHONE = "+7 968 555-75-02"  # Номер телефона, привязанный к аккаунту Авито
MANAGER_NAME = "Дед Мороз и Снегурочка"
BASE_PRICE = "6000"
PHOTOS_PER_AD = 5
SHEET_NAME = "Avito_SEO_50_Ads"

# Пути привязаны к папке, где лежит сам скрипт
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_FILE = os.path.join(BASE_DIR, "Avito_SEO_50_Ded_Moroz_Moskva_MO.xlsx")
PHOTOS_DIR = os.path.join(BASE_DIR, "photos")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_feed")
UNIQUE_IMAGES_DIR = os.path.join(OUTPUT_DIR, "images")

COVER_POOL = [
    "10_oblozhka_vmeste_hq.jpg",
    "01_vmeste_u_elki_1.jpg",
    "06_vmeste_u_elki_2.jpg",
    "04_pozdravlenie_podarok_deti.jpg",
    "09_vruchenie_podarkov_deti.jpg",
]

GALLERY_POOL = [
    "01_vmeste_u_elki_1.jpg",
    "02_ded_moroz_s_meshkom_1.jpg",
    "03_snegurochka_portret_1.jpg",
    "04_pozdravlenie_podarok_deti.jpg",
    "05_snegurochka_snezinki_deti.jpg",
    "06_vmeste_u_elki_2.jpg",
    "07_ded_moroz_s_meshkom_2.jpg",
    "08_snegurochka_portret_2.jpg",
    "09_vruchenie_podarkov_deti.jpg",
    "10_oblozhka_vmeste_hq.jpg",
]

REQUIRED_COLUMNS = [
    "№",
    "Настройка гео в Avito",
    "Локация (Район / Город)",
    "Тип локации",
    "Оптимизированный заголовок (до 50 симв.)",
    "Полный текст объявления (без переспама, готовый к публикации)",
]

MSK = timezone(timedelta(hours=3))


def safe_str(val) -> str:
    return "" if pd.isna(val) else str(val).strip()


def uniqualize_image(src_path: str, dst_path: str, seed: int):
    rng = random.Random(seed)
    with Image.open(src_path) as img:
        img = img.convert("RGB")
        w, h = img.size

        crop_pct = rng.uniform(0.01, 0.025)
        left = int(w * crop_pct)
        top = int(h * crop_pct)
        right = int(w * (1 - crop_pct))
        bottom = int(h * (1 - crop_pct))
        img = img.crop((left, top, right, bottom))

        img = ImageEnhance.Brightness(img).enhance(rng.uniform(0.97, 1.03))
        img = ImageEnhance.Contrast(img).enhance(rng.uniform(0.97, 1.03))
        img = ImageEnhance.Color(img).enhance(rng.uniform(0.98, 1.02))

        img = img.resize((w, h), Image.Resampling.LANCZOS)
        img.save(dst_path, format="JPEG", quality=rng.randint(88, 94), optimize=True)


def generate_feed():
    if not os.path.exists(EXCEL_FILE):
        raise FileNotFoundError(f"Не найдена таблица: {EXCEL_FILE}")
    if not os.path.isdir(PHOTOS_DIR):
        raise FileNotFoundError(f"Не найдена папка с фото: {PHOTOS_DIR}")

    os.makedirs(UNIQUE_IMAGES_DIR, exist_ok=True)

    available_files = {
        f for f in os.listdir(PHOTOS_DIR)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    }
    if not available_files:
        raise FileNotFoundError(f"В папке '{PHOTOS_DIR}' нет изображений.")

    covers = [f for f in COVER_POOL if f in available_files] or sorted(available_files)
    gallery = [f for f in GALLERY_POOL if f in available_files] or sorted(available_files)

    df = pd.read_excel(EXCEL_FILE, sheet_name=SHEET_NAME)
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise KeyError(f"В таблице не хватает столбцов: {missing_cols}")

    root = ET.Element("Ads", formatVersion="3", target="Avito.ru")
    start_time = datetime.now(MSK) + timedelta(minutes=15)
    total_images = 0

    for idx, row in df.iterrows():
        ad_num = int(row["№"])
        ad = ET.SubElement(root, "Ad")
        ET.SubElement(ad, "Id").text = f"ded_moroz_2026_{ad_num:03d}"

        pub_time = start_time + timedelta(minutes=25 * idx)
        ET.SubElement(ad, "DateBegin").text = pub_time.strftime("%Y-%m-%dT%H:%M:%S+03:00")

        ET.SubElement(ad, "Category").text = "Предложение услуг"
        ET.SubElement(ad, "ServiceType").text = "Праздники, мероприятия"


        ET.SubElement(ad, "ServiceSubtype").text = "Аниматоры, ведущие"

        geo_raw = safe_str(row["Настройка гео в Avito"])
        loc_name = safe_str(row["Локация (Район / Город)"])
        loc_type = safe_str(row["Тип локации"])
        if "Москва" in loc_type and "Новая Москва" not in loc_type:
            ET.SubElement(ad, "Address").text = f"Россия, Москва, {geo_raw}"
        else:
            ET.SubElement(ad, "Address").text = f"Россия, Московская область, {loc_name}"

        ET.SubElement(ad, "Title").text = safe_str(row["Оптимизированный заголовок (до 50 симв.)"])[:50]

        raw_desc = safe_str(row["Полный текст объявления (без переспама, готовый к публикации)"])
        html_desc = "".join(f"<p>{line.strip()}</p>" for line in raw_desc.split("\n") if line.strip())
        ET.SubElement(ad, "Description").text = html_desc

        ET.SubElement(ad, "Price").text = BASE_PRICE
        ET.SubElement(ad, "ContactPhone").text = CONTACT_PHONE
        ET.SubElement(ad, "ManagerName").text = MANAGER_NAME
        ET.SubElement(ad, "ContactMethod").text = "По телефону и в сообщениях"

        cover_file = covers[idx % len(covers)]
        other_candidates = [f for f in gallery if f != cover_file]
        rng = random.Random(ad_num * 37)
        rng.shuffle(other_candidates)
        selected_photos = [cover_file] + other_candidates[: max(0, PHOTOS_PER_AD - 1)]

        images_el = ET.SubElement(ad, "Images")
        for p_i, src_filename in enumerate(selected_photos, start=1):
            src_p = os.path.join(PHOTOS_DIR, src_filename)
            out_filename = f"ad_{ad_num:02d}_photo_{p_i}.jpg"
            out_path = os.path.join(UNIQUE_IMAGES_DIR, out_filename)
            uniqualize_image(src_p, out_path, seed=ad_num * 100 + p_i)

            img_tag = ET.SubElement(images_el, "Image")
            img_tag.set("url", f"{BASE_IMAGE_URL.rstrip('/')}/{out_filename}")
            total_images += 1

    xml_str = minidom.parseString(ET.tostring(root, encoding="utf-8")).toprettyxml(
        indent="  ", encoding="utf-8"
    )
    feed_path = os.path.join(OUTPUT_DIR, "avito_feed.xml")
    with open(feed_path, "wb") as f:
        f.write(xml_str)

    print(f"Готово! Создан фид: {feed_path}")
    print(f"Сгенерировано уникальных фото: {total_images} шт. ({len(df)} объявлений)")


if __name__ == "__main__":
    generate_feed()
