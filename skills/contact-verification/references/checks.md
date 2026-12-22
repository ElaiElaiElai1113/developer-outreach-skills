# Local address checks

Run from the installed skill directory or from `skills/contact-verification` in the repository. Requires Python 3.10+. The offline demo uses fictional records and simulated DNS.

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
    "source": "https://ferry.example/careers",
    "published": "mailto:jobs@ferry.example?subject=Open%20QA",
    "checked": "2026-01-12",
    "warnings": [],
    "second": {
      "source": "https://ferry.example/team",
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

## Optional DNS lookup

```sh
python -m pip install "dnspython>=2.6,<3"
python scripts/check_routes.py /private/routes.json --history /private/contacts.csv --dns
```

Only the domain is queried through the configured DNS resolver, once per eligible domain per run. Mailbox names, messages and history stay local. DNS is skipped for earlier conflicts. There is no SMTP connection or catch-all test.

| Result | Interpretation |
| --- | --- |
| `mx` | Mail servers advertised. The mailbox and the servers’ ability to accept this message are unknown. |
| `null_mx`, `nxdomain` | Explicit no-mail record or nonexistent domain. Stop and recheck the source. |
| `no_mx` | An implicit mail route may exist. Hold for review. |
| `invalid_mx`, `dns_error`, `timeout`, `unchecked` | Hold. Recheck configuration or try a domain lookup later. |
| `reserved` | Example or special-use domain. No lookup made. |
| `skipped` | Resolve earlier evidence or contact history concerns first. |

See [RFC 7505 on null MX](https://www.rfc-editor.org/rfc/rfc7505#section-3), [RFC 5321 on implicit routing](https://www.rfc-editor.org/rfc/rfc5321#section-5.1) and [DNS resolver exceptions](https://dnspython.readthedocs.io/en/stable/resolver-class.html).

## Results

| Reason | What to do next |
| --- | --- |
| `prior_contact`, `failed_route`, `opt_out` | Stop new contact. Check original records. An opt-out applies across channels. |
| `delivery_pending`, `check_history`, `batch_overlap` | Reconcile the delivery notice, earlier interaction or duplicate rows privately. |
| `verify_invitation`, `review_warnings` | Check the employer’s hiring instructions and resolve any concerns before sharing information. |
| `single_source`, `duplicate_source` | Find an independent official source. If unavailable, disclose the uncertainty and follow the skill’s single-source rule. |
| `refresh_source`, `check_source_domain`, `invalid_source` | Reopen the original source, check its ownership and record the observation date. |
| `check_address`, `check_subject`, `check_address_or_subject` | Compare the intended message with the visible address, link target and required wording. |
| `dns_unchecked` | Run the optional lookup if appropriate or review the routing evidence manually. |

Standard output is a JSON array with one-based input row, company, decision, reasons, DNS and mailbox state. Treat it as private because company names may reveal your search. Exit 0 means all rows reached human review or the demo completed. Exit 1 means one or more holds or blocks. Exit 2 means bad input or missing dependencies. No exit code authorizes contact.
