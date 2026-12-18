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

## Optional Company Watch integration

Save an update in [Company Watch](https://github.com/ElaiElaiElai1113/company-watch), open Saved and choose **Export brief**. Keep the JSON outside this repo. You can read it directly with the research skill or group saved updates using the offline helper.

```sh
python research.py ../my-search/research-*.json --history ../my-search/history.csv
```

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

Keep messages local for human review. The package has no sending, application or scheduling capability.

## License

Developer Outreach Skills is available under the [MIT License](LICENSE).
