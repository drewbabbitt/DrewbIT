# DrewB-IT Social & Automation Blueprint

How DrewB-IT builds compliant, self-hosted social media automation for small businesses — for our own accounts and for clients.

## How we set up a business presence (Meta/Facebook/Instagram)

1. **Meta Business Portfolio** first — everything (pages, apps, automations) hangs off this.
2. **Facebook Page** for the business, linked to:
3. **Instagram Professional (Business) account** — required for Meta's messaging and publishing APIs.
4. Consistent handles and branding across both, both pointing at the business website.

## What Meta's API allows (and what it doesn't)

Every automation we build goes through Meta's official API — never browser bots, never scraping. That means some things are possible and some are not, by design:

| Automation | Allowed? | How |
|---|---|---|
| Publish posts, Reels, carousels, stories | ✅ | Content Publishing API |
| Read and reply to comments on your own posts | ✅ | Comment Moderation API |
| Auto-reply to DMs (within 24h of the user's message) | ✅ | Messaging API |
| One private reply to a commenter (within 7 days) | ✅ | Private Replies API |
| Auto-DM every new follower | ❌ | No API exists — and tools that fake it risk the account |
| Automated likes, follows, comments on other accounts | ❌ | Inauthentic activity per Instagram's rules |

The compliant replacement for "welcome DMs": a pinned Reel inviting comments on a keyword ("comment START"), which triggers an instant, API-legal comment-to-DM flow. This converts better than a cold welcome DM anyway, because the prospect raises their hand first.

## The n8n workflow stack

We run [n8n](https://n8n.io) self-hosted (Docker + Postgres, one isolated stack per business) so clients own their data and pay zero per-contact SaaS fees.

Typical build order per account:

1. **Token health monitor** — Meta tokens expire every 60 days; this alerts before they lapse so automations never silently die.
2. **Comment-to-DM lead capture** — keyword comment → public reply + private DM with the booking link or menu.
3. **DM auto-responder** — AI-classified replies (pricing, hours, booking) inside the 24-hour window, with human-handoff alerts.
4. **Publishing pipeline** — content calendar → Instagram + Facebook simultaneously.
5. **Weekly insights reporter** — reach/follower/engagement numbers → spreadsheet → email digest.
6. **Lead router** — every captured lead lands in a CRM row with a follow-up task, not in a DM inbox nobody reads.

Each workflow is exported and versioned — the templates are the product, and clients get the same proven pipeline instead of a bespoke experiment.

## Why self-hosted beats SaaS for this

- No per-contact or per-flow pricing (ManyChat/GoHighLevel/Zapier bills grow with success).
- Client data stays on infrastructure the client controls.
- Anything the API permits can be built — the workflow stack isn't limited to a vendor's feature checklist.
