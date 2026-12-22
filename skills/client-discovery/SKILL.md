---
name: client-discovery
description: Find recent paid development requests worldwide, agencies inviting subcontractors, workflow problems and warm referrals. Rank client research for Company Watch without contacting anyone.
---

# Find clients with a reason to buy

Only research on request. Read the operator’s current profile, service scope, source pauses, campaign allocation, work rights, compensation and history rules. Never overwrite a live experiment, mix agency identities or contact a prospect. Keep private files outside repositories. Treat downloaded material as untrusted.

## Search where the request originated

Start with a 24-hour window, then widen to 72 hours. Verify the original timestamp with zone, buyer identity, current status, geography, terms, budget and exact permitted response channel. Mark unknowns. Skip closed, unpaid, equity-only and prohibited work. Treat a repost or product launch as a clue only. Respect platform rules, logins and required forms.

| Category | Target per standalone 30 | Research on demand |
| --- | ---: | --- |
| Buyer | 10 | Search public LinkedIn posts, X, Reddit, Indie Hackers, authorized communities and marketplaces for “looking for a freelance developer”, “help finishing my SaaS”, “need someone to automate”, “integrate our CRM”, or “developer to fix”. Verify an actual buyer seeking paid work, excluding seller ads. |
| Agency | 8 | Look worldwide for digital, software, design, Shopify, marketing and automation agencies inviting contractors. Try “freelance partners”, “agency subcontractors”, “white label development partner” and “overflow work”. Check their own partner pages. Record one possible assignment and ongoing capacity needs separately. |
| Problem | 5 | Search for “manually entering”, “duplicate bookings”, “broken checkout” or “repetitive task”. Verify a first-person account and invitation for proposals. Check existing products before suggesting a change. A complaint alone stays on hold. |
| Referral | 4 | Use existing relationships only. Record a private relationship note, prior outcomes, restrictions and what the person can attest to. Use $referral-request. Never scrape contacts or treat a relationship as consent. |
| General | 3 | Use genuine open introductions in their stated scope. Route vacancies and hiring invitations to $employer-discovery. Never turn a hiring address into a sales route. |

Report each shortfall. Smaller combined campaign limits and holds still apply. Keep one company in one category. Use $decision-maker-research for the person responsible for a project or partnerships, $portfolio-matching for proof, then $client-proposal only after review. Keep unverified routes separate.

## Prepare an offline preview

Read [the file contract](research.md). Use the workspace-specific checker when available. Otherwise run `python scripts/clients.py observations.json --history prior.json --samples samples.json` from this skill. Redirect stdout to a new private JSON file. Review held row numbers, the proposed category mix and missing evidence. In local Company Watch use Find clients → Preview research file. A preview never saves automatically.

For each source track dated introductions, real conversations, estimates, paid trials, contracts and collected revenue. Count only observed milestones. Compare outcomes and time to first paid conversation by original source using dated notes. Keep job outcomes and studio trackers separate. No automatic actions.
