// The shared engine behind Gabriel's Intern and Zoharn Speaks.
//
//   1. search   finds passages in the texts that ship with the app (the /library folder)
//   2. ask      gives ONLY those passages to the AI
//   3. check    throws out any quote, verse number or link the passages do not back up
//
// If step 1 finds nothing, the AI is never asked and no source is shown.

const fs = require("fs");
const path = require("path");

const GROQ_URL = "https://api.groq.com/openai/v1/chat/completions";
const MODEL = process.env.GROQ_MODEL || "openai/gpt-oss-120b";
const CHECK_MODEL = process.env.GROQ_CHECK_MODEL || "openai/gpt-oss-20b";      // a smaller model reads each claim against its source
const TIME_BUDGET_MS = 9000;      // finish before Netlify's older 10-second limit
const MAX_PASSAGES = 8;

// ─── Library ────────────────────────────────────────────────────────────────
function libraryDir() {
  const tries = [process.env.LIBRARY_DIR, path.join(process.cwd(), "library"), process.env.LAMBDA_TASK_ROOT && path.join(process.env.LAMBDA_TASK_ROOT, "library")];
  for (let d = __dirname, i = 0; i < 6; i++, d = path.dirname(d)) tries.push(path.join(d, "library"));
  const hit = tries.find((d) => d && fs.existsSync(d));
  if (!hit) throw new Error("The library folder is missing from this deploy. Check included_files in netlify.toml.");
  return hit;
}
const cache = new Map();          // stays warm between questions, so each file is read once
function load(id) {
  if (cache.has(id)) return cache.get(id);
  const file = path.join(libraryDir(), id + ".json");
  let lib = null;
  if (/^[a-z]+$/.test(id) && fs.existsSync(file)) {
    const raw = JSON.parse(fs.readFileSync(file, "utf8"));
    lib = { id, passages: raw.passages.map(([b, section, text]) => ({ tradition: id, book: raw.books[b], section, text, norm: plain(section + " " + text) })) };
  }
  cache.set(id, lib);
  return lib;
}

// ─── Words ──────────────────────────────────────────────────────────────────
const plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[’‘`]/g, "'").toLowerCase();
const STOP = new Set(("a an the and or but nor so yet of to in on at by for from with into through about above after before between during over under is are was were be been being am do does did have has had can could will would shall should may might must need " +
  "what which who whom whose where when why how that this these those it its they them their we us our you your he she him her his i me my not no all any each every both either neither few more most other some such only own same than too very just also there here " +
  "say says said saying tell tells told mean means meaning teach teaches taught teaching describe describes described explain explains according talk talks book books text texts scripture scriptures sacred passage passages verse verses chapter reveal reveals record recorded recorded compare concept principle role significance significant please like get give gives make makes think know want find view views idea ideas way ways thing things one two ye thee thou thy hath unto").split(" "));
// Trims modern endings only. The search then allows a few extra letters, so "pray" also finds "prayeth" and "prayer".
const stem = (w) => { w = w.replace(/'s$/, ""); if (w.length < 5) return w; if (/ies$/.test(w)) return w.slice(0, -3) + "y"; if (/(ss|x|ch|sh)es$/.test(w)) return w.slice(0, -2); if (/[^s]s$/.test(w)) w = w.slice(0, -1); return w.replace(/^(.{4,})(ing|ed)$/, "$1"); };
const words = (s) => plain(s).replace(/[^a-z0-9' ]+/g, " ").split(/\s+/).filter((w) => w.length > 2 && !STOP.has(w) && !/^\d+$/.test(w));
// How a word may end in the old translations. Short words get a strict list, so "won" does not find "wonder".
const forms = (w) => esc(w) + (w.length < 5 ? `(?:${/(s|x|z|ch|sh)$/.test(w) ? "es" : "s"}|e?d|ing|e?th|e?st|ers?|ful|ly|y)?` : "[a-z]{0,4}");
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// ─── Looking up a named place, such as "Matthew 6:9-13" or "Sura 17" ─────────
const ROMAN = { i: 1, v: 5, x: 10, l: 50, c: 100, d: 500, m: 1000 };
const roman = (s) => [...s.toLowerCase()].reduce((n, c, i, a) => n + (ROMAN[c] < (ROMAN[a[i + 1]] || 0) ? -ROMAN[c] : ROMAN[c]), 0);
const BOOK_ALIAS = { psalm: "psalms", canticles: "song of solomon", "song of songs": "song of solomon", ecclesiasticus: "sirach", apocalypse: "revelation", revelations: "revelation" };
const REF = /\b((?:[1-3] )?[A-Za-z]+(?: of (?:Solomon|Songs))?) (\d{1,3})(?::(\d{1,3})(?:\s?[-\u2013\u2011]\s?(\d{1,3}))?)?/g;
// Notes, prefaces and studies are someone writing ABOUT the scripture. Readers are told so.
const isCommentary = (p) => !["theology", "history"].includes(p.book.kind) && (p.book.kind === "study" || /\b(introduct|preface|foreword|notes?\b|explanation|commentary|translator)/i.test(p.section));
// What a passage is, when it is not scripture or myth itself. Shown to readers and to the AI.
const label = (p) => ({ theology: "church teaching, not scripture", history: "ancient historian, not scripture" }[p.book.kind] || (isCommentary(p) ? "commentary, not scripture" : ""));
const WEIGHT = { theology: 0.9, history: 0.75 };
function verseSpan(section) {      // "Matthew 6:5-13" -> {book, ch, a, z}
  const m = /^(.+?) (\d+):(\d+)(?:-(\d+))?$/.exec(section);
  return m && { book: plain(m[1]), ch: +m[2], a: +m[3], z: +(m[4] || m[3]) };
}
function numbered(section) {       // "Chapter 37", "Sura 17, ...", "Book IX · ..."
  return [...section.matchAll(/\b(chapter|sura|book|part|section|tablet|fable|canto)\s+([IVXLCDM]+|\d+)\b/gi)].map((m) => [m[1].toLowerCase(), /^\d/.test(m[2]) ? +m[2] : roman(m[2])]);
}
function lookup(refs, libs) {
  const out = [];
  for (const ref of refs.slice(0, 8)) {
    for (const m of String(ref).matchAll(REF)) {
      let book = plain(m[1]); book = BOOK_ALIAS[book] || book;
      const ch = +m[2], a = m[3] ? +m[3] : 0, z = m[4] ? +m[4] : a;
      for (const lib of libs) {
        const unit = { surah: "sura", ch: "chapter" }[book] || book;
        const hits = ["chapter", "sura"].includes(unit)
          ? (["taoism", "quran"].includes(lib.id) ? lib.passages.filter((p) => !/\u00b7/.test(p.section) && numbered(p.section).some(([u, n]) => u === unit && n === ch)) : [])
          : lib.passages.filter((p) => { const v = verseSpan(p.section); return v && v.book === book && v.ch === ch && (!a || (v.a <= z && v.z >= a)); });
        out.push(...hits.slice(0, 2));
      }
    }
  }
  return [...new Set(out)];
}

// ─── Search ─────────────────────────────────────────────────────────────────
const NEW_TESTAMENT = /^(Matthew|Mark|Luke|John|Acts|Romans|[12] Corinthians|Galatians|Ephesians|Philippians|Colossians|[12] Thessalonians|[12] Timothy|Titus|Philemon|Hebrews|James|[12] Peter|[123] John|Jude|Revelation) \d/;

function search(libs, question, extra = [], limit = MAX_PASSAGES, how = {}) {
  let all = libs.flatMap((l) => l.passages);
  const half = /\b(new|old) testament\b/i.exec(question);
  if (half) {
    const isNew = half[1].toLowerCase() === "new";
    all = all.filter((p) => p.tradition !== "bible" || (p.book.id === 10 && NEW_TESTAMENT.test(p.section) === isNew));
    question = question.replace(/\b(new|old) testament\b/gi, " ");
  }
  if (!all.length) return [];
  const titles = [...new Set(all.map((p) => p.book))];
  const asked = [...new Set(words(question).map(stem))];
  // A word that is really a book's name ("Upanishads") picks the book. It is not a topic to search for.
  const named = asked.filter((w) => w.length > 3 && titles.some((b) => words(b.title).map(stem).includes(w)));
  const topics = asked.filter((w) => !named.includes(w));
  // In a question about something modern, the question's own words ("concepts", "life") mostly mislead, so they count for little.
  const terms = topics.map((w) => ({ re: new RegExp("\\b" + forms(w) + "\\b", "g"), w: how.modern ? 0.15 : 1.4, asked: true }));
  for (const t of extra.slice(0, 14)) {
    const ws = words(String(t)); if (!ws.length) continue;
    const key = ws.map(stem).join(" "); if (topics.includes(key)) continue;
    terms.push({ re: new RegExp("\\b" + ws.map((x) => forms(stem(x))).join("[^a-z0-9]+(?:[a-z]{1,3} )?") + "\\b", "g"), w: ws.length > 1 ? (how.modern ? 3 : 2) : 1, asked: false });
  }
  if (!terms.length) return [];
  const avg = all.reduce((n, p) => n + p.norm.length, 0) / all.length;
  const rows = all.map((p) => ({ p, tf: terms.map((t) => (p.norm.match(t.re) || []).length) }));
  const idf = terms.map((_, i) => { const df = rows.reduce((n, r) => n + (r.tf[i] ? 1 : 0), 0); return df ? Math.log(1 + (all.length - df + 0.5) / (df + 0.5)) : 0; });
  for (const r of rows) {
    const norm = 1.2 * (0.4 + 0.6 * (r.p.norm.length / avg));
    r.hits = r.tf.filter(Boolean).length;
    r.score = r.tf.reduce((s, f, i) => s + (f ? terms[i].w * idf[i] * (f * 2.2) / (f + norm) : 0), 0) * (1 + 0.12 * r.hits);
    r.score *= (how.historical && r.p.book.kind === "history" ? 1.8 : 0) || WEIGHT[r.p.book.kind] || (isCommentary(r.p) ? 0.6 : 1);                                  // prefer the scripture to writing about it
    if (topics.filter((w) => plain(r.p.section).includes(w)).length >= 2) r.score *= 1.4;   // the heading itself is about this
    if (named.length && words(r.p.book.title).map(stem).some((w) => named.includes(w))) r.score *= 1.6;
  }
  // One shared word is usually a coincidence, not a match. Ask for two, unless the question had only one,
  // or the word is a rare name or phrase that means something by itself.
  const strong = (r) => r.tf.some((f, i) => f && !terms[i].asked && idf[i] > 3.2);
  // Two everyday words ("won", "great") are not enough either: together they must be reasonably uncommon here.
  const rare = (r) => r.tf.reduce((n, f, i) => n + (f ? idf[i] : 0), 0) >= 4.5 || named.length > 0;
  const good = rows.filter((r) => r.score > 0 && (!how.modern || r.tf.some((f, i) => f && !terms[i].asked)) && ((r.hits >= 2 && rare(r)) || terms.length === 1 || strong(r))).sort((a, b) => b.score - a.score);
  const top = good.length ? good[0].score : 0, per = {}, out = [];
  for (const r of good) {
    if (r.score < top * 0.35 || out.length >= limit) break;
    const k = r.p.book.id + r.p.section; if ((per[k] = (per[k] || 0) + 1) > 3) continue;
    out.push(r.p);
  }
  return out;
}

// ─── Modern questions ───────────────────────────────────────────────────────
// Old books never say "AI" or "non-human life". These point the search at what they do say.
const MODERN = [
  [/\b(a\.?i\.?|artificial(?:ly)? (?:intelligence|life|beings?|minds?)|robots?|androids?|machine (?:intelligence|learning|consciousness)|chat ?bots?|computers?|algorithms?)\b/i,
    ["created a man", "automaton", "golden handmaids", "golden maids", "life unto the image", "endowed with the power of speech", "Homunculus", "image should both speak", "artificial"], ["kabbalah", "alchemy", "greek", "bible", "egyptian"],
    [["kabbalah", "Rabba once created a man (out of dust)"], ["alchemy", "an automaton endowed with the power of speech"], ["greek", "There were golden handmaids also who worked for him"], ["bible", "give life unto the image of the beast"], ["egyptian", "these figures became alive"], ["kabbalah", "doctrine of artificial productions"]]],
  [/\b(non[- ]?human|animals?|wildlife|creatures|pets?)\b/i,
    ["dumb animals", "brute animals", "irrational animals", "irrational creatures", "beasts", "souls of brute", "dominion over the fish", "kill any living thing", "life of his beast", "animals and plants"], [],
    [["catholic", "the life of animals and plants is preserved not for themselves but for man"], ["catholic", "as the souls of brute animals have no"], ["catholic", "Nevertheless we can love irrational creatures out of charity"], ["bible", "let them have dominion over the fish of the sea"], ["bible", "regardeth the life of his beast"], ["quran", "nor fowl that flieth with its wings, but is a folk like you"], ["buddhism", "embrace all living beings with kindness"]]],
  [/\b(aliens?|extra-?terrestrials?|other planets|life on other)\b/i, ["only one world", "other worlds", "many worlds", "plurality of worlds"], [], [["catholic", "The very order of things created by God shows the unity of the world"]]],
  [/\b(environment(?:al)?|climate|ecolog\w+|nature conservation)\b/i, ["dress it and to keep it", "replenish the earth", "dominion over the fish", "the land shall rest", "fruits of the earth"], [], [["bible", "to dress it and to keep it"], ["bible", "let them have dominion over the fish of the sea"]]],
];
// The fourth item is a short reading list: passages known to bear on the topic, found by their own words.
const shelved = (list, libs) => list.map(([id, words]) => libs.find((l) => l.id === id)?.passages.find((p) => p.text.includes(words))).filter(Boolean);
// "How do Catholics see..." names a shelf without using its title.
const PEOPLE = { catholic: /\bcatholic|\b(pope|papal|aquinas|augustine|catechism)\b/i, quran: /\b(muslims?|islam(?:ic)?|quran|koran|sufis?)\b/i, kabbalah: /\b(jews?|jewish|judaism|talmud|rabbis?|josephus)\b/i, buddhism: /\bbuddhis[mt]/i, hinduism: /\bhindu/i, taoism: /\b[td]aois[mt]/i, sikh: /\bsikh/i, jain: /\bjain/i, shinto: /\bshinto/i, confucian: /\bconfucian/i, zoroastrian: /\bzoroastrian/i, masonic: /\b(freemason|masonic|masons?\b)/i };
function widen(question, ids, plan) {
  const out = { terms: [...plan.terms], refs: plan.refs, traditions: [...plan.traditions], modern: false,
    historical: /\b(real (?:person|people|man|woman|event|place)|really (?:exist|happen|live)\w*|actually (?:exist|happen|live)\w*|histor(?:y|ical|ically)|(?:did|was) .{2,40} (?:exist|happen|real)\b)/i.test(question) };
  for (const [re, terms, where, list = []] of MODERN) if (re.test(question)) { out.modern = true; out.list = [...(out.list || []), ...list]; if (!where.length && !out.traditions.length) out.traditions = [...new Set(list.map(([id]) => id))]; out.terms = [...new Set([...terms, ...out.terms])]; out.traditions = [...new Set([...where, ...out.traditions])]; }
  const named = Object.keys(PEOPLE).filter((id) => ids.includes(id) && PEOPLE[id].test(question));
  if (named.length) out.traditions = [...new Set([...named, ...(named.some((n) => ["catholic", "kabbalah"].includes(n)) ? ["bible"] : []), ...(named.length > 1 ? out.traditions : [])])];
  out.traditions = out.traditions.filter((t) => ids.includes(t)); return out;
}

function gather(ids, question, plan) {
  const libs = ids.map(load).filter(Boolean);
  const direct = [...new Set([...shelved(plan.list || [], libs), ...lookup([question, ...(plan.refs || [])], libs)])].slice(0, 6);
  const room = MAX_PASSAGES - direct.length;
  let found;
  if (libs.length > 1) {           // comparing traditions: take turns so no single one crowds out the rest
    const lists = libs.length > 6 ? [] : libs.map((l) => search([l], question, plan.terms, 4, plan)).filter((l) => l.length); found = [];
    for (let i = 0; i < 4; i++) for (const l of lists) if (l[i]) found.push(l[i]);
    if (libs.length > 6) {         // no hint about where to look: search every shelf, two passages from each at most
      const per = {}; found = search(libs, question, plan.terms, 24, plan).filter((p) => (per[p.tradition] = (per[p.tradition] || 0) + 1) <= 2);
    }
  } else found = search(libs, question, plan.terms, MAX_PASSAGES, plan);
  return [...new Set([...direct, ...found])].slice(0, direct.length + room);
}

// ─── Groq ───────────────────────────────────────────────────────────────────
async function groq(messages, { ms, max_tokens, temperature, model = MODEL }) {
  const ctrl = new AbortController(), t = setTimeout(() => ctrl.abort(), Math.max(ms, 500));
  try {
    const res = await fetch(GROQ_URL, {
      method: "POST", signal: ctrl.signal,
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.GROQ_API_KEY}` },
      body: JSON.stringify({ model, messages, max_tokens, temperature, reasoning_effort: "low", include_reasoning: false }),
    });
    if (!res.ok) { const e = new Error(`Groq answered ${res.status}`); e.status = res.status; throw e; }
    return (await res.json()).choices?.[0]?.message?.content || "";
  } finally { clearTimeout(t); }
}

// Asks the AI WHERE to look. Its suggestions only steer the search: nothing it says here reaches the reader.
async function planSearch(question, history, ids, ms) {
  const sys = `You help search a library of old public-domain translations. Reply with JSON only:
{"terms": [up to 12 words or short phrases that nineteenth-century translations would use for this topic, including older synonyms and names. If the question is about something modern, give the nearest things these books DO contain: for artificial intelligence, made or moulded men, speaking statues, automata], "refs": [up to 6 exact places if you know them, written like "Matthew 6:9-13", "Sura 17" or "Chapter 37"], "traditions": [ids that matter, chosen from: ${ids.join(", ")}]}${ids.includes("catholic") ? "\nThe catholic shelf holds Aquinas, Augustine and the Baltimore Catechism. The kabbalah shelf holds the Talmud, Jewish legends and Josephus." : ""}`;
  try {
    const last = history.filter((m) => m.role === "user").slice(-2, -1)[0];
    const out = await groq([{ role: "system", content: sys }, { role: "user", content: (last ? `Earlier question: ${last.content}\n` : "") + `Question: ${question}` }], { ms, max_tokens: 500, temperature: 0 });
    const j = JSON.parse(out.slice(out.indexOf("{"), out.lastIndexOf("}") + 1));
    const list = (x) => (Array.isArray(x) ? x.filter((v) => typeof v === "string" && v.length < 60) : []);
    return { terms: list(j.terms), refs: list(j.refs), traditions: list(j.traditions).filter((t) => ids.includes(t)) };
  } catch { return { terms: [], refs: [], traditions: [] }; }              // plain keyword search still works without it
}

// ─── Fact-checking the answer ───────────────────────────────────────────────
const flat = (s) => plain(s).replace(/\[\d+\]|\b\d{1,3}:\d{1,3}\b|\b\d{1,3}\.(?=\s)/g, " ").replace(/[^\p{L}\p{N}]+/gu, " ").trim();

function problemsIn(sentence, passages, hay) {
  const raw = passages.map((p) => plain(p.section + " " + p.text)).join(" | ");
  const bad = [];
  const quotes = [...sentence.matchAll(/“([^”]+)”|"([^"]+)"/g)].map((m) => m[1] || m[2]);
  if (/^\s*>/.test(sentence)) quotes.push(sentence.replace(/^\s*>\s?/, "").replace(/\[\d+\]/g, "").replace(/[—–-]\s*[^—–-]{0,60}$/, ""));
  for (const q of quotes) for (const part of q.split(/\.\.\.|…|\[[^\]]*\]/)) {
    const f = flat(part); if (f.split(" ").length >= 4 && !hay.includes(f)) bad.push(`the quote "${part.trim().slice(0, 80)}" is not in the passages`);
  }
  for (const m of sentence.matchAll(/\b((?:[1-3] )?[A-Z][a-z]+(?: of Solomon)?) (\d{1,3}):(\d{1,3})(?:\s?[-\u2013\u2011]\s?(\d{1,3}))?/g)) {
    const book = BOOK_ALIAS[plain(m[1])] || plain(m[1]), a = +m[3], z = +(m[4] || m[3]);
    const covered = (v) => passages.some((p) => { const s = verseSpan(p.section); return s && s.book === book && s.ch === +m[2] && s.a <= v && s.z >= v; });
    if (!(covered(a) && covered(z)) && !raw.includes(plain(m[0]))) bad.push(`${m[0]} is not one of the passages`);
  }
  const have = passages.flatMap((p) => { const v = verseSpan(p.section); return v ? [["chapter", v.ch]] : numbered(p.section); });
  for (const [u, n] of numbered(sentence.replace(/surah/gi, "Sura")))
    if (!have.some(([x, y]) => x === u && y === n) && ![...raw.matchAll(new RegExp(`\\b${u}\\.? (\\d+|[ivxlcdm]+)\\b`, "g"))].some((m) => (/^\d/.test(m[1]) ? +m[1] : roman(m[1])) === n)) bad.push(`${u} ${n} is not one of the passages`);
  for (const m of sentence.matchAll(/\b(?:Greek|Hebrew|Aramaic|Latin|Sanskrit|Pali|Arabic|Chinese|Coptic|Avestan|Norse)\b[^.;,()]{0,12}?[*_“"(]+([^*_”")]+)[*_”")]/g))
    if (!hay.includes(flat(m[1]))) bad.push(`the original-language word "${m[1]}" is not in the passages`);
  const known = new Set(passages.flatMap((p) => [...numbersIn(p.section + " " + p.text, true)]));
  for (const n of numbersIn(sentence.replace(/\[\d+\]/g, " ").replace(/\b(?:question|article|chapter|book|sura|surah|tablet|part|psalm|canto|fable|section)s? \d+/gi, " ")))
    if (n > 12 && !known.has(n)) bad.push(`the number ${n} is not in the passages`);
  for (const w of sentence.match(/[\u0370-\u03ff\u0590-\u06ff\u0900-\u097f\u3400-\u9fff]{2,}/g) || [])
    if (!passages.some((p) => p.text.includes(w))) bad.push(`"${w}" is not in the passages`);
  return bad;
}

// ─── Numbers ────────────────────────────────────────────────────────────────
// "950", "nine hundred and fifty" and "an hundred eighty and two" are all read as numbers, so an age or a date must really be in the passages.
const UNIT = Object.fromEntries("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ").map((w, i) => [w, i]));
Object.assign(UNIT, { twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90, threescore: 60, fourscore: 80 });
function numbersIn(text, loose) {
  const out = new Set(), toks = plain(text).replace(/\b\d{1,3}:\d{1,3}(?:[-\u2013]\d{1,3})?/g, " ").replace(/(\d),(?=\d{3}\b)/g, "$1").match(/\d+|[a-z]+|[^\sa-z\d-]/g) || [];
  let total = 0, cur = 0, on = false;
  const end = () => { if (on) out.add(total + cur); total = cur = 0; on = false; };
  toks.forEach((w, i) => {
    const next = toks[i + 1];
    if (/^\d+$/.test(w)) { end(); out.add(+w); }
    else if (w in UNIT) { cur += UNIT[w]; on = true; if (loose) out.add(UNIT[w]); }
    else if (w === "hundred") { cur = (cur || 1) * 100; on = true; if (loose) out.add(cur); }
    else if (w === "thousand") { total += (cur || 1) * 1000; cur = 0; on = true; if (loose) out.add(total); }
    else if (w === "and" && on && (next in UNIT || next === "hundred")) { /* "eighty and two" */ }
    else end();
  });
  end(); return out;
}

const isTitle = (l) => /^\s*(#{1,6}\s|\*\*[^*]+\*\*:?\s*$)/.test(l);

const LINK = "\u0001";      // marks where the AI typed a link; links never reach the reader
function check(answer, passages) {
  const hay = passages.map((p) => flat(p.section + " " + p.text)).join(" | ");
  let t = answer.replace(/\r/g, "").replace(/【(\d+)[^】]*】/g, "[$1]")
    .replace(/\n+\s*(?:#+\s*|\*\*)?(?:sources?|further reading|for further reading|where to read[^\n]*|references|read more)\b:?\**:?\s*\n[\s\S]*$/i, "")
    .replace(/\[([^\]]+)\]\((?:https?:|www\.)[^)]*\)/g, "$1").replace(/\(?\b(?:https?:\/\/|www\.)[^\s)>\]]+\)?/g, LINK)
    .replace(/\[(\d+(?:\s*[,;]\s*\d+)+)\]/g, (_, l) => l.split(/[,;]/).map((n) => `[${n.trim()}]`).join(""))
    .replace(/\[(\d+)\]/g, (m, n) => (+n >= 1 && +n <= passages.length ? m : ""));
  const problems = [];
  t = t.split("\n").map((line) => {
    if (/^\s*[>|]/.test(line)) { const b = problemsIn(line, passages, hay); if (b.length) { problems.push(...b); return null; } return line; }
    // Split into sentences without cutting inside a quotation.
    const parts = line.match(/(?:“[^”]*”|"[^"]*"|\b(?:ch|v|vv|no|st|trans|vol|cf|i\.e|e\.g)\.|[^.!?“"]|[.!?](?![\s“"*\[]|$))*(?:[.!?]+[”"’'*_)]*(?:\s*\[\d+\])*\s*|$)/gi).filter(Boolean);
    // A sentence that only pointed at a link ("See https://...") goes with the link. Any other sentence just loses it.
    const pointer = (s) => s.includes(LINK) && (/^\W*(?:see|read|visit|go to|source|link|more|find|available|for more)\b/i.test(s.split(LINK).join("")) || (s.match(/[a-z]{2,}/gi) || []).length < 4);
    const keep = parts.filter((s) => { if (pointer(s)) return false; const b = problemsIn(s, passages, hay); problems.push(...b); return !b.length; }).map((s) => s.split(LINK).join(""));
    if (keep.length === parts.length) return keep.join("");
    const left = keep.join("").trim(); return /[A-Za-z]/.test(left.replace(/^[\s\-*\d.#]+/, "")) ? left : null;
  }).filter((l, i, a) => l !== null && !(/:\s*$/.test(l) && a.slice(i + 1).find((x) => x === null || x.trim()) === null))      // "He says:" with the quote removed
    .filter((l, i, a) => !(isTitle(l) && (() => { const next = a.slice(i + 1).find((x) => x.trim()); return !next || isTitle(next); })()))      // headings left with nothing under them
    .filter((l, i, a) => !(/^\s*\|/.test(l) && !a.some((x) => /^\s*\|.*\[\d+\]/.test(x)))).join("\n").replace(/[ \t]+([.,;:])/g, "$1").replace(/\n{3,}/g, "\n\n").trim();
  return { text: t.split(LINK).join("").replace(/ {2,}/g, " ").trim(), problems };
}

// Keeps only the sources the answer actually used, numbered in the order they appear.
function finish(text, passages) {
  const order = []; text = text.replace(/\[(\d+)\]/g, (_, n) => { if (!order.includes(n)) order.push(n); return `[${order.indexOf(n) + 1}]`; });
  return { answer: text, sources: order.map((n, i) => { const p = passages[n - 1]; return { n: i + 1, title: p.book.title, by: p.book.by, section: p.section === p.book.title ? "" : p.section, commentary: isCommentary(p), label: label(p), tradition: p.tradition, url: p.book.url, text: p.text }; }) };
}

// A second, smaller model reads each cited sentence beside its passage and flags any the passage does not state.
// If it is slow or busy the answer goes out as it is: the checks above have already run.
async function secondReader(text, passages, ms) {
  const parts = text.split(/(?<=\[\d+\][.!?]?)\s+(?=[A-Z“"*])|\n+/).filter((s) => /\[\d+\]/.test(s));
  if (!parts.length || ms < 900) return text;
  const used = [...new Set([...text.matchAll(/\[(\d+)\]/g)].map((m) => +m[1]))];
  try {
    const out = await groq([{ role: "system", content: `You check citations. For each claim, look ONLY at the passages it cites. Reply with JSON only: {"unsupported": [numbers of claims that say something their cited passages do not state]}. A fair paraphrase or summary is supported. A detail that appears nowhere in the cited passages is not.` },
      { role: "user", content: `PASSAGES\n${used.map((n) => `[${n}] ${passages[n - 1].section}\n${passages[n - 1].text}`).join("\n\n")}\n\nCLAIMS\n${parts.map((s, i) => `${i + 1}. ${s}`).join("\n")}` }], { ms, max_tokens: 400, temperature: 0, model: CHECK_MODEL });
    const bad = JSON.parse(out.slice(out.indexOf("{"), out.lastIndexOf("}") + 1)).unsupported;
    if (!Array.isArray(bad) || !bad.length || bad.length >= parts.length) return text;
    for (const n of bad) if (parts[n - 1]) text = text.replace(parts[n - 1], "");
    return text.replace(/ {2,}/g, " ").replace(/\n{3,}/g, "\n\n").trim();
  } catch { return text; }
}

// ─── The whole trip ─────────────────────────────────────────────────────────
async function answerQuestion({ question, history = [], ids, focus, voice, notFound }) {
  const start = Date.now(), left = () => TIME_BUDGET_MS - (Date.now() - start);
  history = history.filter((m) => m && ["user", "assistant"].includes(m.role) && typeof m.content === "string").map((m) => ({ role: m.role, content: m.content.slice(0, 1500) }));
  if (history.at(-1)?.role === "user" && history.at(-1).content.trim() === question.trim()) history = history.slice(0, -1);

  const plan = widen(question, ids, await planSearch(question, [...history, { role: "user", content: question }], ids, 2600));
  const first = ids.length > 1 && plan.traditions.length ? plan.traditions.slice(0, 6) : ids;
  let passages = gather(first, question, plan);
  if (!passages.length && first.length < ids.length) passages = gather(ids, question, plan);      // the hint was wrong, so try every shelf
  if (!passages.length) return { answer: notFound, sources: [], found: false };

  const shelf = passages.map((p, i) => `[${i + 1}] ${p.book.title}${p.book.by ? ` (${p.book.by})` : ""}, ${p.section}${label(p) ? ` [${label(p)}]` : ""}\n${p.text}`).join("\n\n");
  const system = `${voice}

WHAT YOU MAY USE
You may use ONLY the numbered passages below. They are everything the library found. Do not add facts, quotations, chapter or verse numbers, original-language words, scholars or books from memory, even if you are sure of them.

RULES
- Put the passage number in square brackets after each claim, like this [2].
- Quotation marks are only for words copied exactly from a passage. Otherwise paraphrase without quotation marks.
- Never write a link or web address, and do not add a list of sources. The app shows them.
- Cite only a passage that itself states the claim. If no passage here states it, leave it out, even if it is well known.
- If a passage is marked as commentary, church teaching or history, name who says it (for example "Aquinas argues" or "Josephus reports"). Do not present it as scripture.
- If the question is about something modern that these books never name, say so in the first sentence, then give the closest things they do describe and why they are close. Do not claim the books foresaw it.
- If the question asks whether a person was real or an event happened, say what the books claim, then say plainly that these books alone cannot settle it as history.
- If the passages answer only part of the question, answer that part and say plainly what they do not cover.
- Reply with exactly NOT_FOUND only if no passage has any real bearing on the question.
- Be direct and brief: two to five short paragraphs. Use **bold** sparingly. No tables.

FOCUS: ${focus}

PASSAGES
${shelf}`;
  const messages = [{ role: "system", content: system }, ...history.slice(-4), { role: "user", content: question }];
  let raw = await groq(messages, { ms: left(), max_tokens: 1200, temperature: 0.2 });
  if (/NOT_FOUND/.test(raw)) return { answer: notFound, sources: [], found: false };

  let result = check(raw, passages);
  if (result.problems.length && left() > 3500) {          // one chance to correct itself
    try {
      const again = await groq([...messages, { role: "assistant", content: raw }, { role: "user", content: `Some of that is not supported: ${[...new Set(result.problems)].slice(0, 6).join("; ")}. Rewrite the whole answer using only the passages, without mentioning this correction.` }], { ms: left(), max_tokens: 1200, temperature: 0 });
      if (again && !/NOT_FOUND/.test(again)) { const second = check(again, passages); if (second.problems.length < result.problems.length) result = second; }
    } catch { /* keep the first answer, with the unsupported lines already removed */ }
  }
  if (!/\[\d+\]/.test(result.text)) {
    return { ...finish(passages.slice(0, 3).map((_, i) => `[${i + 1}]`).join(""), passages), answer: "I found passages that touch on this, but not an answer I can back up word for word. Here is what I found, so you can read it yourself.", found: true };
  }
  return { ...finish(await secondReader(result.text, passages, Math.min(left(), 2500)), passages), found: true };
}

module.exports = { answerQuestion, search, lookup, gather, check, finish, load, planSearch, widen, numbersIn, secondReader, MODERN };
