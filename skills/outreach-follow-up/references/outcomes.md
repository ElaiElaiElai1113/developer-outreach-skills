# Review one conversation per employer

Use Python 3.10+ from the outreach-follow-up directory. The tool makes no external calls. Keep the records and report private.

```sh
python scripts/review.py --demo
python scripts/review.py --input /private/outcomes.json
```

Use an array of reconciled conversations. Reconcile aliases and combine all events for the original employer, including later replies from other addresses, before running. Convert any delivery and do-not-contact flags to dated events with evidence. Duplicate fields and unconverted flags are rejected. Ambiguous identity or matching evidence warrants a hold. Duplicate employers, threads, receipts or known aliases are rejected so the same employer cannot count twice.

```json
[{
  "company": "Cedar", "aliases": ["Cedar Studio"],
  "status": "sent", "sent": "2026-02-01", "receipt": "send-1", "thread": "thread-1",
  "checked": "2026-02-18", "reconciled": true,
  "allowed": false, "original_verified": true,
  "batch": "pilot", "strategy": "one_question", "route": "named",
  "signal": "team", "sample": "calendar",
  "events": [
    {"date": "2026-02-01", "kind": "automatic", "evidence": "receipt-2"},
    {"date": "2026-02-04", "kind": "referral", "evidence": "reply-3"}
  ]
}]
```

For this example use `--as-of 2026-02-18`. It produces one advancement, one useful answer and no follow-up. Use dates in the applicant’s timezone. A date without a verified sent receipt and thread is insufficient. Put declines and failures in events so the first send remains in the denominator. Include opt-outs and replies across channels. Use dated evidence for each event. Never convert a hypothetical reply into an observation.

| Event | Meaning |
| --- | --- |
| interview, proceed, referral | Interview, requested next step or concrete introduction |
| clarified | Useful location, compensation or timing answer, including a specific negative answer |
| decline, reply, opt_out | Other rejection, other human reply or contact ban |
| automatic | Acknowledgment or automatic response |
| delayed, failed | Delivery pending or final non-delivery for this message |
| followed_up, closed, conflict | Check-in already sent, opportunity closed or unresolved evidence |

Set `checked` to the date through which the inbox and other channels were actually reviewed. Set `reconciled` true after matching evidence against the receipt, tracker and restrictions. A conflict stays out of completed rates pending review. The report does not fetch or update the records.

The default is a check on day 7 and closure on day 14. Only an event-free verified send with today's inbox check, `original_verified` and `allowed` both true can reach review. Set `allowed` only after checking current employer policy and contact restrictions. Optional `defer_until` pauses consideration without extending the closing date. A different user interval takes precedence. Use manual review for other intervals. No decision sends, schedules or grants approval.

**Current** outcomes include late events. **Day 14** comparisons count observations through the end of local day 14 only after checking on a later day. Unfinished records stay pending. Never report an empty group as a zero success rate. Group labels describe the original send and default to unknown. The most advanced useful result wins within each window. Later steps must not erase any stop event. Failures count in the denominator. A final failure supersedes delays. No observed reply does not establish delivery.

For a writing experiment, preassign variants within similar kinds of hiring invitations and routes. Keep the work, eligibility criteria and follow-up policy comparable. Track the primary question separately from route, sample and signal. Report counts before percentages. A few replies cannot demonstrate a causal advantage.

## Compare sources

Record grade and source_type (for example job_post, hiring_notice or direct_invitation) from the original review. On failed events record category as address, routing, policy, other or unknown after comparing the notice. Never assign a grade retrospectively. The observed table counts reconciled attempts, final failures, unresolved delays, useful responses and automatic acknowledgments separately by source, route, grade and hiring signal. These can overlap. The failure percentage uses all reconciled attempts in the group. Missing labels remain unknown. Use day14 for mature comparisons. A quiet inbox says nothing about delivery.
