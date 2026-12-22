# Compare draft wording privately

Run from the outreach-review skill folder with Python 3.10+. Use a private array of messages from one stage, either drafts or sent text. Review each revision separately. Keep all inputs and results outside the public repository.

```sh
python scripts/audit.py --demo
python scripts/audit.py --input /private/drafts.json
```

```json
[{
  "company": "Cedar",
  "subject": "Booking software",
  "body": "I built a calendar for a clinic. Would you consider remote developers in Spain?",
  "strategy": "one_question",
  "decision_count": 1,
  "product_checked": true,
  "deferred_terms_recorded": true
}]
```

The three required fields are company, subject and plain-text body. Supply the following observations when relevant.

- Copy `required_subject` verbatim from hiring instructions. Keep the employer's format even when it repeats across a batch.
- Set `proof` to the exact public work URL. Confirm each destination, redirect and contribution before marking `links_checked` true. A requested profile link alongside a work sample is fine.
- Set `product_checked` true after comparing the pitch to current first-party documentation or checking the employer context when no feature is proposed.
- Count decisions the reader must make in `decision_count`. Asking whether the team hires in one country and requesting an optional range are two decisions even with one question mark. Keep a planned exception visible.
- Use `one_question` for a deferred-pay experiment and `terms_in_first_email` for its comparison. Otherwise omit strategy or use `custom`. Set `deferred_terms_recorded` true only after recording outstanding pay and hours and when to verify them.

Output uses one-based row numbers. A shared phrase is a stretch of seven identical words across messages, ignoring case and links. Count includes greetings, signatures and each URL as one whitespace-delimited word. Review longer drafts for cuts. Required details take priority. English pay keywords can match unrelated words like “rate” in technical writing. The tool cannot read calendars, check employer policies, authenticate evidence or infer intent. Review every flag in context. An empty list has no bearing on permission, eligibility, contact safety or delivery.

## Example of a product check

A billing vendor already shows a transaction log. A proposal to add a log would suggest the applicant missed the documentation. A better note for an invited product idea might read:

> I tested how my checkout handled the same payment request twice. I’d use your transaction log to check that a retry leaves the customer with one charge.

Use a verified contribution. Distinguish an idea from an observed defect. When the existing feature is uncertain, describe work you could contribute to without claiming that anything is missing.
