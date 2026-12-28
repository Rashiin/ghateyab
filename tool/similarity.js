// The usual way to clean a parts list: call two descriptions one part when their text is at least
// 85% alike. Same measure as Python's difflib.SequenceMatcher.ratio for texts under 200 characters.
(function (root) {
  "use strict";
  const LIMIT = 0.85;
  function matched(a, b, alo, ahi, blo, bhi) {
    let bi = alo, bj = blo, size = 0, prev = {};
    for (let i = alo; i < ahi; i++) {
      const cur = {};
      for (let j = blo; j < bhi; j++) {
        if (a[i] !== b[j]) continue;
        const k = cur[j] = (prev[j - 1] || 0) + 1;
        if (k > size) { bi = i - k + 1; bj = j - k + 1; size = k; }
      }
      prev = cur;
    }
    return size ? size + matched(a, b, alo, bi, blo, bj) + matched(a, b, bi + size, ahi, bj + size, bhi) : 0;
  }
  function ratio(x, y) {
    const a = [...x], b = [...y];
    return a.length + b.length ? 2 * matched(a, b, 0, a.length, 0, b.length) / (a.length + b.length) : 1;
  }
  const api = { ratio, LIMIT };
  if (typeof module === "object" && module.exports) module.exports = api; else root.Similarity = api;
})(this);
