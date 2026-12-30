# ✦ Gabriel's Intern

**Live app:** https://gabrielsintern.netlify.app

Ask a question about a religious or esoteric tradition. Gabriel's Intern answers from a built-in library of public-domain and openly licensed sacred texts and shows the passage behind every claim. If the library has no passage that fits, it says so and cites nothing.

The library holds 145,366 passages from 144 books in 28 traditions, including the whole Hebrew Bible with Rashi on the Torah, the Mishnah, Midrash Rabbah, and part of the Zohar.

## How it works

1. The app reads the question and has the AI suggest search words and chapter references. The AI does not answer yet.
2. The app searches its own library, in the `library/` folder. Nothing is fetched from another website.
3. If no passage fits, the app says so. It gives no source and no link.
4. If passages fit, the AI writes an answer from those passages only and marks each claim with a number such as [1].
5. Before the answer is shown, the app checks it. It removes any link the AI typed, and any sentence with a quotation, verse number or foreign-language word that is not in the passages.
6. Under the answer, each source opens to show the exact passage, with a link to the whole book at Project Gutenberg, Sefaria, Wikisource or sacred-texts.com.

## Limits

The Catholic sources are old. The current *Catechism of the Catholic Church* and recent papal documents are under copyright, so they are not here. The app says so and points to vatican.va.

The check catches invented quotations, references and links. It cannot catch every wrong paraphrase, so open the passage before you rely on an answer. The translations are old (most from the 1800s and early 1900s) and reflect the scholarship of their time.

**The Zohar is not complete.** Nurho de Manhar's translation is the longest English one clearly in the public domain. He was a Theosophist and his headings show it. The Soncino translation (1931-34) covers far more. Its first two volumes should leave US copyright on January 1, 2027, if both were published in 1931, and the build script leaves them out until then. The later volumes follow over the next years. The Pritzker edition is under copyright.

**The Talmud is not complete either.** Rodkinson's translation is abridged and was much criticized; Glick's *Ein Yaakov* holds only the stories. Aquinas, Rashi and the rest are old translations.

The Ramayana stops partway through Book 3. The *Popol Vuh* is a retelling, not a translation.

The Bahá'í Faith appears in the menu but has no texts, because the English translations are still under copyright. The app says this and points to bahai.org/library. For some traditions (such as Shinto, Jainism, Gnosticism and the African, Pacific and Native American traditions) much of the shelf is commentary or collected stories by outside scholars. The app labels commentary as commentary.

## What changed in version 2.2

- **The Torah and Judaism** have their own shelf: the Hebrew Bible (JPS 1917), Rashi on the Torah, the Mishnah, parts of the Babylonian Talmud, Midrash Rabbah, *The Legends of the Jews*, Maimonides, Judah Halevi and Josephus.
- **The Zohar and Kabbalah** have another: Nurho de Manhar's Zohar (Genesis to Lekh Lekha), the *Idra Zuta*, *Sefer Yetzirah*, and works by Gikatilla, Cordovero and Vital.
- **New shelves:** early Christianity and the apocrypha, Protestant teaching, the Book of Mormon, and the Aztec and Maya.
- **Larger shelves:** the whole Mahabharata and Rig Veda, all of Aquinas's *Summa* except the Supplement, Jataka tales, the Masnavi, Lieh Tzu, the Kojiki, the Kalevala, the Code of Hammurabi, and Irenaeus and Hippolytus on the Gnostics.
- **More labels:** ancient writings outside the Bible, and accounts written by a tradition's opponents, are marked as such.
- **Numbers and quotations** must be in the passage the sentence cites. If they are really in another passage, that one is cited as well.
- **The second reader** now checks every sentence, including those with no citation.
- **A paragraph with no citation at all is removed**, unless it says what the books do not cover.
- **Two things are always said**, by the app itself if the AI leaves them out: these books never name artificial intelligence, and they cannot settle by themselves whether something happened as history.

## What changed in version 2.1

- **New Catholic shelf:** Aquinas (*Summa Theologica*, Parts I and II-II), Augustine (*The City of God*, *The Confessions*) and the Baltimore Catechism. Aquinas opens each article with objections he goes on to reject. Those are left out, so they cannot be quoted as his view.
- **Josephus** joins the Jewish shelf, as an ancient historian.
- **Modern questions:** questions about artificial intelligence, animals or the environment are pointed at the closest things these books describe, using a short reading list in `src/oracle.js`. The answer must say that the books do not name the modern idea.
- **Numbers and quotations are checked:** if one is not in the passages it is removed. If it is in a different passage from the one cited, that passage is cited too.
- **A second, smaller model** reads every sentence beside the passages and flags what they do not state. Flagged sentences are removed, and if little is left the answer is written again. It can still miss things, so open the passage before you rely on an answer.
- **Source labels:** church teaching, ancient history and commentary are each marked as not scripture.

## What changed in version 2

Version 1 tried to read pages from sacred-texts.com while answering. That site blocks automated readers and its terms do not allow scraping, so the app often received nothing and the AI filled the gap from memory, with links that led nowhere. Version 2 carries its own library instead.

## Set it up on Netlify

### If the site is already connected to GitHub

Replace the files in the repository with these and commit. Netlify rebuilds the site by itself. The `GROQ_API_KEY` you already set stays in place.

### If you are starting fresh

1. Get a free key at https://console.groq.com.
2. Put this folder in a GitHub repository. In Netlify, choose **Add new site**, then **Import an existing project**.
3. In **Site configuration > Environment variables**, add `GROQ_API_KEY` with your key.
4. Open **Deploys** and choose **Trigger deploy**.

`GROQ_MODEL` is optional. Set it only to use a model other than `openai/gpt-oss-120b`.

## Files

- `public/index.html`: the page
- `netlify/functions/ask.js`: receives the question
- `src/oracle.js`: searches the library, asks the AI, checks the answer
- `library/`: the texts, one file for each tradition (large ones are split into parts, such as `judaism-2.json`) (large ones are split into parts, such as `judaism-2.json`)
- `scripts/build_library.py`: rebuilds the library
- `scripts/sources.py`: reads the texts that come from Sefaria, Wikisource and the Zohar PDF
- `test/`: run with `npm test`

## The library

- **The Bible:** [The Bible, King James Version](https://www.gutenberg.org/ebooks/10); [The Apocrypha, King James Version](https://www.gutenberg.org/ebooks/124); [The Book of Enoch](https://www.gutenberg.org/ebooks/77935) (trans. R. H. Charles)
- **Judaism and the Torah:** [Pirke Avot: Sayings of the Fathers](https://www.gutenberg.org/ebooks/8547) (trans. Joseph I. Gorfinkle); [Hebraic Literature: Talmud, Midrashim and Kabbala](https://www.gutenberg.org/ebooks/14368) (ed. Maurice H. Harris); [The Legends of the Jews, Volume 1](https://www.gutenberg.org/ebooks/1493) (Louis Ginzberg); [The Legends of the Jews, Volume 2](https://www.gutenberg.org/ebooks/1494) (Louis Ginzberg); [The Legends of the Jews, Volume 3](https://www.gutenberg.org/ebooks/2881) (Louis Ginzberg); [The Legends of the Jews, Volume 4](https://www.gutenberg.org/ebooks/2882) (Louis Ginzberg); [Antiquities of the Jews](https://www.gutenberg.org/ebooks/2848) (Flavius Josephus, trans. William Whiston); [The Torah and Hebrew Bible (JPS 1917)](https://www.sefaria.org/texts/Tanakh) (Jewish Publication Society; Sefaria); [Rashi on the Torah](https://www.sefaria.org/Rashi_on_Genesis) (trans. M. Rosenbaum and A. M. Silbermann; Sefaria); [The Mishnah](https://www.sefaria.org/texts/Mishnah) (trans. Joshua Kulp; Sefaria, CC BY); [The Babylonian Talmud](https://en.wikisource.org/wiki/Talmud_%28Rodkinson%29) (trans. Michael L. Rodkinson, abridged; Wikisource); [Ein Yaakov: Stories of the Talmud](https://www.sefaria.org/Ein_Yaakov_%28Glick_Edition%29) (trans. S. H. Glick; Sefaria); [Midrash Rabbah](https://www.sefaria.org/texts/Midrash) (trans. Joshua Schreier and the Sefaria Midrash Rabbah, 2022; Sefaria, CC BY); [Pirke de Rabbi Eliezer](https://www.sefaria.org/Pirkei_DeRabbi_Eliezer) (trans. Gerald Friedlander; Sefaria); [Avot de Rabbi Natan](https://www.sefaria.org/Avot_DeRabbi_Natan) (trans. David Kasher; Sefaria, CC BY); [The Guide for the Perplexed](https://www.sefaria.org/Guide_for_the_Perplexed) (Maimonides, trans. M. Friedländer; Sefaria); [The Kuzari](https://www.sefaria.org/Kuzari) (Judah Halevi, trans. Hartwig Hirschfeld; Sefaria)
- **Catholic teaching:** [Summa Theologica, Part I](https://www.gutenberg.org/ebooks/17611) (Thomas Aquinas, trans. English Dominicans); [Summa Theologica, Part II-II](https://www.gutenberg.org/ebooks/18755) (Thomas Aquinas, trans. English Dominicans); [The City of God, Volume I](https://www.gutenberg.org/ebooks/45304) (Augustine, trans. Marcus Dods); [The City of God, Volume II](https://www.gutenberg.org/ebooks/45305) (Augustine, trans. Marcus Dods); [The Confessions](https://www.gutenberg.org/ebooks/3296) (Augustine, trans. E. B. Pusey); [Baltimore Catechism No. 3](https://www.gutenberg.org/ebooks/14553) (Third Council of Baltimore); [An Explanation of the Baltimore Catechism](https://www.gutenberg.org/ebooks/14554) (Thomas L. Kinkead); [Summa Theologica, Part I-II](https://www.gutenberg.org/ebooks/17897) (Thomas Aquinas, trans. English Dominicans); [Summa Theologica, Part III](https://www.gutenberg.org/ebooks/19950) (Thomas Aquinas, trans. English Dominicans); [The Imitation of Christ](https://www.gutenberg.org/ebooks/1653) (Thomas à Kempis, trans. William Benham)
- **Protestant teaching:** [Institutes of the Christian Religion, Volume 1](https://www.gutenberg.org/ebooks/45001) (John Calvin, trans. John Allen); [Institutes of the Christian Religion, Volume 2](https://www.gutenberg.org/ebooks/64392) (John Calvin, trans. John Allen); [The Large Catechism](https://www.gutenberg.org/ebooks/1722) (Martin Luther, trans. F. Bente and W. H. T. Dau); [The Ninety-Five Theses](https://www.gutenberg.org/ebooks/274) (Martin Luther)
- **Early Christianity and the apocrypha:** [New Testament Apocrypha](https://en.wikisource.org/wiki/Ante-Nicene_Fathers/Volume_VIII/Apocrypha_of_the_New_Testament) (trans. Alexander Walker; Wikisource); [Early Christian Visions and Testaments](https://en.wikisource.org/wiki/Ante-Nicene_Fathers/Volume_IX) (ed. Allan Menzies; Wikisource); [The Testaments of the Twelve Patriarchs](https://en.wikisource.org/wiki/Ante-Nicene_Fathers/Volume_VIII/The_Testaments_of_the_Twelve_Patriarchs) (trans. R. Sinker; Wikisource); [The Secrets of Enoch (2 Enoch)](https://en.wikisource.org/wiki/The_Forgotten_Books_of_Eden/The_Book_of_the_Secrets_of_Enoch) (ed. Rutherford H. Platt; Wikisource); [The Psalms of Solomon](https://en.wikisource.org/wiki/The_Forgotten_Books_of_Eden/The_Psalms_of_Solomon) (ed. Rutherford H. Platt; Wikisource); [The Gospel of Barnabas (a medieval work)](https://en.wikisource.org/wiki/The_Gospel_of_Barnabas) (trans. Lonsdale and Laura Ragg; Wikisource); [The Apostolic Fathers and Justin Martyr](https://en.wikisource.org/wiki/Ante-Nicene_Fathers) (ed. Roberts and Donaldson; Wikisource); [Against Celsus](https://en.wikisource.org/wiki/Ante-Nicene_Fathers/Volume_IV/Origen/Origen_Against_Celsus) (Origen, trans. Frederick Crombie; Wikisource); [On First Principles](https://en.wikisource.org/wiki/Ante-Nicene_Fathers/Volume_IV/Origen/Origen_De_Principiis) (Origen, trans. Frederick Crombie; Wikisource)
- **Latter-day Saints:** [The Book of Mormon](https://www.gutenberg.org/ebooks/17) (trans. Joseph Smith)
- **Islam and the Koran:** [The Koran](https://www.gutenberg.org/ebooks/2800) (trans. J. M. Rodwell); [The Mesnevi of Rumi, Book 1](https://www.gutenberg.org/ebooks/61724) (trans. James W. Redhouse); [Religious and Moral Teachings of Al-Ghazzali](https://www.gutenberg.org/ebooks/73140) (trans. Syed Nawab Ali); [The Masnavi of Rumi, all six books (abridged)](https://en.wikisource.org/wiki/Masnavi_I_Ma'navi) (trans. E. H. Whinfield; Wikisource)
- **Hinduism:** [The Upanishads](https://www.gutenberg.org/ebooks/3283) (trans. Swami Paramananda); [The Song Celestial (Bhagavad Gita)](https://www.gutenberg.org/ebooks/2388) (trans. Edwin Arnold); [The Yoga Sutras of Patanjali](https://www.gutenberg.org/ebooks/2526) (trans. Charles Johnston); [The Mahabharata, Volume 1](https://www.gutenberg.org/ebooks/15474) (trans. Kisari Mohan Ganguli); [The Mahabharata, Volume 2](https://www.gutenberg.org/ebooks/15475) (trans. Kisari Mohan Ganguli); [The Mahabharata, Volume 3](https://www.gutenberg.org/ebooks/15476) (trans. Kisari Mohan Ganguli); [The Mahabharata, Volume 4](https://www.gutenberg.org/ebooks/15477) (trans. Kisari Mohan Ganguli); [The Vishnu Purana](https://www.gutenberg.org/ebooks/66208) (trans. Manmatha Nath Dutt); [Vedic Hymns, in Sacred Books of the East](https://www.gutenberg.org/ebooks/12894) (trans. F. Max Müller); [The Rig Veda](https://en.wikisource.org/wiki/The_Rig_Veda) (trans. Ralph T. H. Griffith; Wikisource); [The Ramayana, Books 1 to 3 (part)](https://en.wikisource.org/wiki/The_Ramayana) (trans. Ralph T. H. Griffith; Wikisource)
- **Buddhism:** [The Dhammapada](https://www.gutenberg.org/ebooks/2017) (trans. F. Max Müller); [The Gospel of Buddha](https://www.gutenberg.org/ebooks/35895) (compiled by Paul Carus); [The Diamond Sutra](https://www.gutenberg.org/ebooks/64623) (trans. William Gemmell); [The Lotus of the Wonderful Law](https://www.gutenberg.org/ebooks/79267) (trans. W. E. Soothill); [Life of Buddha, in Sacred Books of the East](https://www.gutenberg.org/ebooks/12894) (trans. Samuel Beal); [Jataka Tales: Buddhist Birth Stories](https://www.gutenberg.org/ebooks/51880) (trans. T. W. Rhys Davids); [Buddhist Psalms of Shinran](https://www.gutenberg.org/ebooks/7015) (trans. S. Yamabe and L. Adams Beck); [The Larger Sukhavati Sutra (Land of Bliss)](https://en.wikisource.org/wiki/Infinite_Life_Sutra) (trans. F. Max Müller; Wikisource)
- **Taoism:** [The Tao Teh King](https://www.gutenberg.org/ebooks/216) (trans. James Legge); [Chuang Tzu](https://www.gutenberg.org/ebooks/59709) (trans. Herbert A. Giles); [The Book of Lieh Tzu](https://en.wikisource.org/wiki/Taoist_teachings_from_the_book_of_Lieh_Tz%C5%AD) (trans. Lionel Giles; Wikisource)
- **Ancient Egypt:** [The Egyptian Book of the Dead](https://www.gutenberg.org/ebooks/69566) (trans. P. Le Page Renouf); [Legends of the Gods](https://www.gutenberg.org/ebooks/9411) (trans. E. A. Wallis Budge); [The Book of the Dead](https://www.gutenberg.org/ebooks/7145) (E. A. Wallis Budge); [Egyptian Ideas of the Future Life](https://www.gutenberg.org/ebooks/11277) (E. A. Wallis Budge); [Egyptian Literature: tales, hymns and litanies](https://www.gutenberg.org/ebooks/28282) (ed. Epiphanius Wilson); [Egyptian Tales, First Series](https://www.gutenberg.org/ebooks/7386) (trans. W. M. Flinders Petrie); [Egyptian Tales, Second Series](https://www.gutenberg.org/ebooks/7413) (trans. W. M. Flinders Petrie)
- **Gnosticism:** [Pistis Sophia](https://www.gutenberg.org/ebooks/76266) (trans. G. Horner); [The Gnostic Crucifixion](https://www.gutenberg.org/ebooks/35735) (G. R. S. Mead); [Against Heresies](https://en.wikisource.org/wiki/Ante-Nicene_Fathers/Volume_I/IRENAEUS) (Irenaeus of Lyons, trans. Roberts and Rambaut; Wikisource); [The Refutation of All Heresies](https://en.wikisource.org/wiki/Ante-Nicene_Fathers/Volume_V/Hippolytus) (Hippolytus of Rome, trans. J. H. MacMahon; Wikisource)
- **Kabbalah and the Zohar:** [The Kabbalah](https://www.gutenberg.org/ebooks/69243) (Christian D. Ginsburg); [The Zohar, Genesis to Lekh Lekha](https://sacred-texts.com/jud/zdm/index.htm) (trans. Nurho de Manhar, 1900-14; sacred-texts.com); [The Zohar: Idra Zuta, the Small Gathering](https://www.sefaria.org/Idra_Zuta) (trans. Michal Ricardo; Sefaria, CC BY); [Sefer Yetzirah, the Book of Creation](https://www.sefaria.org/Sefer_Yetzirah) (trans. Isidor Kalisch; Sefaria); [Gates of Light (Sha'arei Orah)](https://www.sefaria.org/Sha'arei_Orah) (Joseph Gikatilla, trans. Amiram and Yehudah Markel; Sefaria, CC BY); [Gates of Holiness (Sha'arei Kedusha)](https://www.sefaria.org/Sha'arei_Kedusha) (Hayyim Vital, trans. Amiram Markel; Sefaria, CC BY); [The Palm Tree of Deborah (Tomer Devorah)](https://www.sefaria.org/Tomer_Devorah) (Moses Cordovero, trans. Francis Nataf; Sefaria); [Preface to the Zohar](https://www.sefaria.org/Baal_HaSulam's_Preface_to_Zohar) (Yehuda Ashlag, trans. the Sefaria Sulam, 2023; Sefaria, CC BY)
- **Zoroastrianism:** [The Zend-Avesta, in Sacred Books of the East](https://www.gutenberg.org/ebooks/12894) (trans. James Darmesteter)
- **Norse and Finnish myth:** [The Poetic Edda](https://www.gutenberg.org/ebooks/73533) (trans. Henry Adams Bellows); [The Younger Edda](https://www.gutenberg.org/ebooks/18947) (trans. Rasmus B. Anderson); [The Kalevala (Finnish epic)](https://www.gutenberg.org/ebooks/5186) (trans. John Martin Crawford)
- **Greece and Rome:** [Hesiod, the Homeric Hymns and Homerica](https://www.gutenberg.org/ebooks/348) (trans. Hugh G. Evelyn-White); [The Iliad](https://www.gutenberg.org/ebooks/2199) (trans. Samuel Butler); [The Odyssey](https://www.gutenberg.org/ebooks/1727) (trans. Samuel Butler); [Plato, Phaedo](https://www.gutenberg.org/ebooks/1658) (trans. Benjamin Jowett); [Plato, Timaeus](https://www.gutenberg.org/ebooks/1572) (trans. Benjamin Jowett); [Ovid, Metamorphoses I-VII](https://www.gutenberg.org/ebooks/21765) (trans. Henry T. Riley); [Ovid, Metamorphoses VIII-XV](https://www.gutenberg.org/ebooks/26073) (trans. Henry T. Riley)
- **Celtic myth:** [The Mabinogion](https://www.gutenberg.org/ebooks/5160) (trans. Lady Charlotte Guest); [Gods and Fighting Men](https://www.gutenberg.org/ebooks/14465) (Lady Gregory)
- **Freemasonry and Rosicrucianism:** [Morals and Dogma](https://www.gutenberg.org/ebooks/19447) (Albert Pike); [The Symbolism of Freemasonry](https://www.gutenberg.org/ebooks/11937) (Albert G. Mackey); [Masonic Monitor](https://www.gutenberg.org/ebooks/30118) (George Thornburgh); [The Mysteries of Free Masonry](https://www.gutenberg.org/ebooks/18136) (William Morgan); [The Builders](https://www.gutenberg.org/ebooks/19049) (Joseph Fort Newton); [Mysteries of the Rosie Cross](https://www.gutenberg.org/ebooks/35350) (Anonymous); [The Lost Keys of Freemasonry](https://en.wikisource.org/wiki/The_Lost_Keys_of_Freemasonry) (Manly P. Hall; Wikisource)
- **Alchemy and Hermeticism:** [The Kybalion](https://www.gutenberg.org/ebooks/14209) (Three Initiates); [Alchemy: Ancient and Modern](https://www.gutenberg.org/ebooks/43240) (H. Stanley Redgrove); [Lives of Alchemystical Philosophers](https://www.gutenberg.org/ebooks/68687) (A. E. Waite)
- **Native American traditions:** [Myths of the Cherokee](https://www.gutenberg.org/ebooks/45634) (James Mooney); [Navaho Legends](https://www.gutenberg.org/ebooks/60165) (trans. Washington Matthews); [The Iroquois Book of Rites](https://www.gutenberg.org/ebooks/8567) (ed. Horatio Hale); [Myths and Legends of the Sioux](https://www.gutenberg.org/ebooks/341) (Marie L. McLaughlin); [Outlines of Zuñi Creation Myths](https://www.gutenberg.org/ebooks/48342) (Frank Hamilton Cushing)
- **Aztec and Maya:** [The Popol Vuh](https://www.gutenberg.org/ebooks/56550) (Lewis Spence); [Rig Veda Americanus: Hymns of the Ancient Mexicans](https://www.gutenberg.org/ebooks/14993) (trans. Daniel G. Brinton); [The Maya Chronicles](https://www.gutenberg.org/ebooks/20205) (trans. Daniel G. Brinton)
- **African traditions:** [Folk Stories from Southern Nigeria](https://www.gutenberg.org/ebooks/34655) (Elphinstone Dayrell); [West African Folk-Tales](https://www.gutenberg.org/ebooks/66923) (W. H. Barker and Cecilia Sinclair); [Bantu Beliefs and Magic](https://www.gutenberg.org/ebooks/67426) (C. W. Hobley); [Some Zulu Customs and Folk-lore](https://www.gutenberg.org/ebooks/46501) (L. H. Samuelson)
- **Pacific traditions:** [Legends of Ma-ui](https://www.gutenberg.org/ebooks/32601) (W. D. Westervelt); [Unwritten Literature of Hawaii](https://www.gutenberg.org/ebooks/20299) (trans. Nathaniel B. Emerson); [Legends of Gods and Ghosts](https://www.gutenberg.org/ebooks/39195) (W. D. Westervelt); [Te Tohunga: Legends of the Maoris](https://www.gutenberg.org/ebooks/54610) (W. Dittmer)
- **Shinto:** [Shinto (the Way of the Gods)](https://www.gutenberg.org/ebooks/46038) (W. G. Aston); [Shinto: The Ancient Religion of Japan](https://www.gutenberg.org/ebooks/55973) (W. G. Aston); [The Kojiki (selections)](https://en.wikisource.org/wiki/Kojiki_%28Horne%29) (ed. Charles F. Horne; Wikisource)
- **Jainism:** [On the Indian Sect of the Jainas](https://www.gutenberg.org/ebooks/11897) (Georg Bühler)
- **Sikhism and Kabir:** [Songs of Kabir](https://www.gutenberg.org/ebooks/6519) (trans. Rabindranath Tagore); [Sketch of the Sikhs](https://www.gutenberg.org/ebooks/53510) (John Malcolm)
- **Confucianism:** [The Analects of Confucius](https://www.gutenberg.org/ebooks/3330) (trans. James Legge); [The Shih King (Book of Poetry)](https://www.gutenberg.org/ebooks/9394) (trans. James Legge); [Chinese Literature: Analects, Mencius and more](https://www.gutenberg.org/ebooks/10056) (ed. Epiphanius Wilson); [The Classic of Filial Piety](https://en.wikisource.org/wiki/The_Classic_of_Filial_Piety_%28Legge%29) (trans. James Legge; Wikisource)
- **Sumer and Babylon:** [An Old Babylonian Version of the Gilgamesh Epic](https://www.gutenberg.org/ebooks/11000) (Morris Jastrow and Albert T. Clay); [The Epic of Gilgamish](https://www.gutenberg.org/ebooks/18897) (trans. Stephen Langdon); [The Babylonian Story of the Deluge](https://www.gutenberg.org/ebooks/7096) (E. A. Wallis Budge); [The Babylonian Legends of the Creation](https://www.gutenberg.org/ebooks/9914) (E. A. Wallis Budge); [Babylonian and Assyrian Literature](https://www.gutenberg.org/ebooks/10887) (ed. Epiphanius Wilson); [Sumerian Hymns](https://www.gutenberg.org/ebooks/48094) (trans. Frederick A. Vanderburgh); [The Code of Hammurabi](https://www.gutenberg.org/ebooks/17150) (trans. C. H. W. Johns); [Myths of Babylonia and Assyria](https://www.gutenberg.org/ebooks/16653) (Donald A. Mackenzie)

## License

The code is under the MIT license. See `LICENSE`. The texts are not: each keeps its own status.

- Books from Project Gutenberg and Wikisource, and most from Sefaria, are in the public domain in the United States. Project Gutenberg's header and license text have been removed. Rules in other countries may differ.
- Books marked CC BY above come from Sefaria and are shared under [Creative Commons Attribution](https://creativecommons.org/licenses/by/3.0/). The translators are named above. Changes: footnotes were left out and the text was cut into passages.
- The Zohar translated by Nurho de Manhar was transcribed for sacred-texts.com: "Scanned at sacred-texts.com, October 2005. Proofed and formatted by John Bruno Hare. This text is in the public domain in the United States because it was originally published prior to January 1st, 1923. This file may be used for any non-commercial purpose provided this notice of attribution is left intact in all copies, electronic or printed." If this app ever charges money, replace that transcription first.

## Citation

Gautreaux, R. J. (2026). *Gabriel's Intern: A question-answering archive of the world's sacred texts* (Version 2.2.0) [Computer software]. https://github.com/RyanGautreaux/gabriels-intern

All versions are archived at https://doi.org/10.5281/zenodo.24957644. That link always opens the newest one.
