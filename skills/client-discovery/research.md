# Private file format

Use arrays of JSON objects. Inputs are human observations or saved, non-demo company-watch/1 exports. Feed publisher and date may be a site name and update date. Verify both before assigning commercial evidence. Example with fictional data

```json
[{"company":"Example Studio","source":"Partner page","url":"https://studio.example/partners","need":"Looking for freelance partners for CRM integration","lane":"Agency","published":"2026-01-10T09:00:00Z","request":"Specific need"}]
```

Required fields are company, source label (both at most 120 characters), public HTTPS url and need. Optional lane is Buyer, Agency, Problem, Referral or General. Provide referrer for Referral. Optional aliases are an array of business names. Use a single line of up to 900 characters per note. Omit unknown fields. Include published only with original time, seconds and UTC offset. Add budget, deadline or fit only with positive evidence. Use request values Unknown, Specific need or Paid project. No guessed contacts, stages or amounts collected.

Provide prior.json with every previous company and aliases, including holds, suppressions and cross-channel contacts. Empty [] means a verified empty history only. Optional samples.json rows use name, work (workflow strings) and shareable (boolean). Matches suggest names only. Recheck attribution and sharing permission. Use approved local sources only.

The offline helper sorts by evidence of need (0/20/35), original date (20 within 24 hours, 15 through 72 hours, 5 through seven days), confirmed fit (20), documented budget (15) and urgency (10). Recency breaks ties. It suppresses normalized names and candidate URLs, holds ambiguous input and returns up to 200 prospects. Check aliases, domains, redirects, opt-outs and history manually before any action. This research score has no contact authority.

Output is client-research/1 with items, held row numbers and research shortfall by category. Review a file under 2 MB. Import items only after reading held reasons. Enter verified permission and outcomes separately in the private workspace.
