"""
Readers for the texts that do not come from Project Gutenberg. build_library.py uses this file.

  Sefaria      sefaria.org publishes its library for reuse. Every book here is marked by Sefaria as
               public domain, CC0 or CC-BY, and the licence is stored with the book.
  Wikisource   read from the copy Wikimedia publishes for reuse (huggingface.co/datasets/wikimedia/wikisource),
               so Wikisource itself is never crawled. Needs:  pip install duckdb
  The Zohar    Nurho de Manhar's translation (1900-14), as transcribed by John Bruno Hare for sacred-texts.com.
               One file, fetched once, with his notice of attribution kept in the README. Needs pdftotext.
"""
import json, os, re, subprocess, time, urllib.parse, urllib.request
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "_downloads")
AGENT = {"User-Agent": "GabrielsIntern-library-builder/1.0 (https://github.com/RyanGautreaux/gabriels-intern)"}
OPEN = {"Public Domain", "CC0", "CC-BY"}

def saved(name, url):
    p = os.path.join(RAW, name)
    if not os.path.exists(p):
        os.makedirs(RAW, exist_ok=True)
        data = urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=300).read()
        open(p, "wb").write(data); time.sleep(0.5)
    return p

# ─── Tidying ────────────────────────────────────────────────────────────────
class Plain(HTMLParser):
    """Text without tags. Footnotes are left out, because they are a modern editor's words inside an old text."""
    def __init__(self): super().__init__(convert_charrefs=True); self.out, self.note = [], []
    def handle_starttag(self, tag, attrs):
        c = dict(attrs).get("class") or ""
        if self.note:
            if tag not in ("br", "img"): self.note.append(tag)
        elif "footnote" in c: self.note.append(tag)
        elif tag in ("br", "p", "div"): self.out.append(" ")
    def handle_endtag(self, tag):
        if self.note and tag in self.note:
            while self.note and self.note.pop() != tag: pass
    def handle_data(self, d):
        if not self.note: self.out.append(d)
def plain(s): p = Plain(); p.feed(s); p.close(); return re.sub(r"\s+", " ", re.sub(r"#(\d+)#", r"\1", "".join(p.out))).strip()
def squeeze(s): return re.sub(r"\s+", " ", re.sub(r"\[\d+\]", "", s.replace("\xa0", " "))).strip()

def cut(section, text, size=1000):
    """Cuts a long passage at sentence ends."""
    out, buf = [], ""
    for x in re.findall(r".{1,900}(?:[.!?;:][\"”’)]*\s|$)|.{1,900}(?:\s|$)", text):
        if buf and len(buf) + len(x) > size: out.append([section, buf.strip()]); buf = ""
        buf += x
    if len(buf.strip()) > 40: out.append([section, buf.strip()])
    return out

# ─── Sefaria ────────────────────────────────────────────────────────────────
_catalog = None
def sefaria_file(title, version):
    global _catalog
    if _catalog is None: _catalog = json.load(open(saved("sefaria_books.json", "https://raw.githubusercontent.com/Sefaria/Sefaria-Export/master/books.json"), encoding="utf-8"))["books"]
    hit = [b for b in _catalog if b["title"] == title and b["versionTitle"].startswith(version) and "[" not in b["versionTitle"][-6:]]
    if not hit: raise SystemExit(f"Sefaria has no '{version}' of {title}")
    j = json.load(open(saved("sefaria_" + re.sub(r"\W+", "_", title + "_" + version[:24]) + ".json", hit[0]["json_url"].replace(" ", "%20")), encoding="utf-8"))
    if j.get("license") not in OPEN: raise SystemExit(f"{title} ({version}) is '{j.get('license')}', not an open licence. Do not ship it.")
    return j

def leaves(node, path=()):
    if isinstance(node, str):
        if node.strip(): yield path, node
    elif isinstance(node, dict):
        for k, v in node.items(): yield from leaves(v, path + ((k,) if k else ()))
    else:
        for i, v in enumerate(node, 1): yield from leaves(v, path + (i,))

def sefaria(title, version, name=None, only=None, flat=False, unit="Chapter"):
    """[(section, text)] with sections such as 'Genesis 6:9-13' or 'Berakhot, Chapter 1'."""
    name = name or title; j = sefaria_file(title, version); out, cur = [], []
    def flush():
        if not cur: return
        (words, nums), _ = cur[0]; last = cur[-1][0][1]; head = ", ".join([name, *words]) if name else ", ".join(words)
        if flat: head += "".join(f", {unit} {n}" for n in nums[:1])
        elif nums: head += " " + ":".join(map(str, nums[:2])) + (f"-{last[1]}" if len(nums) > 1 and last[1] != nums[1] else "")
        many = len(cur) > 1 and not flat
        body = " ".join((f"{n[0][1][0]}:{n[0][1][1]} " if many and len(n[0][1]) > 1 else "") + n[1] for n in cur)
        out.extend(cut(head, body) if len(cur) == 1 or flat else [[head, body]]); cur.clear()
    for path, text in leaves(j["text"]):
        words, nums = tuple(p for p in path if isinstance(p, str)), tuple(p for p in path if isinstance(p, int))
        if only and not (words and words[0] in only): continue
        text = plain(text)
        if not re.search(r"[A-Za-z]{2}", text): continue
        if cur and (cur[0][0][0] != words or cur[0][0][1][:1] != nums[:1] or sum(len(c[1]) for c in cur) + len(text) > 950): flush()
        cur.append(((words, nums), text))
    flush(); return [q for q in out if len(q[1]) > 40]

TORAH = "Genesis Exodus Leviticus Numbers Deuteronomy".split()
TANAKH = TORAH + ["Joshua", "Judges", "I Samuel", "II Samuel", "I Kings", "II Kings", "Isaiah", "Jeremiah", "Ezekiel", "Hosea", "Joel", "Amos", "Obadiah", "Jonah", "Micah", "Nahum", "Habakkuk", "Zephaniah", "Haggai", "Zechariah", "Malachi", "Psalms", "Proverbs", "Job", "Song of Songs", "Ruth", "Lamentations", "Ecclesiastes", "Esther", "Daniel", "Ezra", "Nehemiah", "I Chronicles", "II Chronicles"]
def arabic(t): return re.sub(r"^(I+) ", lambda m: f"{len(m[1])} ", t)      # "II Kings" -> "2 Kings", as readers write it

def tanakh():
    out = []
    for t in TANAKH:
        ps = sefaria(t, "The Holy Scriptures A New Translation JPS 1917", arabic(t)); assert ps, t; out += ps
    return out
def rashi(): return [q for t in TORAH for q in sefaria(f"Rashi on {t}", "Pentateuch with Rashi's commentary by M. Rosenbaum")]
def mishnah():
    sefaria_file("Mishnah Berakhot", "Mishnah Yomit by Dr. Joshua Kulp")
    names = sorted({b["title"] for b in _catalog if b["versionTitle"].startswith("Mishnah Yomit by Dr") and b["categories"][0] == "Mishnah" and (b["title"].startswith("Mishnah ") or b["title"] == "Pirkei Avot")}); assert len(names) == 63, len(names)
    return [q for t in names for q in sefaria(t, "Mishnah Yomit by Dr. Joshua Kulp")]
RABBAH = [f"{b} Rabbah" for b in "Bereshit Shemot Vayikra Bamidbar Devarim Kohelet Ruth Eikhah Esther".split()] + ["Shir HaShirim Rabbah"]
def rabbah(): return [q for t in RABBAH for q in sefaria(t, "The Sefaria Midrash Rabbah, 2022")]
def ein_yaakov(): return sefaria("Ein Yaakov (Glick Edition)", "En Jacob, translated by SH Glick, 1916", "Talmud", flat=True)

# ─── The Zohar ──────────────────────────────────────────────────────────────
def zohar_manhar():
    pdf = saved("zohar_manhar.pdf", "https://www.markfoster.net/rn/zohar_and_book_of_judas.pdf"); txt = pdf[:-4] + ".txt"
    if not os.path.exists(txt): subprocess.run(["pdftotext", pdf, txt], check=True)
    t = open(txt, encoding="utf-8").read().replace("\f", "\n"); t = t[:t.index("THE GOSPEL OF JUDAS")]
    start = [m.start() for m in re.finditer(r"^THE OCCULT ORIGIN OF ALHIM", t, re.M)][-1]              # before this is the translator's own essay
    t = re.sub(r"^p\. \d+\s*$", "", t[start:], flags=re.M)
    out, head, folio, buf = [], "", "", []
    def flush():
        body = squeeze(" ".join(buf)); buf.clear()
        if len(body) > 60: out.extend(cut(head + (f" (folio {folio})" if folio else ""), body))
    lines = t.split("\n")
    for i, line in enumerate(lines):
        s = line.strip()
        if not s or re.match(r"(THE BOOK OF LIGHT|BY NURHO DE MANHAR|THE SEPHER HA-ZOHAR)", s): continue
        if not buf and head and re.fullmatch(r"[A-Z][A-Z .,'’-]{2,}", s): head = title_case(head + " " + s); continue        # a heading on two lines
        if re.fullmatch(r"[A-Z][A-Z .,'’-]{9,}", s): flush(); head = title_case(s); continue
        marks = re.findall(r"(?<=[\s.,;:!?\"')a-z])(\d{1,3}[ab])(?:-\d{1,3}[ab])?(?=\W|$)", " " + s)
        s = re.sub(r"(?<=[.,;:!?\"')a-z\s])\d{1,3}[ab](?:-\d{1,3}[ab])?(?=\W|$)", "", " " + s).strip()
        s = re.sub(r"\b((?:[1-3] )?[A-Z][a-z]{1,5}\.) ?(\d+:\d+(?:-\d+)?)", r"(\1 \2) ", s)                      # verse numbers from the margin
        buf.append(s)
        if marks:
            if sum(map(len, buf)) > 500: flush()
            folio = marks[-1]
    flush(); return out
def title_case(s):
    s = " ".join(w.capitalize() for w in s.strip(" .").split()); s = re.sub(r"(?<=\s)(Of|The|And|To|In|For|With|On|At|By|From|A|An|Or)(?=\s)", lambda m: m[0].lower(), s)
    return s

SONCINO_GENESIS = ["Introduction", "Bereshit", "Noach", "Lech Lecha", "Vayera", "Chayei Sara", "Toldot", "Vayetzei", "Vayishlach", "Vayeshev", "Miketz", "Vayigash", "Vayechi"]
def zohar_soncino():
    """Volumes 1 and 2 of the Soncino Zohar (Introduction and Genesis), published in 1931."""
    return sefaria("Zohar", "The Zohar; London, Soncino Press, 1933", "Zohar", only=SONCINO_GENESIS)

# ─── Wikisource ─────────────────────────────────────────────────────────────
_db = None
def wikisource(prefix):
    """{page title: text} for every page under a prefix, in reading order."""
    global _db
    import duckdb
    if _db is None:
        path = os.path.join(RAW, "wikisource.duckdb"); new = not os.path.exists(path); os.makedirs(RAW, exist_ok=True); _db = duckdb.connect(path)
        if new:
            base = "https://huggingface.co/datasets/wikimedia/wikisource/resolve/main/20231201.en/train-0000%d-of-00005.parquet"
            _db.execute("INSTALL httpfs; LOAD httpfs;")
            _db.execute("create table t as select title, text, url from read_parquet(?) where regexp_matches(title, ?)", [[base % i for i in range(5)], "^(Ante-Nicene Fathers|The Rig Veda|The Ramayana|Talmud \\(Rodkinson\\)|Masnavi I Ma|Infinite Life Sutra|Taoist teachings|The Classic of Filial|Kojiki \\(Horne|The Gospel of Barnabas|The Forgotten Books of Eden|The Lost Keys of Freemasonry)"])
    rows = _db.execute("select title, text from t where title = ? or starts_with(title, ?)", [prefix, prefix + "/"]).fetchall()
    if not rows: raise SystemExit(f"Wikisource copy has no pages under {prefix}")
    key = lambda s: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", re.sub(r"\b[IVXLC]+\b", lambda m: f"{roman(m[0]):04d}", s))]
    return dict(sorted(rows, key=lambda r: [str(x).zfill(6) if isinstance(x, int) else x for x in key(r[0])]))
ROM = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
def roman(s): v = [ROM[c] for c in s]; return sum(-x if i + 1 < len(v) and x < v[i + 1] else x for i, x in enumerate(v))

NOT_TEXT = re.compile(r"(introduct|preface|elucidation|contents|title page|synoptical|translator|editor|synopsis|appendix$|addenda|dedication|errata|index|explanatory remarks|general introduction)", re.I)
def lost_word(s): return re.sub(r"^(\d+\.\s+)?(?=[a-z,;])", r"\1… ", s)       # the published copy drops a decorated first word here and there

def shorten(h):
    """A chapter summary that runs to several sentences is cut to what fits a label."""
    h = h.strip(" ."); return h if len(h) < 110 else next((h[:m.start()] for m in reversed(list(re.finditer(r"[.;:] ", h[:110])))), h[:100].rsplit(" ", 1)[0] + "…")

def by_heading(where, text, heads):
    """Splits one long page at its own headings. heads is a pattern whose first group is the label."""
    out, marks = [], list(re.finditer(heads, text, re.M))
    for m, nx in zip(marks, marks[1:] + [None]): out += cut(f"{where}, {squeeze(m[1])}", lost_word(squeeze(text[m.end():nx.start() if nx else len(text)])))
    return out

def father(prefix, short="", skip=None, rename={}, heads=None):
    """One work from the Ante-Nicene Fathers. Chapters are either separate pages or headings inside one long page."""
    out = []
    for title, text in wikisource("Ante-Nicene Fathers/" + prefix).items():
        path = title[len("Ante-Nicene Fathers/" + prefix):].strip("/").split("/"); path = [p for p in path if p]
        if any(NOT_TEXT.search(p) for p in path) or (skip and re.search(skip, title)) or re.match(r"\s*Contents", text): continue
        keep = []                                                     # "Against Heresies/Book I/Chapter 3" without repeating the work's own name
        for p in path:
            p = rename.get(p, p)
            if p.lower() not in (short.lower(), prefix.split("/")[-1].lower()) and p not in keep: keep.append(p)
        text = re.sub(r"[—–-]{5,}", "\n\n", text.replace("\xa0", " "))
        if heads: out += by_heading(", ".join(keep) or short, text, heads); continue
        n = re.match(r"\s*Chapter\s+([IVXLC]+)\.", text)
        if n and keep and re.fullmatch(r"Part \d+", keep[-1]): keep[-1] = f"Chapter {roman(n[1])}"      # the site's part numbers run one ahead of the book's chapters
        marks = list(re.finditer(r"^\s*(?:Chapter|Chap\.|CHAPTER)\s+([IVXLC]+|\d+)\b\.?\s*(?:—|-|–)?\s*(.*?)\n\s*\n", text, re.M | re.S))
        marks = [m for m in marks if len(m[2]) < 400]
        if len(marks) > 2:
            for m, nx in zip(marks, marks[1:] + [None]):
                n = m[1] if m[1].isdigit() else roman(m[1]); h = squeeze(m[2]).strip(" .")
                out += cut(", ".join([*keep, f"Chapter {n}"]) + (f": {shorten(h)}" if h else ""), lost_word(squeeze(text[m.end():nx.start() if nx else len(text)])))
            continue
        blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()]; h = ""
        while blocks and len(blocks[0]) < 260 and len(blocks) > 1 and (re.match(r"\s*(Chapter|Chap\.|Section|Part|Book|[IVXLC]+\.)", blocks[0]) or not re.search(r"[.!?][”’\"]?\s*$", blocks[0]) or len(blocks[0]) < 90):
            m = re.search(r"—\s*(.+)", squeeze(blocks.pop(0))); h = m[1].strip(" .") if m and not h else h
        where = ", ".join(keep) or short
        out += cut(where + (f": {shorten(h)}" if h and h.lower() not in where.lower() else ""), lost_word(squeeze(" ".join(blocks))))
    assert out, prefix
    return out

INFANCY = {"Gospel of Thomas: Latin Form": "Infancy Gospel of Thomas (Latin)", "Gospel of Thomas: First Greek Form": "Infancy Gospel of Thomas (Greek A)", "Gospel of Thomas: Second Greek Form": "Infancy Gospel of Thomas (Greek B)", "Various Acts of Thomas": "Acts of Thomas"}
def nt_apocrypha():      # the "Gospel of Thomas" here is the childhood stories, not the sayings found at Nag Hammadi, so it is renamed
    return father("Volume VIII/Apocrypha of the New Testament", rename=INFANCY)
def later_finds():
    out = []
    for w in ["The Gospel of Peter", "The Apocalypse of Peter", "The Vision of Paul", "The Apocalypse of the Virgin", "The Apocalypse of Sedrach", "The Testament of Abraham", "The Acts of Xanthippe and Polyxena", "The Narrative of Zosimus"]:
        out += [[w if s in ("", w) or w.lower() in s.lower() and len(s) < len(w) + 24 else f"{w}, {s}", x] for s, x in father(f"Volume IX/{w}", w)]
    return out
def fathers():
    out = []
    for p, n in [("Volume VII/The Teaching of the Twelve Apostles", "Didache (Teaching of the Twelve Apostles)"), ("Volume I/First Epistle to the Corinthians", "First Epistle of Clement"), ("Volume I/The Epistle of Barnabas", "Epistle of Barnabas"), ("Volume I/Epistle to Diognetus", "Epistle to Diognetus"), ("Volume I/Epistle of Polycarp to the Philippians", "Epistle of Polycarp"), ("Volume I/The Martyrdom of Polycarp", "Martyrdom of Polycarp"), ("Volume II/The Pastor of Hermas", "Shepherd of Hermas"), ("Volume I/The First Apology", "Justin Martyr, First Apology"), ("Volume I/Dialogue with Trypho", "Justin Martyr, Dialogue with Trypho")]:
        out += [[n if s in ("", n, p.split("/")[-1]) else f"{n}, {s}", x] for s, x in father(p, p.split("/")[-1], heads=r"^((?:Vision|Commandment|Similitude) [A-Z][a-z]+)\.?\s*$" if "Hermas" in p else None)]
    return [[re.sub(r"Hermas, Book \w+, ", "Hermas, ", a), b] for a, b in out]

def talmud():
    out = []; tract = {"Book 1": "Tract Sabbath", "Book 2": "Tract Erubin", "Book 3": "Tract Pesachim"}
    for title, text in wikisource("Talmud (Rodkinson)").items():
        m = re.fullmatch(r"Talmud \(Rodkinson\)/(Book [123])/(Rosh Hashana |Shekalim )?Chapter (\d+)", title)
        if m: out += cut(f"{'Tract ' + m[2].strip() if m[2] else tract[m[1]]}, Chapter {m[3]}", lost_word(squeeze(text)))
    assert len({q[0] for q in out}) == 24 + 10 + 8 + 4 + 10, len({q[0] for q in out}); return out

def rig_veda():
    out = []
    for title, text in wikisource("The Rig Veda").items():
        m = re.fullmatch(r"The Rig Veda/Mandala (\d+)/Hymn (\d+)", title)
        if m: out += cut(f"Book {m[1]}, Hymn {m[2]}", squeeze(text))
    n = len({q[0] for q in out}); assert n > 1000, n; return out

def ramayana():
    out = []
    for title, text in wikisource("The Ramayana").items():
        m = re.fullmatch(r"The Ramayana/Book ([IVX]+)/Canto ([IVXLC]+)[:.]? ?(.*)", title)
        if m: out += cut(f"Book {roman(m[1])}, Canto {roman(m[2])}" + (f": {m[3]}" if m[3] else ""), squeeze(text))
    return out

def simple(prefix, label=None, part="", split=None, cutoff=None, subs=True):
    """A book whose chapters are pages. Headings inside a page become part of the label when they are short."""
    out = []
    for title, text in wikisource(prefix).items():
        tail = title[len(prefix):].strip("/")
        if NOT_TEXT.search(tail) or (part and not re.search(part, tail)): continue
        head = ", ".join(x for x in [label, "" if tail == label else tail] if x); sub, buf = "", []
        if cutoff: text = re.sub(cutoff, "\n\n", text, flags=re.S)
        def flush():
            if buf: out.extend(cut(": ".join(x for x in (head, shorten(sub)) if x) or prefix, squeeze(" ".join(buf)))); buf.clear()
        for b in re.split(r"\n\s*\n", text) if not split else re.split(split, text):
            ls = [l.strip() for l in b.strip().split("\n") if l.strip()]
            if not ls: continue
            if subs and len(ls[0]) < 90 and not re.search(r"[‘“\"]|: |\b'|\b(said|replied)\b", "" if ls[0].startswith("STORY ") else ls[0]) and (ls[0].startswith("STORY ") or not re.search(r"[.!?,;:][\"”’]?$", ls[0])) and re.match(r"[A-Z(]", ls[0]) and (ls[0].startswith("STORY ") or len(ls) == 1 or len(ls[1]) > 90):
                if not re.fullmatch(r"(book|chapter|part) [ivxlc\d]+", ls[0], re.I): flush(); sub = ls[0].title() if ls[0].isupper() else ls[0]
                ls = ls[1:]
            buf += ls
        flush()
    assert out, prefix
    return out

def masnavi(): return simple("Masnavi I Ma'navi", cutoff=r"\n\s*NOTES?:\s*\n.*?(?=\n\s*(?:STORY|EPILOGUE|PROLOGUE)\b|\Z)|\nNext: The Masnavi.*")
def filial_piety(): return [q for q in simple("The Classic of Filial Piety (Legge)", split=r"\n(?= - [A-Z])|\n\s*\n", cutoff=r"^\s*The Classic of Filial Piety")]
def barnabas():
    """222 chapters. The first 27 have titles, the rest are a number alone on a line, so each must follow the last."""
    t = wikisource("The Gospel of Barnabas")["The Gospel of Barnabas/The Gospel of Barnabas"]; out, n, marks = [], 1, []
    for m in re.finditer(r"^[ =]*(\d+)(?: - (.+?)|\.?)[ =]*$", t, re.M):
        if int(m[1]) == n: marks.append(m); n += 1
    assert n == 223, n
    for m, nx in zip(marks, marks[1:] + [None]): out += cut(f"Chapter {m[1]}" + (f": {shorten(m[2])}" if m[2] else ""), squeeze(t[m.end():nx.start() if nx else len(t)]))
    return out
def eden(page, name):
    """The 1926 editor put a line of his own summary over many chapters. Those lines are left out."""
    t = wikisource("The Forgotten Books of Eden")[f"The Forgotten Books of Eden/{page}"]; out = []; marks = list(re.finditer(r"^ *Chapter (\d+)\b.*$", t, re.M))
    for i, (m, nx) in enumerate(zip(marks, marks[1:] + [None]), 1):
        assert int(m[1]) == i, (page, m[1], i)
        body = t[m.end():nx.start() if nx else len(t)].strip(); first = re.search(r"^ *1\.? ", body, re.M)
        body = body[first.start():] if first else re.split(r"\n\s*\n", body, maxsplit=1)[-1] if name.startswith("Psalms") else body
        out += cut(f"{name}, Chapter {m[1]}", squeeze(body))
    return out
