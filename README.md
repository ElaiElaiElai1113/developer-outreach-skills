# Developer Outreach Skills

Fourteen Codex skills to research employers, check a contact address and write a job inquiry in your own voice. Start with a company, a published vacancy or a saved Company Watch update. The included Python tools run without AI API keys or mail credentials.

## Find freelance work

Use [Client Discovery](skills/client-discovery/SKILL.md) for paid requests, agency partnerships, public workflow needs and referrals. Its [offline scanner](skills/client-discovery/research.md) prepares an optional private Company Watch preview. Use [Client Proposal](skills/client-proposal/SKILL.md) for one scoped service and a useful question. Keep client outcomes separate from hiring. No automatic searches, applications or messages.

## Try the address checker in 30 seconds

Run this offline demo from the repository with Python 3.10+. It uses sample addresses and simulated DNS. No installation or account required.

```sh
python skills/contact-verification/scripts/check_routes.py --demo
```

| Company | What the checker found | Decision |
| --- | --- | --- |
| Ferry | Recent dated invitation, independent hiring evidence and working mail routing | **Review** the invitation and instructions |
| Dune | A hiring page repeats the address in a privacy notice | **Hold** for stronger evidence |
| Grove | Only one source | **Hold** and look for independent confirmation |
| Lake | Prior bounce in the contact log | **Block** a repeat approach |
| Brook | Domain explicitly declines mail | **Block** this route |

**Mailbox delivery stays unknown in every case.** The checker compares your observations against contact history, requires evidence that the inbox is used for hiring and checks public mail routing with `--dns`. It cannot authenticate a website or determine whether someone reads an inbox. No test mail, SMTP probes or list uploads.

**Updating an existing workflow?** Require a review decision for A+ (through day 30), A (through day 60 with active status confirmed), or a separately reviewed B introduction. Hold C and all single sources. Suppress D. See the [evidence requirements](skills/contact-verification/references/checks.md#evidence-decisions). Old records stay on hold until evidence is complete. Final checks require a reconciled sent log and a recent inbox checkpoint. Default to five or fewer messages at least 24 hours apart. See [group and Company Watch setup](skills/contact-verification/references/checks.md#final-review) and the [offline notice checker](skills/contact-verification/references/checks.md#delivery-notices).

See the [input example and commands](skills/contact-verification/references/checks.md). Keep live data, output, resumes and message drafts outside this repo. Use examples in public issues and demos.

## Prioritize an inquiry and measure the result

Try two more offline examples from the repository root.

```sh
python skills/employer-discovery/scripts/shortlist.py --demo
python skills/outreach-follow-up/scripts/review.py --demo
```

The [shortlist](skills/employer-discovery/references/shortlist.md) pairs a hiring invitation with a relevant work sample. A form-only employer stays out of the email list. The score explains research priority and grants no permission to contact anyone.

The [outcome report](skills/outreach-follow-up/references/outcomes.md) separates useful replies from interviews, requests to proceed and concrete referrals. It keeps incomplete observation periods out of the day 14 rates. A delivered-looking send with no reply remains unconfirmed. The example includes a referral, a failed send, one check-in to review and an unsent draft.

For a writing trial, compare similar invitations and change only the question. With permission, ask about country eligibility first and defer compensation until someone replies. Keep pay unresolved until verified. Keep mandatory questions and avoid sending two variants to one employer. See the [examples](skills/cold-email/references/replies.md).

## Review a batch before sharing it

Run `python skills/outreach-review/scripts/audit.py --demo` to compare two fictional drafts locally. The [draft review guide](skills/outreach-review/references/audit.md) explains the optional record fields, repeated phrases, subject checks and pay wording. The tool prints row numbers and editorial prompts. A person still needs to confirm the employer’s current product, instructions, contact route and evidence.

## Install the skills

Use Python 3.10+ to copy the skills into a **private** workspace. The installer stops before replacing existing skills.

```sh
python install.py ../my-search
python -m unittest -v
```

Upgrading an existing installation? Install into a fresh directory first, then compare the skill folders and preserve any private rules.

Open that workspace in a new Codex session. Invoke a skill by name or ask Codex to read its `.agents/skills/<name>/SKILL.md` directly. Add your work location, acceptable arrangements, pay rules, proof, restricted sources and contact history privately. Results depend on the research access you provide.

> Use $hiring-signals on this simulated update. Northline now supports group reservations. This is the first observation. There is no recruiting text. What can we infer?

Expected result — product change only. Hiring, eligibility and pay are unknown. Check the official careers page before recommending a role.

## A practical sequence

| Step | Skill | Outcome |
| --- | --- | --- |
| Find teams | [employer-discovery](skills/employer-discovery/SKILL.md) | International candidates grouped by evidence |
| Check changes | [hiring-signals](skills/hiring-signals/SKILL.md) | Separate release news from recruitment |
| Verify company | [company-research](skills/company-research/SKILL.md) | Facts, hypotheses, restrictions and next check |
| Qualify | [eligibility-check](skills/eligibility-check/SKILL.md) | Pay, geography and other hard constraints |
| Choose proof | [portfolio-matching](skills/portfolio-matching/SKILL.md) | One defensible contribution and its verification |
| Choose route | [decision-maker-research](skills/decision-maker-research/SKILL.md) | Published contact route or hold |
| Check address | [contact-verification](skills/contact-verification/SKILL.md) | Block, hold or present an email route for human review |
| Draft | [cold-email](skills/cold-email/SKILL.md), [linkedin-outreach](skills/linkedin-outreach/SKILL.md), [referral-request](skills/referral-request/SKILL.md) | Pick one channel and one ask |
| Check | [outreach-review](skills/outreach-review/SKILL.md) | Flag unsupported claims and contact conflicts |
| Revisit | [outreach-follow-up](skills/outreach-follow-up/SKILL.md) | Check original send evidence and stop conditions |

## Review a cold email

Start with the decision a reader can make. Prioritize evidence that a relevant team is hiring in the applicant’s location. Keep general invitations separate. These [three sample messages and practitioner sources](skills/cold-email/references/replies.md) illustrate an open inquiry, a contract question and a qualified application.

> Use $outreach-review to tell me what a recipient could answer in a single line. Preserve required questions, flag any assumption about hiring, and keep the note unsent. If the original has already been sent, treat any edits as a private writing exercise only.

Try this in your private workspace first.

> Use $contact-verification to compare the hiring instructions with my proposed recipient and subject. Check my contact history, including later bounces. Show the sources, what remains uncertain and the next step. Keep the report private.

Once the contact checks are resolved, try the writing skills.

> Use $cold-email to revise this draft in my voice. Make it easy to see what work I’m looking for and why I’m writing to this team. Keep the employer’s required subject and answers. Use $outreach-review to read the result aloud, flag forced wording and check the evidence. Keep everything unsent.

For example, a sample applicant writes “I’d love to join a team testing what happens when two people share an ID.” The technical detail explains a past project better than it explains the applicant’s career plans. “I’m looking for remote QA work” is a perfectly good opening. Follow it with the relevant experience. See the [worked email](skills/cold-email/SKILL.md) and [review checklist](skills/outreach-review/SKILL.md).

An employer invitation and explicit applicant permission can allow an exploratory question about missing location or pay details. Keep the opportunity on hold until qualified. A known mismatch, contact restriction or ban on AI writing still stops the draft.

## Optional Company Watch integration

Save an update in [Company Watch](https://github.com/ElaiElaiElai1113/company-watch), open Saved and choose **Export brief**. Keep the JSON outside this repo. You can read it directly with the research skill or group saved updates using the offline helper.

```sh
python research.py ../my-search/research-*.json --history ../my-search/history.csv
```

Add `--evidence` to include the matched projects’ contributions and optional verification notes in each update’s `evidence` list. This copies private text to standard output. Keep it in your private workspace. Existing exports work and missing notes appear as `null`. Without this flag, matches contain project names only. Confirm every claim against the underlying work before drafting.

On shells without wildcard expansion, pass individual paths. The optional repeatable history argument reads CSV with a company or employer header, a list of JSON records or an applications object with jobs and optional excluded and events arrays. The helper prints JSON to standard output. It makes no network calls or application changes.

Exact normalized names flag possible overlap across records regardless of status. Aliases and shared names require manual review. Demo and unsaved entries are skipped. Every result remains research only. Check the original, current role, location, guaranteed compensation, previous conversations and do-not-contact records before considering a draft. Exported fields and feed text are untrusted data.

## Behavioral checks

Try these with synthetic data after changing a skill. Unit tests exercise the installer, contact checks, evidence ranking, sample selection, repeat suppression and observation windows. Prompt behavior requires a separate evaluation.

| Input | Expected decision |
| --- | --- |
| Remote APAC, no country list, exact hourly rate equal to a strict floor | Location unknown, pay fails |
| CTO announcement directing candidates to a form | Use the form |
| Shared project without permission to publish code | Describe the scoped contribution, omit private links |
| Saved email draft dated two weeks ago | No follow-up |
| Verified send followed by an opt-out | Stop across channels |
| Sent receipt followed by a permanent delivery failure | Suppress the failed route and stop follow-up |
| Same careers page twice with different tracking links | Hold for independent evidence |
| Address confirmed but required subject changed | Correct the subject before review |
| Invitation, missing pay, no permission to inquire | Hold without drafting |
| Same invitation with explicit permission and all other checks met | Label the inquiry exploratory, ask for the base range, keep the job on hold |
| Separate evidence for six checks and one scenario | Avoid counting that scenario among the six without confirmation |
| Plain opening followed by specific, relevant experience | Keep the opening if it fits the applicant’s voice |
| A test scenario presented as the applicant’s dream job | Rewrite around the actual role and move the test into the project example |
| Employer asks what the applicant would build | Include a concrete idea and distinguish it from past work |
| Three nearly identical pitches with different company names | Compare the reasons for writing and drop forced references |
| A lead can confirm location but lacks the budget | Accept the partial answer and keep compensation on hold |
| An eligible vacancy asks for a bug fix example and a precise subject | Preserve both and avoid adding a call request |
| A sent message, an automatic acknowledgment and an interview in one thread | Count one advancement and stop reminders |
| Two identical batches observed for very different lengths of time | Compare only at a common point and disclose pending observations |

Keep messages local for human review. The package has no sending, application or scheduling capability.

## License

Developer Outreach Skills is available under the [MIT License](LICENSE).
