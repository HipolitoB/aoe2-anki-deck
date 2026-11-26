import os
import time
import json
import requests
import csv
import re
from bs4 import BeautifulSoup

# Oinarrizko bideak eta API konfigurazioa
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API_URL = "https://ageofempires.fandom.com/api.php"
HEADERS = {"User-Agent": "AoE2DialogueProject/1.0 (Educational Scraping)"}

# AoE2 DEko 45 zibilizazioen zerrenda osoa Fandom-eko izenburu ofizialekin
CIVILIZATIONS = [
    # Age of Kings
    "Britons", "Byzantines_(Age_of_Empires_II)", "Celts", "Chinese_(Age_of_Empires_II)", 
    "Franks", "Goths", "Japanese_(Age_of_Empires_II)", "Mongols_(Age_of_Empires_II)", 
    "Persians_(Age_of_Empires_II)", "Saracens", "Teutons", "Turks", "Vikings_(Age_of_Empires_II)",
    
    # The Conquerors
    "Aztecs_(Age_of_Empires_II)", "Huns", "Koreans", "Mayans", "Spanish_(Age_of_Empires_II)",
    
    # The Forgotten
    "Incas", "Italians_(Age_of_Empires_II)", "Magyars", "Slavs",
    
    # The African Kingdoms
    "Berbers_(Age_of_Empires_II)", "Ethiopians_(Age_of_Empires_II)", "Malians_(Age_of_Empires_II)", "Portuguese_(Age_of_Empires_II)",
    
    # Rise of the Rajas
    "Burmese", "Khmer", "Malay", "Vietnamese",
    
    # The Last Khans (DE)
    "Bulgarians", "Cumans", "Lithuanians", "Tatars_(Age_of_Empires_II)",
    
    # Lords of the West
    "Burgundians", "Sicilians",
    
    # Dawn of the Dukes
    "Bohemians", "Poles_(Age_of_Empires_II)",
    
    # Dynasties of India
    "Bengalis", "Dravidians", "Gurjaras", "Hindustanis",
    
    # Return of Rome (Joko nagusia)
    "Romans_(Age_of_Empires_II)",
    
    # The Mountain Royals
    "Armenians", "Georgians"
]

# AoE2n dauden alfabeto ez-latindar guztien Unicode eremu zehatzak:
# Grekoa, Zirilikoa, Armeniera, Arabiera/Persiera, Devanagaria (Hindustani/Gurjara),
# Bengaliera, Tamilera (Dravidiarra), Birmaniera, Khmerera, Ge'ez (Etiopiarra),
# Georgiera, Txinera/Kanji (CJK), Hiragana/Katakana, Hangul (Koreera).
NON_LATIN_PATTERN = re.compile(
    r"["
    r"\u0370-\u03FF\u1F00-\u1FFF"  # Grekoa (Bizantziarrak)
    r"\u0400-\u04FF\u0500-\u052F"  # Zirilikoa (Eslaviarrak, Bulgariarrak)
    r"\u0530-\u058F\uFB13-\uFB17"  # Armeniera (Armeniarrak)
    r"\u0600-\u06FF\u0750-\u077F"  # Arabiera eta Persiera (Sarrazenoak, Pertsiarrak, Berberak)
    r"\u0900-\u097F"              # Devanagaria (Hindustaniarrak, Gurjarak)
    r"\u0980-\u09FF"              # Bengaliera (Bengaliarrak)
    r"\u0B80-\u0BFF"              # Tamilera / Dravidiar alfabetoa
    r"\u1000-\u109F"              # Birmaniera (Burmese)
    r"\u1780-\u17FF"              # Khmerera (Khmers)
    r"\u1200-\u137F\u1380-\u139F\u2D80-\u2DDF"  # Ge'ez / Amharera (Etiopiarrak)
    r"\u10A0-\u10FF\u2D00-\u2D2F"  # Georgiera (Georgiarrak)
    r"\u3040-\u309F\u30A0-\u30FF"  # Hiragana eta Katakana (Japoniarrak)
    r"\u4E00-\u9FFF\u3400-\u4DBF"  # Hanzi / Kanji (Txinatarrak, Japoniarrak)
    r"\uAC00-\uD7AF\u1100-\u11FF"  # Hangul (Korearrak)
    r"]"
)

class ScrapeDebugger:
    """Datu-bilketaren egoera eta erroreak kontrolatzeko kudeatzailea."""
    def __init__(self):
        self.successful_civs = {}
        self.failed_civs = {}
        self.missing_audios = []

    def record_success(self, civ_name, dialogue_count):
        self.successful_civs[civ_name] = dialogue_count

    def record_failure(self, civ_name, reason):
        self.failed_civs[civ_name] = reason

    def record_audio_failure(self, civ_name, filename):
        self.missing_audios.append((civ_name, filename))

    def print_summary(self):
        total = len(self.successful_civs) + len(self.failed_civs)
        print("\n" + "=" * 55)
        print("         DATU-BILKETAREN LABURPENA (RESUMEN)")
        print("=" * 55)
        print(f"Aztertutako zibilizazioak guztira: {total}")
        print(f"  - Ondo egindakoak: {len(self.successful_civs)}")
        print(f"  - Huts egindakoak:  {len(self.failed_civs)}")

        if self.successful_civs:
            print(f"\n[+] Guztira lortutako esaldiak: {sum(self.successful_civs.values())}")

        if self.failed_civs:
            print("\n" + "-" * 55)
            print("[!] HUTS EGIN DUTEN ZIBILIZAZIOAK:")
            print("-" * 55)
            for civ, reason in self.failed_civs.items():
                print(f"  * {civ}: {reason}")

        if self.missing_audios:
            print("\n" + "-" * 55)
            print(f"[!] DESKARGATU GABEKO AUDIOAK ({len(self.missing_audios)}):")
            print("-" * 55)
            for civ, fname in self.missing_audios[:10]:
                print(f"  * [{civ}] {fname}")
            if len(self.missing_audios) > 10:
                print(f"  ... eta beste {len(self.missing_audios) - 10} gehiago.")

        print("=" * 55 + "\n")

def download_file(file_url, save_path):
    """Edozein fitxategi (audio edo irudia) deskargatu eta diskoan gordetzen du."""
    if os.path.exists(save_path):
        return True

    clean_url = file_url.split("/revision")[0].split("?")[0]
    try:
        response = requests.get(clean_url, headers=HEADERS, stream=True, timeout=10)
        if response.status_code == 200:
            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        f.write(chunk)
            return True
    except Exception as e:
        print(f"    Fitxategia deskargatzean errorea: {e}")
    return False

def download_civ_icon(soup, clean_civ_name, civ_media_dir):
    """Zibilizazioaren ikur edo armarri nagusia bilatu eta deskargatzen du modu sendoan."""
    img_tag = None

    # 1. Armarriaren irudia bilatu alt atributuaren bidez
    img_tag = soup.find("img", alt=lambda v: v and any(w in str(v).lower() for w in ["emblem", "icon", "crest", clean_civ_name.lower()]))

    # 2. Infobox modernoetako goiburuko irudia
    if not img_tag:
        figure = soup.find("figure", class_=lambda c: c and "pi-image" in c)
        if figure:
            img_tag = figure.find("img")

    # 3. Infobox orokorreko lehenengo irudia
    if not img_tag:
        aside = soup.find(["aside", "table"], class_=lambda c: c and ("infobox" in c or "portable-infobox" in c))
        if aside:
            img_tag = aside.find("img")

    if not img_tag:
        return ""

    raw_src = img_tag.get("data-src") or img_tag.get("src", "")
    if not raw_src:
        return ""

    clean_url = raw_src.split("/revision")[0].split("?")[0]
    ext = clean_url.split(".")[-1].lower()
    if ext not in ["png", "jpg", "jpeg", "webp"]:
        ext = "png"

    icon_filename = f"{clean_civ_name}_icon.{ext}"
    target_path = os.path.join(civ_media_dir, icon_filename)

    if download_file(raw_src, target_path):
        print(f"  [OK] Armarria lortu da: {icon_filename}")
        return icon_filename

    return ""

def get_parsed_soup(page_title):
    """MediaWiki API erabiliz orriaren edukia eskuratzen du."""
    variants = [page_title]
    if "_(Age_of_Empires_II)" in page_title:
        variants.append(page_title.replace("_(Age_of_Empires_II)", ""))
    else:
        variants.append(f"{page_title}_(Age_of_Empires_II)")

    for candidate in variants:
        params = {
            "action": "parse",
            "page": candidate,
            "prop": "text",
            "format": "json",
            "redirects": "true"
        }
        try:
            res = requests.get(API_URL, headers=HEADERS, params=params, timeout=10).json()
            if "parse" in res and "text" in res["parse"]:
                return BeautifulSoup(res["parse"]["text"]["*"], "html.parser")
        except Exception:
            continue
    return None

def find_dialogue_section(soup):
    """Elkarrizketa atalaren hasierako goiburua kokatzen du."""
    anchor_candidates = ["In-game_dialogue_language", "In-game_voices", "In-game_audio", "Language"]
    for anchor in anchor_candidates:
        elem = soup.find(id=lambda v: v and anchor.lower() in str(v).lower())
        if elem:
            header = elem.find_parent(["h2", "div"])
            return header if header else elem

    keywords = ["dialogue", "language", "voices", "audio"]
    for h in soup.find_all(["h2", "h3"]):
        text = h.get_text(" ", strip=True).lower()
        if any(k in text for k in keywords):
            return h

    return None

def scrape_by_section_title(civ_page_name, target_section="In-game dialogue language"):
    """Atalaren izenburuaren arabera zuzenean APIari eskatzen dio HTML zatia."""
    params_sections = {
        "action": "parse",
        "page": civ_page_name,
        "prop": "sections",
        "format": "json"
    }
    try:
        res = requests.get(API_URL, headers=HEADERS, params=params_sections, timeout=10).json()
    except Exception:
        return None

    if "parse" not in res:
        return None

    target_norm = target_section.lower().replace("_", " ")
    section_index = None

    for s in res["parse"].get("sections", []):
        line = s.get("line", "").lower().replace("_", " ")
        anchor = s.get("anchor", "").lower().replace("_", " ")
        if target_norm in line or target_norm in anchor:
            section_index = s["index"]
            break

    if not section_index:
        return None

    params_text = {
        "action": "parse",
        "page": civ_page_name,
        "section": section_index,
        "prop": "text",
        "format": "json"
    }
    try:
        res_text = requests.get(API_URL, headers=HEADERS, params=params_text, timeout=10).json()
        if "parse" in res_text and "text" in res_text["parse"]:
            return BeautifulSoup(res_text["parse"]["text"]["*"], "html.parser")
    except Exception:
        pass

    return None

def parse_dialogue_line(li):
    """
    Testu-lerroa (li) era sendoan aztertzen du.
    Bermatzen du alfabeto originala, erromanizazioa eta itzulpena ez nahastea.
    """
    # 1. Ekintza atera: <b>Select 1</b>, <b>Move 2</b>...
    b_tag = li.find("b")
    action_text = b_tag.get_text(strip=True) if b_tag else ""

    # 2. Erromanizazioa bilatu: normalean <i> etiketaren barruan egoten da
    italic_tag = li.find("i")
    romanization_candidate = italic_tag.get_text(strip=True) if italic_tag else ""

    # 3. Lerroko testu osoa eskuratu eta botoi-etiketak kendu
    full_text = li.get_text(" ", strip=True).replace("–", "-").replace("—", "-")
    for tag in li.find_all(["span", "audio", "a"]):
        tag.decompose()

    # Ekintza testutik kendu
    if action_text and action_text in full_text:
        full_text = full_text.replace(action_text, "", 1).strip()

    # 4. Itzulpena eta jatorrizko zatia bereizi (azken '-' ikurraren bidez)
    if "-" in full_text:
        parts = full_text.rsplit("-", 1)
        dialogue_side = parts[0].strip()
        translation = parts[1].strip()
    else:
        dialogue_side = full_text.strip()
        translation = ""

    # 5. Alfabeto ez-latindarra erauzi (Regex bidezko detekzio zehatza)
    non_latin_chars = NON_LATIN_PATTERN.findall(dialogue_side)
    has_non_latin = len(non_latin_chars) > 0

    original_script = ""
    romanization = romanization_candidate

    if has_non_latin:
        # Parentezi artean dagoen aztertu
        paren_match = re.search(r"\(([^)]+)\)", dialogue_side)
        if paren_match and NON_LATIN_PATTERN.search(paren_match.group(1)):
            original_script = paren_match.group(1).strip()
            # Parentezia kendu ondoren geratzen dena erromanizazioa izan daiteke
            if not romanization:
                romanization = dialogue_side.replace(paren_match.group(0), "").strip(" -/[]()")
        else:
            # Parenteziarik gabe badago, karaktere ez-latindarren blokeak elkartu
            blocks = re.findall(r"[\u0370-\u03FF\u1F00-\u1FFF\u0400-\u052F\u0530-\u058F\u0600-\u077F\u0900-\u097F\u0980-\u09FF\u0B80-\u0BFF\u1000-\u109F\u1780-\u17FF\u1200-\u139F\u2D80-\u2DDF\u10A0-\u10FF\u2D00-\u2D2F\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF\s!?.,]+", dialogue_side)
            original_script = " ".join([b.strip() for b in blocks if NON_LATIN_PATTERN.search(b)]).strip()

            if not romanization:
                # Karaktere latindarrak dituen zatia bilatu erromanizazio gisa
                latin_match = re.findall(r"[A-Za-zāēīōūšžṭḍṣġḥḫ'\s]+", dialogue_side)
                romanization = " ".join([l.strip() for l in latin_match if len(l.strip()) > 1]).strip()

        # Erakusteko formatu egokia prestatu: "Testua (Romanization)"
        if original_script and romanization and original_script != romanization:
            display_native = f"{original_script} ({romanization})"
        elif original_script:
            display_native = original_script
        else:
            display_native = romanization
    else:
        # Zibilizazio latindarrak (gaztelania, siziliera, frantsesa...): ez da ezer asmatu behar
        cleaned_latin = re.sub(r"^[\s\-/.:;]+|[\s\-/.:;]+$", "", dialogue_side)
        display_native = romanization if romanization else cleaned_latin
        romanization = ""

    return action_text, display_native, romanization, translation

def extract_dialogues_from_lis(li_elements, clean_civ_name, civ_media_dir, debugger, current_unit_type="General"):
    """Zerrendako elementuetatik (li) audioak eta testu garbiak ateratzen ditu."""
    dialogues = []

    for li in li_elements:
        # 1. Botoietatik audio fitxategi guztiak lortu
        audio_buttons = li.find_all(attrs={"data-src": True})
        audio_files = []

        for btn in audio_buttons:
            raw_url = btn["data-src"]
            if ".ogg" in raw_url.lower():
                clean_name = raw_url.split("/revision")[0].split("?")[0].split("/")[-1]
                filename = clean_name.replace("File:", "").strip()
                target_path = os.path.join(civ_media_dir, filename)

                if download_file(raw_url, target_path):
                    audio_files.append(filename)
                else:
                    debugger.record_audio_failure(clean_civ_name, filename)

        # 2. Testu-lerroaren parsing segurua
        action_text, display_native, romanization, translation = parse_dialogue_line(li)

        # 3. Fitxategi bakoitzeko sarrera sortu
        if audio_files:
            for audio_f in audio_files:
                sub_unit = current_unit_type
                if "female" in audio_f.lower():
                    sub_unit = f"{current_unit_type} (Female)"
                elif "male" in audio_f.lower():
                    sub_unit = f"{current_unit_type} (Male)"

                dialogues.append({
                    "civilization": clean_civ_name,
                    "unit": sub_unit,
                    "action": action_text,
                    "native": display_native,
                    "romanization": romanization,
                    "translation": translation,
                    "audio_file": audio_f,
                    "image_file": ""
                })
        elif display_native:
            dialogues.append({
                "civilization": clean_civ_name,
                "unit": current_unit_type,
                "action": action_text,
                "native": display_native,
                "romanization": romanization,
                "translation": translation,
                "audio_file": "",
                "image_file": ""
            })

    return dialogues

def scrape_civilization(civ_page_name, debugger):
    """Zibilizazio baten armarria eta esaldiak erauzten ditu osotasunean."""
    clean_civ_name = civ_page_name.replace("_(Age_of_Empires_II)", "")
    print(f"\n==========================================")
    print(f"Prozesatzen: {clean_civ_name}")
    print(f"==========================================")

    civ_media_dir = os.path.join(BASE_DIR, "audios", clean_civ_name)
    os.makedirs(civ_media_dir, exist_ok=True)

    soup = get_parsed_soup(civ_page_name)
    if not soup:
        debugger.record_failure(clean_civ_name, "Konexio errorea edo orria ez da existitzen")
        return []

    civ_dialogues = []

    # LEHENENGO TXARTELA: Zibilizazioaren armarria eskuratu
    icon_filename = download_civ_icon(soup, clean_civ_name, civ_media_dir)
    if icon_filename:
        civ_dialogues.append({
            "civilization": clean_civ_name,
            "unit": "Emblem",
            "action": "Overview",
            "native": clean_civ_name,
            "romanization": "",
            "translation": f"Civilization Emblem: {clean_civ_name}",
            "audio_file": "",
            "image_file": icon_filename
        })

    # 1. Bidea: DOM bidezko bilaketa arrunta
    parent_header = find_dialogue_section(soup)
    if parent_header:
        current_unit = "General"
        for sibling in parent_header.find_next_siblings():
            if sibling.name == "h2" or (sibling.name == "div" and any("heading2" in c for c in sibling.get("class", []))):
                break
            if sibling.name in ["dl", "h3", "h4"]:
                current_unit = sibling.get_text(strip=True)
            elif sibling.name == "ul":
                civ_dialogues.extend(extract_dialogues_from_lis(sibling.find_all("li"), clean_civ_name, civ_media_dir, debugger, current_unit))

    # 2. Bidea: Erreskate modua API bidez atala bilatuz
    if len(civ_dialogues) <= 1:
        section_soup = scrape_by_section_title(civ_page_name, "In-game dialogue language")
        if not section_soup:
            section_soup = scrape_by_section_title(civ_page_name, "dialogue")

        if section_soup:
            current_unit = "General"
            for elem in section_soup.find_all(["h3", "h4", "dl", "ul"]):
                if elem.name in ["h3", "h4", "dl"]:
                    current_unit = elem.get_text(strip=True)
                elif elem.name == "ul":
                    civ_dialogues.extend(extract_dialogues_from_lis(elem.find_all("li"), clean_civ_name, civ_media_dir, debugger, current_unit))

    if civ_dialogues:
        debugger.record_success(clean_civ_name, len(civ_dialogues))
    else:
        debugger.record_failure(clean_civ_name, "Ezin izan da atala aurkitu edo esaldiak erauzi")

    return civ_dialogues

def export_to_anki_tsv(all_dialogues, output_filename="aoe2_anki_deck.txt"):
    """Ankirako tabulazio bidezko esportazio fitxategia sortzen du."""
    filepath = os.path.join(BASE_DIR, output_filename)

    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        # Lehen zutabeak azpi-sortak automatikoki sortzen ditu
        writer.writerow(["#deck column:1"])
        writer.writerow([
            "TargetDeck",
            "ID",
            "Civilization",
            "Unit",
            "Action",
            "Native",
            "Romanization",
            "Translation",
            "Audio",
            "Image"
        ])

        for idx, item in enumerate(all_dialogues, start=1):
            civ = item["civilization"]
            unit = item["unit"]
            filename = item.get("audio_file", "")
            img_file = item.get("image_file", "")

            # Txartelaren ID finkoa: Emblema bada 0000 izango da, beti lehena izateko
            if unit == "Emblem":
                card_id = f"{civ}_Emblem_0000"
            else:
                card_id = f"{civ}_{unit}_{idx:04d}"

            target_deck = f"Age of Empires II::{civ}"
            anki_audio = f"[sound:{filename}]" if filename else ""
            anki_image = f'<img src="{img_file}">' if img_file else ""

            writer.writerow([
                target_deck,
                card_id,
                civ,
                unit,
                item["action"],
                item["native"],
                item.get("romanization", ""),
                item["translation"],
                anki_audio,
                anki_image
            ])

    print(f"\nFitxategia sortuta hemen: {filepath}")

def main():
    debugger = ScrapeDebugger()
    all_data = []

    for civ_page in CIVILIZATIONS:
        dialogues = scrape_civilization(civ_page, debugger)
        all_data.extend(dialogues)
        time.sleep(1)

    if all_data:
        json_path = os.path.join(BASE_DIR, "aoe2_dialogues.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        export_to_anki_tsv(all_data)

    debugger.print_summary()

if __name__ == "__main__":
    main()