// The search on the page. Run with: node --test tests/search.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { createSearch } from "../src/phase_03/web/search.js";

const reviews = JSON.parse(readFileSync(new URL("../src/phase_03/web/data/reviews.json", import.meta.url)));
const search = createSearch(reviews);
const PRICE = 7, FIT = 1, RETURNS = 5;

test("asking for price complaints brings up complaints about price", () => {
  for (const r of search("Show price complaints").slice(0, 5)) assert.ok(r.p && r.t.includes(PRICE), r.x);
});

test("questions find their topic", () => {
  assert.ok(search("size chart is wrong").slice(0, 3).every((r) => r.t.includes(FIT)));
  assert.ok(search("refund not received").slice(0, 3).every((r) => r.t.includes(RETURNS)));
});

test("a plain word finds every review that uses it", () => {
  const found = new Set(search("wishlist").map((r) => r.id));
  const using = reviews.filter((r) => /\bwishlist\b/i.test(r.x));
  assert.ok(using.length && using.every((r) => found.has(r.id)));
});

test("nothing matches nonsense or an empty question", () => {
  assert.deepEqual(search("zzzz qqqq"), []);
  assert.deepEqual(search("  ?? "), []);
});
