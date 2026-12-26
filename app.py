import json
import os
import re
import unicodedata
from pathlib import Path
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)
# Ограничиваем размер входящего запроса (512 КБ) для стабильной работы на серверах с 512 МБ ОЗУ
app.config["MAX_CONTENT_LENGTH"] = 512 * 1024
app.config["JSON_AS_ASCII"] = False
CUSTOM_TERMS_FILE = Path(__file__).resolve().parent / "custom_terms.json"

# Полная база греко-латинских медицинских терминоэлементов (128 записей без сокращений)
MEDICAL_TERMS = [
    {"id": 1, "term": "aetia", "meaning": "причина"},
    {"id": 2, "term": "alg(ia)", "meaning": "боль"},
    {"id": 3, "term": "cardi(a)", "meaning": "сердце"},
    {"id": 4, "term": "log(ia)", "meaning": "наука"},
    {"id": 5, "term": "stomat", "meaning": "ротовая полость"},
    {"id": 6, "term": "therapia", "meaning": "лечение"},
    {"id": 7, "term": "nephr", "meaning": "почка"},
    {"id": 8, "term": "neur(on)", "meaning": "нерв"},
    {"id": 9, "term": "onc(os)", "meaning": "опухоль"},
    {"id": 10, "term": "oste(on)", "meaning": "кость"},
    {"id": 11, "term": "path(ia)", "meaning": "заболевание, чувство, страдание"},
    {"id": 12, "term": "my(os)", "meaning": "мышца"},
    {"id": 13, "term": "odont", "meaning": "зуб"},
    {"id": 14, "term": "encephal(on)", "meaning": "головной мозг"},
    {"id": 15, "term": "bi(os)", "meaning": "жизнь"},
    {"id": 16, "term": "cheil(os)", "meaning": "губа"},
    {"id": 17, "term": "ul(on)", "meaning": "десна"},
    {"id": 18, "term": "pro-", "meaning": "пред, вперёд"},
    {"id": 19, "term": "hydr", "meaning": "вода, водород"},
    {"id": 20, "term": "plastica", "meaning": "пластическая операция, пересадка"},
    {"id": 21, "term": "micro", "meaning": "малый"},
    {"id": 22, "term": "macro", "meaning": "большой"},
    {"id": 23, "term": "meso", "meaning": "средний"},
    {"id": 24, "term": "gnath", "meaning": "челюсть"},
    {"id": 25, "term": "gen(ia)", "meaning": "подбородок"},
    {"id": 26, "term": "hist", "meaning": "ткань"},
    {"id": 27, "term": "haemat- (-aemia)", "meaning": "кровь"},
    {"id": 28, "term": "ptosis", "meaning": "опущение"},
    {"id": 29, "term": "cyst", "meaning": "киста"},
    {"id": 30, "term": "tomia", "meaning": "разрез, рассечение"},
    {"id": 31, "term": "ectomia", "meaning": "удаление, вырезание"},
    {"id": 32, "term": "a(n-)", "meaning": "отрицательная приставка"},
    {"id": 33, "term": "peri-", "meaning": "вокруг, со всех сторон"},
    {"id": 34, "term": "para-", "meaning": "около, рядом, с двух сторон, сходство"},
    {"id": 35, "term": "cry(os)", "meaning": "холод"},
    {"id": 36, "term": "rhin(os)", "meaning": "нос"},
    {"id": 37, "term": "glossa", "meaning": "язык"},
    {"id": 38, "term": "ot(os)", "meaning": "ухо"},
    {"id": 39, "term": "laryng", "meaning": "гортань"},
    {"id": 40, "term": "poly-", "meaning": "много"},
    {"id": 41, "term": "scopia", "meaning": "осмотр"},
    {"id": 42, "term": "log(us)", "meaning": "специалист в какой-либо области"},
    {"id": 43, "term": "angi(on)", "meaning": "сосуд"},
    {"id": 44, "term": "arthr", "meaning": "сустав"},
    {"id": 45, "term": "chondr", "meaning": "хрящ"},
    {"id": 46, "term": "hyper-", "meaning": "выше нормы"},
    {"id": 47, "term": "hypo-", "meaning": "ниже нормы"},
    {"id": 48, "term": "tonia", "meaning": "напряжение, давление"},
    {"id": 49, "term": "kinesis", "meaning": "движение, двигательная функция органа"},
    {"id": 50, "term": "sial", "meaning": "слюна"},
    {"id": 51, "term": "aden", "meaning": "железа"},
    {"id": 52, "term": "glyc(k)", "meaning": "сладкий; сахар"},
    {"id": 53, "term": "dys-", "meaning": "нарушение"},
    {"id": 54, "term": "pepsia", "meaning": "пищеварение"},
    {"id": 55, "term": "plasis", "meaning": "образование, развитие"},
    {"id": 56, "term": "gastr", "meaning": "желудок"},
    {"id": 57, "term": "dia-", "meaning": "раз-, рас-"},
    {"id": 58, "term": "chole", "meaning": "желчь"},
    {"id": 59, "term": "cyst", "meaning": "пузырь, мочевой пузырь"},
    {"id": 60, "term": "arachnoid(os)", "meaning": "паутинная оболочка"},
    {"id": 61, "term": "endo-", "meaning": "внутри"},
    {"id": 62, "term": "erythr(os)", "meaning": "красный"},
    {"id": 63, "term": "leuc(os)", "meaning": "белый"},
    {"id": 64, "term": "cyt(us)", "meaning": "клетка"},
    {"id": 65, "term": "derm(at)", "meaning": "кожа"},
    {"id": 66, "term": "myc", "meaning": "грибок"},
    {"id": 67, "term": "sarc(os)", "meaning": "мясо"},
    {"id": 68, "term": "pan-", "meaning": "весь, целый"},
    {"id": 69, "term": "syn-(sym)", "meaning": "с, соединение"},
    {"id": 70, "term": "dermat", "meaning": "кожа"},
    {"id": 71, "term": "py(on)", "meaning": "гной"},
    {"id": 72, "term": "ophthalm", "meaning": "глаз"},
    {"id": 73, "term": "stomia", "meaning": "устье, соустье, искусственный свищ"},
    {"id": 74, "term": "melan", "meaning": "чёрный"},
    {"id": 75, "term": "blephar", "meaning": "веко"},
    {"id": 76, "term": "plegia", "meaning": "паралич"},
    {"id": 77, "term": "ergia", "meaning": "действие, реактивность организма"},
    {"id": 78, "term": "lip(os)", "meaning": "жир"},
    {"id": 79, "term": "rrhagia", "meaning": "кровотечение"},
    {"id": 80, "term": "rrhaphia", "meaning": "шов, зашивание, ушивание"},
    {"id": 81, "term": "rrhoea", "meaning": "истечение секрета, течь"},
    {"id": 82, "term": "spondyl", "meaning": "позвонок"},
    {"id": 83, "term": "kerat", "meaning": "рог, роговое вещество"},
    {"id": 84, "term": "aut(os)", "meaning": "сам, свой"},
    {"id": 85, "term": "col(on)", "meaning": "толстая ободочная кишка"},
    {"id": 86, "term": "enter(on)", "meaning": "тонкая кишка"},
    {"id": 87, "term": "aesthesia", "meaning": "чувствительность"},
    {"id": 88, "term": "all(os)", "meaning": "иной, другой"},
    {"id": 89, "term": "embry", "meaning": "зародыш"},
    {"id": 90, "term": "gramma", "meaning": "запись (снимок)"},
    {"id": 91, "term": "graphia", "meaning": "записывание (обследование)"},
    {"id": 92, "term": "gynaec", "meaning": "женщина"},
    {"id": 93, "term": "oxy", "meaning": "«кислород», кислый"},
    {"id": 94, "term": "phleb", "meaning": "вена"},
    {"id": 95, "term": "trophia", "meaning": "питание"},
    {"id": 96, "term": "physis", "meaning": "1) природа; 2) рост; 3) физические методы"},
    {"id": 97, "term": "brady(s)", "meaning": "медленный"},
    {"id": 98, "term": "tachy(s)", "meaning": "быстрый"},
    {"id": 99, "term": "genesis (gen)", "meaning": "рождение, образование"},
    {"id": 100, "term": "geront", "meaning": "старость"},
    {"id": 101, "term": "iatria", "meaning": "врачевание"},
    {"id": 102, "term": "iater", "meaning": "врач"},
    {"id": 103, "term": "lith(os)", "meaning": "камень"},
    {"id": 104, "term": "malacia", "meaning": "размягчение"},
    {"id": 105, "term": "meta", "meaning": "переход"},
    {"id": 106, "term": "opsis (optic)", "meaning": "зрение"},
    {"id": 107, "term": "orth(os)", "meaning": "прямой, правильный"},
    {"id": 108, "term": "mono", "meaning": "один"},
    {"id": 109, "term": "paedi(on)", "meaning": "ребёнок"},
    {"id": 110, "term": "stasis", "meaning": "неподвижность, состояние"},
    {"id": 111, "term": "penia", "meaning": "бедность, недостаток"},
    {"id": 112, "term": "pexia", "meaning": "прикрепление"},
    {"id": 113, "term": "phagia", "meaning": "глотание"},
    {"id": 114, "term": "phagos", "meaning": "пожиратель"},
    {"id": 115, "term": "philia", "meaning": "склонность"},
    {"id": 116, "term": "phobia", "meaning": "боязнь"},
    {"id": 117, "term": "paedia", "meaning": "воспитание (наука об исправлении)"},
    {"id": 118, "term": "myel", "meaning": "мозг (спинной)"},
    {"id": 119, "term": "phyt(on)", "meaning": "растение"},
    {"id": 120, "term": "poli(os)", "meaning": "серый"},
    {"id": 121, "term": "psyche", "meaning": "душа"},
    {"id": 122, "term": "scleros", "meaning": "затвердение, твердый"},
    {"id": 123, "term": "stenos", "meaning": "сжатый, узкий"},
    {"id": 124, "term": "sthenia", "meaning": "сила"},
    {"id": 125, "term": "toxis", "meaning": "яд"},
    {"id": 126, "term": "crino", "meaning": "выделяю"},
    {"id": 127, "term": "exo-", "meaning": "снаружи"},
    {"id": 128, "term": "thromb(os)", "meaning": "тромб, сгусток"},
]

LEXICAL_TERMS = [
    {"id": 1, "latin": "Phenolum, i n", "meaning": "фенол"},
    {"id": 2, "latin": "purus, a, um", "meaning": "чистый"},
    {"id": 3, "latin": "camphoratus, a, um", "meaning": "камфорный"},
    {"id": 4, "latin": "oleum, i n", "meaning": "масло"},
    {"id": 5, "latin": "tabuletta, ae f", "meaning": "таблетка"},
    {"id": 6, "latin": "Analginum, i n", "meaning": "анальгин"},
    {"id": 7, "latin": "dragee", "meaning": "драже"},
    {"id": 8, "latin": "Aminazinum, i n", "meaning": "аминазин"},
    {"id": 9, "latin": "acidum, i n", "meaning": "кислота"},
    {"id": 10, "latin": "ascorbinicus, a, um", "meaning": "аскорбиновый"},
    {"id": 11, "latin": "tinctura, ae f", "meaning": "настойка"},
    {"id": 12, "latin": "Valeriana, ae f", "meaning": "валериана"},
    {"id": 13, "latin": "Tanninum, i n", "meaning": "танин"},
    {"id": 14, "latin": "Glycerinum, i n", "meaning": "глицерин"},
    {"id": 15, "latin": "Iodum, i n", "meaning": "йод"},
    {"id": 16, "latin": "Anaesthesinum, i n", "meaning": "анестезин"},
    {"id": 17, "latin": "Zincum, i n", "meaning": "цинк"},
    {"id": 18, "latin": "oxydum, i n", "meaning": "окись"},
    {"id": 19, "latin": "Talcum, i n", "meaning": "тальк"},
    {"id": 20, "latin": "unguentum, i n", "meaning": "мазь"},
    {"id": 21, "latin": "Naphthalanum, i n", "meaning": "нафталан"},
    {"id": 22, "latin": "pasta, ae f", "meaning": "паста"},
    {"id": 23, "latin": "benzoas, atis m", "meaning": "бензоат"},
    {"id": 24, "latin": "aqua, ae f", "meaning": "вода"},
    {"id": 25, "latin": "destillatus, a, um", "meaning": "дистиллированный"},
    {"id": 26, "latin": "Kalium, i n", "meaning": "калий"},
    {"id": 27, "latin": "iodidum, i n", "meaning": "иодид"},
    {"id": 28, "latin": "Mentha, ae f", "meaning": "мята"},
    {"id": 29, "latin": "piperitus, a, um", "meaning": "перечный"},
    {"id": 30, "latin": "Vitaminum, i n", "meaning": "витамин"},
    {"id": 31, "latin": "Saccharum, i n", "meaning": "сахар"},
    {"id": 32, "latin": "flos, oris m", "meaning": "цветок"},
    {"id": 33, "latin": "Chamomilla, ae f", "meaning": "ромашка"},
    {"id": 34, "latin": "pulvis, eris m", "meaning": "порошок"},
    {"id": 35, "latin": "bolus, i f", "meaning": "глина"},
    {"id": 36, "latin": "solutio, onis f", "meaning": "раствор"},
    {"id": 37, "latin": "Novocainum, i n", "meaning": "новокаин"},
    {"id": 38, "latin": "Adrenalinum, i n", "meaning": "адреналин"},
    {"id": 39, "latin": "Atropinum, i n", "meaning": "атропин"},
    {"id": 40, "latin": "Lidocainum, i n", "meaning": "лидокаин"},
    {"id": 41, "latin": "Ephedrinum, i n", "meaning": "эфедрин"},
    {"id": 42, "latin": "spirituosus, a, um", "meaning": "спиртовой"},
    {"id": 43, "latin": "infusum, i n", "meaning": "настой"},
    {"id": 44, "latin": "Ammonium, i n", "meaning": "аммоний"},
    {"id": 45, "latin": "Chloroformium, i n", "meaning": "хлороформ"},
    {"id": 46, "latin": "spiritus, us m", "meaning": "спирт"},
    {"id": 47, "latin": "aethylicus, a, um", "meaning": "этиловый"},
    {"id": 48, "latin": "aether, eris m", "meaning": "эфир"},
    {"id": 49, "latin": "linimentum, i n", "meaning": "линимент"},
    {"id": 50, "latin": "Synthomycinum, i n", "meaning": "синтомицин"},
    {"id": 51, "latin": "tritus, a, um", "meaning": "тертый"},
    {"id": 52, "latin": "ceratus, a, um", "meaning": "вощеный"},
    {"id": 53, "latin": "salicylicus, a, um", "meaning": "салициловый"},
    {"id": 54, "latin": "sulfur, uris n", "meaning": "сера"},
    {"id": 55, "latin": "praecipitatus, a, um", "meaning": "осажденный"},
    {"id": 56, "latin": "Amylum, i n", "meaning": "крахмал"},
    {"id": 57, "latin": "Vaselinum, i n", "meaning": "вазелин"},
    {"id": 58, "latin": "flavus, a, um", "meaning": "жёлтый"},
    {"id": 59, "latin": "Hydrargyrum, i n", "meaning": "ртуть"},
    {"id": 60, "latin": "Ichthyolum, i n", "meaning": "ихтиол"},
    {"id": 61, "latin": "Tetracyclinum, i n", "meaning": "тетрациклин"},
    {"id": 62, "latin": "Nystatinum, i n", "meaning": "нистатин"},
    {"id": 63, "latin": "dilutus, a, um", "meaning": "разведённый"},
    {"id": 64, "latin": "Hydrogenium, i n", "meaning": "водород"},
    {"id": 65, "latin": "peroxydum, i n", "meaning": "перекись"},
    {"id": 66, "latin": "Tricicum, i n", "meaning": "пшеница"},
    {"id": 67, "latin": "Mentholum, i n", "meaning": "ментол"},
    {"id": 68, "latin": "oleum Persicorum", "meaning": "персиковое масло"},
    {"id": 69, "latin": "Iodoformium, i n", "meaning": "иодоформ"},
    {"id": 70, "latin": "Streptocidum, i n", "meaning": "стрептоцид"},
    {"id": 71, "latin": "medicinalis, e", "meaning": "медицинский"},
    {"id": 72, "latin": "Thymolum, i n", "meaning": "тимол"},
    {"id": 73, "latin": "Viride nitens, Viridis nitentis n", "meaning": "бриллиантовая зелень"},
    {"id": 74, "latin": "Dimedrolum, i n", "meaning": "димедрол"},
    {"id": 75, "latin": "fluidus, a, um", "meaning": "жидкий"},
    {"id": 76, "latin": "folium, i n", "meaning": "лист"},
    {"id": 77, "latin": "Eucalyptus, i f", "meaning": "эвкалипт"},
    {"id": 78, "latin": "Salvia, ae f", "meaning": "шалфей"},
    {"id": 79, "latin": "rhizoma, atis n", "meaning": "корневище"},
    {"id": 80, "latin": "Adonis, idis f (m)", "meaning": "адонис, горицвет"},
    {"id": 81, "latin": "vernalis, e", "meaning": "весенний"},
    {"id": 82, "latin": "Cocainum, i n", "meaning": "кокаин"},
    {"id": 83, "latin": "Erythromycinum, i n", "meaning": "эритромицин"},
]

ADJECTIVE_ENDINGS_RE = re.compile(r"(ой|ый|ий|ая|яя|ое|ее)$", re.IGNORECASE)


def load_custom_terms() -> list[dict]:
    if not CUSTOM_TERMS_FILE.exists():
        return []
    try:
        data = json.loads(CUSTOM_TERMS_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        cleaned = []
        for item in data:
            if (
                isinstance(item, dict)
                and isinstance(item.get("id"), int)
                and isinstance(item.get("term"), str)
                and isinstance(item.get("meaning"), str)
                and item["term"].strip()
                and item["meaning"].strip()
            ):
                cleaned.append(
                    {
                        "id": item["id"],
                        "term": item["term"].strip(),
                        "meaning": item["meaning"].strip(),
                        "is_custom": True,
                    }
                )
        return cleaned
    except Exception:
        return []


CUSTOM_TERMS: list[dict] = load_custom_terms()


def save_custom_terms() -> None:
    try:
        CUSTOM_TERMS_FILE.write_text(
            json.dumps(CUSTOM_TERMS, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass


def get_all_terms() -> list[dict]:
    return MEDICAL_TERMS + CUSTOM_TERMS


def parse_term_line(line: str) -> dict | None:
    trimmed = line.strip()
    if not trimmed:
        return None
    dash_match = re.match(r"^(.+?)\s+[—–-]\s+(.+)$", trimmed)
    if dash_match:
        term, meaning = dash_match.group(1).strip(), dash_match.group(2).strip()
        if term and meaning:
            return {"term": term, "meaning": meaning}
    tight_dash = re.match(r"^(.+?)[—–](.+)$", trimmed)
    if tight_dash:
        term, meaning = tight_dash.group(1).strip(), tight_dash.group(2).strip()
        if term and meaning:
            return {"term": term, "meaning": meaning}
    if "\t" in trimmed:
        left, *rest = trimmed.split("\t")
        term, meaning = left.strip(), " ".join(rest).strip()
        if term and meaning:
            return {"term": term, "meaning": meaning}
    comma_idx = trimmed.find(",")
    if comma_idx > 0:
        term, meaning = trimmed[:comma_idx].strip(), trimmed[comma_idx + 1 :].strip()
        if term and meaning:
            return {"term": term, "meaning": meaning}
    return None


def parse_terms_batch(raw_text: str) -> tuple[list[dict], list[str]]:
    entries: list[dict] = []
    invalid: list[str] = []
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parsed = parse_term_line(line)
        if parsed:
            entries.append(parsed)
        else:
            invalid.append(line)
    return entries, invalid


def add_custom_terms(inputs: list[dict]) -> list[dict]:
    all_items = get_all_terms()
    next_id = max((item["id"] for item in all_items), default=0) + 1
    created: list[dict] = []
    for item in inputs:
        term = str(item.get("term", "")).strip()
        meaning = str(item.get("meaning", "")).strip()
        if not term or not meaning:
            continue
        entry = {"id": next_id, "term": term, "meaning": meaning, "is_custom": True}
        next_id += 1
        CUSTOM_TERMS.append(entry)
        created.append(entry)
    if created:
        save_custom_terms()
    return created


def delete_custom_term(term_id: int) -> bool:
    for idx, item in enumerate(CUSTOM_TERMS):
        if item["id"] == term_id:
            CUSTOM_TERMS.pop(idx)
            save_custom_terms()
            return True
    return False


def normalize_text(raw: str) -> str:
    text = unicodedata.normalize('NFKC', raw).lower().replace('ё', 'е').replace('æ', 'ae').replace('œ', 'oe')
    text = re.sub(r'[\u200b-\u200d\ufeff\u00ad]', '', text)
    text = re.sub(r'[‐‑‒–—−]', '-', text)
    text = re.sub(r'[«»"\'“”„‟]', "", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^[-–—\s.,;:]+|[-–—\s.,;:]+$", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def expand_latin_variants(term: str) -> list[str]:
    variants: set[str] = set()
    trimmed = term.strip().lower()

    def add(val: str) -> None:
        norm = normalize_text(val)
        if norm:
            variants.add(norm)

    add(trimmed)

    space_alt = re.match(r"^([a-z-]+)\s+\(([^)]+)\)$", trimmed)
    if space_alt:
        left = normalize_text(space_alt.group(1))
        right = normalize_text(space_alt.group(2))
        add(left)
        add(right)
        add(f"{left} {right}")
    else:
        hyphen_alt = re.match(r"^([a-z]+)-\(([^)]+)\)$", trimmed)
        if hyphen_alt:
            add(hyphen_alt.group(1))
            add(hyphen_alt.group(2))
        else:
            inline_paren = re.match(r"^([a-z]+)\(([^)]+)\)$", trimmed)
            if inline_paren:
                stem = normalize_text(inline_paren.group(1))
                inside = normalize_text(inline_paren.group(2))
                add(stem)
                add(stem + inside)
                if len(inside) == 1 and len(stem) > 1 and inside not in ("a", "n", "s"):
                    add(stem[:-1] + inside)
            else:
                add(re.sub(r"[()]", "", trimmed))

    return sorted(variants)


def expand_russian_variants(meaning: str) -> list[str]:
    variants: set[str] = set()

    def add(val: str) -> None:
        norm = normalize_text(val)
        if norm:
            variants.add(norm)

    without_numbers = re.sub(r"\b\d+\)\s*", "", meaning)
    add(meaning)
    add(without_numbers)
    add(re.sub(r"[()]", "", without_numbers))

    segments = [s.strip() for s in re.split(r"[,;/]+", without_numbers) if s.strip()]
    for segment in segments:
        paren_match = re.match(r"^(.*?)\s*\(([^)]+)\)\s*(.*)$", segment)
        if paren_match:
            before = normalize_text(paren_match.group(1))
            inside = normalize_text(paren_match.group(2))
            after = normalize_text(paren_match.group(3))
            outer = normalize_text(f"{before} {after}")
            if outer:
                add(outer)
            if outer and inside:
                add(f"{outer} {inside}")
                add(f"{inside} {outer}")
            inside_words = [w for w in inside.split(" ") if w]
            is_single_adj = len(inside_words) == 1 and bool(
                ADJECTIVE_ENDINGS_RE.search(inside_words[0])
            )
            if inside and not is_single_adj:
                add(inside)
        else:
            add(segment)

    return sorted(variants)


def check_answer(user_input: str, card: dict, direction: str) -> dict:
    normalized_input = normalize_text(user_input)
    accepted: set[str] = set()
    homonyms: list[dict] = []
    all_terms = get_all_terms()

    if direction == "lat-to-ru":
        card_key = normalize_text(card["term"])
        for entry in all_terms:
            if normalize_text(entry["term"]) == card_key:
                if entry["id"] != card["id"]:
                    homonyms.append(entry)
                accepted.update(expand_russian_variants(entry["meaning"]))
        full_answer = (
            " / ".join([card["meaning"]] + [h["meaning"] for h in homonyms])
            if homonyms
            else card["meaning"]
        )
    else:
        meaning_key = normalize_text(card["meaning"])
        for entry in all_terms:
            if normalize_text(entry["meaning"]) == meaning_key:
                if entry["id"] != card["id"]:
                    homonyms.append(entry)
                accepted.update(expand_latin_variants(entry["term"]))
        full_answer = (
            " / ".join([card["term"]] + [h["term"] for h in homonyms])
            if homonyms
            else card["term"]
        )

    accepted.add(normalize_text(full_answer))
    is_correct = False
    if normalized_input:
        if normalized_input in accepted:
            is_correct = True
        else:
            stripped = re.sub(r"\b\d+\)\s*", "", user_input)
            if re.search(r"[,;/]", stripped):
                parts = [
                    normalize_text(p)
                    for p in re.split(r"[,;/]+", stripped)
                    if normalize_text(p)
                ]
                if parts and all(part in accepted for part in parts):
                    is_correct = True

    return {
        "is_correct": is_correct,
        "full_correct_answer": full_answer,
        "homonyms": homonyms,
    }


def normalize_lexical_tokens(raw: str) -> list[str]:
    cleaned = normalize_text(raw)
    cleaned = re.sub(r'[(),.;:«»"\'“”]', " ", cleaned)
    tokens = []
    for tok in cleaned.split():
        stripped = re.sub(r"^[-–—]+|[-–—]+$", "", tok)
        if stripped:
            tokens.append(stripped)
    return tokens


def get_accepted_lexical_signatures(latin: str) -> list[str]:
    signatures: set[str] = set()
    clean_tokens = normalize_lexical_tokens(latin)
    if clean_tokens:
        signatures.add(" ".join(clean_tokens))
    dual_match = re.match(r"^(.*\b[fmn])\s*\(([fmn])\)\s*$", latin, re.IGNORECASE)
    if dual_match:
        base_tokens = normalize_lexical_tokens(dual_match.group(1))
        alt_gender = dual_match.group(2).lower()
        if base_tokens:
            signatures.add(" ".join(base_tokens))
            signatures.add(" ".join(base_tokens[:-1] + [alt_gender]))
    return sorted(signatures)


def check_lexical_answer(user_input: str, entry: dict) -> dict:
    input_sig = " ".join(normalize_lexical_tokens(user_input))
    accepted = get_accepted_lexical_signatures(entry["latin"])
    return {
        "is_correct": bool(input_sig) and input_sig in accepted,
        "full_correct_answer": entry["latin"],
    }


HTML_TEMPLATE = r"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#0f766e">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <link rel="manifest" href="/static/manifest.webmanifest">
  <link rel="apple-touch-icon" href="/static/icon-180.png">
  <title>MedLexicon — Тренажер медицинских терминоэлементов</title>
  <script>
    (function () {
      try {
        var saved = localStorage.getItem("medlexicon_theme_v1");
        var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        if (saved === "dark" || (!saved && prefersDark)) {
          document.documentElement.classList.add("dark");
        }
      } catch (e) {}
    })();
  </script>
  <style>
    :root {
      --bg: #f5f8fa;
      --surface: #ffffff;
      --surface-muted: #eff4f7;
      --surface-input: #ffffff;
      --border: #d9e4ec;
      --border-strong: #cbd8e2;
      --text: #0f172a;
      --text-muted: #475569;
      --text-subtle: #64748b;
      --accent: #0f766e;
      --accent-hover: #0d625b;
      --accent-soft: #e6f4f2;
      --row-selected: #f0fdfa;
      --ok-bg: #ecfdf5;
      --ok-border: #6ee7b7;
      --ok-text: #065f46;
      --err-bg: #fef2f2;
      --err-border: #fca5a5;
      --err-text: #991b1b;
      --font-sans: "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      --font-serif: Georgia, Cambria, "Times New Roman", serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      color-scheme: light;
    }
    html.dark {
      --bg: #0b1117;
      --surface: #131c26;
      --surface-muted: #0d141c;
      --surface-input: #0d141c;
      --border: #243242;
      --border-strong: #2c3d4f;
      --text: #f1f5f9;
      --text-muted: #94a3b8;
      --text-subtle: #64748b;
      --accent: #14b8a6;
      --accent-hover: #0d9488;
      --accent-soft: #133230;
      --row-selected: #0f2a2b;
      --ok-bg: rgba(6, 78, 59, 0.35);
      --ok-border: rgba(16, 185, 129, 0.5);
      --ok-text: #6ee7b7;
      --err-bg: rgba(127, 29, 29, 0.35);
      --err-border: rgba(248, 113, 113, 0.5);
      --err-text: #fca5a5;
      color-scheme: dark;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--font-sans);
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      min-height: 100vh;
      transition: background-color 0.15s ease, color 0.15s ease;
    }
    .topbar {
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      position: sticky;
      top: 0;
      z-index: 20;
    }
    .topbar-inner {
      max-width: 1040px;
      margin: 0 auto;
      padding: 12px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .brand {
      font-size: 18px;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--text);
      white-space: nowrap;
      flex-shrink: 0;
    }
    .nav {
      display: flex;
      align-items: center;
      gap: 20px;
    }
    .nav button {
      background: none;
      border: none;
      padding: 6px 2px;
      font: inherit;
      font-size: 14px;
      font-weight: 500;
      color: var(--text-muted);
      cursor: pointer;
      border-bottom: 2px solid transparent;
      white-space: nowrap;
    }
    .nav button.active {
      color: var(--accent);
      border-bottom-color: var(--accent);
    }
    .top-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }
    .icon-btn {
      width: 38px;
      height: 38px;
      border-radius: 10px;
      border: 1px solid var(--border-strong);
      background: var(--surface-muted);
      color: var(--text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      font-size: 16px;
      line-height: 1;
    }
    .icon-btn:hover { border-color: var(--accent); }
    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 10px 18px;
      border-radius: 10px;
      border: 1px solid transparent;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
    }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-sm {
      padding: 7px 12px;
      font-size: 13px;
      font-weight: 500;
      border-radius: 8px;
    }
    .btn-primary {
      background: #0f766e;
      color: #ffffff;
    }
    .btn-primary:hover:not(:disabled) { background: #0d625b; }
    html.dark .btn-primary { background: #0d9488; color: #ffffff; }
    html.dark .btn-primary:hover:not(:disabled) { background: #0f766e; }
    .btn-secondary {
      background: var(--surface);
      color: var(--text);
      border-color: var(--border-strong);
    }
    .btn-secondary:hover:not(:disabled) { background: var(--surface-muted); }
    .btn-active-soft {
      background: var(--accent-soft);
      color: var(--accent);
      border-color: var(--accent);
    }
    .btn:focus-visible, input:focus-visible, textarea:focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }
    .container {
      max-width: 920px;
      margin: 0 auto;
      padding: 28px 20px 56px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 28px;
    }
    h1 {
      margin: 0 0 8px;
      font-size: clamp(23px, 3vw, 30px);
      line-height: 1.2;
      letter-spacing: -0.02em;
    }
    h2 {
      margin: 0 0 6px;
      font-size: 17px;
      line-height: 1.3;
    }
    .subtitle {
      margin: 0 0 22px;
      color: var(--text-muted);
      font-size: 15px;
      font-variant-numeric: tabular-nums;
    }
    .section-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin: 0 0 8px;
    }
    .section-label {
      font-size: 13px;
      font-weight: 600;
      color: var(--text-muted);
      margin: 0 0 8px;
    }
    .segmented {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      padding: 5px;
      background: var(--surface-muted);
      border-radius: 12px;
      margin-bottom: 18px;
    }
    .segmented button {
      flex: 1 1 auto;
      min-height: 40px;
      padding: 8px 12px;
      border: none;
      border-radius: 8px;
      background: transparent;
      color: var(--text-muted);
      font: inherit;
      font-size: 14px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }
    .segmented button.active {
      background: var(--surface);
      color: var(--text);
      font-weight: 600;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.12);
    }
    html.dark .segmented button.active {
      background: #1c2836;
    }
    .hint-note {
      font-size: 13px;
      color: var(--text-muted);
      margin: -10px 0 16px;
    }
    .hint-note.warn { color: var(--err-text); }
    .rules-list {
      margin: 24px 0 0;
      padding: 18px 0 0;
      border-top: 1px solid var(--border);
      color: var(--text-muted);
      font-size: 14px;
      display: grid;
      gap: 8px;
    }
    .stats-bar {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 10px;
      font-size: 14px;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
    }
    .stats-bar strong { color: var(--text); }
    .stat-accent { color: var(--accent); font-weight: 600; }
    .stat-ok { color: var(--ok-text); font-weight: 600; }
    .stat-err { color: var(--err-text); font-weight: 600; }
    .progress-track {
      width: 100%;
      height: 8px;
      background: var(--surface-muted);
      border-radius: 999px;
      overflow: hidden;
      margin-bottom: 22px;
    }
    .progress-fill {
      height: 100%;
      background: var(--accent);
      width: 0%;
      transition: width 0.2s ease;
    }
    .card-top-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 10px;
    }
    .direction-meta {
      font-size: 13px;
      color: var(--text-muted);
    }
    .prompt-word {
      font-family: var(--font-serif);
      font-size: clamp(28px, 5vw, 42px);
      font-weight: 600;
      line-height: 1.25;
      color: var(--text);
      margin: 0 0 20px;
      word-break: break-word;
    }
    .prompt-word.ru {
      font-family: var(--font-sans);
      font-size: clamp(24px, 4vw, 34px);
    }
    .hint-box {
      margin-bottom: 18px;
      padding: 10px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface-muted);
      font-family: var(--font-mono);
      font-size: 14px;
      color: var(--text-muted);
    }
    .hint-box strong { color: var(--accent); }
    .answer-form {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    .answer-input {
      flex: 1 1 260px;
      min-height: 46px;
      padding: 10px 14px;
      font-size: 15px;
      border: 1px solid var(--border-strong);
      border-radius: 10px;
      background: var(--surface-input);
      color: var(--text);
    }
    .answer-input:disabled {
      background: var(--surface-muted);
      color: var(--text-muted);
    }
    .feedback {
      margin-top: 20px;
      padding: 16px 18px;
      border-radius: 12px;
      border: 1px solid var(--border);
      font-size: 15px;
    }
    .feedback.ok {
      background: var(--ok-bg);
      border-color: var(--ok-border);
      color: var(--ok-text);
    }
    .feedback.err {
      background: var(--err-bg);
      border-color: var(--err-border);
      color: var(--err-text);
    }
    .feedback-title {
      font-weight: 700;
      margin-bottom: 6px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .feedback-detail { color: var(--text); }
    .card-footer {
      margin-top: 22px;
      padding-top: 16px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      font-size: 13px;
      color: var(--text-muted);
    }
    .link-btn {
      background: none;
      border: none;
      padding: 4px 0;
      color: var(--accent);
      font: inherit;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      text-decoration: underline;
      text-underline-offset: 3px;
    }
    .link-btn.muted { color: var(--text-muted); }
    .link-btn:hover { color: var(--text); }
    .link-btn:disabled { opacity: 0.5; cursor: not-allowed; text-decoration: none; }
    .summary-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
      margin: 22px 0;
      font-variant-numeric: tabular-nums;
    }
    .summary-cell {
      padding: 16px;
      background: var(--surface-muted);
      border-radius: 12px;
    }
    .summary-num {
      font-size: 28px;
      font-weight: 700;
      line-height: 1.1;
      margin-bottom: 4px;
    }
    .summary-lbl {
      font-size: 13px;
      color: var(--text-muted);
    }
    .table-wrap {
      overflow-x: auto;
      margin-top: 12px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }
    th, td {
      text-align: left;
      padding: 10px 10px;
      border-bottom: 1px solid var(--border);
    }
    th {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      background: var(--surface-muted);
    }
    tr.row-selected td { background: var(--row-selected); }
    .term-cell {
      font-family: var(--font-serif);
      font-weight: 600;
      font-size: 15px;
    }
    .term-click {
      background: none;
      border: none;
      padding: 0;
      font: inherit;
      color: inherit;
      cursor: pointer;
      text-align: left;
    }
    .term-click:hover { color: var(--accent); }
    .inline-meta {
      font-family: var(--font-sans);
      font-size: 12px;
      font-weight: 400;
      margin-left: 6px;
    }
    .actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 18px;
    }
    .panel-box {
      margin: 16px 0 20px;
      padding: 18px;
      background: var(--surface-muted);
      border: 1px solid var(--border);
      border-radius: 12px;
    }
    .add-grid {
      display: grid;
      grid-template-columns: 1fr 1fr auto;
      gap: 10px;
      align-items: end;
    }
    .prompt-grid {
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 12px;
      align-items: end;
      margin-bottom: 10px;
    }
    .preset-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px 14px;
      font-size: 12px;
      color: var(--text-muted);
      margin-bottom: 12px;
    }
    .prompt-pre {
      margin: 0 0 14px;
      padding: 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-family: var(--font-mono);
      font-size: 13px;
      white-space: pre-wrap;
      line-height: 1.5;
    }
    .add-textarea {
      width: 100%;
      min-height: 104px;
      padding: 10px 12px;
      font: inherit;
      font-size: 14px;
      border: 1px solid var(--border-strong);
      border-radius: 10px;
      background: var(--surface-input);
      color: var(--text);
      margin-bottom: 10px;
    }
    .form-msg {
      margin-top: 10px;
      font-size: 13px;
      font-weight: 600;
    }
    .form-msg.err { color: var(--err-text); }
    .form-msg.ok { color: var(--ok-text); }
    .del-btn {
      background: none;
      border: none;
      padding: 4px 6px;
      font: inherit;
      font-size: 12px;
      font-weight: 600;
      color: var(--err-text);
      cursor: pointer;
    }
    .dict-toolbar {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin: 14px 0 8px;
    }
    .dict-filters {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      padding: 4px;
      background: var(--surface-muted);
      border-radius: 10px;
    }
    .dict-filters button {
      border: none;
      background: transparent;
      color: var(--text-muted);
      font: inherit;
      font-size: 13px;
      font-weight: 500;
      padding: 6px 10px;
      border-radius: 7px;
      cursor: pointer;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    .dict-filters button.active {
      background: var(--surface);
      color: var(--text);
      font-weight: 600;
    }
    html.dark .dict-filters button.active { background: #1c2836; }
    .chk {
      width: 16px;
      height: 16px;
      accent-color: #0f766e;
      cursor: pointer;
      vertical-align: middle;
    }
    .hidden { display: none !important; }
    body { padding: env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left); }
    @media (pointer: coarse) {
      button, .term-click { min-height: 44px; }
      input:not([type=checkbox]), textarea { font-size: 16px !important; }
      .chk { width: 22px; height: 22px; }
    }
    @media (max-width: 640px) {
      .topbar-inner { padding: 4px 14px; gap: 0; flex-wrap: wrap; }
      .nav { order: 1; width: 100%; justify-content: space-between; gap: 4px; flex-wrap: wrap; }
      .segmented, .dict-filters, .card-footer { max-width: 100%; flex-wrap: wrap; }
      .table-wrap { overflow-x: auto; }
      #view-dict tr > :nth-child(2), #view-lexical-setup tr > :nth-child(2) { display:none; }
      td, .card-prompt { overflow-wrap: anywhere; }
      #btn-top-reset { display: none; }
      .card { padding: 18px; }
      .summary-grid, .add-grid, .prompt-grid { grid-template-columns: 1fr; }
      .btn { min-height: 44px; }
    }
  </style>
</head>
<body>
  <header class="topbar" inert>
    <div class="topbar-inner">
      <div class="brand">MedLexicon</div>
      <nav class="nav" aria-label="Навигация">
        <button id="nav-trainer" class="active" type="button">Термины</button>
        <button id="nav-lexical" type="button">Словарные формы</button>
        <button id="nav-dict" type="button">Словарь</button>
        <button id="nav-custom" type="button">Свои слова</button>
      </nav>
      <div class="top-actions">
        <button id="btn-theme" class="icon-btn" type="button" aria-label="Переключить тему" title="Светлая / тёмная тема">🌙</button>
        <button id="btn-top-reset" class="btn btn-secondary" type="button">Настройки</button>
      </div>
    </div>
  </header>

  <main class="container" inert>
    <p id="storage-status" role="status" class="hint-note hidden"></p>
    <!-- Экран настроек -->
    <section id="view-setup" class="card">
      <h1>Тренажер медицинских терминоэлементов</h1>
      <p class="subtitle">
        База из <span id="setup-total-count">{{ total_terms }}</span> терминов
        <span id="setup-mastered-meta"></span>
      </p>

      <div class="section-header">
        <p class="section-label" style="margin:0;">Какие термины учить</p>
        <button id="btn-setup-pick" type="button" class="link-btn">Выбрать в словаре</button>
      </div>
      <div class="segmented" id="source-group" role="group" aria-label="Выбор терминов">
        <button type="button" data-source="all" id="src-btn-all" class="active">Вся база ({{ total_terms }})</button>
        <button type="button" data-source="selected" id="src-btn-selected">Выбранные (0)</button>
        <button type="button" data-source="weak" id="src-btn-weak">Сложные (0)</button>
      </div>
      <p id="source-note" class="hint-note hidden"></p>

      <p class="section-label">Направление тренировки</p>
      <div class="segmented" id="mode-group" role="group" aria-label="Направление">
        <button type="button" data-mode="lat-to-ru" class="active">Латынь / Греч. → Русский</button>
        <button type="button" data-mode="ru-to-lat">Русский → Латынь / Греч.</button>
        <button type="button" data-mode="mixed">Смешанный</button>
      </div>

      <p class="section-label">Количество карточек в раунде</p>
      <div class="segmented" id="count-group" role="group" aria-label="Количество карточек">
        <button type="button" data-count="20" class="active">20 случайных</button>
        <button type="button" data-count="50">50 случайных</button>
        <button type="button" data-count="all" id="btn-count-all">Все ({{ total_terms }})</button>
      </div>

      <div class="actions-row" style="margin-top:0;">
        <button id="btn-start" type="button" class="btn btn-primary">Начать тренировку</button>
        <button id="btn-open-select" type="button" class="btn btn-secondary">Выбрать термины</button>
        <button id="btn-open-prompt" type="button" class="btn btn-secondary">Промт для ИИ и свои слова</button>
      </div>

      <div class="rules-list">
        <div>Умная проверка не чувствительна к регистру, пробелам, букве «ё» и крайним дефисам (например, <strong>pro</strong> вместо <strong>pro-</strong>).</div>
        <div>Учитываются скобки и варианты: для <strong>alg(ia)</strong> подойдут <strong>alg</strong> и <strong>algia</strong>, для <strong>syn-(sym)</strong> — <strong>syn</strong> и <strong>sym</strong>.</div>
        <div>Доступны пошаговые подсказки на карточке, выбор нужных слов галочками, тёмная тема и автоматический список сложных терминов.</div>
      </div>
    </section>

    <!-- Экран активной карточки -->
    <section id="view-trainer" class="hidden">
      <div class="stats-bar">
        <div>
          <span id="round-label-wrap" class="stat-accent hidden"></span>
          Карточка <strong id="counter-current">1</strong> из <strong id="counter-total">20</strong>
        </div>
        <div>
          <span id="counter-streak-wrap" class="stat-accent hidden"></span>
          <span class="stat-ok"><span id="counter-correct">0</span> верно</span>
          <span aria-hidden="true"> · </span>
          <span class="stat-err"><span id="counter-wrong-text">0 ошибок</span></span>
        </div>
      </div>
      <div class="progress-track" aria-hidden="true">
        <div id="progress-fill" class="progress-fill"></div>
      </div>

      <div class="card">
        <div class="card-top-row">
          <div id="card-direction" class="direction-meta"></div>
          <button id="btn-hint" type="button" class="link-btn">Подсказка</button>
        </div>
        <div id="card-prompt" class="prompt-word"></div>
        <div id="card-hint" class="hint-box hidden"></div>

        <div class="answer-form">
          <form id="answer-form" class="answer-form" style="flex:1 1 auto;" autocomplete="off">
            <input
              id="answer-input"
              class="answer-input"
              type="text"
              placeholder="Введите ответ..."
              aria-label="Ваш ответ"
              spellcheck="false"
              autocapitalize="off"
            >
            <button id="btn-submit" type="submit" class="btn btn-primary">Проверить</button>
          </form>
          <button id="btn-next" type="button" class="btn btn-primary hidden">Дальше →</button>
        </div>

        <div id="feedback-box" class="feedback hidden" role="status" aria-live="polite">
          <div id="feedback-title" class="feedback-title"></div>
          <div id="feedback-detail" class="feedback-detail"></div>
        </div>

        <div class="card-footer">
          <span>Enter — проверить ответ и перейти к следующей карточке</span>
          <button id="btn-finish-early" type="button" class="link-btn muted">Завершить раунд</button>
        </div>
      </div>
    </section>

    <!-- Итоговый экран -->
    <section id="view-results" class="card hidden">
      <h1>Раунд завершён</h1>
      <p id="results-subtitle" class="subtitle"></p>

      <div class="summary-grid">
        <div class="summary-cell">
          <div id="res-percent" class="summary-num">0%</div>
          <div class="summary-lbl">Точность</div>
        </div>
        <div class="summary-cell">
          <div id="res-correct" class="summary-num stat-ok">0</div>
          <div class="summary-lbl">Правильно</div>
        </div>
        <div class="summary-cell">
          <div id="res-wrong" class="summary-num stat-err">0</div>
          <div class="summary-lbl">С ошибкой</div>
        </div>
      </div>

      <div class="actions-row">
        <button id="btn-retry-mistakes" type="button" class="btn btn-primary hidden">Повторить слова с ошибками</button>
        <button id="btn-restart" type="button" class="btn btn-secondary">Начать заново</button>
        <button id="btn-results-setup" type="button" class="btn btn-secondary">Изменить режим</button>
      </div>

      <div id="mistakes-section" class="table-wrap hidden">
        <p class="section-label" style="margin-top:24px;">Слова с ошибками</p>
        <table>
          <thead>
            <tr>
              <th>Терминоэлемент</th>
              <th>Правильное значение</th>
              <th>Ваш ответ</th>
            </tr>
          </thead>
          <tbody id="mistakes-tbody"></tbody>
        </table>
      </div>
    </section>

    <!-- Словарь -->
    <section id="view-dict" class="card hidden">
      <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:12px;">
        <div>
          <h1 id="dict-title">Встроенный словарь</h1>
          <p class="subtitle" style="margin-bottom:0;">
            Всего: <span id="dict-total-count">{{ total_terms }}</span>
            <span id="dict-selected-meta"></span>
          </p>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:8px;">
          <button id="btn-toggle-prompt" type="button" class="btn btn-secondary">Промт для ИИ</button>
          <button id="btn-toggle-add" type="button" class="btn btn-primary">+ Добавить</button>
        </div>
      </div>

      <!-- Генератор промта для ИИ -->
      <div id="prompt-panel" class="panel-box hidden">
        <h2>Генератор промта для ИИ</h2>
        <p class="subtitle" style="margin-bottom:14px; font-size:13px;">
          Скопируйте этот промт в любой ИИ-чат — он выдаст термины в формате «термин — значение», готовом для вставки списком.
        </p>

        <div class="prompt-grid">
          <div>
            <label for="ai-topic-input" class="section-label" style="display:block; margin-bottom:4px;">Тема или раздел медицины</label>
            <input id="ai-topic-input" class="answer-input" style="width:100%; min-height:40px; font-size:14px;" type="text" value="Кардиология и сосуды" placeholder="Например: Гастроэнтерология...">
          </div>
          <div>
            <p class="section-label" style="margin-bottom:4px;">Сколько терминов</p>
            <div class="segmented" id="ai-count-group" style="margin-bottom:0; padding:3px;">
              <button type="button" data-aicount="15" style="min-height:34px; padding:4px 8px;">15</button>
              <button type="button" data-aicount="30" class="active" style="min-height:34px; padding:4px 8px;">30</button>
              <button type="button" data-aicount="50" style="min-height:34px; padding:4px 8px;">50</button>
            </div>
          </div>
        </div>

        <div class="preset-row" id="ai-presets">
          <span>Быстрый выбор:</span>
          <button type="button" class="link-btn" data-topic="Кардиология и сосуды">Кардиология</button>
          <button type="button" class="link-btn" data-topic="Стоматология и челюстно-лицевая хирургия">Стоматология</button>
          <button type="button" class="link-btn" data-topic="Неврология и органы чувств">Неврология</button>
          <button type="button" class="link-btn" data-topic="Приставки и суффиксы в клинике">Приставки и суффиксы</button>
          <button type="button" class="link-btn" data-topic="Анатомия внутренних органов">Анатомия</button>
        </div>

        <pre id="ai-prompt-preview" class="prompt-pre"></pre>

        <div style="display:flex; flex-wrap:wrap; gap:8px;">
          <button id="btn-copy-prompt" type="button" class="btn btn-primary">Скопировать промт</button>
          <button id="btn-paste-from-ai" type="button" class="btn btn-secondary">Вставить ответ ИИ списком →</button>
        </div>
      </div>

      <!-- Добавление своих слов -->
      <div id="add-panel" class="panel-box hidden">
        <div class="segmented" id="add-mode-group" style="margin-bottom:14px;">
          <button type="button" data-addmode="single" class="active">По одному</button>
          <button type="button" data-addmode="batch">Списком</button>
        </div>

        <form id="form-add-single" class="add-grid" autocomplete="off">
          <div>
            <label for="new-term" class="section-label" style="display:block; margin-bottom:4px;">Терминоэлемент</label>
            <input id="new-term" class="answer-input" style="width:100%; min-height:42px; font-size:14px;" type="text" placeholder="Например: hepat(os)">
          </div>
          <div>
            <label for="new-meaning" class="section-label" style="display:block; margin-bottom:4px;">Значение (на русском)</label>
            <input id="new-meaning" class="answer-input" style="width:100%; min-height:42px; font-size:14px;" type="text" placeholder="Например: печень">
          </div>
          <button type="submit" class="btn btn-primary" style="min-height:42px;">Добавить</button>
        </form>

        <form id="form-add-batch" class="hidden" autocomplete="off">
          <label for="batch-text" class="section-label" style="display:block; margin-bottom:6px;">По одному слову на строку («термин — значение» или «термин, значение»)</label>
          <textarea id="batch-text" class="add-textarea" placeholder="hepat(os) — печень&#10;splen — селезёнка"></textarea>
          <button type="submit" class="btn btn-primary">Добавить список</button>
        </form>

        <div id="add-msg" class="form-msg hidden" role="status"></div>
      </div>

      <input
        id="dict-search"
        class="answer-input"
        style="width:100%; margin:16px 0 8px;"
        type="search"
        placeholder="Поиск по латинскому корню или русскому значению..."
        aria-label="Поиск по словарю"
      >

      <div class="dict-toolbar">
        <div class="dict-filters" id="dict-filter-group" role="tablist" aria-label="Фильтр словаря">
          <button type="button" data-filter="all" class="active">Все</button>
          <button type="button" data-filter="selected">Выбранные</button>
          <button type="button" data-filter="weak">Сложные</button>
        </div>

        <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center;">
          <button id="btn-select-shown" type="button" class="btn btn-secondary btn-sm">Выбрать показанные</button>
           <button id="btn-clear-selected" type="button" class="link-btn muted hidden">Сбросить выбор</button>
           <button id="btn-delete-selected" type="button" class="del-btn hidden">Удалить выбранные</button>
           <button id="restore-terms" type="button" class="link-btn hidden">Вернуть базовые слова</button>
          <button id="btn-export-txt" type="button" class="btn btn-secondary btn-sm">Экспорт .txt</button>
          <button id="btn-train-selected" type="button" class="btn btn-primary btn-sm hidden">Тренировать выбранные</button>
        </div>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th style="width:36px;">
                <input id="chk-select-all" type="checkbox" class="chk" aria-label="Выбрать все показанные">
              </th>
              <th style="width:46px;">№</th>
              <th>Терминоэлемент</th>
              <th>Значение</th>
              <th style="width:82px; text-align:right;">Действие</th>
            </tr>
          </thead>
          <tbody id="dict-tbody"></tbody>
        </table>
      </div>
    </section>

    <!-- Словарные формы: настройки и выбор -->
    <section id="view-lexical-setup" class="hidden">
      <div class="card" style="margin-bottom:20px;">
        <h1>Тренажер словарных форм</h1>
        <p class="subtitle">
          Показывается русский перевод — введите латинское слово и его словарную форму (например, <strong>Phenolum, i n</strong>)
          <span id="lex-mastered-meta"></span>
        </p>

        <div class="section-header">
          <p class="section-label" style="margin:0;">Какие слова учить</p>
        </div>
        <div class="segmented" id="lex-source-group" role="group" aria-label="Набор словарных форм">
          <button type="button" data-lexsource="all" id="lex-src-all" class="active">Все (83)</button>
          <button type="button" data-lexsource="selected" id="lex-src-selected">Выбранные (0)</button>
          <button type="button" data-lexsource="weak" id="lex-src-weak">Сложные (0)</button>
        </div>

        <p class="section-label">Порядок слов</p>
        <div class="segmented" id="lex-order-group" role="group" aria-label="Порядок слов">
          <button type="button" data-lexorder="sequential" class="active">По списку</button>
          <button type="button" data-lexorder="random">Случайно</button>
        </div>

        <p class="section-label">Количество карточек</p>
        <div class="segmented" id="lex-count-group" role="group" aria-label="Количество карточек">
          <button type="button" data-lexcount="all" id="lex-count-all" class="active">Все (83)</button>
          <button type="button" data-lexcount="20">20</button>
          <button type="button" data-lexcount="40">40</button>
        </div>

        <div class="actions-row" style="margin-top:0;">
          <button id="btn-lex-start" type="button" class="btn btn-primary">Начать тренировку</button>
        </div>
      </div>

      <div class="card">
        <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:12px;">
          <div>
            <h2>Список слов для выбора</h2>
            <p class="subtitle" style="margin-bottom:0;">Всего: <span id="lex-total-count">83</span> <span id="lex-selected-meta"></span></p>
          </div>
          <input id="lex-search" class="answer-input" style="max-width:300px; min-height:40px; font-size:14px;" type="search" placeholder="Поиск по переводу или латыни...">
        </div>

        <div class="dict-toolbar">
          <div class="dict-filters" id="lex-filter-group">
            <button type="button" data-lexfilter="all" class="active">Все</button>
            <button type="button" data-lexfilter="selected">Выбранные</button>
            <button type="button" data-lexfilter="weak">Сложные</button>
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center;">
            <button id="btn-lex-select-shown" type="button" class="btn btn-secondary btn-sm">Выбрать показанные</button>
            <button id="btn-lex-clear" type="button" class="link-btn muted hidden">Сбросить выбор</button>
            <button id="btn-lex-delete" type="button" class="del-btn hidden">Удалить выбранные</button>
            <button id="restore-lex" type="button" class="link-btn hidden">Вернуть базовые формы</button>
            <button id="btn-lex-train-selected" type="button" class="btn btn-primary btn-sm hidden">Тренировать выбранные</button>
          </div>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th style="width:36px;"><input id="chk-lex-all" type="checkbox" class="chk" aria-label="Выбрать все показанные"></th>
                <th style="width:46px;">№</th>
                <th>Русский перевод</th>
                <th>Латынь и словарная форма</th>
              </tr>
            </thead>
            <tbody id="lex-tbody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Словарные формы: активная карточка -->
    <section id="view-lexical-trainer" class="hidden">
      <div class="stats-bar">
        <div>
          <span id="lex-order-meta" class="stat-accent">По списку · </span>
          Карточка <strong id="lex-current">1</strong> из <strong id="lex-total">83</strong>
        </div>
        <div>
          <span id="lex-streak-wrap" class="stat-accent hidden"></span>
          <span class="stat-ok"><span id="lex-correct">0</span> верно</span>
          <span aria-hidden="true"> · </span>
          <span class="stat-err"><span id="lex-wrong-text">0 ошибок</span></span>
        </div>
      </div>
      <div class="progress-track" aria-hidden="true">
        <div id="lex-progress-fill" class="progress-fill"></div>
      </div>

      <div class="card">
        <div class="card-top-row">
          <div class="direction-meta">Русский → Латынь + словарная форма</div>
          <button id="btn-lex-hint" type="button" class="link-btn">Подсказка</button>
        </div>
        <div id="lex-prompt" class="prompt-word ru"></div>
        <div id="lex-hint" class="hint-box hidden"></div>

        <div class="answer-form">
          <form id="lex-answer-form" class="answer-form" style="flex:1 1 auto;" autocomplete="off">
            <input id="lex-answer-input" class="answer-input" type="text" placeholder="Например: Phenolum, i n" spellcheck="false" autocapitalize="off">
            <button id="btn-lex-submit" type="submit" class="btn btn-primary">Проверить</button>
          </form>
          <button id="btn-lex-next" type="button" class="btn btn-primary hidden">Дальше →</button>
        </div>

        <div id="lex-feedback-box" class="feedback hidden" role="status" aria-live="polite">
          <div id="lex-feedback-title" class="feedback-title"></div>
          <div id="lex-feedback-detail" class="feedback-detail"></div>
        </div>

        <div class="card-footer">
          <span>Enter — проверить ответ и перейти дальше</span>
          <div style="display:flex; gap:14px;">
            <button id="btn-lex-finish" type="button" class="link-btn muted">Завершить</button>
            <button id="btn-lex-back" type="button" class="link-btn muted">К списку</button>
          </div>
        </div>
      </div>
    </section>

    <!-- Словарные формы: результаты -->
    <section id="view-lexical-results" class="card hidden">
      <h1>Раунд словарных форм завершён</h1>
      <p id="lex-res-subtitle" class="subtitle"></p>
      <div class="summary-grid">
        <div class="summary-cell"><div id="lex-res-pct" class="summary-num">0%</div><div class="summary-lbl">Точность</div></div>
        <div class="summary-cell"><div id="lex-res-ok" class="summary-num stat-ok">0</div><div class="summary-lbl">Правильно</div></div>
        <div class="summary-cell"><div id="lex-res-err" class="summary-num stat-err">0</div><div class="summary-lbl">С ошибкой</div></div>
      </div>
      <div class="actions-row">
        <button id="btn-lex-retry-mistakes" type="button" class="btn btn-primary hidden">Повторить ошибки</button>
        <button id="btn-lex-restart" type="button" class="btn btn-secondary">Начать заново</button>
        <button id="btn-lex-to-setup" type="button" class="btn btn-secondary">К списку и настройкам</button>
      </div>
      <div id="lex-mistakes-section" class="table-wrap hidden">
        <p class="section-label" style="margin-top:24px;">Ошибки</p>
        <table>
          <thead><tr><th>Перевод</th><th>Словарная форма</th><th>Ваш ответ</th></tr></thead>
          <tbody id="lex-mistakes-tbody"></tbody>
        </table>
      </div>
    </section>
  </main>

  <script src="/static/answers.js"></script>
  <script src="/static/library.js"></script>
  <script>
    (async () => {
    const seed = {{ terms | tojson }};
    const lexSeed = {{ lexical_terms | tojson }};
    let ALL_TERMS = seed, LEXICAL_TERMS = lexSeed, library;
    function storageWarning() {
      const el = document.getElementById('storage-status');
      el.textContent = 'Не удалось открыть или сохранить локальные данные. Проверьте свободное место и разрешение на хранение данных.';
      el.classList.remove('hidden');
    }
    async function refreshWords() {
      const {words, hidden} = await library.read();
      ALL_TERMS = seed.filter(t => !t.is_custom && !hidden.has('terms:' + t.id)).concat(words);
      LEXICAL_TERMS = lexSeed.filter(t => !hidden.has('lex:' + t.id));
      document.getElementById('restore-lex').classList.toggle('hidden', LEXICAL_TERMS.length === lexSeed.length);
    }
    try { library = await openLibrary(seed); await refreshWords(); } catch { storageWarning(); }
    async function addWords(entries) {
      try { await library.add(entries); await refreshWords(); return true; }
      catch { storageWarning(); return false; }
    }

    const THEME_KEY = "medlexicon_theme_v1";
    const SELECTED_KEY = "medlexicon_selected_ids_v1";
    const PROGRESS_KEY = "medlexicon_progress_v1";

    function loadSelectedSet() {
      try {
        const raw = localStorage.getItem(SELECTED_KEY);
        const arr = raw ? JSON.parse(raw) : [];
        const valid = new Set(ALL_TERMS.map(t => t.id));
        return new Set((Array.isArray(arr) ? arr : []).filter(id => valid.has(id)));
      } catch (e) {
        return new Set();
      }
    }

    function saveSelectedSet(set) {
      try {
        localStorage.setItem(SELECTED_KEY, JSON.stringify(Array.from(set)));
      } catch (e) {}
    }

    function loadProgress() {
      try {
        const raw = localStorage.getItem(PROGRESS_KEY);
        const parsed = raw ? JSON.parse(raw) : {};
        return parsed && typeof parsed === "object" ? parsed : {};
      } catch (e) {
        return {};
      }
    }

    function saveProgress(map) {
      try {
        localStorage.setItem(PROGRESS_KEY, JSON.stringify(map));
      } catch (e) {}
    }

    function getTermStatus(stats) {
      if (!stats || (!stats.correct && !stats.wrong)) return "new";
      if (stats.wrong > stats.correct) return "weak";
      if (stats.correct >= 2 && stats.correct >= stats.wrong * 2) return "mastered";
      if (stats.wrong > 0 && stats.correct === 0) return "weak";
      return "new";
    }

    const state = {
      source: "all",
      mode: "lat-to-ru",
      count: "20",
      roundLabel: "",
      deck: [],
      index: 0,
      correct: 0,
      wrong: 0,
      streak: 0,
      bestStreak: 0,
      hintLevel: 0,
      mistakes: [],
      checked: false,
      busy: false,
      dictFilter: "all",
      customTab: false,
      aiCount: 30,
      selectedIds: loadSelectedSet(),
      progress: loadProgress()
    };

    const views = {
      setup: document.getElementById("view-setup"),
      trainer: document.getElementById("view-trainer"),
      results: document.getElementById("view-results"),
      dict: document.getElementById("view-dict"),
      lexSetup: document.getElementById("view-lexical-setup"),
      lexTrainer: document.getElementById("view-lexical-trainer"),
      lexResults: document.getElementById("view-lexical-results")
    };

    const navTrainer = document.getElementById("nav-trainer");
    const navLexical = document.getElementById("nav-lexical");
    const navDict = document.getElementById("nav-dict");
    const btnTheme = document.getElementById("btn-theme");
    const answerInput = document.getElementById("answer-input");
    const btnSubmit = document.getElementById("btn-submit");
    const btnNext = document.getElementById("btn-next");
    const btnHint = document.getElementById("btn-hint");
    const cardHintEl = document.getElementById("card-hint");
    const feedbackBox = document.getElementById("feedback-box");
    const feedbackTitle = document.getElementById("feedback-title");
    const feedbackDetail = document.getElementById("feedback-detail");

    function updateThemeButton() {
      const isDark = document.documentElement.classList.contains("dark");
      btnTheme.textContent = isDark ? "☀" : "🌙";
      btnTheme.setAttribute("aria-label", isDark ? "Включить светлую тему" : "Включить тёмную тему");
    }

    btnTheme.addEventListener("click", () => {
      const nextDark = !document.documentElement.classList.contains("dark");
      document.documentElement.classList.toggle("dark", nextDark);
      try {
        localStorage.setItem(THEME_KEY, nextDark ? "dark" : "light");
      } catch (e) {}
      updateThemeButton();
    });
    updateThemeButton();

    function showView(name) {
      Object.keys(views).forEach(k => views[k].classList.toggle("hidden", k !== name));
      const isLex = name.startsWith("lex");
      navTrainer.classList.toggle("active", !isLex && name !== "dict");
      navLexical.classList.toggle("active", isLex);
      navDict.classList.toggle("active", name === "dict" && !state.customTab);
      document.getElementById('nav-custom').classList.toggle('active', name === 'dict' && state.customTab);
      if (name === "setup") syncAllCounts();
      if (name === "lexSetup") renderLexList();
    }

    function shuffle(arr) {
      const copy = arr.slice();
      for (let i = copy.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        const tmp = copy[i];
        copy[i] = copy[j];
        copy[j] = tmp;
      }
      return copy;
    }

    function getWeakTerms() {
      return ALL_TERMS.filter(t => getTermStatus(state.progress[t.id]) === "weak");
    }

    function getMasteredCount() {
      return ALL_TERMS.filter(t => getTermStatus(state.progress[t.id]) === "mastered").length;
    }

    function getDictionaryTerms() {
      return ALL_TERMS.filter(t => Boolean(t.is_custom) === state.customTab);
    }

    function getSelectedTerms(terms = ALL_TERMS) {
      return terms.filter(t => state.selectedIds.has(t.id));
    }

    function buildDeck(sourceTerms, mode, count) {
      const shuffled = shuffle(sourceTerms);
      const limit = count === "all" ? shuffled.length : Math.min(Number(count), shuffled.length);
      return shuffled.slice(0, limit).map(entry => ({
        entry: entry,
        direction: mode === "mixed" ? (Math.random() < 0.5 ? "lat-to-ru" : "ru-to-lat") : mode
      }));
    }

    function buildHintMask(entry, direction, level) {
      let raw = "";
      if (direction === "lat-to-ru") {
        raw = entry.meaning
          .replace(/\b\d+\)\s*/g, "")
          .split(/[,;]/)[0]
          .replace(/[«»"'()]/g, "")
          .trim();
      } else {
        raw = entry.term
          .split(/\s+/)[0]
          .replace(/[()]/g, "")
          .replace(/^-+|-+$/g, "")
          .trim();
      }
      if (!raw) return "";
      const words = raw.split(/\s+/).map(w => {
        const chars = Array.from(w);
        if (chars.length <= 1) return w;
        const reveal = level === 1 ? 1 : Math.min(chars.length - 1, Math.max(2, Math.ceil(chars.length * 0.45)));
        return chars.slice(0, reveal).join("") + "·".repeat(Math.max(1, chars.length - reveal));
      });
      const letterCount = Array.from(raw.replace(/\s+/g, "")).length;
      return words.join(" ") + " (" + letterCount + " букв)";
    }

    function buildAiPrompt(topic, count) {
      const cleanTopic = (topic || "").trim() || "Общая клиническая и анатомическая терминология";
      const safeCount = Math.max(5, Math.min(100, Number(count) || 30));
      return [
        "Составь список из " + safeCount + " греко-латинских медицинских терминоэлементов (корней, приставок и суффиксов) по теме: «" + cleanTopic + "».",
        "",
        "Строгие требования к формату ответа:",
        "1. Выведи ТОЛЬКО список строк вида: терминоэлемент — русское значение",
        "2. Без нумерации, без заголовков, без пояснений и без лишнего текста до или после списка.",
        "3. Каждый термин с новой строки. Разделитель — длинное тире с пробелами (« — »).",
        "4. Необязательные окончания указывай в скобках, например: cardi(a), neur(on), alg(ia).",
        "5. Приставки пиши с дефисом в конце (например: hyper-, endo-), суффиксы при необходимости с дефисом в начале.",
        "6. Если у терминоэлемента несколько значений, перечисляй их через запятую.",
        "",
        "Пример правильного формата:",
        "hepat(os) — печень",
        "brady(s) — медленный",
        "hyper- — выше нормы, избыток"
      ].join("\n");
    }

    function updatePromptPreview() {
      const topic = document.getElementById("ai-topic-input").value;
      document.getElementById("ai-prompt-preview").textContent = buildAiPrompt(topic, state.aiCount);
    }

    function startRound(customDeck, roundLabel) {
      let deck = customDeck;
      let label = roundLabel || "";
      if (!deck) {
        let pool = ALL_TERMS;
        if (state.source === "selected") {
          pool = getSelectedTerms();
          label = "Выбранные термины";
        } else if (state.source === "weak") {
          pool = getWeakTerms();
          label = "Сложные слова";
        }
        if (pool.length === 0) return;
        deck = buildDeck(pool, state.mode, state.count);
      }
      state.deck = deck;
      state.roundLabel = label;
      state.index = 0;
      state.correct = 0;
      state.wrong = 0;
      state.streak = 0;
      state.bestStreak = 0;
      state.hintLevel = 0;
      state.mistakes = [];
      state.checked = false;
      showView("trainer");
      renderCard();
    }

    function formatErrorsLabel(count) {
      const mod10 = count % 10;
      const mod100 = count % 100;
      if (mod10 === 1 && mod100 !== 11) return count + " ошибка";
      if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return count + " ошибки";
      return count + " ошибок";
    }

    function updateStreakUi() {
      const wrap = document.getElementById("counter-streak-wrap");
      if (state.streak >= 2) {
        wrap.textContent = "серия " + state.streak + " · ";
        wrap.classList.remove("hidden");
      } else {
        wrap.classList.add("hidden");
      }
    }

    function renderCard() {
      const card = state.deck[state.index];
      if (!card) {
        renderResults();
        return;
      }
      state.checked = false;
      state.hintLevel = 0;

      const labelWrap = document.getElementById("round-label-wrap");
      if (state.roundLabel) {
        labelWrap.textContent = state.roundLabel + " · ";
        labelWrap.classList.remove("hidden");
      } else {
        labelWrap.classList.add("hidden");
      }

      document.getElementById("counter-current").textContent = String(state.index + 1);
      document.getElementById("counter-total").textContent = String(state.deck.length);
      document.getElementById("counter-correct").textContent = String(state.correct);
      document.getElementById("counter-wrong-text").textContent = formatErrorsLabel(state.wrong);
      updateStreakUi();

      const pct = Math.round((state.index / state.deck.length) * 100);
      document.getElementById("progress-fill").style.width = pct + "%";

      const isLatToRu = card.direction === "lat-to-ru";
      document.getElementById("card-direction").textContent = isLatToRu
        ? "Латынь / Греческий → Русский"
        : "Русский → Латынь / Греческий";

      const promptEl = document.getElementById("card-prompt");
      promptEl.textContent = isLatToRu ? card.entry.term : card.entry.meaning;
      promptEl.classList.toggle("ru", !isLatToRu);

      btnHint.classList.remove("hidden");
      btnHint.disabled = false;
      btnHint.textContent = "Подсказка";
      cardHintEl.classList.add("hidden");
      cardHintEl.innerHTML = "";

      answerInput.value = "";
      answerInput.disabled = false;
      answerInput.placeholder = isLatToRu
        ? "Введите русское значение..."
        : "Введите латинский или греческий корень...";

      btnSubmit.classList.remove("hidden");
      btnNext.classList.add("hidden");
      feedbackBox.classList.add("hidden");
      feedbackBox.classList.remove("ok", "err");
      answerInput.focus();
    }

    btnHint.addEventListener("click", () => {
      if (state.checked) return;
      const card = state.deck[state.index];
      if (!card) return;
      state.hintLevel = state.hintLevel === 0 ? 1 : 2;
      const mask = buildHintMask(card.entry, card.direction, state.hintLevel);
      cardHintEl.innerHTML = "Подсказка: <strong>" + escapeHtml(mask) + "</strong>";
      cardHintEl.classList.remove("hidden");
      if (state.hintLevel === 1) {
        btnHint.textContent = "Ещё буквы";
      } else {
        btnHint.textContent = "Подсказка открыта";
        btnHint.disabled = true;
      }
      answerInput.focus();
    });

    async function handleCheck(event) {
      event.preventDefault();
      if (state.checked || state.busy) return;
      const card = state.deck[state.index];
      if (!card) return;

      const userAnswer = answerInput.value.trim();
      state.busy = true;
      try {
        const data = gradeTerm(userAnswer, card.entry, card.direction, ALL_TERMS);
        state.checked = true;
        answerInput.disabled = true;
        btnSubmit.classList.add("hidden");
        btnHint.classList.add("hidden");
        cardHintEl.classList.add("hidden");
        btnNext.classList.remove("hidden");
        btnNext.textContent = state.index + 1 >= state.deck.length ? "К результатам →" : "Дальше →";

        const stat = state.progress[card.entry.id] || { correct: 0, wrong: 0 };
        if (data.is_correct) {
          state.correct += 1;
          state.streak += 1;
          state.bestStreak = Math.max(state.bestStreak, state.streak);
          stat.correct += 1;
          feedbackBox.className = "feedback ok";
          feedbackTitle.textContent = "✓ Верно";
        } else {
          state.wrong += 1;
          state.streak = 0;
          stat.wrong += 1;
          state.mistakes.push({
            card: card,
            userAnswer: userAnswer || "—",
            fullAnswer: data.full_correct_answer
          });
          feedbackBox.className = "feedback err";
          feedbackTitle.textContent = "✕ Неверно";
        }
        state.progress[card.entry.id] = stat;
        saveProgress(state.progress);

        const extraHomonyms = (data.homonyms || [])
          .map(h => h.term + " — " + h.meaning)
          .join("; ");
        feedbackDetail.innerHTML =
          "<strong>Правильный ответ:</strong> " + escapeHtml(data.full_correct_answer) +
          (extraHomonyms ? "<br><span style='color:var(--text-muted);font-size:13px;'>Также в базе: " + escapeHtml(extraHomonyms) + "</span>" : "");

        document.getElementById("counter-correct").textContent = String(state.correct);
        document.getElementById("counter-wrong-text").textContent = formatErrorsLabel(state.wrong);
        updateStreakUi();
        const pct = Math.round(((state.index + 1) / state.deck.length) * 100);
        document.getElementById("progress-fill").style.width = pct + "%";
        btnNext.focus();
      } finally {
        state.busy = false;
      }
    }

    function nextCard() {
      state.index += 1;
      if (state.index >= state.deck.length) {
        renderResults();
      } else {
        renderCard();
      }
    }

    function renderResults() {
      const answered = state.correct + state.wrong;
      const pct = answered > 0 ? Math.round((state.correct / answered) * 100) : 0;
      document.getElementById("res-percent").textContent = pct + "%";
      document.getElementById("res-correct").textContent = String(state.correct);
      document.getElementById("res-wrong").textContent = String(state.wrong);
      document.getElementById("results-subtitle").textContent =
        "Пройдено карточек: " + answered + " из " + state.deck.length +
        (state.bestStreak >= 2 ? " · лучшая серия: " + state.bestStreak : "");

      const btnRetry = document.getElementById("btn-retry-mistakes");
      const mistakesSection = document.getElementById("mistakes-section");
      const tbody = document.getElementById("mistakes-tbody");

      if (state.mistakes.length > 0) {
        btnRetry.classList.remove("hidden");
        btnRetry.textContent = "Повторить слова с ошибками (" + state.mistakes.length + ")";
        mistakesSection.classList.remove("hidden");
        tbody.innerHTML = state.mistakes.map(m =>
          "<tr>" +
            "<td class='term-cell'>" + escapeHtml(m.card.entry.term) + "</td>" +
            "<td>" + escapeHtml(m.card.entry.meaning) + "</td>" +
            "<td style='color:var(--err-text);'>" + escapeHtml(m.userAnswer) + "</td>" +
          "</tr>"
        ).join("");
      } else {
        btnRetry.classList.add("hidden");
        mistakesSection.classList.add("hidden");
        tbody.innerHTML = "";
      }

      showView("results");
    }

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
    }

    function syncAllCounts() {
      const total = ALL_TERMS.length;
      const selectedCount = getSelectedTerms().length;
      const weakCount = getWeakTerms().length;
      const masteredCount = getMasteredCount();
      const words = getDictionaryTerms();
      const selectedHere = getSelectedTerms(words).length;
      const weakHere = words.filter(t => getTermStatus(state.progress[t.id]) === 'weak').length;
      document.getElementById('restore-terms').classList.toggle('hidden', state.customTab || words.length === seed.filter(t => !t.is_custom).length);

      document.getElementById("setup-total-count").textContent = String(total);
      document.getElementById("setup-mastered-meta").textContent =
        masteredCount > 0 ? " · выучено: " + masteredCount : "";
      document.getElementById("dict-total-count").textContent = String(words.length);
      document.getElementById("dict-selected-meta").textContent =
        selectedHere > 0 ? " · выбрано для карточек: " + selectedHere : "";

      document.getElementById("src-btn-all").textContent = "Вся база (" + total + ")";
      document.getElementById("src-btn-selected").textContent = "Выбранные (" + selectedCount + ")";
      document.getElementById("src-btn-weak").textContent = "Сложные (" + weakCount + ")";

      const activePoolSize =
        state.source === "selected" ? selectedCount : state.source === "weak" ? weakCount : total;
      document.getElementById("btn-count-all").textContent = "Все (" + activePoolSize + ")";
      document.getElementById("btn-start").disabled = activePoolSize === 0;

      const note = document.getElementById("source-note");
      if (state.source === "selected" && selectedCount === 0) {
        note.textContent = "Пока не выбрано ни одного термина — отметьте нужные слова во вкладке «Словарь».";
        note.className = "hint-note warn";
      } else if (state.source === "weak" && weakCount === 0) {
        note.textContent = "Сложные слова появятся автоматически, когда встретятся ошибки в раундах.";
        note.className = "hint-note";
      } else {
        note.className = "hint-note hidden";
      }

      const filters = document.querySelectorAll("#dict-filter-group button");
      filters.forEach(btn => {
        const f = btn.dataset.filter;
        if (f === "all") btn.textContent = "Все (" + words.length + ")";
        if (f === "selected") btn.textContent = "Выбранные (" + selectedHere + ")";
        if (f === "weak") btn.textContent = "Сложные (" + weakHere + ")";
      });

      const trainBtn = document.getElementById("btn-train-selected");
      const clearBtn = document.getElementById("btn-clear-selected");
      const deleteBtn = document.getElementById('btn-delete-selected');
      deleteBtn.classList.toggle('hidden', !selectedHere);
      deleteBtn.textContent = `Удалить выбранные (${selectedHere})`;
      if (selectedHere > 0) {
        trainBtn.textContent = "Тренировать выбранные (" + selectedHere + ") →";
        trainBtn.classList.remove("hidden");
        clearBtn.classList.remove("hidden");
      } else {
        trainBtn.classList.add("hidden");
        clearBtn.classList.add("hidden");
      }
    }

    function getFilteredDictTerms(query) {
      const q = (query || "").trim().toLowerCase().replace(/ё/g, "е");
      return getDictionaryTerms().filter(item => {
        if (state.dictFilter === "selected" && !state.selectedIds.has(item.id)) return false;
        if (state.dictFilter === "weak" && getTermStatus(state.progress[item.id]) !== "weak") return false;
        if (!q) return true;
        return (
          item.term.toLowerCase().includes(q) ||
          item.meaning.toLowerCase().replace(/ё/g, "е").includes(q)
        );
      }).sort((a, b) => state.customTab ? b.id - a.id : a.id - b.id);
    }

    function renderDictionary(query) {
      syncAllCounts();
      const filtered = getFilteredDictTerms(query);
      const allShownSelected = filtered.length > 0 && filtered.every(item => state.selectedIds.has(item.id));
      document.getElementById("chk-select-all").checked = allShownSelected;
      document.getElementById("chk-select-all").indeterminate = !allShownSelected && filtered.some(t => state.selectedIds.has(t.id));
      document.getElementById("btn-select-shown").textContent =
        allShownSelected ? "Снять с показанных" : "Выбрать показанные";
      document.getElementById("btn-select-shown").disabled = filtered.length === 0;
      document.getElementById('btn-export-txt').disabled = !filtered.length && !getSelectedTerms(getDictionaryTerms()).length;

      if (filtered.length === 0) {
        document.getElementById("dict-tbody").innerHTML =
          "<tr><td colspan='5' style='text-align:center; padding:28px; color:var(--text-muted);'>" +
          (state.customTab && !getDictionaryTerms().length ? 'Здесь будут ваши слова. Нажмите «+ Добавить», чтобы внести одно слово или список.' : 'Ничего не найдено для текущего фильтра.') + '</td></tr>';
        return;
      }

      document.getElementById("dict-tbody").innerHTML = filtered.map(item => {
        const isSelected = state.selectedIds.has(item.id);
        const status = getTermStatus(state.progress[item.id]);
        const metaCustom = item.is_custom ? "<span class='inline-meta' style='color:var(--accent);'>· своё</span>" : "";
        const metaStatus =
          status === "mastered"
            ? "<span class='inline-meta' style='color:var(--ok-text);'>· выучено</span>"
            : status === "weak"
              ? "<span class='inline-meta' style='color:var(--err-text);'>· сложное</span>"
              : "";

        return (
          "<tr class='" + (isSelected ? "row-selected" : "") + "'>" +
            "<td><input type='checkbox' class='chk' data-sel-id='" + item.id + "'" + (isSelected ? " checked" : "") + " aria-label='Выбрать " + escapeHtml(item.term) + "'></td>" +
            "<td style='color:var(--text-subtle);font-variant-numeric:tabular-nums;'>" + item.id + "</td>" +
            "<td class='term-cell'>" +
              "<button type='button' class='term-click' data-toggle-id='" + item.id + "'>" + escapeHtml(item.term) + "</button>" +
              metaCustom + metaStatus +
            "</td>" +
            "<td>" + escapeHtml(item.meaning) + "</td>" +
            "<td style='text-align:right;'>" +
              (item.is_custom
                ? "<button type='button' class='del-btn' data-del-id='" + item.id + "'>Удалить</button>"
                : "<span style='font-size:12px;color:var(--text-subtle);'>база</span>") +
            "</td>" +
          "</tr>"
        );
      }).join("");
    }

    function toggleSelectTerm(id) {
      if (state.selectedIds.has(id)) {
        state.selectedIds.delete(id);
      } else {
        state.selectedIds.add(id);
      }
      saveSelectedSet(state.selectedIds);
      renderDictionary(document.getElementById("dict-search").value);
    }

    function toggleShownSelection() {
      const filtered = getFilteredDictTerms(document.getElementById("dict-search").value);
      if (filtered.length === 0) return;
      const allShownSelected = filtered.every(item => state.selectedIds.has(item.id));
      filtered.forEach(item => {
        if (allShownSelected) {
          state.selectedIds.delete(item.id);
        } else {
          state.selectedIds.add(item.id);
        }
      });
      saveSelectedSet(state.selectedIds);
      renderDictionary(document.getElementById("dict-search").value);
    }

    function showAddMessage(text, isError) {
      const el = document.getElementById("add-msg");
      el.textContent = text;
      el.className = "form-msg " + (isError ? "err" : "ok");
    }

    function openDictPanel(which) {
      const promptPanel = document.getElementById("prompt-panel");
      const addPanel = document.getElementById("add-panel");
      const btnPrompt = document.getElementById("btn-toggle-prompt");
      promptPanel.classList.toggle("hidden", which !== "prompt");
      addPanel.classList.toggle("hidden", which !== "add");
      btnPrompt.classList.toggle("btn-active-soft", which === "prompt");
    }

    document.querySelectorAll("#source-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        state.source = btn.dataset.source;
        document.querySelectorAll("#source-group button").forEach(b => b.classList.toggle("active", b === btn));
        syncAllCounts();
      });
    });

    document.querySelectorAll("#mode-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        state.mode = btn.dataset.mode;
        document.querySelectorAll("#mode-group button").forEach(b => b.classList.toggle("active", b === btn));
      });
    });

    document.querySelectorAll("#count-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        state.count = btn.dataset.count;
        document.querySelectorAll("#count-group button").forEach(b => b.classList.toggle("active", b === btn));
      });
    });

    document.querySelectorAll("#dict-filter-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        state.dictFilter = btn.dataset.filter;
        document.querySelectorAll("#dict-filter-group button").forEach(b => b.classList.toggle("active", b === btn));
        renderDictionary(document.getElementById("dict-search").value);
      });
    });

    document.querySelectorAll("#add-mode-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        const mode = btn.dataset.addmode;
        document.querySelectorAll("#add-mode-group button").forEach(b => b.classList.toggle("active", b === btn));
        document.getElementById("form-add-single").classList.toggle("hidden", mode !== "single");
        document.getElementById("form-add-batch").classList.toggle("hidden", mode !== "batch");
        document.getElementById("add-msg").classList.add("hidden");
      });
    });

    document.querySelectorAll("#ai-count-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        state.aiCount = Number(btn.dataset.aicount);
        document.querySelectorAll("#ai-count-group button").forEach(b => b.classList.toggle("active", b === btn));
        updatePromptPreview();
      });
    });

    document.getElementById("ai-topic-input").addEventListener("input", updatePromptPreview);
    document.querySelectorAll("#ai-presets button[data-topic]").forEach(btn => {
      btn.addEventListener("click", () => {
        document.getElementById("ai-topic-input").value = btn.dataset.topic;
        updatePromptPreview();
      });
    });

    document.getElementById("btn-copy-prompt").addEventListener("click", async () => {
      const text = document.getElementById("ai-prompt-preview").textContent;
      const btn = document.getElementById("btn-copy-prompt");
      try {
        await navigator.clipboard.writeText(text);
        btn.textContent = "✓ Промт скопирован";
        setTimeout(() => { btn.textContent = "Скопировать промт"; }, 1800);
      } catch (e) {}
    });

    document.getElementById("btn-paste-from-ai").addEventListener("click", () => {
      openDictPanel("add");
      document.querySelectorAll("#add-mode-group button").forEach(b => {
        b.classList.toggle("active", b.dataset.addmode === "batch");
      });
      document.getElementById("form-add-single").classList.add("hidden");
      document.getElementById("form-add-batch").classList.remove("hidden");
      document.getElementById("batch-text").focus();
    });

    document.getElementById("btn-toggle-prompt").addEventListener("click", () => {
      const isHidden = document.getElementById("prompt-panel").classList.contains("hidden");
      openDictPanel(isHidden ? "prompt" : "none");
      if (isHidden) updatePromptPreview();
    });

    document.getElementById("btn-toggle-add").addEventListener("click", () => {
      const isHidden = document.getElementById("add-panel").classList.contains("hidden");
      openDictPanel(isHidden ? "add" : "none");
    });

    document.getElementById("btn-open-prompt").addEventListener("click", () => {
      openDictionary(true, 'prompt');
      updatePromptPreview();
    });

    function openDictionary(custom, panel = 'none') {
      state.customTab = custom;
      state.dictFilter = 'all';
      document.getElementById('dict-search').value = '';
      document.querySelectorAll('#dict-filter-group button').forEach(b => b.classList.toggle('active', b.dataset.filter === 'all'));
      document.getElementById('dict-title').textContent = custom ? 'Свои слова' : 'Встроенный словарь';
      document.getElementById('btn-toggle-add').classList.toggle('hidden', !custom);
      document.getElementById('btn-toggle-prompt').classList.toggle('hidden', !custom);
      openDictPanel(panel);
      renderDictionary('');
      showView("dict");
    }

    document.getElementById("btn-open-select").addEventListener("click", () => openDictionary(false));
    document.getElementById("btn-setup-pick").addEventListener("click", () => openDictionary(false));

    document.getElementById("btn-select-shown").addEventListener("click", toggleShownSelection);
    document.getElementById("chk-select-all").addEventListener("change", toggleShownSelection);

    document.getElementById("btn-clear-selected").addEventListener("click", () => {
      getDictionaryTerms().forEach(t => state.selectedIds.delete(t.id));
      saveSelectedSet(state.selectedIds);
      renderDictionary(document.getElementById("dict-search").value);
    });

    document.getElementById("btn-train-selected").addEventListener("click", () => {
      const pool = getSelectedTerms(getDictionaryTerms());
      if (pool.length === 0) return;
      state.source = "selected";
      document.querySelectorAll("#source-group button").forEach(b => {
        b.classList.toggle("active", b.dataset.source === "selected");
      });
      startRound(buildDeck(pool, state.mode, "all"), "Выбранные термины");
    });

    document.getElementById("btn-export-txt").addEventListener("click", () => {
      const selected = getSelectedTerms(getDictionaryTerms());
      const filtered = getFilteredDictTerms(document.getElementById("dict-search").value);
      const list = selected.length > 0 ? selected : filtered;
      const text = list.map(t => t.term + " — " + t.meaning).join("\n");
      const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = selected.length > 0 ? "medlexicon-selected.txt" : "medlexicon-terms.txt";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    });

    document.getElementById("form-add-single").addEventListener("submit", async e => {
      e.preventDefault();
      const termEl = document.getElementById("new-term");
      const meaningEl = document.getElementById("new-meaning");
      const term = termEl.value.trim();
      const meaning = meaningEl.value.trim();
      if (!term || !meaning) {
        showAddMessage("Заполните оба поля: терминоэлемент и значение.", true);
        return;
      }
      if (!(await addWords([{term, meaning}]))) return;
      renderDictionary(document.getElementById("dict-search").value);
      termEl.value = "";
      meaningEl.value = "";
      showAddMessage("Добавлено слово «" + term + " — " + meaning + "».", false);
    });

    document.getElementById("form-add-batch").addEventListener("submit", async e => {
      e.preventDefault();
      const batchEl = document.getElementById("batch-text");
      const raw = batchEl.value.trim();
      if (!raw) {
        showAddMessage("Вставьте хотя бы одну строку в формате «термин — значение».", true);
        return;
      }
      const {entries, invalid_lines} = parseWordList(raw);
      if (!entries.length) {
        showAddMessage('Не удалось распознать ни одной строки.', true);
        return;
      }
      if (!(await addWords(entries))) return;
      const data = {invalid_lines, added_count: entries.length};
      renderDictionary(document.getElementById("dict-search").value);
      if (data.invalid_lines && data.invalid_lines.length > 0) {
        batchEl.value = data.invalid_lines.join("\n");
        showAddMessage("Добавлено: " + data.added_count + ". Нераспознанные строки оставлены в поле.", false);
      } else {
        batchEl.value = "";
        showAddMessage("Добавлено терминов: " + data.added_count + ".", false);
      }
    });

    document.getElementById("dict-tbody").addEventListener("change", e => {
      const chk = e.target.closest("input[data-sel-id]");
      if (chk) {
        toggleSelectTerm(Number(chk.dataset.selId));
      }
    });

    document.getElementById("dict-tbody").addEventListener("click", async e => {
      const toggleBtn = e.target.closest("button[data-toggle-id]");
      if (toggleBtn) {
        toggleSelectTerm(Number(toggleBtn.dataset.toggleId));
        return;
      }
      const delBtn = e.target.closest("button[data-del-id]");
      if (!delBtn) return;
      const termId = Number(delBtn.dataset.delId);
      await removeWords('terms', ALL_TERMS.filter(t => t.id === termId));
    });

    document.getElementById("btn-start").addEventListener("click", () => startRound());
    document.getElementById("answer-form").addEventListener("submit", handleCheck);
    btnNext.addEventListener("click", e => {
      e.preventDefault();
      nextCard();
    });
    document.getElementById("btn-finish-early").addEventListener("click", renderResults);
    document.getElementById("btn-restart").addEventListener("click", () => startRound());
    document.getElementById("btn-results-setup").addEventListener("click", () => showView("setup"));
    document.getElementById("btn-retry-mistakes").addEventListener("click", () => {
      const retryDeck = shuffle(state.mistakes.map(m => m.card));
      startRound(retryDeck, "Работа над ошибками");
    });
    document.getElementById("btn-top-reset").addEventListener("click", () => showView("setup"));
    navTrainer.addEventListener("click", () => {
      if (state.deck.length > 0 && state.index < state.deck.length) {
        showView("trainer");
        if (!state.checked) answerInput.focus();
      } else {
        showView("setup");
      }
    });
    navDict.addEventListener('click', () => openDictionary(false));
    document.getElementById('nav-custom').addEventListener('click', () => openDictionary(true));
    document.getElementById("dict-search").addEventListener("input", e => renderDictionary(e.target.value));

    document.addEventListener("keydown", e => {
      if (e.key === "Enter" && !e.repeat && !views.trainer.classList.contains("hidden") && state.checked) {
        e.preventDefault();
        nextCard();
      }
      if (e.key === "Enter" && !e.repeat && !views.lexTrainer.classList.contains("hidden") && lexState.checked) {
        e.preventDefault();
        nextLexCard();
      }
    });

    // --- Словарные формы (Лексический минимум) ---
    const LEX_SEL_KEY = "medlexicon_lexical_selected_v1";
    const LEX_PROG_KEY = "medlexicon_lexical_progress_v1";

    function loadLexSel() {
      try {
        const arr = JSON.parse(localStorage.getItem(LEX_SEL_KEY) || "[]");
        const valid = new Set(LEXICAL_TERMS.map(t => t.id));
        return new Set((Array.isArray(arr) ? arr : []).filter(id => valid.has(id)));
      } catch (e) { return new Set(); }
    }
    function loadLexProg() {
      try {
        const obj = JSON.parse(localStorage.getItem(LEX_PROG_KEY) || "{}");
        return obj && typeof obj === "object" ? obj : {};
      } catch (e) { return {}; }
    }

    const lexState = {
      source: "all",
      order: "sequential",
      count: "all",
      filter: "all",
      selectedIds: loadLexSel(),
      progress: loadLexProg(),
      deck: [],
      orderLabel: "По списку",
      index: 0,
      correct: 0,
      wrong: 0,
      streak: 0,
      bestStreak: 0,
      hintLevel: 0,
      mistakes: [],
      checked: false,
      busy: false
    };

    function getLexWeak() {
      return LEXICAL_TERMS.filter(t => getTermStatus(lexState.progress[t.id]) === "weak");
    }
    function getLexMasteredCount() {
      return LEXICAL_TERMS.filter(t => getTermStatus(lexState.progress[t.id]) === "mastered").length;
    }
    function getLexFiltered() {
      const q = (document.getElementById("lex-search").value || "").trim().toLowerCase().replace(/ё/g, "е");
      return LEXICAL_TERMS.filter(item => {
        if (lexState.filter === "selected" && !lexState.selectedIds.has(item.id)) return false;
        if (lexState.filter === "weak" && getTermStatus(lexState.progress[item.id]) !== "weak") return false;
        if (!q) return true;
        return item.latin.toLowerCase().includes(q) || item.meaning.toLowerCase().replace(/ё/g, "е").includes(q);
      });
    }

    function syncLexCounts() {
      const total = LEXICAL_TERMS.length;
      const selCount = lexState.selectedIds.size;
      const weakCount = getLexWeak().length;
      const mastered = getLexMasteredCount();

      document.getElementById("lex-total-count").textContent = String(total);
      document.getElementById("lex-selected-meta").textContent = selCount > 0 ? " · выбрано: " + selCount : "";
      document.getElementById("lex-mastered-meta").textContent = mastered > 0 ? " · выучено: " + mastered : "";

      document.getElementById("lex-src-all").textContent = "Все (" + total + ")";
      document.getElementById("lex-src-selected").textContent = "Выбранные (" + selCount + ")";
      document.getElementById("lex-src-weak").textContent = "Сложные (" + weakCount + ")";

      const poolSize = lexState.source === "selected" ? selCount : lexState.source === "weak" ? weakCount : total;
      document.getElementById("lex-count-all").textContent = "Все (" + poolSize + ")";
      document.getElementById("btn-lex-start").disabled = poolSize === 0;

      document.querySelectorAll("#lex-filter-group button").forEach(b => {
        const f = b.dataset.lexfilter;
        if (f === "all") b.textContent = "Все (" + total + ")";
        if (f === "selected") b.textContent = "Выбранные (" + selCount + ")";
        if (f === "weak") b.textContent = "Сложные (" + weakCount + ")";
      });

      const trainSelBtn = document.getElementById("btn-lex-train-selected");
      const clearBtn = document.getElementById("btn-lex-clear");
      const deleteBtn = document.getElementById('btn-lex-delete');
      deleteBtn.classList.toggle('hidden', !selCount);
      deleteBtn.textContent = `Удалить выбранные (${selCount})`;
      if (selCount > 0) {
        trainSelBtn.textContent = "Тренировать выбранные (" + selCount + ") →";
        trainSelBtn.classList.remove("hidden");
        clearBtn.classList.remove("hidden");
      } else {
        trainSelBtn.classList.add("hidden");
        clearBtn.classList.add("hidden");
      }
    }

    function renderLexList() {
      syncLexCounts();
      const filtered = getLexFiltered();
      const allShown = filtered.length > 0 && filtered.every(i => lexState.selectedIds.has(i.id));
      document.getElementById("chk-lex-all").checked = allShown;
      document.getElementById("chk-lex-all").indeterminate = !allShown && filtered.some(t => lexState.selectedIds.has(t.id));
      document.getElementById("btn-lex-select-shown").textContent = allShown ? "Снять с показанных" : "Выбрать показанные";
      document.getElementById("btn-lex-select-shown").disabled = filtered.length === 0;

      if (filtered.length === 0) {
        document.getElementById("lex-tbody").innerHTML = "<tr><td colspan='4' style='text-align:center; padding:24px; color:var(--text-muted);'>Ничего не найдено.</td></tr>";
        return;
      }

      document.getElementById("lex-tbody").innerHTML = filtered.map(item => {
        const isSel = lexState.selectedIds.has(item.id);
        const status = getTermStatus(lexState.progress[item.id]);
        const badge = status === "mastered" ? "<span class='inline-meta' style='color:var(--ok-text);'>· выучено</span>"
          : status === "weak" ? "<span class='inline-meta' style='color:var(--err-text);'>· сложное</span>" : "";
        return "<tr class='" + (isSel ? "row-selected" : "") + "'>" +
          "<td><input type='checkbox' class='chk' data-lex-sel='" + item.id + "'" + (isSel ? " checked" : "") + "></td>" +
          "<td style='color:var(--text-subtle);font-variant-numeric:tabular-nums;'>" + item.id + "</td>" +
          "<td><button type='button' class='term-click' data-lex-toggle='" + item.id + "' style='font-weight:500;'>" + escapeHtml(item.meaning) + "</button>" + badge + "</td>" +
          "<td class='term-cell'>" + escapeHtml(item.latin) + "</td>" +
        "</tr>";
      }).join("");
    }

    function toggleLexSelect(id) {
      if (lexState.selectedIds.has(id)) lexState.selectedIds.delete(id);
      else lexState.selectedIds.add(id);
      try { localStorage.setItem(LEX_SEL_KEY, JSON.stringify(Array.from(lexState.selectedIds))); } catch (e) {}
      renderLexList();
    }

    function startLexRound(customPool, labelOverride, forceAll) {
      let pool = customPool;
      if (!pool) {
        pool = lexState.source === "selected" ? LEXICAL_TERMS.filter(t => lexState.selectedIds.has(t.id))
          : lexState.source === "weak" ? getLexWeak() : LEXICAL_TERMS;
      }
      if (pool.length === 0) return;
      const ordered = lexState.order === "random" ? shuffle(pool) : pool.slice();
      const limit = (forceAll || lexState.count === "all") ? ordered.length : Math.min(Number(lexState.count), ordered.length);
      lexState.deck = ordered.slice(0, limit);
      lexState.orderLabel = labelOverride || (lexState.order === "sequential" ? "По списку" : "Случайно");
      lexState.index = 0;
      lexState.correct = 0;
      lexState.wrong = 0;
      lexState.streak = 0;
      lexState.bestStreak = 0;
      lexState.mistakes = [];
      lexState.checked = false;
      showView("lexTrainer");
      renderLexCard();
    }

    function buildLexHint(latin, level) {
      return latin.trim().split(/\s+/).map((part, idx) => {
        const hasComma = part.endsWith(",");
        const core = part.replace(/,$/, "");
        const chars = Array.from(core);
        if (chars.length <= 1) return (level === 1 ? "·" : core) + (hasComma ? "," : "");
        const reveal = idx === 0
          ? (level === 1 ? 1 : Math.min(chars.length - 1, Math.max(2, Math.ceil(chars.length * 0.45))))
          : (level === 1 ? 0 : 1);
        return (reveal > 0 ? chars.slice(0, reveal).join("") + "·".repeat(chars.length - reveal) : "·".repeat(chars.length)) + (hasComma ? "," : "");
      }).join(" ");
    }

    function renderLexCard() {
      const card = lexState.deck[lexState.index];
      if (!card) { renderLexResults(); return; }
      lexState.checked = false;
      lexState.hintLevel = 0;
      document.getElementById("lex-order-meta").textContent = lexState.orderLabel + " · ";
      document.getElementById("lex-current").textContent = String(lexState.index + 1);
      document.getElementById("lex-total").textContent = String(lexState.deck.length);
      document.getElementById("lex-correct").textContent = String(lexState.correct);
      document.getElementById("lex-wrong-text").textContent = formatErrorsLabel(lexState.wrong);
      const stWrap = document.getElementById("lex-streak-wrap");
      if (lexState.streak >= 2) { stWrap.textContent = "серия " + lexState.streak + " · "; stWrap.classList.remove("hidden"); }
      else stWrap.classList.add("hidden");

      document.getElementById("lex-progress-fill").style.width = Math.round((lexState.index / lexState.deck.length) * 100) + "%";
      document.getElementById("lex-prompt").textContent = card.meaning;

      const btnLexHint = document.getElementById("btn-lex-hint");
      btnLexHint.classList.remove("hidden");
      btnLexHint.disabled = false;
      btnLexHint.textContent = "Подсказка";
      document.getElementById("lex-hint").classList.add("hidden");

      const inp = document.getElementById("lex-answer-input");
      inp.value = "";
      inp.disabled = false;
      document.getElementById("btn-lex-submit").classList.remove("hidden");
      document.getElementById("btn-lex-next").classList.add("hidden");
      document.getElementById("lex-feedback-box").className = "feedback hidden";
      inp.focus();
    }

    function nextLexCard() {
      lexState.index += 1;
      if (lexState.index >= lexState.deck.length) renderLexResults();
      else renderLexCard();
    }

    function renderLexResults() {
      const answered = lexState.correct + lexState.wrong;
      const pct = answered > 0 ? Math.round((lexState.correct / answered) * 100) : 0;
      document.getElementById("lex-res-pct").textContent = pct + "%";
      document.getElementById("lex-res-ok").textContent = String(lexState.correct);
      document.getElementById("lex-res-err").textContent = String(lexState.wrong);
      document.getElementById("lex-res-subtitle").textContent =
        "Пройдено слов: " + answered + " из " + lexState.deck.length + (lexState.bestStreak >= 2 ? " · лучшая серия: " + lexState.bestStreak : "");

      const btnRetry = document.getElementById("btn-lex-retry-mistakes");
      const sec = document.getElementById("lex-mistakes-section");
      const tbody = document.getElementById("lex-mistakes-tbody");
      if (lexState.mistakes.length > 0) {
        btnRetry.classList.remove("hidden");
        btnRetry.textContent = "Повторить ошибки (" + lexState.mistakes.length + ")";
        sec.classList.remove("hidden");
        tbody.innerHTML = lexState.mistakes.map(m =>
          "<tr><td>" + escapeHtml(m.entry.meaning) + "</td><td class='term-cell'>" + escapeHtml(m.entry.latin) + "</td><td style='color:var(--err-text);'>" + escapeHtml(m.userAnswer) + "</td></tr>"
        ).join("");
      } else {
        btnRetry.classList.add("hidden");
        sec.classList.add("hidden");
        tbody.innerHTML = "";
      }
      showView("lexResults");
    }

    navLexical.addEventListener("click", () => {
      if (lexState.deck.length > 0 && lexState.index < lexState.deck.length && !views.lexTrainer.classList.contains("hidden")) {
        showView("lexTrainer");
      } else {
        showView("lexSetup");
      }
    });

    document.querySelectorAll("#lex-source-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        lexState.source = btn.dataset.lexsource;
        document.querySelectorAll("#lex-source-group button").forEach(b => b.classList.toggle("active", b === btn));
        syncLexCounts();
      });
    });
    document.querySelectorAll("#lex-order-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        lexState.order = btn.dataset.lexorder;
        document.querySelectorAll("#lex-order-group button").forEach(b => b.classList.toggle("active", b === btn));
      });
    });
    document.querySelectorAll("#lex-count-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        lexState.count = btn.dataset.lexcount;
        document.querySelectorAll("#lex-count-group button").forEach(b => b.classList.toggle("active", b === btn));
      });
    });
    document.querySelectorAll("#lex-filter-group button").forEach(btn => {
      btn.addEventListener("click", () => {
        lexState.filter = btn.dataset.lexfilter;
        document.querySelectorAll("#lex-filter-group button").forEach(b => b.classList.toggle("active", b === btn));
        renderLexList();
      });
    });

    document.getElementById("lex-search").addEventListener("input", renderLexList);
    function toggleLexShown() {
      const filtered = getLexFiltered();
      if (!filtered.length) return;
      const allShown = filtered.every(i => lexState.selectedIds.has(i.id));
      filtered.forEach(i => allShown ? lexState.selectedIds.delete(i.id) : lexState.selectedIds.add(i.id));
      try { localStorage.setItem(LEX_SEL_KEY, JSON.stringify(Array.from(lexState.selectedIds))); } catch (e) {}
      renderLexList();
    }
    document.getElementById("btn-lex-select-shown").addEventListener("click", toggleLexShown);
    document.getElementById("chk-lex-all").addEventListener("change", toggleLexShown);
    document.getElementById("btn-lex-clear").addEventListener("click", () => {
      lexState.selectedIds.clear();
      try { localStorage.setItem(LEX_SEL_KEY, "[]"); } catch (e) {}
      renderLexList();
    });
    document.getElementById("lex-tbody").addEventListener("change", e => {
      const chk = e.target.closest("input[data-lex-sel]");
      if (chk) toggleLexSelect(Number(chk.dataset.lexSel));
    });
    document.getElementById("lex-tbody").addEventListener("click", e => {
      const btn = e.target.closest("button[data-lex-toggle]");
      if (btn) toggleLexSelect(Number(btn.dataset.lexToggle));
    });

    document.getElementById("btn-lex-start").addEventListener("click", () => startLexRound());
    document.getElementById("btn-lex-train-selected").addEventListener("click", () => {
      const pool = LEXICAL_TERMS.filter(t => lexState.selectedIds.has(t.id));
      if (!pool.length) return;
      lexState.source = "selected";
      document.querySelectorAll("#lex-source-group button").forEach(b => b.classList.toggle("active", b.dataset.lexsource === "selected"));
      startLexRound(pool, "Выбранные · " + (lexState.order === "sequential" ? "по списку" : "случайно"), true);
    });

    document.getElementById("btn-lex-hint").addEventListener("click", () => {
      if (lexState.checked) return;
      const card = lexState.deck[lexState.index];
      if (!card) return;
      lexState.hintLevel = lexState.hintLevel === 0 ? 1 : 2;
      const hintEl = document.getElementById("lex-hint");
      hintEl.innerHTML = "Подсказка: <strong>" + escapeHtml(buildLexHint(card.latin, lexState.hintLevel)) + "</strong>";
      hintEl.classList.remove("hidden");
      const btn = document.getElementById("btn-lex-hint");
      if (lexState.hintLevel === 1) btn.textContent = "Ещё буквы";
      else { btn.textContent = "Подсказка открыта"; btn.disabled = true; }
      document.getElementById("lex-answer-input").focus();
    });

    document.getElementById("lex-answer-form").addEventListener("submit", async e => {
      e.preventDefault();
      if (lexState.checked || lexState.busy) return;
      const card = lexState.deck[lexState.index];
      if (!card) return;
      const inp = document.getElementById("lex-answer-input");
      const userAnswer = inp.value.trim();
      lexState.busy = true;
      try {
        const data = {is_correct: gradeLexical(userAnswer, card.latin)};
        lexState.checked = true;
        inp.disabled = true;
        document.getElementById("btn-lex-submit").classList.add("hidden");
        document.getElementById("btn-lex-hint").classList.add("hidden");
        document.getElementById("lex-hint").classList.add("hidden");
        const nextBtn = document.getElementById("btn-lex-next");
        nextBtn.classList.remove("hidden");
        nextBtn.textContent = lexState.index + 1 >= lexState.deck.length ? "К результатам →" : "Дальше →";

        const stat = lexState.progress[card.id] || { correct: 0, wrong: 0 };
        const fb = document.getElementById("lex-feedback-box");
        const ft = document.getElementById("lex-feedback-title");
        if (data.is_correct) {
          lexState.correct += 1;
          lexState.streak += 1;
          lexState.bestStreak = Math.max(lexState.bestStreak, lexState.streak);
          stat.correct += 1;
          fb.className = "feedback ok";
          ft.textContent = "✓ Верно";
        } else {
          lexState.wrong += 1;
          lexState.streak = 0;
          stat.wrong += 1;
          lexState.mistakes.push({ entry: card, userAnswer: userAnswer || "—" });
          fb.className = "feedback err";
          ft.textContent = "✕ Неверно";
        }
        lexState.progress[card.id] = stat;
        try { localStorage.setItem(LEX_PROG_KEY, JSON.stringify(lexState.progress)); } catch (err) {}

        document.getElementById("lex-feedback-detail").innerHTML =
          "<strong>Словарная форма:</strong> " + escapeHtml(card.latin) + " — " + escapeHtml(card.meaning);
        document.getElementById("lex-correct").textContent = String(lexState.correct);
        document.getElementById("lex-wrong-text").textContent = formatErrorsLabel(lexState.wrong);
        const stWrap = document.getElementById("lex-streak-wrap");
        if (lexState.streak >= 2) { stWrap.textContent = "серия " + lexState.streak + " · "; stWrap.classList.remove("hidden"); }
        else stWrap.classList.add("hidden");
        document.getElementById("lex-progress-fill").style.width = Math.round(((lexState.index + 1) / lexState.deck.length) * 100) + "%";
        nextBtn.focus();
      } finally {
        lexState.busy = false;
      }
    });

    document.getElementById("btn-lex-next").addEventListener("click", e => { e.preventDefault(); nextLexCard(); });
    document.getElementById("btn-lex-finish").addEventListener("click", renderLexResults);
    document.getElementById("btn-lex-back").addEventListener("click", () => showView("lexSetup"));
    document.getElementById("btn-lex-to-setup").addEventListener("click", () => showView("lexSetup"));
    document.getElementById("btn-lex-restart").addEventListener("click", () => startLexRound());
    document.getElementById("btn-lex-retry-mistakes").addEventListener("click", () => {
      if (lexState.mistakes.length) startLexRound(lexState.mistakes.map(m => m.entry), "Работа над ошибками", true);
    });

    async function removeWords(group, entries) {
      if (!entries.length || !confirm(`Удалить слов с этого устройства: ${entries.length}?`)) return;
      try { await library.remove(group, entries); await refreshWords(); }
      catch { storageWarning(); return; }
      const current = group === 'terms' ? state : lexState;
      for (const entry of entries) {
        current.selectedIds.delete(entry.id);
        delete current.progress[entry.id];
      }
      current.deck = [];
      try {
        localStorage.setItem(group === 'terms' ? SELECTED_KEY : LEX_SEL_KEY, JSON.stringify([...current.selectedIds]));
        localStorage.setItem(group === 'terms' ? PROGRESS_KEY : LEX_PROG_KEY, JSON.stringify(current.progress));
      } catch { storageWarning(); }
      if (group === 'terms') renderDictionary(document.getElementById('dict-search').value);
      else renderLexList();
    }
    document.getElementById('btn-delete-selected').onclick = () => removeWords('terms', getSelectedTerms(getDictionaryTerms()));
    for (const group of ['terms', 'lex']) {
      document.getElementById('restore-' + group).onclick = async () => {
        try {
          await library.restore(group, group === 'terms' ? seed : lexSeed);
          await refreshWords();
          if (group === 'terms') renderDictionary(document.getElementById('dict-search').value);
          else renderLexList();
        } catch { storageWarning(); }
      };
    }
    document.getElementById('btn-lex-delete').onclick = () => removeWords('lex', LEXICAL_TERMS.filter(t => lexState.selectedIds.has(t.id)));
    updatePromptPreview();
    syncAllCounts();
    syncLexCounts();
    document.querySelector('header').inert = false;
    document.querySelector('main').inert = false;
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {
      const el = document.getElementById('storage-status');
      el.classList.remove('hidden'); el.append(' Не удалось включить автономный запуск.');
    });
    })();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    all_terms = get_all_terms()
    return render_template_string(
        HTML_TEMPLATE,
        total_terms=len(all_terms),
        terms=all_terms,
        lexical_terms=LEXICAL_TERMS,
    )


@app.get('/sw.js')
def service_worker():
    response = app.send_static_file('sw.js')
    response.headers['Cache-Control'] = 'no-cache'
    return response


@app.route("/api/terms", methods=["GET", "POST"])
def api_terms():
    if request.method == "GET":
        return jsonify(get_all_terms())

    payload = request.get_json(silent=True) or {}
    if "batch" in payload:
        entries, invalid_lines = parse_terms_batch(str(payload.get("batch", "")))
        if not entries:
            return jsonify({"error": "Не удалось распознать ни одной строки."}), 400
        created = add_custom_terms(entries)
        return jsonify(
            {
                "added": created,
                "added_count": len(created),
                "invalid_lines": invalid_lines,
                "terms": get_all_terms(),
            }
        )

    term = str(payload.get("term", "")).strip()
    meaning = str(payload.get("meaning", "")).strip()
    if not term or not meaning:
        return jsonify({"error": "Заполните оба поля: терминоэлемент и значение."}), 400

    created = add_custom_terms([{"term": term, "meaning": meaning}])
    return jsonify({"added": created, "added_count": len(created), "terms": get_all_terms()})


@app.route("/api/terms/<int:term_id>", methods=["DELETE"])
def api_delete_term(term_id: int):
    deleted = delete_custom_term(term_id)
    if not deleted:
        return jsonify({"error": "Пользовательское слово не найдено."}), 404
    return jsonify({"deleted_id": term_id, "terms": get_all_terms()})


@app.route("/api/check", methods=["POST"])
def api_check():
    payload = request.get_json(silent=True) or {}
    term_id = payload.get("id")
    direction = payload.get("direction", "lat-to-ru")
    answer = str(payload.get("answer", ""))

    card = next((item for item in get_all_terms() if item["id"] == term_id), None)
    if not card:
        return jsonify({"error": "Term not found"}), 404

    result = check_answer(answer, card, direction)
    return jsonify(result)


@app.route("/api/lexical/check", methods=["POST"])
def api_lexical_check():
    payload = request.get_json(silent=True) or {}
    term_id = payload.get("id")
    answer = str(payload.get("answer", ""))

    entry = next((item for item in LEXICAL_TERMS if item["id"] == term_id), None)
    if not entry:
        return jsonify({"error": "Lexical term not found"}), 404

    return jsonify(check_lexical_answer(answer, entry))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
