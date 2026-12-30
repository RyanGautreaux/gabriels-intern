"""
Builds the /library folder that Gabriel's Intern reads from.

The app used to pull pages from sacred-texts.com while you waited. That site's terms
do not allow scraping, and it now blocks apps, so the texts ship with the app instead.
They come from Project Gutenberg, Sefaria and Wikisource. sources.py reads the last two.

Run it only when you want to add or change books:   python scripts/build_library.py
To rebuild only some shelves, name them:            python scripts/build_library.py catholic kabbalah
Books are saved in scripts/_downloads so they are only downloaded once.
"""
import datetime, json, os, re, time, urllib.parse, urllib.request
import sources as src

HERE = os.path.dirname(os.path.abspath(__file__))
RAW, OUT = os.path.join(HERE, "_downloads"), os.path.join(HERE, "..", "library")

# tradition id -> list of (Gutenberg number, short title, translator/author, kind)
# kind: "text" = the scripture or myth itself, "study" = a scholar writing about it,
#       "theology" = a tradition's own teachers and catechisms, "history" = an ancient historian,
#       "apocrypha" = an ancient or medieval religious writing outside the Bible, "critic" = someone arguing against the tradition
B = {
 "catholic": [(17611,"Summa Theologica, Part I","Thomas Aquinas, trans. English Dominicans","theology"),(18755,"Summa Theologica, Part II-II","Thomas Aquinas, trans. English Dominicans","theology"),(45304,"The City of God, Volume I","Augustine, trans. Marcus Dods","theology"),(45305,"The City of God, Volume II","Augustine, trans. Marcus Dods","theology"),(3296,"The Confessions","Augustine, trans. E. B. Pusey","theology"),(14553,"Baltimore Catechism No. 3","Third Council of Baltimore","theology"),(14554,"An Explanation of the Baltimore Catechism","Thomas L. Kinkead","theology"),(17897,"Summa Theologica, Part I-II","Thomas Aquinas, trans. English Dominicans","theology"),(19950,"Summa Theologica, Part III","Thomas Aquinas, trans. English Dominicans","theology"),(1653,"The Imitation of Christ","Thomas à Kempis, trans. William Benham","theology")],
 "bible": [(10,"The Bible, King James Version","","text"),(124,"The Apocrypha, King James Version","","text"),(77935,"The Book of Enoch","trans. R. H. Charles","text")],
 "quran": [(2800,"The Koran","trans. J. M. Rodwell","text"),(61724,"The Mesnevi of Rumi, Book 1","trans. James W. Redhouse","text"),(73140,"Religious and Moral Teachings of Al-Ghazzali","trans. Syed Nawab Ali","text")],
 "hinduism": [(3283,"The Upanishads","trans. Swami Paramananda","text"),(2388,"The Song Celestial (Bhagavad Gita)","trans. Edwin Arnold","text"),(2526,"The Yoga Sutras of Patanjali","trans. Charles Johnston","text"),(15474,"The Mahabharata, Volume 1","trans. Kisari Mohan Ganguli","text"),(15475,"The Mahabharata, Volume 2","trans. Kisari Mohan Ganguli","text"),(15476,"The Mahabharata, Volume 3","trans. Kisari Mohan Ganguli","text"),(15477,"The Mahabharata, Volume 4","trans. Kisari Mohan Ganguli","text"),(66208,"The Vishnu Purana","trans. Manmatha Nath Dutt","text"),(12894,"Vedic Hymns, in Sacred Books of the East","trans. F. Max Müller","text")],
 "buddhism": [(2017,"The Dhammapada","trans. F. Max Müller","text"),(35895,"The Gospel of Buddha","compiled by Paul Carus","text"),(64623,"The Diamond Sutra","trans. William Gemmell","text"),(79267,"The Lotus of the Wonderful Law","trans. W. E. Soothill","text"),(12894,"Life of Buddha, in Sacred Books of the East","trans. Samuel Beal","text"),(51880,"Jataka Tales: Buddhist Birth Stories","trans. T. W. Rhys Davids","text"),(7015,"Buddhist Psalms of Shinran","trans. S. Yamabe and L. Adams Beck","text")],
 "taoism": [(216,"The Tao Teh King","trans. James Legge","text"),(59709,"Chuang Tzu","trans. Herbert A. Giles","text")],
 "egyptian": [(69566,"The Egyptian Book of the Dead","trans. P. Le Page Renouf","text"),(9411,"Legends of the Gods","trans. E. A. Wallis Budge","text"),(7145,"The Book of the Dead","E. A. Wallis Budge","study"),(11277,"Egyptian Ideas of the Future Life","E. A. Wallis Budge","study"),(28282,"Egyptian Literature: tales, hymns and litanies","ed. Epiphanius Wilson","text"),(7386,"Egyptian Tales, First Series","trans. W. M. Flinders Petrie","text"),(7413,"Egyptian Tales, Second Series","trans. W. M. Flinders Petrie","text")],
 "gnostic": [(76266,"Pistis Sophia","trans. G. Horner","text"),(35735,"The Gnostic Crucifixion","G. R. S. Mead","study")],
 "judaism": [(8547,"Pirke Avot: Sayings of the Fathers","trans. Joseph I. Gorfinkle","text"),(14368,"Hebraic Literature: Talmud, Midrashim and Kabbala","ed. Maurice H. Harris","text"),(1493,"The Legends of the Jews, Volume 1","Louis Ginzberg","text"),(1494,"The Legends of the Jews, Volume 2","Louis Ginzberg","text"),(2881,"The Legends of the Jews, Volume 3","Louis Ginzberg","text"),(2882,"The Legends of the Jews, Volume 4","Louis Ginzberg","text"),(2848,"Antiquities of the Jews","Flavius Josephus, trans. William Whiston","history")],
 "kabbalah": [(69243,"The Kabbalah","Christian D. Ginsburg","study")],
 "zoroastrian": [(12894,"The Zend-Avesta, in Sacred Books of the East","trans. James Darmesteter","text")],
 "norse": [(73533,"The Poetic Edda","trans. Henry Adams Bellows","text"),(18947,"The Younger Edda","trans. Rasmus B. Anderson","text"),(5186,"The Kalevala (Finnish epic)","trans. John Martin Crawford","text")],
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
 "sumerian": [(11000,"An Old Babylonian Version of the Gilgamesh Epic","Morris Jastrow and Albert T. Clay","text"),(18897,"The Epic of Gilgamish","trans. Stephen Langdon","text"),(7096,"The Babylonian Story of the Deluge","E. A. Wallis Budge","text"),(9914,"The Babylonian Legends of the Creation","E. A. Wallis Budge","text"),(10887,"Babylonian and Assyrian Literature","ed. Epiphanius Wilson","text"),(48094,"Sumerian Hymns","trans. Frederick A. Vanderburgh","text"),(17150,"The Code of Hammurabi","trans. C. H. W. Johns","text"),(16653,"Myths of Babylonia and Assyria","Donald A. Mackenzie","study")],
 "early": [],
 "protestant": [(45001,"Institutes of the Christian Religion, Volume 1","John Calvin, trans. John Allen","theology"),(64392,"Institutes of the Christian Religion, Volume 2","John Calvin, trans. John Allen","theology"),(1722,"The Large Catechism","Martin Luther, trans. F. Bente and W. H. T. Dau","theology"),(274,"The Ninety-Five Theses","Martin Luther","theology")],
 "mormon": [(17,"The Book of Mormon","trans. Joseph Smith","text")],
 "maya": [(56550,"The Popol Vuh, retold","Lewis Spence","study"),(14993,"Rig Veda Americanus: Hymns of the Ancient Mexicans","trans. Daniel G. Brinton","text"),(20205,"The Maya Chronicles","trans. Daniel G. Brinton","text")],
}
WS, SF, ANF = "https://en.wikisource.org/wiki/", "https://www.sefaria.org/", "Ante-Nicene Fathers/Volume "
S = src.sefaria
# The same, for books from Sefaria and Wikisource: (short id, title, translator/author, kind, page, licence, reader)
MORE = {
 "judaism": [
  ("tanakh","The Torah and Hebrew Bible (JPS 1917)","Jewish Publication Society","text",SF+"texts/Tanakh","",src.tanakh),
  ("rashi","Rashi on the Torah","trans. M. Rosenbaum and A. M. Silbermann","study",SF+"Rashi_on_Genesis","",src.rashi),
  ("mishnah","The Mishnah","trans. Joshua Kulp","text",SF+"texts/Mishnah","CC-BY",src.mishnah),
  ("talmud","The Babylonian Talmud","trans. Michael L. Rodkinson, abridged","text",WS+"Talmud_(Rodkinson)","",src.talmud),
  ("einyaakov","Ein Yaakov: Stories of the Talmud","trans. S. H. Glick","text",SF+"Ein_Yaakov_(Glick_Edition)","",src.ein_yaakov),
  ("rabbah","Midrash Rabbah","trans. Joshua Schreier and the Sefaria Midrash Rabbah, 2022","text",SF+"texts/Midrash","CC-BY",src.rabbah),
  ("pre","Pirke de Rabbi Eliezer","trans. Gerald Friedlander","text",SF+"Pirkei_DeRabbi_Eliezer","",lambda: S("Pirkei DeRabbi Eliezer","Pirke de Rabbi Eliezer, trans. Rabbi")),
  ("arn","Avot de Rabbi Natan","trans. David Kasher","text",SF+"Avot_DeRabbi_Natan","CC-BY",lambda: S("Avot DeRabbi Natan","Avot DeRabbi Natan, trans. by David Kasher")),
  ("guide","The Guide for the Perplexed","Maimonides, trans. M. Friedländer","theology",SF+"Guide_for_the_Perplexed","",lambda: S("Guide for the Perplexed","Guide for the Perplexed, English")),
  ("kuzari","The Kuzari","Judah Halevi, trans. Hartwig Hirschfeld","theology",SF+"Kuzari","",lambda: S("Kuzari","Kitab al Khazari")),
 ],
 "kabbalah": [
  ("zohar","The Zohar, Genesis to Lekh Lekha","trans. Nurho de Manhar, 1900-14","text","https://sacred-texts.com/jud/zdm/index.htm","",src.zohar_manhar),
  ("zoharsoncino","The Zohar, Volumes 1 and 2","trans. Harry Sperling and Maurice Simon, 1931","text",SF+"Zohar","",src.zohar_soncino),
  ("idra","The Zohar: Idra Zuta, the Small Gathering","trans. Michal Ricardo","text",SF+"Idra_Zuta","CC-BY",lambda: S("Idra Zuta","Idra Zuta, The Small")),
  ("yetzirah","Sefer Yetzirah, the Book of Creation","trans. Isidor Kalisch","text",SF+"Sefer_Yetzirah","",lambda: S("Sefer Yetzirah","Sefer Yezirah")),
  ("orah","Gates of Light (Sha'arei Orah)","Joseph Gikatilla, trans. Amiram and Yehudah Markel","theology",SF+"Sha'arei_Orah","CC-BY",lambda: S("Sha'arei Orah","Gates of Light","Gates of Light")),
  ("kedusha","Gates of Holiness (Sha'arei Kedusha)","Hayyim Vital, trans. Amiram Markel","theology",SF+"Sha'arei_Kedusha","CC-BY",lambda: S("Sha'arei Kedusha","Gates of Holiness","Gates of Holiness")),
  ("tomer","The Palm Tree of Deborah (Tomer Devorah)","Moses Cordovero, trans. Francis Nataf","theology",SF+"Tomer_Devorah","",lambda: S("Tomer Devorah","Tomer Devorah")),
  ("sulam","Preface to the Zohar","Yehuda Ashlag, trans. the Sefaria Sulam, 2023","study",SF+"Baal_HaSulam's_Preface_to_Zohar","CC-BY",lambda: S("Baal HaSulam's Preface to Zohar","The Sefaria Sulam","Preface to the Zohar")),
 ],
 "hinduism": [
  ("rigveda","The Rig Veda","trans. Ralph T. H. Griffith","text",WS+"The_Rig_Veda","",src.rig_veda),
  ("ramayana","The Ramayana, Books 1 to 3 (part)","trans. Ralph T. H. Griffith","text",WS+"The_Ramayana","",src.ramayana),
 ],
 "buddhism": [("sukhavati","The Larger Sukhavati Sutra (Land of Bliss)","trans. F. Max Müller","text",WS+"Infinite_Life_Sutra","",lambda: src.simple("Infinite Life Sutra",subs=False))],
 "taoism": [("liehtzu","The Book of Lieh Tzu","trans. Lionel Giles","text",WS+"Taoist_teachings_from_the_book_of_Lieh_Tzŭ","",lambda: src.simple("Taoist teachings from the book of Lieh Tzŭ"))],
 "confucian": [("hsiao","The Classic of Filial Piety","trans. James Legge","text",WS+"The_Classic_of_Filial_Piety_(Legge)","",src.filial_piety)],
 "shinto": [("kojiki","The Kojiki (selections)","ed. Charles F. Horne","text",WS+"Kojiki_(Horne)","",lambda: src.simple("Kojiki (Horne)"))],
 "quran": [("masnavi","The Masnavi of Rumi, all six books (abridged)","trans. E. H. Whinfield","text",WS+"Masnavi_I_Ma'navi","",src.masnavi)],
 "masonic": [("hall","The Lost Keys of Freemasonry","Manly P. Hall","study",WS+"The_Lost_Keys_of_Freemasonry","",lambda: src.simple("The Lost Keys of Freemasonry"))],
 "gnostic": [
  ("irenaeus","Against Heresies","Irenaeus of Lyons, trans. Roberts and Rambaut","critic",WS+ANF.replace(" ","_")+"I/IRENAEUS","",lambda: src.father("Volume I/IRENAEUS",skip="Fragments",rename={f"Against Heresies: Book {r}": f"Book {i}" for i, r in enumerate(["I","II","III","IV","V"], 1)})),
  ("hippolytus","The Refutation of All Heresies","Hippolytus of Rome, trans. J. H. MacMahon","critic",WS+ANF.replace(" ","_")+"V/Hippolytus","",lambda: src.father("Volume V/Hippolytus/The Refutation of All Heresies")),
 ],
 "early": [
  ("ntapocrypha","New Testament Apocrypha","trans. Alexander Walker","apocrypha",WS+ANF.replace(" ","_")+"VIII/Apocrypha_of_the_New_Testament","",src.nt_apocrypha),
  ("laterfinds","Early Christian Visions and Testaments","ed. Allan Menzies","apocrypha",WS+ANF.replace(" ","_")+"IX","",src.later_finds),
  ("patriarchs","The Testaments of the Twelve Patriarchs","trans. R. Sinker","apocrypha",WS+ANF.replace(" ","_")+"VIII/The_Testaments_of_the_Twelve_Patriarchs","",lambda: src.father("Volume VIII/The Testaments of the Twelve Patriarchs")),
  ("enoch2","The Secrets of Enoch (2 Enoch)","ed. Rutherford H. Platt","apocrypha",WS+"The_Forgotten_Books_of_Eden/The_Book_of_the_Secrets_of_Enoch","",lambda: src.eden("The Book of the Secrets of Enoch","Secrets of Enoch")),
  ("solomon","The Psalms of Solomon","ed. Rutherford H. Platt","apocrypha",WS+"The_Forgotten_Books_of_Eden/The_Psalms_of_Solomon","",lambda: src.eden("The Psalms of Solomon","Psalms of Solomon")),
  ("barnabas","The Gospel of Barnabas (a medieval work)","trans. Lonsdale and Laura Ragg","apocrypha",WS+"The_Gospel_of_Barnabas","",src.barnabas),
  ("fathers","The Apostolic Fathers and Justin Martyr","ed. Roberts and Donaldson","theology",WS+"Ante-Nicene_Fathers","",src.fathers),
  ("celsus","Against Celsus","Origen, trans. Frederick Crombie","theology",WS+ANF.replace(" ","_")+"IV/Origen/Origen_Against_Celsus","",lambda: src.father("Volume IV/Origen/Origen Against Celsus")),
  ("principiis","On First Principles","Origen, trans. Frederick Crombie","theology",WS+ANF.replace(" ","_")+"IV/Origen/Origen_De_Principiis","",lambda: src.father("Volume IV/Origen/Origen De Principiis",rename={"I":"Book 1","II":"Book 2","III":"Book 3","IV":"Book 4"})),
 ],
}
# A book published in 1931 is protected in the United States until the end of 2026. Until then the build leaves it out.
FREE_FROM = {"zoharsoncino": datetime.date(2027, 1, 1)}
PART_SIZE = 3_600_000           # a bigger shelf is saved in parts, so every file is quick to upload to GitHub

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

def pieces(section, text, size=1000):
    """Cuts a long section at sentence ends."""
    out, buf = [], ""
    for x in re.findall(r".{1,900}(?:[.!?;:][\"”’)]*\s|$)|.{1,900}(?:\s|$)", tidy(text)):
        if buf and len(buf) + len(x) > size: out.append([section, buf.strip()]); buf = ""
        buf += x
    if len(buf.strip()) > 60: out.append([section, buf.strip()])
    return out

def summa(t, part):
    """Aquinas opens each article with objections he goes on to REJECT. They are left out, so they can never be quoted as his view."""
    out = []; heads = list(re.finditer(r"^[A-Z]+ ARTICLE +\[\*?(I(?:I-II)?|I-II|III),? Q[.,] ?(\d+)[.,]? (?:[Aa]rt[.,]|A\.) ?(\d+)\]?\s*\n+(.+?)\n\s*\n", t, re.M | re.S))
    for m, nx in zip(heads, heads[1:] + [None]):
        body = re.split(r"\n_{10,}|\nQUESTION \d+", t[m.end():nx.start() if nx else len(t)])[0]
        body = re.sub(r"\[\*[^\]]*\]", "", body)
        where = f"{part}, Question {m[2]}, Article {m[3]}: {tidy(m[4]).rstrip('?')}?"
        a = re.search(r"_?I answer that,?_?", body); c = re.search(r"_?On the contrary,?_?", body)
        if not a: continue
        rep = re.search(r"\n\s*Reply (?:to )?Obj", body[a.start():]); end = a.start() + rep.start() if rep else len(body)
        out += pieces(where + " · His answer", body[a.start():end])
        if rep: out += pieces(where + " · His replies", body[end:])
        if c and c.start() < a.start(): out += pieces(where + " · Authority he cites", body[c.start():a.start()])
    return out, len(heads)

def catechism(t):
    qs = re.findall(r"^Q\. (\d+)\. (.+?)\n\s*A\. (.+?)(?=\n\s*\n)", t, re.M | re.S); assert len(qs) > 1200, len(qs)
    return [[f"Question {n}", tidy(q) + " " + tidy(a)] for n, q, a in qs]

ORD = "FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH EIGHTH NINTH TENTH ELEVENTH TWELFTH THIRTEENTH FOURTEENTH FIFTEENTH SIXTEENTH SEVENTEENTH EIGHTEENTH NINETEENTH TWENTIETH TWENTY-FIRST TWENTY-SECOND".split()
def in_order(rows, name):
    """Every chapter must follow the one before it, or the citations would be wrong."""
    prev = (0, 0)
    for b, c in rows:
        assert (b, c) == (prev[0], prev[1] + 1) or (c == 1 and b == prev[0] + 1) or prev == (0, 0), f"{name}: {b}.{c} follows {prev}"
        prev = (b, c)

def city(t):
    """Books are headed 'BOOK FOURTH.' and chapters '2. _Of that death which can affect..._'"""
    out, book, seen = [], 0, []; marks = list(re.finditer(r"^ *BOOK ([A-Z-]+)\.(?:\[\d+\])?[ \t]*$|^ *(\d+)\. _(.+?)_", t, re.M | re.S))
    marks = [m for m in marks if not m[1] or m[1] in ORD]
    for m, nx in zip(marks, marks[1:] + [None]):
        if m[1]: book = ORD.index(m[1]) + 1; continue
        seen.append((book, int(m[2])))
        body = re.split(r"\n *(?:FOOTNOTES|INDEX)", t[m.end():nx.start() if nx else len(t)])[0]
        out += pieces(f"Book {book}, Chapter {m[2]}: {tidy(m[3])}", body)
    in_order(seen, "City of God"); return out

def josephus(t):
    out, book, seen = [], 0, []; t = t[[m.start() for m in re.finditer(r"^BOOK I\. ", t, re.M)][-1]:]
    marks = list(re.finditer(r"^(BOOK) ([IVXLC]+)\. |^CHAPTER (\d+)\b[.,]? ?(.*?)\n\s*\n", t, re.M | re.S))
    for m, nx in zip(marks, marks[1:] + [None]):
        if m[1]:
            if book == roman(m[2]): seen = [q for q in seen if q[0] != book]; out = [q for q in out if not q[0].startswith(f"Book {book}, ")]    # Book 8 prints its contents list twice
            book = roman(m[2]); continue
        seen.append((book, int(m[3])))
        out += pieces(f"Book {book}, Chapter {m[3]}" + (f": {tidy(m[4])}" if tidy(m[4]) else ""), t[m.end():nx.start() if nx else len(t)])
    in_order(seen, "Antiquities"); return out

def outline(t, *levels):
    """For books in numbered parts. Each level is (pattern, how to write its label); a new part clears the labels under it."""
    marks = sorted(((m.start(), i, m) for i, (rx, _) in enumerate(levels) for m in re.finditer(rx, t, re.M)), key=lambda x: x[0])
    out, cur = [], [""] * len(levels)
    for (_, i, m), nx in zip(marks, marks[1:] + [None]):
        cur[i] = levels[i][1](m); cur[i + 1:] = [""] * (len(levels) - i - 1)
        body = t[m.end():nx[0] if nx else len(t)]
        if i == len(levels) - 1: out += pieces(", ".join(c for c in cur if c), body)
    return out

PARVA = "Adi Sabha Vana Virata Udyoga Bhishma Drona Karna Shalya Sauptika Stri Santi Anusasana Aswamedha Asramavasika Mausala Mahaprasthanika Svargarohanika".split()
def mahabharata(t): return outline(re.sub(r"\n *(?:FOOTNOTES|Footnotes)\b.*?(?=\n *(?:BOOK|SECTION|Section) )", "\n", t, flags=re.S), (r"^ *BOOK (\d+) *$", lambda m: f"Book {m[1]} ({PARVA[int(m[1])-1]} Parva)"), (r"^ *(?:SECTION|Section) ([IVXLC]+|\d+)\.? *$", lambda m: f"Section {roman(m[1]) if not m[1].isdigit() else m[1]}"))
def noted(t): return re.sub(r"(?<=[.,;:!?”’\"\w_])\(\d{1,4}\)", "", t)      # footnote numbers in round brackets
def calvin(t):
    t = re.split(r"\n *(?:FOOTNOTES|END OF THE INSTITUTES|INDEX OF)\b", t)[0]; t = re.sub(r"^Footnote \d+:\n\s*\n(?:.+\n)+", "", t, flags=re.M); t = noted(t)
    return outline(t[re.search(r"^ *BOOK I{1,3}\.", t, re.M).start():], (r"^ *BOOK (I|II|III|IV)\.", lambda m: f"Book {roman(m[1])}"), (r"^ *(?:Chapter|CHAPTER) ([IVXL]+)\.\s+((?:.+\n)+)", lambda m: f"Chapter {roman(m[1])}: {src.shorten(nice(m[2]) if m[2].isupper() else tidy(m[2]))}"))
def imitation(t): t = noted(t); return outline(t[t.index("\nTHE FIRST BOOK"):], (r"^THE (FIRST|SECOND|THIRD|FOURTH) BOOK", lambda m: f"Book {ORD.index(m[1])+1}"), (r"^CHAPTER ([IVXL]+)\s+((?:.+\n)+)", lambda m: f"Chapter {roman(m[1])}: {src.shorten(tidy(m[2]))}"))
def kalevala(t): return outline(t, (r"^RUNE ([IVXL]+)\.\s+(.+)$", lambda m: f"Rune {roman(m[1])}: {tidy(m[2]).title().replace("’S", "’s")}"))
def vishnu(t): return outline(t[[m.start() for m in re.finditer(r"^PART I\.", t, re.M)][-1]:], (r"^PART ([IVX]+)[.:]?\s*$", lambda m: f"Part {roman(m[1])}"), (r"^SECTION ([IVXLC]+)\.?\s*$", lambda m: f"Section {roman(m[1])}"))
def shinran(t): return [[re.sub(r"^L\. Cranmer-Byng\. S\. A\. Kapadia · ", "", a), b] for a, b in general(t, "Buddhist Psalms")]
def jataka(t):
    i = re.search(r"^No\. ?1\.--", t, re.M).start()
    return general(t[:i], "Introduction to the Jataka") + outline(t[i:], (r"^No\. ?(\d+)\.--(.+)$", lambda m: f"No. {m[1]}: {tidy(m[2])}"))
def theses(t):
    t = re.sub(r"(?<=[.!?])\s+(\d+)\. (?=[A-Z])", r"\n\n\1. ", t[:re.search(r"^1\. Dominus", t, re.M).start()])
    out = []
    for n, x in re.findall(r"^(\d+)\. ((?:.+\n?)+)", t, re.M):
        if int(n) == len(out) + 1: out.append([f"Thesis {n}", tidy(x)])
    assert [q[0] for q in out] == [f"Thesis {i}" for i in range(1, 96)], len(out); return out
def hammurabi(t): return [[f"Section {n}", tidy(x)] for n, x in re.findall(r"^section (\d+)\. +((?:.+\n)+)", t, re.M)]
NEPHI = ["1 Nephi","2 Nephi","Jacob","Enos","Jarom","Omni","Words of Mormon","Mosiah","Alma","Helaman","3 Nephi","4 Nephi","Mormon","Ether","Moroni"]
def mormon(t):
    t = re.sub(r"(?<=[.;,?!]) (?:(?:\d )?[A-Z][a-z]+ )?(\d+:\d+)\s(?=[A-Z])", r"\n\n\1 ", t)       # six verses run on from the one before
    book, vs, out, cur = -1, [], [], []
    for m in re.finditer(r"^(?:4 Nephi )?(\d+):(\d+) (.+?)(?=\n\s*\n)", t, re.M | re.S):
        if m[1] == m[2] == "1": book += 1                                        # every book starts again at 1:1
        vs.append((NEPHI[book], m[1], m[2], m[3]))
    assert book == 14 and len(vs) == 6604, (book, len(vs))
    def flush():
        if cur: n, c, a = cur[0][:3]; z = cur[-1][2]; out.append([f"{n} {c}:{a}" + (f"-{z}" if z != a else ""), " ".join(f"{q[1]}:{q[2]} {tidy(q[3])}" for q in cur)]); cur.clear()
    for q in vs:
        if cur and (q[:2] != cur[0][:2] or sum(len(x[3]) for x in cur) > 650): flush()
        cur.append(q)
    flush(); return out
def english(x):
    """Some collections print the original beside the translation. Only English paragraphs are kept."""
    w = re.findall(r"[a-z']+", x.lower()); return len(w) > 5 and sum(v in {"the","of","and","a","to","in","is","was","he","his","they","it","that","i","my","with","for","by","as","were","on","are","from","be"} for v in w) / len(w) > .2

READERS = {1653: imitation, 5186: kalevala, 66208: vishnu, 7015: shinran, 51880: jataka, 274: theses, 17150: hammurabi, 17: mormon}

def main():
    import sys
    only = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True); total = 0
    for trad, books in B.items():
        if only and trad not in only: continue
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
            elif n in (17611, 18755, 17897, 19950): ps, k = summa(t, {17611: "I", 18755: "II-II", 17897: "I-II", 19950: "III"}[n]); assert k > 540, k
            elif n in (15474, 15475, 15476, 15477): ps = mahabharata(t)
            elif n in (45001, 64392): ps = calvin(t)
            elif n in READERS: ps = READERS[n](t)
            elif n in (45304, 45305): ps = city(t)
            elif n == 14553: ps = catechism(t)
            elif n == 2848: ps = josephus(t)
            else: ps = general(t, title)
            if trad == "maya": ps = [q for q in ps if english(q[1])]
            if trad == "catholic": ps = [q for q in ps if not re.match(r"An Explanation of|The Confessions of Saint|Approbation|Preface|Nihil", q[0])]      # title pages
            i = len(lib["books"]); lib["books"].append({"id": n, "title": title, "by": by, "kind": kind, "url": f"https://www.gutenberg.org/ebooks/{n}"})
            lib["passages"] += [[i, s, x] for s, x in ps]; print(f"{trad:12} {n:>12} {len(ps):5} passages  {title}")
        for n, title, by, kind, url, licence, read in MORE.get(trad, []):
            if n in FREE_FROM and datetime.date.today() < FREE_FROM[n]: print(f"{trad:12} {n:>12} left out until {FREE_FROM[n]}"); continue
            ps = read(); assert len(ps) > 4, n
            i = len(lib["books"]); lib["books"].append({"id": n, "title": title, "by": by, "kind": kind, "url": urllib.parse.quote(url, safe=":/()'"), **({"license": licence} if licence else {})})
            lib["passages"] += [[i, s, x] for s, x in ps]; print(f"{trad:12} {n:>12} {len(ps):5} passages  {title}")
        for old in os.listdir(OUT):
            if re.fullmatch(rf"{trad}(-\d+)?\.json", old): os.remove(os.path.join(OUT, old))
        parts, size = [[]], 0
        for q in lib["passages"]:
            n = len(q[2].encode()) + len(q[1].encode()) + 12
            if size + n > PART_SIZE: parts.append([]); size = 0
            parts[-1].append(q); size += n
        for k, part in enumerate(parts, 1):
            with open(os.path.join(OUT, trad + (f"-{k}" if k > 1 else "") + ".json"), "w", encoding="utf-8") as f: json.dump({**lib, "passages": part}, f, ensure_ascii=False, separators=(",", ":"))
        total += len(lib["passages"])
    print(total, "passages in", len(B), "traditions")
if __name__ == "__main__": main()
