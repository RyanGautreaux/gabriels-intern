"""
Builds the /library folder that Gabriel's Intern reads from.

The app used to pull pages from sacred-texts.com while you waited. That site's terms
do not allow scraping, and it now blocks apps, so the texts ship with the app instead.
They are public-domain translations from Project Gutenberg.

Run it only when you want to add or change books:   python scripts/build_library.py
Books are saved in scripts/_downloads so they are only downloaded once.
"""
import json, os, re, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW, OUT = os.path.join(HERE, "_downloads"), os.path.join(HERE, "..", "library")

# tradition id -> list of (Gutenberg number, short title, translator/author, kind)
# kind: "text" = the scripture or myth itself, "study" = a scholar writing about it
B = {
 "bible": [(10,"The Bible, King James Version","","text"),(124,"The Apocrypha, King James Version","","text"),(77935,"The Book of Enoch","trans. R. H. Charles","text")],
 "quran": [(2800,"The Koran","trans. J. M. Rodwell","text"),(61724,"The Mesnevi of Rumi, Book 1","trans. James W. Redhouse","text"),(73140,"Religious and Moral Teachings of Al-Ghazzali","trans. Syed Nawab Ali","text")],
 "hinduism": [(3283,"The Upanishads","trans. Swami Paramananda","text"),(2388,"The Song Celestial (Bhagavad Gita)","trans. Edwin Arnold","text"),(2526,"The Yoga Sutras of Patanjali","trans. Charles Johnston","text"),(12333,"The Mahabharata, Vana Parva, Part 2","trans. Kisari Mohan Ganguli","text"),(12894,"Vedic Hymns, in Sacred Books of the East","trans. F. Max Müller","text")],
 "buddhism": [(2017,"The Dhammapada","trans. F. Max Müller","text"),(35895,"The Gospel of Buddha","compiled by Paul Carus","text"),(64623,"The Diamond Sutra","trans. William Gemmell","text"),(79267,"The Lotus of the Wonderful Law","trans. W. E. Soothill","text"),(12894,"Life of Buddha, in Sacred Books of the East","trans. Samuel Beal","text")],
 "taoism": [(216,"The Tao Teh King","trans. James Legge","text"),(59709,"Chuang Tzu","trans. Herbert A. Giles","text")],
 "egyptian": [(69566,"The Egyptian Book of the Dead","trans. P. Le Page Renouf","text"),(9411,"Legends of the Gods","trans. E. A. Wallis Budge","text"),(7145,"The Book of the Dead","E. A. Wallis Budge","study"),(11277,"Egyptian Ideas of the Future Life","E. A. Wallis Budge","study")],
 "gnostic": [(76266,"Pistis Sophia","trans. G. Horner","text"),(35735,"The Gnostic Crucifixion","G. R. S. Mead","study")],
 "kabbalah": [(8547,"Pirke Avot: Sayings of the Fathers","trans. Joseph I. Gorfinkle","text"),(14368,"Hebraic Literature: Talmud, Midrashim and Kabbala","ed. Maurice H. Harris","text"),(1493,"The Legends of the Jews, Volume 1","Louis Ginzberg","text"),(69243,"The Kabbalah","Christian D. Ginsburg","study")],
 "zoroastrian": [(12894,"The Zend-Avesta, in Sacred Books of the East","trans. James Darmesteter","text")],
 "norse": [(73533,"The Poetic Edda","trans. Henry Adams Bellows","text"),(18947,"The Younger Edda","trans. Rasmus B. Anderson","text")],
 "greek": [(348,"Hesiod, the Homeric Hymns and Homerica","trans. Hugh G. Evelyn-White","text"),(2199,"The Iliad","trans. Samuel Butler","text"),(1727,"The Odyssey","trans. Samuel Butler","text"),(1658,"Plato, Phaedo","trans. Benjamin Jowett","text"),(1572,"Plato, Timaeus","trans. Benjamin Jowett","text"),(21765,"Ovid, Metamorphoses I-VII","trans. Henry T. Riley","text"),(26073,"Ovid, Metamorphoses VIII-XV","trans. Henry T. Riley","text")],
 "celtic": [(5160,"The Mabinogion","trans. Lady Charlotte Guest","text"),(14465,"Gods and Fighting Men","Lady Gregory","text")],
 "masonic": [(19447,"Morals and Dogma","Albert Pike","text"),(11937,"The Symbolism of Freemasonry","Albert G. Mackey","study"),(30118,"Masonic Monitor","George Thornburgh","text"),(18136,"The Mysteries of Free Masonry","William Morgan","text"),(19049,"The Builders","Joseph Fort Newton","study"),(35350,"Mysteries of the Rosie Cross","Anonymous","study")],
 "alchemy": [(14209,"The Kybalion","Three Initiates","text"),(43240,"Alchemy: Ancient and Modern","H. Stanley Redgrove","study"),(68687,"Lives of Alchemystical Philosophers","A. E. Waite","study")],
 "native": [(45634,"Myths of the Cherokee","James Mooney","text"),(60165,"Navaho Legends","trans. Washington Matthews","text"),(8567,"The Iroquois Book of Rites","ed. Horatio Hale","text"),(341,"Myths and Legends of the Sioux","Marie L. McLaughlin","text"),(48342,"Outlines of Zuñi Creation Myths","Frank Hamilton Cushing","text")],
 "african": [(34655,"Folk Stories from Southern Nigeria","Elphinstone Dayrell","text"),(66923,"West African Folk-Tales","W. H. Barker and Cecilia Sinclair","text"),(67426,"Bantu Beliefs and Magic","C. W. Hobley","study"),(46501,"Some Zulu Customs and Folk-lore","L. H. Samuelson","study")],
 "pacific": [(32601,"Legends of Ma-ui","W. D. Westervelt","text"),(20299,"Unwritten Literature of Hawaii","trans. Nathaniel B. Emerson","text"),(39195,"Legends of Gods and Ghosts","W. D. Westervelt","text"),(54610,"Te Tohunga: Legends of the Maoris","W. Dittmer","text")],
 "shinto": [(46038,"Shinto (the Way of the Gods)","W. G. Aston","study"),(55973,"Shinto: The Ancient Religion of Japan","W. G. Aston","study")],
 "jain": [(11897,"On the Indian Sect of the Jainas","Georg Bühler","study")],
 "sikh": [(6519,"Songs of Kabir","trans. Rabindranath Tagore","text"),(53510,"Sketch of the Sikhs","John Malcolm","study")],
 "confucian": [(3330,"The Analects of Confucius","trans. James Legge","text"),(9394,"The Shih King (Book of Poetry)","trans. James Legge","text"),(10056,"Chinese Literature: Analects, Mencius and more","ed. Epiphanius Wilson","text")],
 "sumerian": [(11000,"An Old Babylonian Version of the Gilgamesh Epic","Morris Jastrow and Albert T. Clay","text"),(18897,"The Epic of Gilgamish","trans. Stephen Langdon","text"),(7096,"The Babylonian Story of the Deluge","E. A. Wallis Budge","text"),(9914,"The Babylonian Legends of the Creation","E. A. Wallis Budge","text"),(10887,"Babylonian and Assyrian Literature","ed. Epiphanius Wilson","text"),(48094,"Sumerian Hymns","trans. Frederick A. Vanderburgh","text")],
}
# "Sacred Books of the East" (12894) is an anthology: use only the part that belongs to each tradition.
SLICE = {("hinduism",12894):("VEDIC HYMNS","SELECTIONS FROM THE ZEND-AVESTA"),("zoroastrian",12894):("SELECTIONS FROM THE ZEND-AVESTA","THE DHAMMAPADA"),("buddhism",12894):("LIFE OF BUDDHA",None)}

BIBLE = "Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges Ruth 1_Samuel 2_Samuel 1_Kings 2_Kings 1_Chronicles 2_Chronicles Ezra Nehemiah Esther Job Psalms Proverbs Ecclesiastes Song_of_Solomon Isaiah Jeremiah Lamentations Ezekiel Daniel Hosea Joel Amos Obadiah Jonah Micah Nahum Habakkuk Zephaniah Haggai Zechariah Malachi Matthew Mark Luke John Acts Romans 1_Corinthians 2_Corinthians Galatians Ephesians Philippians Colossians 1_Thessalonians 2_Thessalonians 1_Timothy 2_Timothy Titus Philemon Hebrews James 1_Peter 2_Peter 1_John 2_John 3_John Jude Revelation".split()

def fetch(n):
    p = os.path.join(RAW, f"{n}.txt")
    if not os.path.exists(p):
        os.makedirs(RAW, exist_ok=True)
        req = urllib.request.Request(f"https://gutenberg.pglaf.org/cache/epub/{n}/pg{n}.txt", headers={"User-Agent": "GabrielsIntern-library-builder/1.0"})
        open(p, "wb").write(urllib.request.urlopen(req, timeout=60).read()); time.sleep(2)   # Gutenberg asks for a pause
    t = open(p, encoding="utf-8-sig", errors="replace").read().replace("\r\n", "\n")
    if re.search(r"COPYRIGHTED Project Gutenberg", t[:3000]): raise SystemExit(f"{n} is under copyright. Do not ship it.")
    a = re.search(r"\*\*\* ?START OF TH\w+ PROJECT GUTENBERG.*?\*\*\*", t, re.S); z = re.search(r"\*\*\* ?END OF TH\w+ PROJECT GUTENBERG", t)
    return t[a.end():z.start()]

ROM = {"I":1,"V":5,"X":10,"L":50,"C":100,"D":500,"M":1000}
def roman(s):
    v = [ROM[c] for c in s]; return sum(-x if i+1 < len(v) and x < v[i+1] else x for i, x in enumerate(v))
def tidy(s): return re.sub(r"\s+", " ", re.sub(r"\[(?:\d+|Footnote[^\]]*)\]", "", s.replace("_", ""))).strip(" .")
def nice(s):
    s = tidy(s)
    m = re.match(r"SURA ([IVXLC]+)\.?\d*\.?-+(.*)", s)
    if m: return f"Sura {roman(m[1])}, {re.sub(r' *[\[(].*', '', m[2]).title().replace(chr(39)+'S', chr(39)+'s')}"
    if s.isupper() and len(s) > 5:
        s = re.sub(r"[^\W\d_]+(?:['’][^\W\d_]+)?", lambda w: w[0] if re.fullmatch(r"[IVXLC]+[A-D]?", w[0]) else w[0].capitalize(), s)
        s = re.sub(r"(?<=\s)(Of|The|And|To|In|For|With|On|At|By|From|A|An)(?=\s)", lambda w: w[0].lower(), s)
    return s

def bible(t, names):
    """Splits on 6:9-style verse numbers so every passage carries its exact chapter and verse."""
    out, book, prev = [], -1, (0, 0); vs = []
    parts = re.split(r"(?<![\d:])(\d{1,3}):(\d{1,3})\s+", t)
    for c, v, x in zip(parts[1::3], parts[2::3], parts[3::3]):
        c, v = int(c), int(v)
        if (c, v) == (1, 1): book += 1
        x = re.split(r"\n\s*\n\s*\n", x)[0]                     # stops before the next book's title
        if 0 <= book < len(names): vs.append((names[book], c, v, tidy(x)))
    cur = []
    def flush():
        if cur:
            n, c = cur[0][0], cur[0][1]; a, z = cur[0][2], cur[-1][2]
            out.append([f"{n} {c}:{a}" + (f"-{z}" if z != a else ""), " ".join(f"{q[1]}:{q[2]} {q[3]}" for q in cur)]); cur.clear()
    for q in vs:
        if cur and (q[0] != cur[0][0] or q[1] != cur[0][1] or sum(len(x[3]) for x in cur) > 650): flush()
        cur.append(q)
    flush(); return out, book + 1

APOC = [("The First Book of Esdras","1 Esdras"),("The Second Book of Esdras","2 Esdras"),("The Book of Tobit","Tobit"),("The Book of Judith","Judith"),("The Greek Additions to Esther","Additions to Esther"),("The Book of Wisdom","Wisdom"),("The Book of Sirach","Sirach"),("The Book of Baruch","Baruch"),("The Song of the Three Holy Children","Song of the Three Children"),("[The History of Susanna","Susanna"),("The History of the Destruction of","Bel and the Dragon"),("The Prayer of Manasses","Prayer of Manasses"),("The First Book of the Maccabees","1 Maccabees"),("The Second Book of the Maccabees","2 Maccabees")]
def apocrypha(t):
    hits = sorted((m.start(), n) for h, n in APOC for m in [re.search(rf"^{re.escape(h)}.*$", t, re.M)] if m)
    out = []
    for (a, n), (z, _) in zip(hits, hits[1:] + [(len(t), "")]):
        x = t[a:z]; parts = re.split(r"(?<![\d:])(\d{1,3}):(\d{1,3})\s+", x); cur = []
        if len(parts) < 10: out += [[n, q[1]] for q in general(x, n)]; continue
        def flush():
            if cur: out.append([f"{n} {cur[0][0]}:{cur[0][1]}" + (f"-{cur[-1][1]}" if len(cur) > 1 else ""), " ".join(f"{q[0]}:{q[1]} {q[2]}" for q in cur)]); cur.clear()
        for c, v, y in zip(parts[1::3], parts[2::3], parts[3::3]):
            if cur and (c != cur[0][0] or sum(len(q[2]) for q in cur) > 650): flush()
            cur.append((c, v, tidy(y)))
        flush()
    assert len(hits) == len(APOC), "an Apocrypha book is missing"
    return out

def tao(t):
    """The Tao Teh King numbers both chapters and paragraphs, so chapters are counted in order."""
    t = t[re.search(r"^Ch\. 1\. 1\. ", t, re.M).start():]; ch, inner, sec, out = 0, 0, [], []
    def flush():
        if sec: out.append([f"Chapter {ch}", tidy(" ".join(sec))]); sec.clear()
    for p in re.split(r"\n\s*\n", t):
        p = p.strip(); m = re.match(r"(?:Ch\. )?(\d+)\.\s*(1\. )?", p)
        if m:
            k = int(m[1])
            if (m[2] and k == ch + 1) or (k != inner + 1 and k == ch + 1): flush(); ch, inner = k, 1
            elif k == inner + 1: inner = k
        if p and not re.match(r"PART ", p): sec.append(p)
    flush(); return out, ch

MAJOR = re.compile(r"(CHAPTER|Chapter|BOOK|Book|SURA|PART|Part|SECTION|Section|FABLE|TABLET|THE (FIRST|SECOND|THIRD|FOURTH|FIFTH) (BOOK|TABLET|DOCUMENT)|[IVXLC]+\.?$|[IVXLC]+\. )")
def is_head(l): return 2 < len(l) < 80 and l[0] != "[" and not re.fullmatch(r"(?:[A-Z]\. ?){2,4}", l) and re.search(r"[A-Za-z]", l) and not re.search(r"\s{4,}\d+$|\.{3,}|\. \. \.|[│|]", l) and (re.search(r"[A-Z]{3}", l) and l.upper() == l or MAJOR.match(l))
SKIP = re.compile(r"^(some proposed|works by|london|printed|advert|contents|index|footnotes?|list of|illustrations|bibliography|errata|transcriber|other books)|vocabulary|glossary|abbreviations|digest of|pronunciation|table of reference|\bindex\b", re.I)

# Headings that only make sense with the title above them ("Notes" -> "Voluspo · Notes")
GENERIC = re.compile(r"(notes?|introductory note|introduction|explanation|commentary|(first|second|third|fourth|fifth) section|translation|reverse.*|col.*)$", re.I)

def general(t, title=""):
    t = re.sub(r"(?<=[a-z,;:.!?’\"])(\d{1,3})(?=[\s,;:.!?])", "", t) if title == "The Koran" else t    # footnote numbers stuck to words
    out, major, minor, sub, buf, skip = [], "", "", "", [], False
    def flush():
        x = tidy(" ".join(buf)); buf.clear()
        if len(x) > 60 and not skip and len(re.findall(r"\d", x)) < len(x) * .12: out.append([" · ".join(s for s in (major, minor, sub) if s) or title, x])
    for p in re.split(r"\n\s*\n", t):
        ls = [l.strip() for l in p.strip().split("\n") if l.strip()]
        if not ls: continue
        if len(ls) <= 2 and is_head(ls[0]):
            flush(); h = nice(" ".join(ls)); skip = bool(SKIP.match(h))
            if MAJOR.match(ls[0]): major, minor, sub = h, "", ""
            elif GENERIC.match(h): sub = h
            elif h.lower() != minor.lower(): minor, sub = h, ""
            continue
        if re.match(r"_{5,}$", ls[0]): flush(); sub = "Translator's notes"; continue      # Rodwell puts his notes under a rule
        if re.match(r"\[(Illustration|Footnote|Transcriber|FIGURE|\d+\]|[A-Z]\])", ls[0]): continue
        if sum(bool(re.search(r"\s{3,}\S*\d+$", l)) for l in ls) > len(ls) * .4: continue   # contents pages
        p = " ".join(ls)
        if not re.search(r"[A-Za-z]{3}", p): continue
        for s in ([p] if len(p) < 1300 else re.findall(r".{1,1000}(?:[.!?;:][\"”’)]*\s|$)|.{1,1000}(?:\s|$)", p)):
            if sum(map(len, buf)) + len(s) > 1100: flush()
            buf.append(s)
        if sum(map(len, buf)) > 800: flush()
    flush(); return out

def main():
    os.makedirs(OUT, exist_ok=True); total = 0
    for trad, books in B.items():
        lib = {"tradition": trad, "books": [], "passages": []}
        for n, title, by, kind in books:
            t = fetch(n)
            if (trad, n) in SLICE:
                a, z = SLICE[(trad, n)]; ix = [m.start() for m in re.finditer(rf"^\s*{re.escape(a)}\s*$", t, re.M)][1:]   # [0] is the contents page
                zs = [m.start() for m in re.finditer(rf"^\s*{re.escape(z)}\s*$", t, re.M)] if z else []
                t = t[ix[0] if ix else t.index(a):(min([q for q in zs if q > (ix[0] if ix else 0)], default=len(t)))]
            if n == 10: ps, k = bible(t, [x.replace("_", " ") for x in BIBLE]); assert k == 66, k
            elif n == 124: ps = apocrypha(t)
            elif n == 216: ps, k = tao(t); assert k == 81, k
            else: ps = general(t, title)
            i = len(lib["books"]); lib["books"].append({"id": n, "title": title, "by": by, "kind": kind, "url": f"https://www.gutenberg.org/ebooks/{n}"})
            lib["passages"] += [[i, s, x] for s, x in ps]; print(f"{trad:12} {n:6} {len(ps):5} passages  {title}")
        with open(os.path.join(OUT, trad + ".json"), "w", encoding="utf-8") as f: json.dump(lib, f, ensure_ascii=False, separators=(",", ":"))
        total += len(lib["passages"])
    print(total, "passages in", len(B), "traditions")
if __name__ == "__main__": main()
