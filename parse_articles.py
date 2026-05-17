from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from xml.etree import ElementTree as ET


ABSTRACT_RE = re.compile(
    r"^(?:abstract|a\s+b\s+s\s+t\s+r\s+a\s+c\s+t)\s*[:.\-\u2013\u2014]?\s*(.*)$",
    re.IGNORECASE,
)
INTRO_RE = re.compile(r"^(?:[ivxlcdm]+\.?\s+|\d+\.?\s+)?introduction\b", re.IGNORECASE)
BIBLIO_RE = re.compile(
    r"^(?:(?:[ivxlcdm]+|\d+)\.?\s+)?(?:references|bibliography|bibliographie|r[eé]f[eé]rences)\s*$",
    re.IGNORECASE,
)
CONCLUSION_RE = re.compile(
    r"^(?:(?:[ivxlcdm]+|\d+)\.?\s+)?(?:conclusion|conclusions|conclusion et perspectives)\b",
    re.IGNORECASE,
)
DISCUSSION_RE = re.compile(
    r"^(?:(?:[ivxlcdm]+|\d+)\.?\s+)?discussion\b",
    re.IGNORECASE,
)
BIBLIO_RE = re.compile(
    r"^(?:(?:[ivxlcdm]+|\d+)\.?\s+)?(?:references|bibliographical references|bibliography|"
    r"bibliographie|r[eé]f[eé]rences)\s*$",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BRACED_EMAIL_RE = re.compile(r"\{([^{}@]+)\}@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})")
NEXT_SECTION_RE = re.compile(
    r"^(?:keywords|index terms|introduction|(?:[ivxlcdm]+|\d+)\.?\s+[a-z].*|"
    r"related work|background|methods?|methodology|results|discussion|"
    r"conclusion|future work|references|bibliography)\b",
    re.IGNORECASE,
)
GENERIC_SECTION_RE = re.compile(r"^(?:(?:[ivxlcdm]+|\d+)\.?\s+)[A-Z][A-Za-z0-9 ,;:'()/-]{2,}$")

NOISE_RE = re.compile(
    r"licens|copyright|all rights|^c\s+\d{4}|^\d+$|^doi\b|^https?://|^www\.|"
    r"furnished to the author|education use|sharing with colleagues|other uses|"
    r"websites are prohibited|archiving and manuscript|encouraged to visit|"
    r"authors are permitted|word or tex form|institutional repository|requiring further information|"
    r"a\s+r\s+t\s+i\s+c\s+l\s+e\s+i\s+n\s+f\s+o|article history|received in revised form|"
    r"accepted \d|available online",
    re.IGNORECASE,
)

HEADER_NOISE_RE = re.compile(
    r"proceedings|conference|workshop|pages?\s+\d+|association for computational linguistics|"
    r"springer|copyright|\d{4}$|attached copy|author'?s personal copy|elsevier|"
    r"contents lists available|journal homepage|sciencedirect|compiled \w+ \d{1,2}, \d{4}|"
    r"article history",
    re.IGNORECASE,
)

AFFILIATION_WORDS = {
    "association",
    "avignon",
    "canada",
    "carnegie",
    "cedex",
    "center",
    "centre",
    "chemin",
    "cnrs",
    "college",
    "department",
    "departement",
    "ecole",
    "faculty",
    "federal",
    "france",
    "gandhinagar",
    "google",
    "grenoble",
    "india",
    "institute",
    "institut",
    "instituto",
    "ceri",
    "laboratoire",
    "laboratory",
    "lia",
    "linguistics",
    "marseille",
    "mexico",
    "montreal",
    "polytechnique",
    "pompeu",
    "quebec",
    "rambla",
    "research",
    "school",
    "spain",
    "sussex",
    "brighton",
    "brasil",
    "brazil",
    "ceara",
    "sobral",
    "universite",
    "universit",
    "universitari",
    "universidade",
    "university",
    "uk",
    "upf",
    "vannes",
}

TITLE_CONTINUATION_WORDS = {
    "a",
    "and",
    "for",
    "from",
    "in",
    "of",
    "on",
    "the",
    "to",
    "using",
    "with",
}

TITLE_CONTINUATION_TERMS = {
    "article",
    "boundary",
    "classification",
    "compression",
    "corpus",
    "evaluation",
    "metadata",
    "summarization",
    "systems",
    "task",
    "tasks",
    "units",
}


@dataclass(slots=True)
class ParsedArticle:
    source_filename: str
    title: str
    authors: str
    emails: list[str]
    affiliation: str
    abstract: str
    introduction: str
    body: str
    conclusion: str
    discussion: str
    biblio: str


PdfConverter = Callable[[Path], str]


def normalize_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip(" \t-")


def normalize_for_match(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char)).replace("?", "")


def text_lines(text: str) -> list[str]:
    return [line for line in (normalize_line(line) for line in text.splitlines()) if line]


def is_noise(line: str) -> bool:
    stripped = normalize_for_match(line).lower().strip()
    if NOISE_RE.search(stripped):
        return True
    if re.fullmatch(r"\d+(?:st|nd|rd|th)", stripped):
        return True
    if stripped == "letter" or stripped.startswith("letter communicated"):
        return True
    if stripped.startswith("communicated by"):
        return True
    if re.fullmatch(r"[\W_]+", stripped):
        return True
    return len(stripped) <= 2


def is_header_noise(line: str) -> bool:
    return is_noise(line) or HEADER_NOISE_RE.search(normalize_for_match(line)) is not None


def is_affiliation(line: str) -> bool:
    lowered = normalize_for_match(line).lower()
    if "@" in lowered:
        return True
    if re.search(r"\b\d{4,}\b", lowered):
        return True
    words = set(re.findall(r"[a-z]+", lowered))
    return bool(words & AFFILIATION_WORDS)


def looks_like_author(line: str) -> bool:
    simplified = normalize_for_match(line)
    if "/" in simplified or re.match(r"^\d", simplified.strip()):
        return False
    if is_affiliation(simplified):
        return False
    tokens = re.findall(r"[A-Za-z][A-Za-z'`-]*", simplified)
    if not 2 <= len(tokens) <= 30:
        return False

    particles = {"and", "da", "de", "del", "le", "van", "von"}
    important = [
        token
        for token in tokens
        if token.lower() not in particles and not (len(token) == 1 and token.islower())
    ]
    capitalized = sum(token[0].isupper() for token in important)
    connectors = simplified.count(",") + simplified.count("&")
    if " and " in simplified.lower() or simplified.lower().startswith("and "):
        connectors += 1

    return capitalized >= 2 and (connectors > 0 or capitalized == len(important))


def is_broken_name_fragment(line: str) -> bool:
    normalized = normalize_for_match(line)
    tokens = re.findall(r"[A-Za-z][A-Za-z'`-]*", normalized)
    return bool(tokens) and len(tokens) <= 2 and line.rstrip(" ,").endswith(("´", "`", "'"))


def should_extend_title(title_lines: list[str], line: str) -> bool:
    words = line.split()
    if not 1 <= len(words) <= 14:
        return False
    if any(separator in line for separator in (",", "@")):
        return False
    if "." in line or ":" in line:
        return False
    previous = title_lines[-1].split()[-1].lower()
    if previous in TITLE_CONTINUATION_WORDS:
        return True
    if previous.endswith("-") or "-" in previous:
        return not is_affiliation(line)
    if line[0].islower():
        return True
    if len(title_lines) == 1 and len(title_lines[0].split()) == 1:
        return True
    lower_words = {word.lower().strip(".,:;*") for word in words}
    if lower_words & TITLE_CONTINUATION_TERMS:
        return not is_affiliation(line)
    if looks_like_author(line) or is_affiliation(line):
        return False
    return False


def find_abstract_index(lines: list[str]) -> int | None:
    for index, line in enumerate(lines):
        if ABSTRACT_RE.match(line):
            return index
    return None


def extract_title_and_authors(lines: list[str], stop_index: int | None) -> tuple[str, str]:
    header_limit = stop_index if stop_index is not None else min(len(lines), 20)
    header = [line for line in lines[:header_limit] if not is_header_noise(line)]
    if not header:
        return "", ""

    title_lines = [header[0]]
    for line in header[1:]:
        if len(title_lines) < 3 and should_extend_title(title_lines, line):
            title_lines.append(line)
            continue
        break

    author_lines: list[str] = []
    for line in header[len(title_lines):]:
        if ABSTRACT_RE.match(line) or INTRO_RE.match(line):
            break
        if author_lines and author_lines[-1].rstrip(" ,").endswith(("´", "`", "'")):
            author_lines[-1] = f"{author_lines[-1].rstrip(' ,')} {clean_author_line(line)}".strip()
            continue
        if is_broken_name_fragment(line):
            author_lines.append(clean_author_line(line))
            continue
        if is_noise(line) or is_affiliation(line):
            if author_lines:
                continue
            continue
        if looks_like_author(line):
            author_lines.append(clean_author_line(line))
            continue
        if author_lines:
            break

    return " ".join(title_lines).strip(), ", ".join(author_lines)


def clean_author_line(line: str) -> str:
    cleaned = re.sub(r"[\[\]\\*†‡§⇑∗]", "", line)
    cleaned = re.sub(r"\b\d+(?:st|nd|rd|th)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(?:\s+|^)[a-z]\s*$", "", cleaned)
    cleaned = re.sub(r"\s*\d+\s*$", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip(" ,")


def clean_author_name_fragment(name: str) -> str:
    cleaned = re.sub(r"[\[\]\\*†‡§⇑∗]", "", name)
    cleaned = re.sub(r"\s*\d+\s*$", "", cleaned)
    cleaned = re.sub(r"(?:\s+|^)[a-z]\s*$", "", cleaned)
    cleaned = re.sub(r"^[a-z]\s+", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,")
    lowered = normalize_for_match(cleaned).lower()
    if is_affiliation(cleaned) or "/" in cleaned or "montr" in lowered:
        return ""
    if len(re.findall(r"[A-Za-z][A-Za-z'`-]*", normalize_for_match(cleaned))) < 2:
        return ""
    return cleaned


def extract_abstract(lines: list[str], abstract_index: int | None, title: str, authors: str) -> str:
    if abstract_index is not None and ABSTRACT_RE.match(lines[abstract_index]):
        match = ABSTRACT_RE.match(lines[abstract_index])
        collected = [match.group(1).lstrip(" .:-\u2013\u2014").strip()] if match and match.group(1).strip() else []
        start = abstract_index + 1
    elif abstract_index is not None:
        collected = []
        start = abstract_index
    else:
        collected = []
        start = skip_header(lines, title, authors)

    for line in lines[start:]:
        if collected and is_section_heading(line):
            break
        if ABSTRACT_RE.match(line):
            continue
        if is_noise(line) or (abstract_index is None and is_affiliation(line)):
            if collected:
                break
            continue
        if not collected and len(line) < 25:
            continue
        collected.append(line)

    return " ".join(collected).strip()


def extract_emails(text: str) -> list[str]:
    emails: list[str] = []
    normalized_text = re.sub(r"-\s*\n\s*", "", text)
    for email in EMAIL_RE.findall(normalized_text):
        if email not in emails:
            emails.append(email)
    for prefixes, domain in BRACED_EMAIL_RE.findall(normalized_text):
        for prefix in re.split(r"\s*,\s*", prefixes):
            prefix = prefix.strip()
            if not prefix:
                continue
            email = f"{prefix}@{domain}"
            if email not in emails:
                emails.append(email)
    return emails


def extract_biblio(lines: list[str]) -> str:
    for index, line in enumerate(lines):
        if BIBLIO_RE.match(line):
            collected = [candidate for candidate in lines[index + 1:] if not is_noise(candidate)]
            return " ".join(collected).strip()
    return ""


def is_section_heading(line: str) -> bool:
    return (
        NEXT_SECTION_RE.match(line) is not None
        or GENERIC_SECTION_RE.match(line) is not None
        or CONCLUSION_RE.match(line) is not None
        or BIBLIO_RE.match(line) is not None
    )


def find_section_index(lines: list[str], pattern: re.Pattern[str]) -> int | None:
    for index, line in enumerate(lines):
        if pattern.match(line):
            return index
    return None


def find_body_start_index(lines: list[str], intro_index: int | None, stop_indexes: list[int | None]) -> int | None:
    if intro_index is None:
        return None
    first_stop = min(
        [index for index in stop_indexes if index is not None and index > intro_index],
        default=len(lines),
    )
    for index in range(intro_index + 1, first_stop):
        line = lines[index]
        if is_section_heading(line) and not INTRO_RE.match(line):
            return index
    return None


def clean_section_heading(line: str, pattern: re.Pattern[str]) -> str:
    return pattern.sub("", line, count=1).lstrip(" .:-\u2013\u2014").strip()


def collect_section(
    lines: list[str],
    start_index: int | None,
    start_pattern: re.Pattern[str],
    stop_indexes: list[int | None],
) -> str:
    if start_index is None:
        return ""

    stop_candidates = [index for index in stop_indexes if index is not None and index > start_index]
    stop_index = min(stop_candidates) if stop_candidates else len(lines)
    first_line = clean_section_heading(lines[start_index], start_pattern)
    collected = [first_line] if first_line and not is_noise(first_line) else []
    collected.extend(line for line in lines[start_index + 1:stop_index] if not is_noise(line))
    return " ".join(collected).strip()


def find_first_section_after_abstract(
    lines: list[str],
    abstract_index: int | None,
    title: str,
    authors: str,
) -> int | None:
    start = abstract_index + 1 if abstract_index is not None else skip_header(lines, title, authors)
    for index in range(start, len(lines)):
        line = lines[index]
        if ABSTRACT_RE.match(line):
            continue
        if is_section_heading(line):
            return index
        if is_noise(line) or is_affiliation(line):
            continue
    return None


def collect_fallback_introduction(
    lines: list[str],
    start_index: int | None,
    stop_indexes: list[int | None],
) -> str:
    if start_index is None:
        return ""
    stop_candidates = [index for index in stop_indexes if index is not None and index > start_index]
    stop_index = min(stop_candidates) if stop_candidates else len(lines)
    collected = []
    for index in range(start_index, stop_index):
        line = lines[index]
        if index > start_index and is_section_heading(line):
            break
        if not is_noise(line):
            collected.append(line)
    return " ".join(collected).strip()


def extract_body(
    lines: list[str],
    intro_index: int | None,
    stop_indexes: list[int | None],
    title: str,
    authors: str,
    abstract: str,
) -> str:
    start_index = intro_index + 1 if intro_index is not None else skip_header(lines, title, authors)
    stop_candidates = [index for index in stop_indexes if index is not None and index > start_index]
    stop_index = min(stop_candidates) if stop_candidates else len(lines)
    collected = []
    abstract_seen = not abstract
    for line in lines[start_index:stop_index]:
        if abstract and not abstract_seen:
            if line in abstract or abstract.startswith(line):
                continue
            abstract_seen = True
        if not is_noise(line):
            collected.append(line)
    return " ".join(collected).strip()


def extract_affiliation(lines: list[str], stop_index: int | None, authors: str) -> str:
    if not authors:
        return ""
    header_limit = stop_index if stop_index is not None else min(len(lines), 25)
    author_names = split_author_names(authors)
    first_author_index: int | None = None
    for index, line in enumerate(lines[:header_limit]):
        if any(name and name in line for name in author_names):
            first_author_index = index
            break
    if first_author_index is None:
        return ""

    collected = []
    for line in lines[first_author_index + 1:header_limit]:
        if ABSTRACT_RE.match(line) or INTRO_RE.match(line):
            break
        normalized = normalize_for_match(line).lower()
        if (
            "a r t i c l e i n f o" in normalized
            or normalized.startswith("article history")
            or normalized.startswith("keywords")
            or normalized.startswith("received ")
            or normalized.startswith("accepted ")
            or normalized.startswith("available online")
        ):
            break
        if EMAIL_RE.search(line):
            continue
        if is_affiliation(line) and not is_noise(line):
            collected.append(line)
            continue
        if collected and not looks_like_author(line):
            collected.append(line)
    return " ".join(collected).strip()


def split_author_names(authors: str) -> list[str]:
    if not authors.strip():
        return []
    normalized = re.sub(r"\s+\band\b\s+", ", ", authors)
    names = [
        cleaned
        for name in normalized.split(",")
        if (cleaned := clean_author_name_fragment(name))
    ]
    return names or [authors.strip()]


def xml_text(text: str) -> str:
    return "".join(
        char
        for char in text
        if char in "\t\n\r" or ord(char) >= 0x20
    )


def skip_header(lines: list[str], title: str, authors: str) -> int:
    title_words = len(title.split())
    seen = 0
    index = 0
    for index, line in enumerate(lines):
        seen += len(line.split())
        if title_words and seen >= title_words:
            break
    if authors:
        author_parts = [part.strip() for part in re.split(r",| and ", authors) if part.strip()]
        for candidate_index in range(index + 1, min(index + 15, len(lines))):
            if any(part and part in lines[candidate_index] for part in author_parts):
                index = candidate_index
    return index + 1


def parse_article_text(text: str, source_filename: str) -> ParsedArticle:
    lines = text_lines(text)
    abstract_index = find_abstract_index(lines)
    title, authors = extract_title_and_authors(lines, abstract_index)
    abstract = extract_abstract(lines, abstract_index, title, authors)
    emails = extract_emails(text)
    affiliation = extract_affiliation(lines, abstract_index, authors)
    intro_index = find_section_index(lines, INTRO_RE)
    discussion_index = find_section_index(lines, DISCUSSION_RE)
    conclusion_index = find_section_index(lines, CONCLUSION_RE)
    biblio_index = find_section_index(lines, BIBLIO_RE)
    fallback_intro_index = None
    if intro_index is None:
        fallback_intro_index = find_first_section_after_abstract(lines, abstract_index, title, authors)
    body_start_index = find_body_start_index(
        lines,
        intro_index,
        [discussion_index, conclusion_index, biblio_index],
    )
    if intro_index is not None:
        introduction = collect_section(
            lines,
            intro_index,
            INTRO_RE,
            [body_start_index, discussion_index, conclusion_index, biblio_index],
        )
    else:
        introduction = collect_fallback_introduction(
            lines,
            fallback_intro_index,
            [discussion_index, conclusion_index, biblio_index],
        )
    body = extract_body(
        lines,
        body_start_index or intro_index or fallback_intro_index,
        [discussion_index, conclusion_index, biblio_index],
        title,
        authors,
        abstract,
    )
    discussion = collect_section(lines, discussion_index, DISCUSSION_RE, [conclusion_index, biblio_index])
    conclusion = collect_section(lines, conclusion_index, CONCLUSION_RE, [discussion_index, biblio_index])
    biblio = extract_biblio(lines)
    return ParsedArticle(
        source_filename,
        title,
        authors,
        emails,
        affiliation,
        abstract,
        introduction,
        body,
        conclusion,
        discussion,
        biblio,
    )


def convert_pdf_to_text(pdf_path: Path, pdftotext_command: str = "pdftotext") -> str:
    completed = subprocess.run(
        [pdftotext_command, "-raw", "-enc", "UTF-8", str(pdf_path), "-"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    return completed.stdout


def write_output(article: ParsedArticle, output_path: Path) -> None:
    payload = "\n".join(
        [article.source_filename, article.title, article.authors, article.abstract]
    )
    output_path.write_text(f"{payload}\n", encoding="utf-8")


def write_xml_output(article: ParsedArticle, output_path: Path) -> None:
    root = ET.Element("article")
    ET.SubElement(root, "preamble").text = xml_text(article.source_filename)
    ET.SubElement(root, "titre").text = xml_text(article.title)

    authors_element = ET.SubElement(root, "auteurs")
    author_names = split_author_names(article.authors)
    max_count = max(len(author_names), len(article.emails), 1 if article.authors or article.emails else 0)
    for index in range(max_count):
        author_element = ET.SubElement(authors_element, "auteur")
        ET.SubElement(author_element, "name").text = xml_text(author_names[index]) if index < len(author_names) else ""
        ET.SubElement(author_element, "mail").text = xml_text(article.emails[index]) if index < len(article.emails) else ""
        ET.SubElement(author_element, "affiliation").text = xml_text(article.affiliation)

    ET.SubElement(root, "abstract").text = xml_text(article.abstract)
    ET.SubElement(root, "introduction").text = xml_text(article.introduction)
    ET.SubElement(root, "body").text = xml_text(article.body)
    ET.SubElement(root, "conclusion").text = xml_text(article.conclusion)
    ET.SubElement(root, "discussion").text = xml_text(article.discussion)
    ET.SubElement(root, "biblio").text = xml_text(article.biblio)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=True)


def recreate_output_dir(output_dir: Path) -> None:
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)


def find_pdf_files(input_dir: Path) -> list[Path]:
    return sorted(path for path in input_dir.glob("*.pdf") if path.is_file())


def print_selected_pdf_files(pdf_files: list[Path]) -> None:
    print("PDF selectionnes :")
    for pdf_path in pdf_files:
        print(f"- {pdf_path.name}")


def choose_pdf_files(pdf_files: list[Path]) -> list[Path]:
    print("PDF disponibles :")
    for index, pdf_path in enumerate(pdf_files, start=1):
        print(f"{index}. {pdf_path.name}")
    print("A. Tous les fichiers")
    print("0. Quitter")

    while True:
        choice = input("Choix (ex: 1,3 ou A) : ").strip()
        if choice.lower() == "a":
            return pdf_files
        if choice == "0":
            return []
        selected_indexes: list[int] = []
        try:
            for item in choice.split(","):
                selected_indexes.append(int(item.strip()))
        except ValueError:
            print("Choix invalide.")
            continue

        if selected_indexes and all(1 <= index <= len(pdf_files) for index in selected_indexes):
            return [pdf_files[index - 1] for index in dict.fromkeys(selected_indexes)]
        print("Choix invalide.")


def choose_pdf_files_gui(pdf_files: list[Path]) -> list[Path] | None:
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        print("Tkinter indisponible, retour au menu texte.")
        return None

    try:
        root = tk.Tk()
    except tk.TclError:
        print("Impossible d'ouvrir la fenetre graphique, retour au menu texte.")
        return None

    selected_files: list[Path] = []
    variables = [tk.BooleanVar(value=False) for _ in pdf_files]

    def submit_selection() -> None:
        nonlocal selected_files
        selected_files = [
            pdf_path for pdf_path, selected in zip(pdf_files, variables) if selected.get()
        ]
        root.destroy()

    def select_all() -> None:
        for selected in variables:
            selected.set(True)

    def clear_all() -> None:
        for selected in variables:
            selected.set(False)

    def cancel_selection() -> None:
        selected_files.clear()
        root.destroy()

    root.title("Selection des PDF")
    root.geometry("520x420")
    root.minsize(360, 260)
    root.protocol("WM_DELETE_WINDOW", cancel_selection)

    main_frame = ttk.Frame(root, padding=12)
    main_frame.pack(fill="both", expand=True)

    ttk.Label(main_frame, text="Choisissez les PDF a parser :").pack(anchor="w")

    list_frame = ttk.Frame(main_frame)
    list_frame.pack(fill="both", expand=True, pady=(8, 12))

    canvas = tk.Canvas(list_frame, highlightthickness=0)
    scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
    checkboxes_frame = ttk.Frame(canvas)
    window_id = canvas.create_window((0, 0), window=checkboxes_frame, anchor="nw")

    def update_scroll_region(_: object) -> None:
        canvas.configure(scrollregion=canvas.bbox("all"))

    def resize_inner_frame(event: object) -> None:
        canvas.itemconfigure(window_id, width=event.width)

    checkboxes_frame.bind("<Configure>", update_scroll_region)
    canvas.bind("<Configure>", resize_inner_frame)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    for pdf_path, selected in zip(pdf_files, variables):
        ttk.Checkbutton(
            checkboxes_frame,
            text=pdf_path.name,
            variable=selected,
        ).pack(anchor="w", fill="x", padx=4, pady=2)

    buttons_frame = ttk.Frame(main_frame)
    buttons_frame.pack(fill="x")

    ttk.Button(buttons_frame, text="Parser selection", command=submit_selection).pack(
        side="left", padx=(0, 8)
    )
    ttk.Button(buttons_frame, text="Tout cocher", command=select_all).pack(side="left", padx=(0, 8))
    ttk.Button(buttons_frame, text="Tout decocher", command=clear_all).pack(side="left", padx=(0, 8))
    ttk.Button(buttons_frame, text="Annuler", command=cancel_selection).pack(side="right")

    root.mainloop()

    if selected_files:
        print_selected_pdf_files(selected_files)
    return selected_files


def process_directory(
    input_dir: Path,
    output_subdir: str,
    output_type: str = "text",
    converter: PdfConverter | None = None,
    selected_files: list[Path] | None = None,
) -> tuple[int, Path, list[str]]:
    pdf_files = selected_files if selected_files is not None else find_pdf_files(input_dir)
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in '{input_dir}'.")

    output_dir = input_dir / output_subdir
    recreate_output_dir(output_dir)

    failures: list[str] = []
    pdf_to_text = converter or convert_pdf_to_text
    for pdf_path in pdf_files:
        try:
            article = parse_article_text(pdf_to_text(pdf_path), pdf_path.name)
        except subprocess.CalledProcessError as exc:
            failures.append(f"{pdf_path.name}: pdftotext exit code {exc.returncode}")
            article = ParsedArticle(pdf_path.name, "", "", [], "", "", "", "", "", "", "")
        if output_type == "xml":
            write_xml_output(article, output_dir / f"{pdf_path.stem}.xml")
        else:
            write_output(article, output_dir / f"{pdf_path.stem}.txt")

    return len(pdf_files), output_dir, failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert PDF articles with pdftotext -raw, then extract text or XML metadata."
    )
    parser.add_argument("input_dir", type=Path, help="Directory containing PDF files.")
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "-t",
        "--text",
        action="store_true",
        help="Write Sprint 2 plain-text .txt outputs.",
    )
    output_group.add_argument(
        "-x",
        "--xml",
        action="store_true",
        help="Write Sprint 3 UTF-8 XML .xml outputs.",
    )
    parser.add_argument(
        "--output-subdir",
        default="output",
        help="Name of the subdirectory created inside input_dir.",
    )
    parser.add_argument(
        "--pdftotext",
        default="pdftotext",
        help="pdftotext executable name or full path.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all PDF files without opening the selection menu.",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Open a Tkinter selection window and fall back to the text menu if unavailable.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    input_dir = args.input_dir.resolve()
    if not input_dir.is_dir():
        parser.error(f"'{input_dir}' is not a directory.")

    try:
        available_pdf_files = find_pdf_files(input_dir)
        if not available_pdf_files:
            raise FileNotFoundError
        if args.all:
            selected_files = available_pdf_files
        elif args.gui:
            selected_files = choose_pdf_files_gui(available_pdf_files)
            if selected_files is None:
                selected_files = choose_pdf_files(available_pdf_files)
        else:
            selected_files = choose_pdf_files(available_pdf_files)
        if not selected_files:
            print("Aucun PDF selectionne.")
            return 0
        processed_count, output_dir, failures = process_directory(
            input_dir,
            args.output_subdir,
            output_type="xml" if args.xml else "text",
            converter=lambda pdf_path: convert_pdf_to_text(pdf_path, args.pdftotext),
            selected_files=selected_files,
        )
    except FileNotFoundError:
        parser.error(
            "pdftotext was not found or no PDF files were found. Install Poppler/pdftotext "
            "or pass the full path with --pdftotext."
        )

    print(f"Processed {processed_count} PDF file(s).")
    print(f"Output directory: {output_dir}")
    if failures:
        print("Conversion warning(s):")
        for failure in failures:
            print(f"- {failure}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
