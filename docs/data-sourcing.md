# ReachForge — data sourcing note

## Sample size and scope

- **12 Indian startup records and 29 founder profiles.**
- **Coverage:** fintech, e-commerce, developer tools, SaaS, mobility, healthtech and AI.
- **Geography:** Bengaluru-heavy, with Chennai / San Mateo represented for Freshworks.
- **Research pass:** 6 December 2026.
- **Email status:** no individual founder email addresses are included, inferred or marked verified. All sample records use `Not sourced`.

## Company and founder evidence

Each startup has a source URL stored in the database. Every founder row stores the same source page used to substantiate the listed founder/company relationship. Where the page is a company leadership or about page, it is a first-party source; Ather's entry uses IIT Madras Research Park's company profile.

| Startup | Founder evidence URL |
|---|---|
| Razorpay | https://razorpay.com/newsroom/leadership-team/ |
| Zerodha | https://zerodha.com/about/ |
| Meesho | https://www.meesho.io/life |
| Postman | https://www.postman.com/company/about-postman/ |
| PhonePe | https://www.phonepe.com/about-us/ |
| Groww | https://groww.in/investor-relations/our-story |
| Freshworks | https://www.freshworks.com/theworks/company-news/freshworks-golden-birthday-13/ |
| Ather Energy | https://respark.iitm.ac.in/Ather-Energy |
| Sarvam AI | https://www.sarvam.ai/about-us |
| Rapido | https://rapido.bike/About |
| Practo | https://www.practo.com/company/leadership?override=true |
| CRED | https://newsroom.cred.club/cred-to-raise-8-550-crore-us-900m-from-meta/ |

These links support the sample founder/company associations; they do not imply that a person is currently hiring or that a direct email address is publicly available. Recheck company leadership and source freshness before using the directory for any real outreach.

## Founder email discovery and verification approach

1. Start with the startup's official website, leadership page, press page, careers page and published contact channels. Prefer a published company recruiting/contact address when an individual's business email is not explicitly published.
2. Check public founder profiles and company announcements for a business contact explicitly published for professional enquiries. Record the exact URL, capture date and context.
3. If the address is not public, do not guess common patterns such as firstname@domain. Use a licensed business-data provider only after checking its provenance, permitted use, geographic coverage, retention and deletion terms.
4. Normalize the address and validate syntax. Check the domain's DNS MX records; this shows that the domain has mail infrastructure but does **not** prove the named mailbox exists or that the person accepts unsolicited email.
5. Where permitted, use an email verification provider and save its result, timestamp and confidence. Treat catch-all, accept-all and unknown results as unverified. Never send a live message just to test whether an address works.
6. Keep a suppression/opt-out list and comply with the applicable privacy, anti-spam and platform rules before any real campaign.

No direct founder emails were found in the sources used for this demo sample, so the app deliberately leaves those fields blank. The process above is a proposed operating method, not a claim that 29 founder inboxes have been verified.

## Cost estimate per 1,000 founder records

A transparent manual-research planning estimate:

- Assumed time: **6 minutes per founder record** to locate the official source, confirm the founder/company relationship and check for an explicitly published business contact.
- Time for 1,000 records: **100 researcher hours**.
- Assumed loaded research rate: **₹300 per hour**.
- Estimated labour: **100 × ₹300 = ₹30,000 per 1,000 founder records**.
- Direct software fee for public-page research and open-source syntax/MX checks: **₹0**.
- Excluded: commercial enrichment/verification credits, taxes, hosting, internet and any deeper manual investigation.

This is an explicit labour assumption, not a vendor quote and not a promise that all 1,000 records will yield a personal founder email. At 10 minutes per record, the same labour model becomes approximately ₹50,000 per 1,000. A paid-provider total should be added only after choosing a provider and confirming its current price and permitted use.

## Data handling

- Email addresses are blank until explicitly sourced.
- There is no automatic inference of founder email addresses.
- Source links are visible in the UI.
- No real founder outreach is performed by this assignment build.
