"""Output-history diagnostic only. This never estimates wall time or GPU throughput."""
from collections import defaultdict
import json
from analyze import DATA, read

def suggest(history, last, n, m):
    # Independent Python equivalent of llama.cpp common_ngram_simple_draft.
    # history does not contain last. Search backwards, skipping position zero.
    end = len(history)
    if end <= n + m + 1:
        return []
    needle = history[end - n + 1:] + [last]
    for j in range(end - n - 1, 0, -1):
        if history[j:j+n] == needle:
            draft = history[j+n:j+n+m]
            return draft if len(draft) >= n else []
    return []

def replay(prompt, output, n, m):
    history = list(prompt)
    calls = offered = accepted = step = 0
    while step < len(output):
        draft = suggest(history[:-1], history[-1], n, m) if step else []
        draft = draft[:len(output)-step-1]
        offered += len(draft)
        matched = 0
        for token in draft:
            if output[step + matched] != token:
                break
            matched += 1
        # The target supplies one correction or bonus token.
        history.extend(output[step:step + matched + 1])
        accepted += matched
        step += matched + 1
        calls += 1
    assert calls + accepted == len(output)
    return calls, offered, accepted

if __name__ == "__main__":
    inputs = json.loads((DATA / "prompt_ids.json").read_text())
    ref = json.loads((DATA / "reference.json").read_text())
    rows = [r for r in read() if r["arm"] in ("original", "orig")]
    for n, m in [(12, 48), (3, 4), (4, 8)]:
        sums = defaultdict(lambda: [0, 0, 0])
        for r in rows:
            k = r["id"]
            group = "JSON" if k.startswith("R") else ("regular" if r["regular"]=="1" else "other")
            result = replay(inputs[k], ref[k], n, m)
            sums[group] = [a+b for a,b in zip(sums[group], result)]
        for label, (calls, offers, matches) in sums.items():
            print(f"n={n} m={m} {label}: {offers} proposed, {matches} correct prefix tokens, {calls} groups")
