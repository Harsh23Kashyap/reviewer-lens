export function noteKey(packet, profileIndex, pairIndex) {
  const pair = packet.cases[profileIndex].pairs[pairIndex];
  return `${packet.reviewer.reviewer}:${profileIndex + 1}:${pair.i}-${pair.j}`;
}

export function reviewPacket(
  index,
  packet,
  profileIndex,
  pairIndex,
  queue,
  budget,
  manualNote = null,
) {
  const record = packet.cases[profileIndex],
    pair = record.pairs[pairIndex];
  if (!pair || !record.review_queues[queue]?.[String(budget)])
    throw Error("Invalid recorded review view");
  return {
    schema_version: 1,
    study: "Reviewer Lens",
    protocol_commit: index.freeze_commit,
    raw_outcomes_sha256: index.raw_outcomes_sha256,
    case_canonical_sha256: packet.case_canonical_sha256[profileIndex],
    source_manifest: index.source_manifest,
    annotation_license: index.annotation_license,
    reviewer: packet.reviewer,
    recorded_profile: record,
    selected_pair_index: pairIndex,
    selected_pair: pair,
    queue,
    budget_percent: budget,
    saved_oracle_queue: record.review_queues[queue][String(budget)],
    manual_review: manualNote,
    interpretation:
      "Manual review is local user input, not the recorded expertise or an evaluated correction. Saved queue residuals assume a perfect oracle; this packet does not establish globally consistent ranking or actual human improvement.",
  };
}
