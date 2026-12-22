# Local address checks

Run from the installed skill directory or from `skills/contact-verification` in the repository. Requires Python 3.10+. The offline demo uses sample records and simulated DNS.

```sh
python scripts/check_routes.py --demo
python scripts/check_routes.py /private/routes.json --history /private/contacts.csv
```

The optional [conversation report input](../../outreach-follow-up/references/outcomes.md) can be passed as an additional `--history` file alongside receipts and exclusions. Keep the original receipt even if delivery fails later. An opt-out or final failed event takes precedence over earlier delays. Only include reconciled evidence.

## Inputs

Keep files outside the public repository. Use a JSON array. The following synthetic example illustrates the format. Replace dates with the dates you actually checked the pages. The script does no web scraping. A person or research tool must inspect the sources before using the results.

```json
[
  {
    "company": "Ferry",
    "aliases": ["Ferry Studio"],
    "to": "jobs@ferry.example",
    "subject": "Open QA",
    "invited": true,
    "issued": "2026-01-02",
    "purpose": "hiring",
    "excerpt": "Send an open application by email",
    "source": "https://ferry.example/careers",
    "published": "mailto:jobs@ferry.example?subject=Open%20QA",
    "checked": "2026-01-12",
    "warnings": [],
    "second": {
      "source": "https://ferry.example/jobs/tester",
      "purpose": "hiring",
      "excerpt": "Email your CV to apply for the tester opening",
      "independent": true,
      "basis": "separate_posting",
      "rationale": "QA advert carries its own hiring lead and role-specific instructions",
      "published": "jobs@ferry.example",
      "checked": "2026-01-12"
    }
  }
]
```

- Enter the proposed `to` and `subject` separately from the observed `published` value. Copy the public address or the exact decoded HTML link, preserving URL escapes. Any prefilled subject must match. Links with extra recipients, parameters or unusual addressing require manual review. Confirm the hiring purpose even when a link resolves.
- Use `invited: true` only for an employer-approved channel for this approach. Include concerns in `warnings`. The optional `second` object is a separate observation. The helper checks distinct HTTPS paths or hosts under the mailbox domain. It cannot establish ownership, independent authorship or whether the page changed. Third-party hiring sites and internationalized or uncommon addresses require manual review.
- Observations older than seven days or dated in the future prompt a fresh check. This is a review interval based on the local date, not a guarantee of freshness. Check the original again before acting.
- Repeat `--history` for each CSV ledger or JSON receipt array. Use a header-only CSV for a genuinely new history. Never substitute an empty file for missing records. The first two columns below are required. An optional address catches duplicates across different company names. JSON also accepts `to`, `aliases` and `delivery`.

```csv
company,status,email,do_not_contact
Lake,bounced,careers@lake.example,
Marsh,contacted,,yes
```

Compare company names after case, punctuation and common legal suffix normalization. Review collisions, alternative names and prior messages manually. A receipt with `delivery: "failed"` overrides a sent status. Mark temporary deferrals as `deferred` and wait for the final result. Keep the original error and its date in the private evidence log. Do not infer an opt-out from a delivery failure.

## Evidence decisions

A grade describes evidence quality. Require decision review before drafting. A B on hold is a research task.

| Grade | Evidence and next step |
| --- | --- |
| A+ | Primary employer invitation up to 30 days old, independent corroboration, history and mail routing checks passed. |
| A | Same requirements on days 31 through 60 with the invitation still active. |
| B | Undated open invitation corroborated by an independently maintained active vacancy dated within 60 days. Hold until manual checks are recorded today. Never treat B as a vacancy. |
| C | Weak, stale, conflicting or incomplete evidence. Hold and record what is missing. |
| D | Blocked by a prior contact, suppression or domain failure. Do not retry. |

Record the primary issue date in **issued** as YYYY-MM-DD, no later than the check date. For days 31 to 60 also set **active** true after confirming that hiring remains open. Do not omit an old date to use B.

For B only, leave **issued** absent on the undated primary. Set **introduction** and **active** true after checking that the employer explicitly accepts this approach. Require **second.purpose** hiring, **second.basis** separate_posting and **second.active** true. Record the actual job title in **second.role** and employer publication date in **second.issued**. If only the corroborating vacancy specifies its own subject, preserve it in **second.role_subject**. Check it against its own exact mail link. A different mailbox, copied template, incidental address or a general contact page cannot qualify. A secondary vacancy proves only how the address is advertised.

Check both pages today. Independently review the invitation, published addresses and links, separate ownership or editorial context, company legitimacy, restrictions and suitability of remote work. Keep any objections in warnings. After review add a manual object with checked (today) and rationale (specific evidence). These are human observations. A script cannot authenticate them. Keep B separate and repeat the check before each authorized group.

Example additions to an undated record after actual review, retaining the two pages, addresses, excerpts and other fields from the input example.

    "active": true, "introduction": true,
    "manual": {"checked":"2026-01-12","rationale":"Careers welcomes QA introductions. Separate live tester advert directs CVs to this inbox."}

In the existing second object include these fields.

    "role":"QA tester", "issued":"2025-12-01", "active":true

Record `second.basis` as `separate_posting`, `separate_team` or `separate_channel`. Explain the observable reason in `second.rationale`. A separate URL alone is insufficient. Matching or nested wording triggers a hold. Even different wording can be copied, so inspect the publisher and context yourself.

Use final page URLs after redirects. Save a short verbatim instruction or link label as `excerpt` from each page. Check both the visible address and underlying link, including required subjects. The primary `purpose` must be `hiring` for the proposed approach. Verify that the second page is independently maintained, then set `second.independent` to true. Never count copied templates or translated copies. A longer excerpt from the same invitation is still one source.

| Support | Required evidence |
| --- | --- |
| `two_hiring` | Another applicant instruction naming the same inbox. A distinct hiring section on a contact page can qualify. The other job need not be one the applicant is pursuing. |
| `recent_hiring` | The employer dated the primary invitation within 60 days. Record its ISO date in top-level `issued` and use `second.purpose` of `contact` for an independent, general contact listing. |
| `unconfirmed` | Hold for stronger evidence. Use `privacy`, `sales`, `support`, `footer` or `unknown` for such secondary listings even when the primary is recent. |
| `single` | One source only. The checker leaves it on hold. |

The 60-day window is a conservative screening choice. Never use a crawl date, copyright year or undated "now hiring" label as a publication date. These fields describe observations supplied by the reviewer. The checker can reject missing or identical excerpts but cannot authenticate claims or interpret the wording. Check restrictions and conflicting addresses by hand. Legacy rows need fresh observations.

## Optional DNS lookup

```sh
python -m pip install "dnspython>=2.6,<3"
python scripts/check_routes.py /private/routes.json --history /private/contacts.csv --dns
```

The configured DNS resolver receives the eligible domain for MX and advertised mail server names for A or AAAA. Mailbox names, messages and history stay local. No SMTP, catch-all or test mail. Resolve earlier conflicts before querying. The checker requires at least one direct public address per advertised host, including backups. A failed lookup warrants investigation and may be temporary.

| Result | Interpretation |
| --- | --- |
| `mx` | Advertised hosts resolved. Acceptance is unknown. |
| `primary_unresolved` | No lowest-preference host resolved to a direct public address. Hold even if a backup resolves. |
| `partial_mx`, `review_mx_set` | Hold for an unresolved peer or backup, or more than 12 advertised records. Check DNS again. A failed backup lookup cannot diagnose a bounce. |
| `null_mx`, `nxdomain` | Explicit no-mail record or nonexistent domain. Stop and recheck the source. |
| `no_mx` | An implicit mail route may exist. Hold for review. |
| `invalid_mx`, `dns_error`, `timeout`, `unchecked` | Hold. Recheck configuration or try a domain lookup later. |
| `reserved` | Example or special-use domain. No lookup made. |
| `skipped` | Resolve earlier evidence or contact history concerns first. |

See [RFC 7505 on null MX](https://www.rfc-editor.org/rfc/rfc7505#section-3), [RFC 5321 on implicit routing](https://www.rfc-editor.org/rfc/rfc5321#section-5.1) and [DNS resolver exceptions](https://dnspython.readthedocs.io/en/stable/resolver-class.html).

## Final review

Refresh both observations on the local day of sending. Save a private JSON array in the same order containing the actual `company`, single `to` and exact `subject` of each remaining message. Include any `cc` or `bcc` fields. The checker refuses extra recipients. Use only the unsent group's routes and corresponding messages.

```sh
python scripts/check_routes.py /private/routes.json --history /private/contacts.csv --dns --final /private/outgoing.json --log /private/sent.json --checkpoint /private/inbox.json
```

Compare the mail client to the supplied records, including attachments, body and recipients. Recheck recent conversations and failures before every group. The checker cannot access the mail client.

Use the complete reconciled sent log, including past failures. Supply a JSON array with one row per first send. Keep all other history inputs. Use [] only for a genuinely empty sent history. Each row includes company, receipt, status "sent", reconciled true, the offset-aware send timestamp sent_at, and events. Retain the original recipient and mark failures as dated events. Example files for a group after one failed attempt follow.

```json
[{"company":"Lake","receipt":"m1","status":"sent","sent_at":"2026-01-10T09:00:00+00:00","reconciled":true,"events":[{"kind":"failed","date":"2026-01-10","evidence":"notice 1"}]}]
```

```json
{"checked_at":"2026-01-12T10:00:00+00:00","inbox_clear":true,"latest":"m1","sent_count":1,"reviewed_failures":["m1"]}
```

Create the checkpoint only after inspecting messages, spam, drafts, notices and exclusions. List all investigated failed receipt IDs. Use null for latest if empty. The checkpoint expires in 15 minutes. The default limit is five and the interval is 24 hours from the most recent send. Respect any stricter local rules. Public CLI options --limit and --hours take positive integers. Both files are manual records. The checker cannot poll Gmail, enforce the actual sends or detect an omitted history by itself. Pause at any new notice and reconcile before proceeding.

## Company Watch

Optionally supply the saved route digest in watch_digest. With both observations checked today and a review decision, copy only the nested watch_receipt into the private route-results.json array for the outreach-v2 checker. Match aliases and restrictions manually. A missing receipt means hold. Never reuse a stale pass. The optional receipt contains private contact data and permits manual draft review only.

## Delivery notices

```sh
python scripts/check_notice.py /private/sent.eml /private/notice.eml
```

Export the original sent message and its delivery notice privately. The offline helper matches the returned Message-ID and single recipient from a standard multipart delivery report. Exit 0 means a match only. Read the decision. A delayed action holds the route. A failed action blocks it, even after retries with a 4.x.x diagnostic. Exit 2 means hold for manual reconciliation, including forwarded notices, missing headers and multiple recipients. See [delivery actions in RFC 3464](https://www.rfc-editor.org/rfc/rfc3464#section-2.3.3).

The category groups status codes by address, routing, policy or other. Review the diagnostic before attributing a cause. Verify authenticity, date, full diagnostic and conversation separately. Keep the notice ID and original receipt together. Update private history only with confirmed evidence. Neither helper changes a ledger. A matching report cannot establish that an inbox is missing.

## Results

| Reason | What to do next |
| --- | --- |
| `prior_contact`, `failed_route`, `opt_out` | Stop new contact. Check original records. An opt-out applies across channels. |
| `delivery_pending`, `check_history`, `batch_overlap` | Reconcile the delivery notice, earlier interaction or duplicate rows privately. |
| `verify_invitation`, `review_warnings` | Check the employer’s hiring instructions and resolve any concerns before sharing information. |
| `single_source`, `duplicate_source` | Find an independent official source. Hold if independent confirmation remains unavailable. |
| `refresh_source`, `check_source_domain`, `invalid_source` | Reopen the original source, check its ownership and record the observation date. |
| `check_address`, `check_subject`, `check_address_or_subject` | Compare the intended message with the visible address, link target and required wording. |
| `confirm_hiring_use`, `missing_context`, `confirm_independence`, `weak_corroboration` | Verify the applicant instruction, independent wording and second page's purpose. |
| `batch_domain_overlap`, `domain_history` | Resolve shared domains and aliases across records. Never switch inboxes to evade a block. |
| `refresh_before_send` | Reopen both original pages today. |
| `dns_unchecked` | Run the optional lookup if appropriate or review the routing evidence manually. |

Standard output is a JSON array with one-based input row, company, decision, reasons, DNS and mailbox state. Treat it as private because company names may reveal your search. Exit 0 means all rows reached human review or the demo completed. Exit 1 means one or more holds or blocks. Exit 2 means bad input or missing dependencies. No exit code authorizes contact.
