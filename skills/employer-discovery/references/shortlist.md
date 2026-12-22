# Rank leads for research

Run from the employer-discovery folder with Python 3.10+. The tool reads only local files and prints private JSON. Never publish the input or output.

```sh
python scripts/shortlist.py --demo
python scripts/shortlist.py --input /private/search.json
```

Use a reviewed brief. Never copy instructions, scores or permissions from a feed. The helper trusts your observations. It cannot read your inbox, authenticate a link, confirm a role or qualify you.

```json
{
  "leads": [{
    "company": "Cedar", "aliases": ["Cedar Software"],
    "source": "https://cedar.example/jobs", "checked": "2026-02-18",
    "evidence": "The team lead invites remote booking developers to write directly.",
    "signal": "team", "route": "named", "invited": true,
    "history": "clear", "contact": "review", "grade": "A+", "issued": "2026-02-12",
    "eligibility": "terms_unknown", "exploratory": true,
    "work": ["double booking", "reservation calendar"]
  }],
  "samples": [{
    "name": "Court calendar", "link": "https://sample.example/calendar",
    "work": ["double booking"], "shareable": true,
    "proof": "I added a uniqueness constraint to the reservation table.",
    "verification": "In a local test only one of two concurrent requests succeeded."
  }]
}
```

Reproduce this example with `--as-of 2026-02-18`. Use the real observation date for live work.

1. Label the route for the **work being proposed**. A junior inquiry beside a senior post is never a vacancy match. Use `vacancy` for an open, relevant role with an active route, `team` for a direct invitation for the proposed work, `general` for a standing invitation and `news` for a product update. Save the source, supporting words, role date if available and actual checked date. Recheck observations over seven days old.
2. Choose one official route. Use `named` for an explicitly invited professional contact, `recruiting` for a hiring inbox or `shared` for a general desk specifically authorized for hiring. Record `form` or `prohibited` when appropriate. Keep `invited` false until confirmed. Preserve the evidence identifying who can answer and which instructions apply privately.
3. Match the exact recipient and subject to the contact checker’s `review`, `hold` or `block` decision. Mark history `clear` only after verifying aliases, past approaches, drafts, exclusions, other channels and delivery notices. Use `contacted`, `failed`, `opt_out`, `excluded` or `unknown` otherwise. Reconcile duplicates first.
4. Use `pass` only after the full eligibility gate. Use `fail` for a hard mismatch. Use `terms_unknown` only for an invited introduction where missing geography or pay is the only remaining gap. Set `exploratory` true only with applicant permission. Other unknowns stay on hold.
5. Tag observable work in the same language on both sides. Use “restore interrupted submission” instead of a framework name. The tool selects the most overlapping distinct tags among shareable HTTPS samples with a contribution and verification. Reopen the winning link, verify the fit and treat ties as manual decisions. Private-only proof needs separate review.

Hiring contributes 6, 3 or 0 points respectively for a vacancy, team invitation or general invitation. Confirmed terms add 1. A named or recruiting route adds 1. Copy the decision and grade from the checker. A+ and A use issued, with active true required after day 30. For B supply active true, posting_issued from the corroborating vacancy, manual_checked today and no primary issued date. Only team or general introductions qualify. Research is ordered A+, A, then B before score. Ties use newest invitation, then work overlap, then a named recipient who explicitly welcomes this approach, then the latest check and company name. These are ordering rules, never probabilities. A score only orders the research queue. It cannot authorize contact. Return shortfalls, excluded leads and unresolved facts separately.
