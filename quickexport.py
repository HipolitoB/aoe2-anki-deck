import os
import time
import json
import requests
import csv
import re
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API_URL = "https://ageofempires.fandom.com/api.php"
HEADERS = {"User-Agent": "AoE2DialogueProject/1.0 (Educational Scraping)"}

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
    
    # Return of Rome (Main game)
    "Romans_(Age_of_Empires_II)",
    
    # The Mountain Royals
    "Armenians", "Georgians"
]

class ScrapeDebugger:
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
        print("           RESUM DEL PROCÉS D'EXTRACCIÓ")
        print("=" * 55)
        print(f"Total civilitzacions analitzades: {total}")
        print(f"  - Correctes: {len(self.successful_civs)}")
        print(f"  - Fallides:  {len(self.failed_civs)}")

        if self.successful_civs:
            print(f"\n[+] Frases extretes en total: {sum(self.successful_civs.values())}")

        if self.failed_civs:
            print("\n" + "-" * 55)
            print("[!] CIVILITZACIONS QUE NO HAN FUNCIONAT:")
            print("-" * 55)
            for civ, reason in self.failed_civs.items():
                print(f"  * {civ}: {reason}")

        if self.missing_audios:
            print("\n" + "-" * 55)
            print(f"[!] ÀUDIOS NO DESCARREGATS ({len(self.missing_audios)}):")
            print("-" * 55)
            for civ, fname in self.missing_audios[:10]:
                print(f"  * [{civ}] {fname}")
            if len(self.missing_audios) > 10:
                print(f"  ... i {len(self.missing_audios) - 10} més.")

        print("=" * 55 + "\n")

def download_audio(file_url, save_path):
    if os.path.exists(save_path):
        return True

    clean_url = file_url.split("/revision")[0]
    try:
        response = requests.get(clean_url, headers=HEADERS, stream=True, timeout=10)
        if response.status_code == 200:
            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        f.write(chunk)
            return True
    except Exception as e:
        print(f"    Error descarregant àudio: {e}")
    return False

def get_parsed_soup(page_title):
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

def extract_dialogues_from_lis(li_elements, clean_civ_name, civ_audio_dir, debugger, current_unit_type="General"):
    dialogues = []

    for li in li_elements:
        # 1. Extreure tots els botons d'àudio
        audio_buttons = li.find_all(attrs={"data-src": True})
        audio_files = []

        for btn in audio_buttons:
            raw_url = btn["data-src"]
            if ".ogg" in raw_url.lower():
                clean_name = raw_url.split("/revision")[0].split("?")[0].split("/")[-1]
                filename = clean_name.replace("File:", "").strip()
                target_path = os.path.join(civ_audio_dir, filename)

                if download_audio(raw_url, target_path):
                    audio_files.append(filename)
                else:
                    debugger.record_audio_failure(clean_civ_name, filename)

        # 2. Extracció de l'acció
        b_tag = li.find("b")
        action_text = b_tag.get_text(strip=True) if b_tag else ""

        # 3. Romanització (dins de <i>)
        italic_tag = li.find("i")
        romanization = italic_tag.get_text(strip=True) if italic_tag else ""

        # 4. Separació de text original i traducció abans d'eliminar nodes
        full_line_text = li.get_text(" ", strip=True).replace("–", "-")

        for tag in li.find_all(["span", "audio", "a"]):
            tag.decompose()

        parts = full_line_text.split("-")
        left_side = parts[0].strip() if len(parts) > 0 else ""
        translation = parts[1].strip() if len(parts) > 1 else ""

        # 5. Extracció de l'escriptura original nativa
        script_match = re.search(r"\(([^)]+)\)", left_side)
        original_script = ""

        # Rang Unicode per a alfabets no llatins:
        # \u4e00-\u9fff (Cheroqui/Kanji), \u3040-\u30ff (Hiragana/Katakana),
        # \u1200-\u137f (Ge'ez/Amhàric), \u0400-\u04ff (Ciríl·lic),
        # \u0600-\u06ff (Àrab), \uac00-\ud7af (Hangul), \u0590-\u05ff (Hebreu/Arameu)
        NON_LATIN_PATTERN = r"[\u1200-\u137F\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF\u0400-\u04FF\u0600-\u06FF\u0590-\u05FF]"

        if script_match:
            candidate = script_match.group(1).strip()
            # Només l'acceptem si realment conté caràcters d'un alfabet no llatí
            if re.search(NON_LATIN_PATTERN, candidate):
                original_script = candidate

        # Si no hi havia parèntesis però hi ha caràcters no llatins solts a la línia
        if not original_script:
            found_non_latin = re.findall(NON_LATIN_PATTERN + r"+", left_side)
            if found_non_latin:
                original_script = "".join(found_non_latin)

        # Configuració final del camp "Native":
        # - Si té escriptura no llatina: "はい? (Hai?)"
        # - Si és llatina (sicilià, castellà, francès...): "Minaturi"
        if original_script and original_script != romanization:
            display_native = f"{original_script} ({romanization})" if romanization else original_script
        else:
            display_native = romanization

        # 6. Mapeig de registres amb suport de variants per gènere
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
                    "audio_file": audio_f
                })
        elif display_native:
            dialogues.append({
                "civilization": clean_civ_name,
                "unit": current_unit_type,
                "action": action_text,
                "native": display_native,
                "romanization": romanization,
                "translation": translation,
                "audio_file": ""
            })

    return dialogues

def scrape_civilization(civ_page_name, debugger):
    clean_civ_name = civ_page_name.replace("_(Age_of_Empires_II)", "")
    print(f"\n==========================================")
    print(f"Processant: {clean_civ_name}")
    print(f"==========================================")

    civ_audio_dir = os.path.join(BASE_DIR, "audios", clean_civ_name)
    os.makedirs(civ_audio_dir, exist_ok=True)

    soup = get_parsed_soup(civ_page_name)
    parent_header = find_dialogue_section(soup) if soup else None

    civ_dialogues = []

    # Descarregar la icona de la civilització
    icon_file = download_civ_icon(soup, clean_civ_name, civ_audio_dir)
    
    # Targeta 0: Introducció de la Civilització
    if icon_file:
        civ_dialogues.append({
            "civilization": clean_civ_name,
            "unit": "Emblem",
            "action": "Overview",
            "native": clean_civ_name,
            "romanization": "",
            "translation": f"Civilization Emblem: {clean_civ_name}",
            "audio_file": "",
            "image_file": icon_file  # Guardem la referència a la imatge
        })

    # 1. Intent mitjançant germans (DOM)
    if parent_header:
        current_unit = "General"
        for sibling in parent_header.find_next_siblings():
            if sibling.name == "h2" or (sibling.name == "div" and any("heading2" in c for c in sibling.get("class", []))):
                break
            if sibling.name in ["dl", "h3", "h4"]:
                current_unit = sibling.get_text(strip=True)
            elif sibling.name == "ul":
                civ_dialogues.extend(extract_dialogues_from_lis(sibling.find_all("li"), clean_civ_name, civ_audio_dir, debugger, current_unit))

    # 2. Rescat automàtic per secció d'API
    if not civ_dialogues:
        section_soup = scrape_by_section_title(civ_page_name, "In-game dialogue language")
        if not section_soup:
            section_soup = scrape_by_section_title(civ_page_name, "dialogue")

        if section_soup:
            current_unit = "General"
            for elem in section_soup.find_all(["h3", "h4", "dl", "ul"]):
                if elem.name in ["h3", "h4", "dl"]:
                    current_unit = elem.get_text(strip=True)
                elif elem.name == "ul":
                    civ_dialogues.extend(extract_dialogues_from_lis(elem.find_all("li"), clean_civ_name, civ_audio_dir, debugger, current_unit))

    if civ_dialogues:
        debugger.record_success(clean_civ_name, len(civ_dialogues))
    else:
        debugger.record_failure(clean_civ_name, "No s'ha trobat la secció o no s'han pogut extreure diàlegs")

    return civ_dialogues

def export_to_anki_tsv(all_dialogues, output_filename="aoe2_anki_deck.txt"):
    filepath = os.path.join(BASE_DIR, output_filename)
    
    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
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
            filename = item["audio_file"]
            img_name = item.get("image_file", "")
            
            target_deck = f"Age of Empires II::{civ}"
            card_id = f"{civ}_{unit}_{idx:04d}"
            anki_audio = f"[sound:{filename}]" if filename else ""
            anki_image = f'<img src="{img_name}">' if img_name else ""
            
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
            
    print(f"\nFitxer per a Anki generat a: {filepath}")

def download_civ_icon(soup, clean_civ_name, civ_audio_dir):
    """Localitza i descarrega la imatge/emblema principal de la civilització."""
    # A Fandom sol ser la imatge de la infobox (pi-image o infobox image)
    img_tag = soup.find("figure", class_="pi-item") 
    if img_tag:
        img_tag = img_tag.find("img")
    if not img_tag:
        img_tag = soup.find("aside", class_="portable-infobox")
        if img_tag:
            img_tag = img_tag.find("img")
    if not img_tag:
        # Fallback a la primera imatge rellevant de la infobox general
        img_tag = soup.find("table", class_="infobox")
        if img_tag:
            img_tag = img_tag.find("img")

    if not img_tag:
        return ""

    raw_src = img_tag.get("data-src") or img_tag.get("src", "")
    if not raw_src:
        return ""

    clean_url = raw_src.split("/revision")[0].split("?")[0]
    ext = clean_url.split(".")[-1]
    if ext.lower() not in ["png", "jpg", "jpeg", "webp"]:
        ext = "png"

    icon_filename = f"{clean_civ_name}_icon.{ext}"
    target_path = os.path.join(civ_audio_dir, icon_filename)

    if not os.path.exists(target_path):
        try:
            r = requests.get(clean_url, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                with open(target_path, "wb") as f:
                    f.write(r.content)
                print(f"  [OK] Icona descarregada: {icon_filename}")
                return icon_filename
        except Exception:
            return ""
    else:
        return icon_filename

    return ""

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