// Finds the reviews that best match a question, inside the browser. No server and no AI.
// It is ordinary word matching (BM25), plus a push towards what the question asks for:
// "price complaints" should bring up complaints about price, even if they never say "complaint".

const SKIP = new Set(("a about all am an and any are as at be been but by can did do does for from get gets had has have how i if in into is it its " +
  "just me my of on or our out people review reviews say says saying show so some tell than that the their them there they this to us was we were what " +
  "when where which who why will with would you your myntra").split(" "));

const TOPIC_WORDS = {
  1: "fit fitting size sizing tight loose measurement",
  2: "quality fabric material cloth fake genuine original stitching",
  4: "wrong damaged damage defective broken missing used empty",
  5: "return refund exchange pickup",
  6: "delivery deliver delivered late delay delayed courier parcel shipping",
  7: "price expensive cheap discount offer coupon fee cost sale charge",
  10: "support service helpline chat agent care",
  11: "app update crash login account bug ads notification",
};

const COMPLAINING = new Set(["complain", "complaint", "problem", "issue", "bad", "worst", "worse", "hate", "wrong", "fail", "never", "annoy"]);

export function stem(word) {
  if (word.length > 5 && word.endsWith("ing")) return word.slice(0, -3);
  if (word.length > 4 && word.endsWith("ies")) return word.slice(0, -3) + "y";
  if (word.length > 4 && word.endsWith("ed")) return word.slice(0, -2);
  if (word.length > 3 && word.endsWith("s") && !word.endsWith("ss")) return word.slice(0, -1);
  return word;
}

const wordsOf = (text) => (text.toLowerCase().match(/[a-z0-9]+/g) || []).filter((w) => !SKIP.has(w)).map(stem);

const topicOf = new Map();
for (const [id, list] of Object.entries(TOPIC_WORDS)) for (const w of list.split(" ")) topicOf.set(stem(w), Number(id));

export function createSearch(reviews) {
  const docs = reviews.map((r) => {
    const count = new Map();
    const words = wordsOf(r.x);
    for (const w of words) count.set(w, (count.get(w) || 0) + 1);
    return { r, count, length: words.length };
  });
  const average = docs.reduce((sum, d) => sum + d.length, 0) / docs.length;
  const found = new Map();
  for (const d of docs) for (const w of d.count.keys()) found.set(w, (found.get(w) || 0) + 1);

  return function search(question) {
    const words = [...new Set(wordsOf(question))];
    const complaints = words.some((w) => COMPLAINING.has(w));
    const topics = new Set(words.map((w) => topicOf.get(w)).filter(Boolean));
    const hits = [];
    for (const d of docs) {
      let score = 0;
      for (const w of words) {
        const n = d.count.get(w);
        if (!n) continue;
        const rarity = Math.log(1 + (docs.length - found.get(w) + 0.5) / (found.get(w) + 0.5));
        score += (rarity * n * 2.2) / (n + 1.2 * (0.4 + (0.6 * d.length) / average));
      }
      const onTopic = d.r.t.some((t) => topics.has(t));
      if (onTopic && complaints && d.r.p) score += 4;
      if (score === 0) continue;
      if (onTopic) score *= 1.3;
      if (complaints) score *= d.r.p ? 2 : 0.3;
      hits.push([score, d.r]);
    }
    return hits.sort((a, b) => b[0] - a[0]).map((h) => h[1]);
  };
}
