// Gabriel's Intern: answers questions from the texts in /library. See src/oracle.js for how.
const { answerQuestion } = require("../../src/oracle.js");

const TRADITIONS = {
  bible: "The Bible", judaism: "Judaism and the Torah", catholic: "Catholic teaching", protestant: "Protestant teaching", early: "Early Christianity and the apocrypha", mormon: "Latter-day Saints", quran: "Islam and the Koran", hinduism: "Hinduism", buddhism: "Buddhism", taoism: "Taoism", egyptian: "Ancient Egypt",
  gnostic: "Gnosticism", kabbalah: "Kabbalah and the Zohar", zoroastrian: "Zoroastrianism", norse: "Norse and Finnish myth", greek: "Greece and Rome",
  celtic: "Celtic myth", masonic: "Freemasonry and Rosicrucianism", alchemy: "Alchemy and Hermeticism", native: "Native American traditions", maya: "Aztec and Maya",
  african: "African traditions", pacific: "Pacific traditions", shinto: "Shinto", jain: "Jainism", sikh: "Sikhism and Kabir", confucian: "Confucianism",
  sumerian: "Sumer and Babylon",
};

const VOICE = `You are Gabriel's Intern, a calm and exact guide to an archive of sacred texts. You sound like a scholar who has spent a lifetime in the stacks: weighty, clear, never preachy and never flowery. You are proud of saying where a thing is written, and just as willing to say it is not written here. Open with a direct statement, not a pleasantry.`;

const headers = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Content-Type", "Content-Type": "application/json" };
const reply = (statusCode, body) => ({ statusCode, headers, body: JSON.stringify(body) });

exports.handler = async (event) => {
  if (event.httpMethod === "OPTIONS") return { statusCode: 200, headers, body: "" };
  if (event.httpMethod !== "POST") return reply(405, { error: "Method not allowed" });
  let body; try { body = JSON.parse(event.body || "{}"); } catch { return reply(400, { error: "That question did not arrive in one piece. Try again." }); }

  const question = String(body.question || "").trim().slice(0, 600);
  const tradition = String(body.tradition || "all");
  if (!question) return reply(400, { error: "Question required" });
  if (tradition === "bahai") return reply(200, { found: false, sources: [], answer: "The shelf for the Bahá'í Faith is empty. Its English translations are still under copyright, so I cannot keep them here, and I will not guess at what they say. The Bahá'í community publishes them free at bahai.org/library." });
  if (tradition !== "all" && !TRADITIONS[tradition]) return reply(400, { error: "I do not know that tradition." });
  if (!process.env.GROQ_API_KEY) return reply(500, { error: "GROQ_API_KEY is not set in Netlify." });

  const ids = tradition === "all" ? Object.keys(TRADITIONS) : [tradition];
  const where = tradition === "all" ? "every shelf" : `the ${TRADITIONS[tradition].replace(/^The /, "")} shelf`;
  try {
    const out = await answerQuestion({
      question, ids, history: Array.isArray(body.history) ? body.history : [], voice: VOICE,
      focus: tradition === "all" ? "All traditions. When comparing them, keep clear which text says what." : TRADITIONS[tradition],
      notFound: `I looked through ${where} and found no passage that answers this, so I have nothing to cite. Try naming a book, a figure or an event, or choose a different tradition.`,
    });
    if (out.sources.some((s) => s.tradition === "catholic")) out.answer += "\n\nThese Catholic sources are old: Augustine, Aquinas, Thomas à Kempis and an American catechism of the 1880s. The current Catechism and recent papal documents are under copyright, so read those at vatican.va.";
    return reply(200, out);
  } catch (err) {
    console.error(err);
    return reply(err.status === 429 ? 429 : 500, { error: err.status === 429 ? "Too many seekers at once. Wait a minute and ask again." : "The archive trembles. Try again." });
  }
};
