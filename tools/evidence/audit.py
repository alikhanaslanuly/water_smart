import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ID_PREFIXES = "FR|NFR|VT|DIP|H|D|R|ADR|E|V|UC"
ID_REF = re.compile(rf"(?<![\w-])((?:{ID_PREFIXES})-\d{{1,2}})(?![\w-])")
ID_DEF_ROW = re.compile(rf"^\|\s*\**\s*((?:{ID_PREFIXES})-\d{{1,2}})(?![\w-])")
ID_DEF_HEAD = re.compile(rf"^#+\s+((?:{ID_PREFIXES})-\d{{1,2}})(?![\w-])")
REF_ST = re.compile(r"(?<![\w-])([ST])(\d{1,2})(?:\s*[–-]\s*\1?(\d{1,2}))?(?![\w-])")
DEF_ST = re.compile(r"\*\*\[?([ST]\d{1,2})\]?\*\*|^\|\s*\**\s*([ST]\d{1,2})(?![\w-])")
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
PLACEHOLDER = re.compile(r"\[date\]|\[date / pending\]|\[name\]|\[имя\]|\bTBD\b|\bTODO\b|\bpending\b", re.IGNORECASE)
STATUS_PHRASES = re.compile(r"not yet connected|mock data|not connected to the|is pending|not started", re.IGNORECASE)

SKIPPED_NAMES = {"audit-report.md", "results.md"}


def slug(heading):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"[`*_]", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def collect_files(root):
    files = [root / "README.md"] if (root / "README.md").exists() else []
    files += sorted(p for p in (root / "docs").rglob("*.md") if p.name not in SKIPPED_NAMES)
    return files


def read_lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def anchors_of(path, cache):
    if path not in cache:
        found = set()
        in_code = False
        for line in read_lines(path):
            if line.startswith("```"):
                in_code = not in_code
                continue
            m = None if in_code else HEADING.match(line)
            if m:
                found.add(slug(m.group(2)))
        cache[path] = found
    return cache[path]


def check_links(root, files):
    problems = []
    cache = {}
    for path in files:
        in_code = False
        for number, line in enumerate(read_lines(path), start=1):
            if line.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for match in LINK.finditer(line):
                target = match.group(1).strip("<>")
                if re.match(r"^[a-z]+:", target):
                    continue
                file_part, _, anchor = target.partition("#")
                resolved = path if not file_part else (path.parent / file_part).resolve()
                where = f"{path.relative_to(root)}:{number}"
                if not resolved.exists():
                    problems.append(f"{where}: link target '{file_part}' does not exist")
                elif anchor and resolved.suffix == ".md" and slug(anchor) not in anchors_of(resolved, cache):
                    problems.append(f"{where}: anchor '#{anchor}' not found in {resolved.name}")
    return problems


def check_ids(root, files):
    refs = defaultdict(set)
    defs = set()
    for path in files:
        rel = str(path.relative_to(root))
        for line in read_lines(path):
            for m in ID_REF.finditer(line):
                refs[m.group(1)].add(rel)
            for rx in (ID_DEF_ROW, ID_DEF_HEAD):
                m = rx.match(line)
                if m:
                    defs.add(m.group(1))
            for m in REF_ST.finditer(line):
                kind, first, last = m.group(1), int(m.group(2)), m.group(3)
                for n in range(first, int(last) + 1) if last and int(last) >= first else [first]:
                    refs[f"{kind}{n}"].add(rel)
            for m in DEF_ST.finditer(line):
                defs.add(m.group(1) or m.group(2))
    undefined = {i: sorted(f) for i, f in refs.items() if i not in defs}
    return undefined, len(refs)


def normalise(text):
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2014", "-").replace("\u2013", "-")
    text = re.sub(r"-\s*\n\s*", "-", text)
    return re.sub(r"\s+", " ", text).strip()


def loose(text):
    return normalise(text).replace("-", "")


def extract_qa(md_text):
    items = []
    for line in md_text.splitlines():
        q = re.match(r"^\*\*(Q\d+\..*?)\*\*\s*$", line)
        a = re.match(r"^\*\*Answer:\*\*\s*(.*)$", line)
        if q:
            items.append(("question", q.group(1)))
        elif a:
            items.append(("answer", a.group(1)))
    return items


def pdf_text(pdf):
    if not shutil.which("pdftotext"):
        return None
    out = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


def check_records_against_pdf(md_path, pdf_path):
    if not md_path.exists() and not pdf_path.exists():
        return None, []
    if not md_path.exists() or not pdf_path.exists():
        return None, ["interview record or source PDF is missing"]
    text = pdf_text(pdf_path)
    if text is None:
        return None, []
    haystack = loose(text)
    items = extract_qa(md_path.read_text(encoding="utf-8"))
    problems = [f"{kind} not found verbatim in the PDF: {normalise(value)[:90]}..." for kind, value in items if loose(value) not in haystack]
    return len(items), problems


def check_confirmations(records_path, confirm_dir):
    problems, open_items = [], []
    if not records_path.exists():
        return problems, open_items
    for line in read_lines(records_path):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 3 or not re.fullmatch(r"E-\d{2}", cells[0]):
            continue
        record, sent, received = cells
        files = sorted(confirm_dir.glob(f"{record}-confirmation.*")) if confirm_dir.exists() else []
        pending = "pending" in received.lower() or "[" in received
        if "[" in sent:
            open_items.append(f"{record}: date the written record was sent is not filled in")
        if pending:
            open_items.append(f"{record}: confirmation pending")
            if files:
                problems.append(f"{record}: table says pending but {files[0].name} exists")
        elif not files:
            problems.append(f"{record}: table says confirmed but no docs/evidence/confirmations/{record}-confirmation.* file exists")
    return problems, open_items


def list_matches(root, files, regex):
    out = []
    for path in files:
        for number, line in enumerate(read_lines(path), start=1):
            if regex.search(line):
                out.append(f"{path.relative_to(root)}:{number}: {line.strip()[:110]}")
    return out


def group_matches(root, files, regex):
    groups = defaultdict(list)
    for path in files:
        for number, line in enumerate(read_lines(path), start=1):
            for m in regex.finditer(line):
                groups[(str(path.relative_to(root)), m.group(0).lower())].append(number)
    return [f"{name}: `{text}` x{len(lines)} (lines {', '.join(str(n) for n in sorted(set(lines)))})" for (name, text), lines in sorted(groups.items())]


def build_report(root):
    files = collect_files(root)
    evidence = root / "docs" / "evidence"
    records = evidence / "interview-records-2026-10-21.md"
    link_problems = check_links(root, files)
    undefined, total_ids = check_ids(root, files)
    checked, pdf_problems = check_records_against_pdf(records, evidence / "expert-interviews-2026-10-21.pdf")
    confirm_problems, open_items = check_confirmations(records, evidence / "confirmations")
    placeholders = group_matches(root, files, PLACEHOLDER)
    status_lines = list_matches(root, files, STATUS_PHRASES)

    errors = len(link_problems) + len(undefined) + len(pdf_problems) + len(confirm_problems)
    out = ["# Evidence audit (generated)", "", f"Files scanned: {len(files)}. Distinct requirement, test, task, risk and source IDs referenced: {total_ids}.", "",
           f"**Errors: {errors}.** Items to review are listed separately and are not counted as errors.", ""]

    out += ["## 1. Links and anchors", ""]
    out += [f"- {p}" for p in link_problems] or ["No broken relative links or anchors."]

    out += ["", "## 2. IDs referenced but not defined", "",
            "An ID counts as defined when it opens a table row or a heading, or (sources) is a bold list label. Inline mentions do not count.", ""]
    out += [f"- {i} (used in {', '.join(f)})" for i, f in sorted(undefined.items())] or ["Every referenced ID is defined."]

    out += ["", "## 3. Interview records against the source PDF", ""]
    if checked is None and not pdf_problems:
        out.append("Skipped: no interview record and PDF pair found, or `pdftotext` is not installed.")
    else:
        if checked is not None:
            out.append(f"Questions and answers compared: {checked}.")
        out += [f"- {p}" for p in pdf_problems] or ["Every question and answer in the record appears verbatim in the PDF."]

    out += ["", "## 4. Respondent confirmations", ""]
    out += [f"- ERROR {p}" for p in confirm_problems]
    out += [f"- Open: {p}" for p in open_items] or ([] if confirm_problems else ["No open confirmations."])

    out += ["", "## 5. Placeholders and pending items (review)", ""]
    out += [f"- {p}" for p in placeholders] or ["None."]

    out += ["", "## 6. Status statements to re-check against the current state (review)", ""]
    out += [f"- {p}" for p in status_lines] or ["None."]
    return "\n".join(out) + "\n", errors


def main(argv):
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parents[2]
    report, errors = build_report(root)
    target = root / "docs" / "evidence" / "audit-report.md"
    target.write_text(report, encoding="utf-8")
    print(report)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
