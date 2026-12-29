# ✦ Gabriel's Intern

**Live app:** https://gabrielsintern.netlify.app

Ask a question about a religious or esoteric tradition. Gabriel's Intern answers from a built-in library of public-domain sacred texts and shows the passage behind every claim. If the library has no passage that fits, it says so and cites nothing.

The library holds 60,443 passages from 82 books in 23 traditions.

## How it works

1. The app reads the question and has the AI suggest search words and chapter references. The AI does not answer yet.
2. The app searches its own library, in the `library/` folder. Nothing is fetched from another website.
3. If no passage fits, the app says so. It gives no source and no link.
4. If passages fit, the AI writes an answer from those passages only and marks each claim with a number such as [1].
5. Before the answer is shown, the app checks it. It removes any link the AI typed, and any sentence with a quotation, verse number or foreign-language word that is not in the passages.
6. Under the answer, each source opens to show the exact passage, with a link to the whole book at Project Gutenberg.

## Limits

The Catholic sources are old. The current *Catechism of the Catholic Church* and recent papal documents are under copyright, so they are not here. The app says so and points to vatican.va.

The check catches invented quotations, references and links. It cannot catch every wrong paraphrase, so open the passage before you rely on an answer. The translations are old (most from the 1800s and early 1900s) and reflect the scholarship of their time.

The Bahá'í Faith appears in the menu but has no texts, because the English translations are still under copyright. The app says this and points to bahai.org/library. For some traditions (such as Shinto, Jainism, Gnosticism and the African, Pacific and Native American traditions) much of the shelf is commentary or collected stories by outside scholars. The app labels commentary as commentary.

## What changed in version 2.1

- **New Catholic shelf:** Aquinas (*Summa Theologica*, Parts I and II-II), Augustine (*The City of God*, *The Confessions*) and the Baltimore Catechism. Aquinas opens each article with objections he goes on to reject. Those are left out, so they cannot be quoted as his view.
- **Josephus** joins the Jewish shelf, as an ancient historian.
- **Modern questions:** questions about artificial intelligence, animals or the environment are pointed at the closest things these books describe, using a short reading list in `src/oracle.js`. The answer must say that the books do not name the modern idea.
- **Numbers are checked:** an age, date or count that is not in the passages is removed.
- **A second, smaller model** compares each claim with the passage it cites and removes what the passage does not state.
- **Source labels:** church teaching, ancient history and commentary are each marked as not scripture.

## What changed in version 2

Version 1 tried to read pages from sacred-texts.com while answering. That site blocks automated readers and its terms do not allow scraping, so the app often received nothing and the AI filled the gap from memory, with links that led nowhere. Version 2 carries its own library of public-domain books instead.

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
- `library/`: the texts, one file for each tradition
- `scripts/build_library.py`: rebuilds the library from Project Gutenberg
- `test/`: run with `npm test`

## The library

- **Catholic teaching:** [Summa Theologica, Part I](https://www.gutenberg.org/ebooks/17611) and [Part II-II](https://www.gutenberg.org/ebooks/18755) (Thomas Aquinas); [The City of God, Volume I](https://www.gutenberg.org/ebooks/45304) and [Volume II](https://www.gutenberg.org/ebooks/45305) (Augustine, trans. Marcus Dods); [The Confessions](https://www.gutenberg.org/ebooks/3296) (Augustine, trans. E. B. Pusey); [Baltimore Catechism No. 3](https://www.gutenberg.org/ebooks/14553); [An Explanation of the Baltimore Catechism](https://www.gutenberg.org/ebooks/14554) (Thomas L. Kinkead)
- **African traditions:** [Folk Stories from Southern Nigeria](https://www.gutenberg.org/ebooks/34655) (Elphinstone Dayrell); [West African Folk-Tales](https://www.gutenberg.org/ebooks/66923) (W. H. Barker and Cecilia Sinclair); [Bantu Beliefs and Magic](https://www.gutenberg.org/ebooks/67426) (C. W. Hobley); [Some Zulu Customs and Folk-lore](https://www.gutenberg.org/ebooks/46501) (L. H. Samuelson)
- **Alchemy and Hermeticism:** [The Kybalion](https://www.gutenberg.org/ebooks/14209) (Three Initiates); [Alchemy: Ancient and Modern](https://www.gutenberg.org/ebooks/43240) (H. Stanley Redgrove); [Lives of Alchemystical Philosophers](https://www.gutenberg.org/ebooks/68687) (A. E. Waite)
- **Ancient Egypt:** [The Egyptian Book of the Dead](https://www.gutenberg.org/ebooks/69566) (trans. P. Le Page Renouf); [Legends of the Gods](https://www.gutenberg.org/ebooks/9411) (trans. E. A. Wallis Budge); [The Book of the Dead](https://www.gutenberg.org/ebooks/7145) (E. A. Wallis Budge); [Egyptian Ideas of the Future Life](https://www.gutenberg.org/ebooks/11277) (E. A. Wallis Budge)
- **Bible:** [The Bible, King James Version](https://www.gutenberg.org/ebooks/10); [The Apocrypha, King James Version](https://www.gutenberg.org/ebooks/124); [The Book of Enoch](https://www.gutenberg.org/ebooks/77935) (trans. R. H. Charles)
- **Buddhism:** [The Dhammapada](https://www.gutenberg.org/ebooks/2017) (trans. F. Max Müller); [The Gospel of Buddha](https://www.gutenberg.org/ebooks/35895) (compiled by Paul Carus); [The Diamond Sutra](https://www.gutenberg.org/ebooks/64623) (trans. William Gemmell); [The Lotus of the Wonderful Law](https://www.gutenberg.org/ebooks/79267) (trans. W. E. Soothill); [Life of Buddha, in Sacred Books of the East](https://www.gutenberg.org/ebooks/12894) (trans. Samuel Beal)
- **Celtic myth:** [The Mabinogion](https://www.gutenberg.org/ebooks/5160) (trans. Lady Charlotte Guest); [Gods and Fighting Men](https://www.gutenberg.org/ebooks/14465) (Lady Gregory)
- **Confucianism:** [The Analects of Confucius](https://www.gutenberg.org/ebooks/3330) (trans. James Legge); [The Shih King (Book of Poetry)](https://www.gutenberg.org/ebooks/9394) (trans. James Legge); [Chinese Literature: Analects, Mencius and more](https://www.gutenberg.org/ebooks/10056) (ed. Epiphanius Wilson)
- **Freemasonry and Rosicrucianism:** [Morals and Dogma](https://www.gutenberg.org/ebooks/19447) (Albert Pike); [The Symbolism of Freemasonry](https://www.gutenberg.org/ebooks/11937) (Albert G. Mackey); [Masonic Monitor](https://www.gutenberg.org/ebooks/30118) (George Thornburgh); [The Mysteries of Free Masonry](https://www.gutenberg.org/ebooks/18136) (William Morgan); [The Builders](https://www.gutenberg.org/ebooks/19049) (Joseph Fort Newton); [Mysteries of the Rosie Cross](https://www.gutenberg.org/ebooks/35350) (Anonymous)
- **Gnosticism:** [Pistis Sophia](https://www.gutenberg.org/ebooks/76266) (trans. G. Horner); [The Gnostic Crucifixion](https://www.gutenberg.org/ebooks/35735) (G. R. S. Mead)
- **Greece and Rome:** [Hesiod, the Homeric Hymns and Homerica](https://www.gutenberg.org/ebooks/348) (trans. Hugh G. Evelyn-White); [The Iliad](https://www.gutenberg.org/ebooks/2199) (trans. Samuel Butler); [The Odyssey](https://www.gutenberg.org/ebooks/1727) (trans. Samuel Butler); [Plato, Phaedo](https://www.gutenberg.org/ebooks/1658) (trans. Benjamin Jowett); [Plato, Timaeus](https://www.gutenberg.org/ebooks/1572) (trans. Benjamin Jowett); [Ovid, Metamorphoses I-VII](https://www.gutenberg.org/ebooks/21765) (trans. Henry T. Riley); [Ovid, Metamorphoses VIII-XV](https://www.gutenberg.org/ebooks/26073) (trans. Henry T. Riley)
- **Hinduism:** [The Upanishads](https://www.gutenberg.org/ebooks/3283) (trans. Swami Paramananda); [The Song Celestial (Bhagavad Gita)](https://www.gutenberg.org/ebooks/2388) (trans. Edwin Arnold); [The Yoga Sutras of Patanjali](https://www.gutenberg.org/ebooks/2526) (trans. Charles Johnston); [The Mahabharata, Vana Parva, Part 2](https://www.gutenberg.org/ebooks/12333) (trans. Kisari Mohan Ganguli); [Vedic Hymns, in Sacred Books of the East](https://www.gutenberg.org/ebooks/12894) (trans. F. Max Müller)
- **Islam and the Koran:** [The Koran](https://www.gutenberg.org/ebooks/2800) (trans. J. M. Rodwell); [The Mesnevi of Rumi, Book 1](https://www.gutenberg.org/ebooks/61724) (trans. James W. Redhouse); [Religious and Moral Teachings of Al-Ghazzali](https://www.gutenberg.org/ebooks/73140) (trans. Syed Nawab Ali)
- **Jainism:** [On the Indian Sect of the Jainas](https://www.gutenberg.org/ebooks/11897) (Georg Bühler)
- **Judaism and Kabbalah:** [Pirke Avot: Sayings of the Fathers](https://www.gutenberg.org/ebooks/8547) (trans. Joseph I. Gorfinkle); [Hebraic Literature: Talmud, Midrashim and Kabbala](https://www.gutenberg.org/ebooks/14368) (ed. Maurice H. Harris); [The Legends of the Jews, Volume 1](https://www.gutenberg.org/ebooks/1493) (Louis Ginzberg); [The Kabbalah](https://www.gutenberg.org/ebooks/69243) (Christian D. Ginsburg); [Antiquities of the Jews](https://www.gutenberg.org/ebooks/2848) (Flavius Josephus, trans. William Whiston)
- **Native American traditions:** [Myths of the Cherokee](https://www.gutenberg.org/ebooks/45634) (James Mooney); [Navaho Legends](https://www.gutenberg.org/ebooks/60165) (trans. Washington Matthews); [The Iroquois Book of Rites](https://www.gutenberg.org/ebooks/8567) (ed. Horatio Hale); [Myths and Legends of the Sioux](https://www.gutenberg.org/ebooks/341) (Marie L. McLaughlin); [Outlines of Zuñi Creation Myths](https://www.gutenberg.org/ebooks/48342) (Frank Hamilton Cushing)
- **Norse and Icelandic myth:** [The Poetic Edda](https://www.gutenberg.org/ebooks/73533) (trans. Henry Adams Bellows); [The Younger Edda](https://www.gutenberg.org/ebooks/18947) (trans. Rasmus B. Anderson)
- **Pacific traditions:** [Legends of Ma-ui](https://www.gutenberg.org/ebooks/32601) (W. D. Westervelt); [Unwritten Literature of Hawaii](https://www.gutenberg.org/ebooks/20299) (trans. Nathaniel B. Emerson); [Legends of Gods and Ghosts](https://www.gutenberg.org/ebooks/39195) (W. D. Westervelt); [Te Tohunga: Legends of the Maoris](https://www.gutenberg.org/ebooks/54610) (W. Dittmer)
- **Shinto:** [Shinto (the Way of the Gods)](https://www.gutenberg.org/ebooks/46038) (W. G. Aston); [Shinto: The Ancient Religion of Japan](https://www.gutenberg.org/ebooks/55973) (W. G. Aston)
- **Sikhism and Kabir:** [Songs of Kabir](https://www.gutenberg.org/ebooks/6519) (trans. Rabindranath Tagore); [Sketch of the Sikhs](https://www.gutenberg.org/ebooks/53510) (John Malcolm)
- **Sumer and Babylon:** [An Old Babylonian Version of the Gilgamesh Epic](https://www.gutenberg.org/ebooks/11000) (Morris Jastrow and Albert T. Clay); [The Epic of Gilgamish](https://www.gutenberg.org/ebooks/18897) (trans. Stephen Langdon); [The Babylonian Story of the Deluge](https://www.gutenberg.org/ebooks/7096) (E. A. Wallis Budge); [The Babylonian Legends of the Creation](https://www.gutenberg.org/ebooks/9914) (E. A. Wallis Budge); [Babylonian and Assyrian Literature](https://www.gutenberg.org/ebooks/10887) (ed. Epiphanius Wilson); [Sumerian Hymns](https://www.gutenberg.org/ebooks/48094) (trans. Frederick A. Vanderburgh)
- **Taoism:** [The Tao Teh King](https://www.gutenberg.org/ebooks/216) (trans. James Legge); [Chuang Tzu](https://www.gutenberg.org/ebooks/59709) (trans. Herbert A. Giles)
- **Zoroastrianism:** [The Zend-Avesta, in Sacred Books of the East](https://www.gutenberg.org/ebooks/12894) (trans. James Darmesteter)

## License

The code is under the MIT license. See `LICENSE`. The books are in the public domain in the United States; the copies come from Project Gutenberg, with its header and license text removed.

## Citation

Gautreaux, R. J. (2026). *Gabriel's Intern: A question-answering archive of the world's sacred texts* (Version 2.1.0) [Computer software]. https://github.com/RyanGautreaux/gabriels-intern

Version 1.0.0 is archived at https://doi.org/10.5281/zenodo.24957644.
