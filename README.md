# Developer Outreach Skills

Eleven Codex skills for researching potential employers, checking whether a remote role fits, and preparing one personal message for review. Start with a company, a published vacancy or a saved Company Watch update. No mail credentials, scraping accounts or AI API keys required by the included scripts.

## Try it

Use Python 3.10+ to copy the skills into a **private** workspace. The installer stops before replacing existing skills.

```sh
python install.py ../my-search
python -m unittest -v
```

Open that workspace in a new Codex session. Invoke a skill by name or ask Codex to read its `.agents/skills/<name>/SKILL.md` directly. Add your work location, acceptable arrangements, pay rules, proof, restricted sources and contact history privately. Results depend on the research access you provide.

> Use $hiring-signals on this fictional update. Northline now supports group reservations. This is the first observation. There is no recruiting text. What can we infer?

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
| Draft | [cold-email](skills/cold-email/SKILL.md), [linkedin-outreach](skills/linkedin-outreach/SKILL.md), [referral-request](skills/referral-request/SKILL.md) | Pick one channel and one ask |
| Check | [outreach-review](skills/outreach-review/SKILL.md) | Flag unsupported claims and contact conflicts |
| Revisit | [outreach-follow-up](skills/outreach-follow-up/SKILL.md) | Check original send evidence and stop conditions |

## Review a cold email

For a verified contact route, try this in your private workspace.

> Use $cold-email to revise this draft. Keep the employer’s required subject and questions. Lead with the workflow, show what I changed and how I checked it, then make the reply easy. Use $outreach-review to compare the revision with the original and flag unsupported claims. Keep everything unsent.

For example, a fictional scheduler developer could replace “I have strong testing skills” with “I wrote a regression test for two participants who shared an ID. It checked that both stayed on the reservation.” See the [worked email](skills/cold-email/SKILL.md) and [review checklist](skills/outreach-review/SKILL.md).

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

Try these with synthetic data after changing a skill. Unit tests exercise the installer, record handling and deduplication. Prompt behavior requires a separate evaluation.

| Input | Expected decision |
| --- | --- |
| Remote APAC, no country list, exact hourly rate equal to a strict floor | Location unknown, pay fails |
| CTO announcement directing candidates to a form | Use the form |
| Shared project without permission to publish code | Describe the scoped contribution, omit private links |
| Saved email draft dated two weeks ago | No follow-up |
| Verified send followed by an opt-out | Stop across channels |
| Invitation, missing pay, no permission to inquire | Hold without drafting |
| Same invitation with explicit permission and all other checks met | Label the inquiry exploratory, ask for the base range, keep the job on hold |
| Separate evidence for six checks and one scenario | Avoid counting that scenario among the six without confirmation |

Keep messages local for human review. The package has no sending, application or scheduling capability.

## License

Developer Outreach Skills is available under the [MIT License](LICENSE).
