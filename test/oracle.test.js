// Run with:  node --test
const test = require("node:test"), assert = require("node:assert");
const { check, gather, lookup, load, answerQuestion, finish, widen, numbersIn, secondReader, without, mend, cited, honest, MODERN } = require("../src/oracle.js");
const none = { terms: [], refs: [] };

test("the library is complete", () => {
  const kjv = load("bible").passages.filter((p) => p.book.id === 10);
  assert.equal(kjv.reduce((n, p) => n + p.text.match(/(^| )\d+:\d+ /g).length, 0), 31102);
  assert.equal(new Set(load("taoism").passages.filter((p) => p.book.id === 216).map((p) => p.section)).size, 81);
});
test("named places are found", () => {
  assert.match(lookup(["Matthew 6:9-13"], [load("bible")])[0].text, /Our Father which art in heaven/);
  assert.match(lookup(["Psalm 23"], [load("bible")])[0].text, /The LORD is my shepherd/i);
  assert.match(lookup(["Chapter 37"], [load("taoism")])[0].text, /The Tao in its regular course does nothing/);
  assert.match(lookup(["Sura 17"], [load("quran")])[0].text, /carried his servant by night/);
});
test("off-topic questions find nothing", () => {
  assert.equal(gather(["bible"], "What is the best pizza topping in Chicago?", none).length, 0);
  assert.equal(gather(["taoism"], "How do I fix a carburetor?", none).length, 0);
});

// These are real sentences the old site published on Dec 28, 2026.
const bible = () => gather(["bible"], "How does the New Testament say to pray?", { terms: ["pray"], refs: ["Matthew 6:9-13", "Romans 12:12"] });
test("invented links, Greek words and modern misquotes are removed", () => {
  const p = bible();
  const bad = `Jesus gives a model prayer: “Our Father which art in heaven, Hallowed be thy name” [1]. The verb *faithful* (Greek *eisthētoi*) implies continual prayer [1]. Paul adds “be joyful in hope, patient in affliction, faithful in prayer” [1].

### For further reading
- **Matthew 6:9-13** - https://www.sacred-texts.com/bib/matt/matt06.htm#9`;
  const { text, problems } = check(bad, p);
  assert.match(text, /Hallowed be thy name/); assert.doesNotMatch(text, /eisth|joyful in hope|http|sacred-texts|further reading/i); assert.equal(problems.length, 2);
});
test("the made-up Tao Te Ching line is removed", () => {
  const p = gather(["taoism"], "wu wei", { terms: ["does nothing"], refs: ["Chapter 37", "Chapter 73"] });
  const { text } = check(`The sage acts without forcing: "The Tao in its regular course does nothing" [1]. Chapter 73 says "When the people are hungry, I feed them; when they are in distress, I sacrifice myself" [2]. See 民之饑兮，吾以食之.`, p);
  assert.match(text, /regular course does nothing/); assert.doesNotMatch(text, /hungry|民/);
});
test("verse and chapter numbers must be among the passages", () => {
  const p = bible();
  assert.match(check("Matthew 6:9 gives the prayer [1].", p).text, /6:9/);
  assert.equal(check("Philippians 9:99 says so [1].", p).text, "");
  assert.equal(check("Chapter 412 says so [1].", p).text, "");
});
test("citations to passages that do not exist are dropped, and sources are only what was used", () => {
  const p = bible(), r = finish(check("One claim [2]. Another claim [99]. A third [2].", p).text, p);
  assert.equal(r.sources.length, 1); assert.equal(r.sources[0].n, 1); assert.match(r.sources[0].url, /^https:\/\/www\.gutenberg\.org\/ebooks\/\d+$/); assert.doesNotMatch(r.answer, /99/);
});

// The AI is played by a stand-in here, so the tests need no key.
const fake = (...replies) => { const calls = []; global.fetch = async (_, o) => { calls.push(JSON.parse(o.body)); const r = replies.shift(); if (r instanceof Error) throw r; return { ok: true, json: async () => ({ choices: [{ message: { content: r } }] }) }; }; return calls; };
const ask = (question, ids = ["bible"], history = []) => answerQuestion({ question, ids, history, focus: "test", voice: "You are a test.", notFound: "NOTHING FOUND" });
const PLAN = '{"terms":["pray"],"refs":["Matthew 6:9-13"],"traditions":[]}';

test("no match: the AI is never asked to answer, and no source is shown", async () => {
  const calls = fake('{"terms":[],"refs":[]}');
  assert.deepEqual(await ask("What is the best pizza topping in Chicago?"), { answer: "NOTHING FOUND", sources: [], found: false }); assert.equal(calls.length, 1);
});
test("the AI saying it cannot answer also shows no source", async () => { fake(PLAN, "NOT_FOUND"); assert.deepEqual((await ask("How should I pray?")).sources, []); });
test("a good answer comes back with its real source", async () => {
  fake(PLAN, "Jesus says “Our Father which art in heaven” [1].");
  const r = await ask("How should I pray?"); assert.equal(r.sources[0].section, "Matthew 6:6-12"); assert.match(r.answer, /\[1\]/);
});
test("a bad quote gets one chance to be corrected", async () => {
  const calls = fake(PLAN, "He says “never ever pray on Tuesdays at all” [1].", "He says to pray in secret [1].");
  assert.match((await ask("How should I pray?")).answer, /in secret/); assert.equal(calls.length, 4); assert.match(JSON.stringify(calls[2]), /never ever pray/);      // plan, answer, correction, second reader
});
test("if nothing survives the check, readers get the passages themselves", async () => {
  fake(PLAN, "“This is a quote I completely made up” [1].", "“This is another quote I made up” [1].");
  const r = await ask("How should I pray?"); assert.match(r.answer, /read it yourself/); assert.ok(r.sources.length);
});
test("search still works if the planning step fails", async () => { fake(new Error("down"), "Pray in secret [1]."); assert.ok((await ask("How should Christians pray in secret?")).sources.length); });
test("the current question is not sent twice", async () => {
  const calls = fake(PLAN, "Pray [1]."); await ask("How should I pray?", ["bible"], [{ role: "user", content: "How should I pray?" }]);
  assert.equal(calls[1].messages.filter((m) => m.content === "How should I pray?").length, 1);
});
test("a sentence that only points at a link goes away with it", () => {
  const p = bible();
  const { text } = check("Jesus says to pray in private [1]. See https://www.sacred-texts.com/bib/kjv/mat006.htm for more.\n> Our Father which art in heaven [1] https://example.com/x", p);
  assert.match(text, /private \[1\]\./); assert.doesNotMatch(text, /\bSee\b|http|example|\u0001/);
});

// Real questions a reader asked version 2.0 on Dec 29, 2026.
const ALL = require("node:fs").readdirSync(require("node:path").join(__dirname, "..", "library")).filter((f) => !/-\d+\.json$/.test(f)).map((f) => f.replace(".json", ""));
const find = (q) => { const w = widen(q, ALL, { terms: [], refs: [], traditions: [] }); return gather(w.traditions.length ? w.traditions.slice(0, w.modern ? 8 : 6) : ALL, q, w); };
test("Catholics on non-human life: Aquinas is found, and his objections are never passed off as his view", () => {
  const p = find("how do catholics view non human life");
  assert.ok(p.some((x) => x.tradition === "catholic"), "no Catholic source");
  for (const x of load("catholic").passages) if (/^Summa/.test(x.book.title)) assert.doesNotMatch(x.text, /^Objection \d/);
});
test("AI: the made man of the Talmud and the other artificial beings are found", () => {
  const p = find("how do the religions treat concepts that would be arguably akin to AI"), t = p.map((x) => x.text).join(" ");
  assert.ok(p.length >= 4); assert.match(t, /created a man/); assert.ok(new Set(p.map((x) => x.tradition)).size >= 3);
});
test("every passage on the reading list is really in the library", () => {
  for (const [, , , list] of MODERN) for (const [id, words] of list) assert.ok(load(id).passages.some((p) => p.text.includes(words)), `${id}: ${words}`);
});
test("a question about a real person brings in the ancient historian", () => {
  const w = widen("was noah a real person", ALL, { terms: ["Noah", "flood"], refs: [], traditions: ["bible", "judaism"] });
  assert.ok(gather(w.traditions, "was noah a real person", w).some((p) => p.book.title === "Antiquities of the Jews"));
});
test("numbers written as words are read correctly", () => {
  assert.ok(numbersIn("seven hundred eighty and two years").has(782)); assert.ok(numbersIn("nine hundred and fifty years").has(950));
  assert.ok(numbersIn("an hundred eighty and two").has(182)); assert.ok(numbersIn("threescore and ten").has(70)); assert.ok(numbersIn("lived 950 years").has(950));
});
test("Noah: an age that is not in the cited passages is removed, one that is stays", () => {
  const p = lookup(["Genesis 5:26-32", "Genesis 7:1-6"], [load("bible")]);
  const { text } = check("Noah lives 950 years [1]. He was six hundred years old when the flood came [2].", p);
  assert.doesNotMatch(text, /950/); assert.match(text, /six hundred/);
});
test("the second reader lists unsupported sentences, and never blocks an answer", async () => {
  const p = lookup(["Genesis 7:1-6"], [load("bible")]), a = "God gives instructions for building the ark [1]. Noah was six hundred years old [1].";
  fake('{"unsupported":[1]}'); const bad = await secondReader(a, p, 2000);
  assert.equal(without(a, bad), "Noah was six hundred years old [1].");
  fake(new Error("busy")); assert.equal(await secondReader(a, p, 2000), null);
});

// Two mistakes version 2.1.0 published on Dec 29, 2026.
test("a number or quotation is cited to the passage that really has it", () => {
  const p = lookup(["Genesis 6:6-12", "Genesis 7:7-12"], [load("bible")]);
  assert.match(check("Genesis gives his age as six hundred years at the time of the flood [1].", p).text, /\[1\]\[2\]/);
  assert.match(check("He “was a just man and perfect in his generations” [2].", p).text, /\[2\]\[1\]/);
});
test("an answer with a single wrong claim is rewritten, not published", async () => {
  const q = { question: "Is there anything like AI in alchemy?", ids: ["alchemy"], focus: "", voice: "", notFound: "none" };
  const calls = fake('{"terms":[],"refs":[],"traditions":[]}', "The talking automaton was built by Michael Maier [1].", '{"unsupported":[1]}', "Albertus Magnus is said to have built a talking automaton [1].", '{"unsupported":[]}');
  const out = await answerQuestion(q); assert.match(out.answer, /Albertus Magnus/); assert.doesNotMatch(out.answer, /Maier/); assert.equal(calls.length, 5); assert.equal(out.checked, true);
});
test("if every claim fails twice, readers get the passages themselves", async () => {
  fake('{"terms":[],"refs":[],"traditions":[]}', "The talking automaton was built by Michael Maier [1].", '{"unsupported":[1]}', "Maier built the talking automaton himself [1].", '{"unsupported":[1]}');
  const out = await answerQuestion({ question: "Is there anything like AI in alchemy?", ids: ["alchemy"], focus: "", voice: "", notFound: "none" });
  assert.doesNotMatch(out.answer, /Maier/); assert.match(out.answer, /read it yourself/); assert.ok(out.sources.length);
});

// Version 2.2: the Torah, the Zohar and the rest of the larger library.
test("the Torah is complete, and every source is free to use", () => {
  const verses = new Set();
  for (const p of load("judaism").passages) if (p.book.id === "tanakh") { const m = /^(.+) (\d+):(\d+)(?:-(\d+))?$/.exec(p.section); for (let v = +m[3]; v <= +(m[4] || m[3]); v++) verses.add(`${m[1]} ${m[2]}:${v}`); }
  const count = (b) => [...verses].filter((v) => v.startsWith(b + " ")).length;
  assert.deepEqual(["Genesis", "Exodus", "Leviticus", "Numbers"].map(count), [1533, 1210, 859, 1288]); assert.equal(count("Deuteronomy"), 956); assert.equal(verses.size, 23206);
  for (const id of ALL) for (const b of new Set(load(id).passages.map((p) => p.book))) { assert.ok(["", "CC-BY"].includes(b.license || ""), b.title); assert.match(b.url, /^https:\/\/((www|en)\.)?(gutenberg|sefaria|wikisource|sacred-texts)\.(org|com)\//); }
});
test("Jewish and Latter-day Saint references are found by name", () => {
  const at = (ref, id) => lookup([ref], [load(id)])[0]?.section || "";
  assert.match(at("What does Genesis 6:9 say", "judaism"), /^Genesis 6:/); assert.match(at("Rashi on Genesis 6:9", "judaism"), /^Rashi on Genesis 6:/);
  assert.match(at("Mishnah Berakhot 1:1", "judaism"), /^Mishnah Berakhot 1:1/); assert.match(at("Berakhot 1:1", "judaism"), /^Mishnah Berakhot 1:1/);
  assert.equal(at("Bereshit Rabbah 3:7", "judaism"), "Bereshit Rabbah 3:7"); assert.match(at("1 Nephi 3:7", "mormon"), /^1 Nephi 3:/); assert.match(at("Song of Songs 1:1", "judaism"), /^Song of Songs 1:1/);
});
test("the Zohar answers questions about itself, and stays out of the way of its commentary label", () => {
  const p = gather(["kabbalah"], "What does the Zohar say about the Schekina?", none);
  assert.ok(p.some((x) => /^The Zohar/.test(x.book.title))); assert.equal(finish("[1]", p.filter((x) => x.book.id === "zohar")).sources[0].label, "");
});
test("writers against a tradition, and books outside the Bible, are marked", () => {
  const mark = (id, book) => { const p = load(id).passages.filter((x) => x.book.id === book); return finish("[1]", p).sources[0].label; };
  assert.match(mark("gnostic", "irenaeus"), /opponent/); assert.match(mark("early", "ntapocrypha"), /outside the Bible/); assert.match(mark("judaism", "guide"), /religious teaching/); assert.match(mark("protestant", 1722), /church teaching/);
});
test("the childhood stories of Jesus are not passed off as the Gospel of Thomas from Nag Hammadi", () => {
  assert.ok(load("early").passages.some((p) => /^Infancy Gospel of Thomas/.test(p.section))); assert.ok(!load("early").passages.some((p) => /^Gospel of Thomas/.test(p.section)));
});
test("AI: artificial beings from at least six traditions reach the answer", () => {
  assert.ok(new Set(find("how do the religions treat concepts that would be arguably akin to AI").map((x) => x.tradition)).size >= 6);
});
test("every shelf file is small enough for GitHub's website", () => {
  const fs = require("node:fs"), dir = require("node:path").join(__dirname, "..", "library");
  for (const f of fs.readdirSync(dir)) assert.ok(fs.statSync(require("node:path").join(dir, f)).size < 25e6, f);
});

// Real answers from the test copy of version 2.2, Dec 29, 2026.
test("Noah: the reader is always told that the books alone cannot settle it, and Josephus is heard", async () => {
  fake('{"terms":["Noah","ark","flood"],"refs":["Genesis 6:9","Genesis 7:6","Genesis 7:7","Genesis 8:1"],"traditions":["bible"]}', "Genesis records that Noah was righteous [1].", '{"unsupported":[]}');
  const r = await ask("was noah a real person", ALL); assert.match(r.answer, /cannot settle whether it happened/);
  const w = widen("was noah a real person", ALL, { terms: ["Noah", "ark", "flood"], refs: ["Genesis 6:9", "Genesis 7:6", "Genesis 7:7", "Genesis 8:1"], traditions: ["bible"] });
  assert.ok(gather(w.traditions, "was noah a real person", w).some((p) => p.book.kind === "history"));
  assert.equal((honest("They cannot prove it as history [1].", { historical: true }).match(/cannot/g) || []).length, 1);
});
test("the second reader cannot remove the line that says what the books do not cover", async () => {
  fake(PLAN, "These books do not name computers. He says to pray in secret [1]. He says to be brief [1].", '{"unsupported":[1]}');
  assert.match((await ask("How should I pray?")).answer, /do not name computers/);
});
test("a paragraph from memory, with no citation, is removed", () => {
  const t = cited("The canonical Gospels contain only a few brief references to Jesus' youth (the visit to the temple at age twelve in Luke). The apocryphal texts preserve these stories:\n\n- He makes sparrows from clay [1].\n\nThis shows how faith grows over time.");
  assert.doesNotMatch(t, /age twelve|faith grows/); assert.match(t, /preserve these stories:/); assert.match(t, /sparrows from clay \[1\]/);
});
test("a question about AI opens by saying the books never name it", () => {
  const w = widen("how do religions treat AI", ALL, { terms: [], refs: [], traditions: [] });
  assert.match(honest("The Lieh Tzu tells of an artificer [1].", w), /^None of these books names artificial intelligence/); assert.doesNotMatch(honest("These books never name it [1].", w), /^None/);
  assert.match(honest("Raba made a man, and he did not answer [1].", w), /^None/);
});
