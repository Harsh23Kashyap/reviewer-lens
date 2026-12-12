import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { createHash } from "node:crypto";
import { noteKey, reviewPacket } from "./website/records.mjs";

const index = JSON.parse(
  readFileSync(new URL("./website/index.json", import.meta.url)),
);
const raw = JSON.parse(
  readFileSync(new URL("./results/raw-outcomes.json", import.meta.url)),
);
const inputs = JSON.parse(
  readFileSync(new URL("./inputs/reviewer-scores.json", import.meta.url)),
);
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
let views = 0;
const manual = {
  preference: "unsure",
  text: "A local note: café\nNeed the method section.",
  recorded_at: "test-fixture-not-a-real-review",
};
for (let ri = 0; ri < index.reviewers.length; ri++) {
  const metadata = index.reviewers[ri];
  const compressed = readFileSync(
    new URL(`./website/${metadata.file}`, import.meta.url),
  );
  assert.equal(sha(compressed), metadata.sha256);
  const unpacked = gunzipSync(compressed);
  assert.equal(sha(unpacked), metadata.uncompressed_sha256);
  const packet = JSON.parse(unpacked);
  assert.deepEqual(packet.reviewer, inputs.reviewers[ri]);
  for (let profile = 0; profile < 10; profile++) {
    const expected = raw.cases.find(
      (c) => c.reviewer_position === ri && c.replicate === profile + 1,
    );
    assert.deepEqual(packet.cases[profile], expected);
    for (let pair = 0; pair < expected.pairs.length; pair++) {
      assert.equal(
        noteKey(packet, profile, pair),
        `${metadata.id}:${profile + 1}:${expected.pairs[pair].i}-${expected.pairs[pair].j}`,
      );
      for (const rule of ["disagreement", "single_margin", "hash"])
        for (const budget of [10, 20, 40]) {
          const out = reviewPacket(
            index,
            packet,
            profile,
            pair,
            rule,
            budget,
            manual,
          );
          assert.strictEqual(out.recorded_profile, packet.cases[profile]);
          assert.strictEqual(
            out.selected_pair,
            packet.cases[profile].pairs[pair],
          );
          assert.strictEqual(
            out.saved_oracle_queue,
            packet.cases[profile].review_queues[rule][String(budget)],
          );
          assert.deepEqual(out.manual_review, manual);
          assert.equal(out.raw_outcomes_sha256, index.raw_outcomes_sha256);
          assert.equal(
            out.case_canonical_sha256,
            packet.case_canonical_sha256[profile],
          );
          views++;
        }
    }
  }
}
console.log(
  `58 packet projections and ${views} actual review-export views checked; manual notes stay separate`,
);
