# brewing.affairs — Full Product Vision & Validation Brief

**Version:** June 2026  
**Author:** Shashank  
**Status:** Idea 1 built and functional. Idea 2 is the strategic direction.

---

## Background

The founder has a pattern of identifying market shifts early and not acting on them. Eight years before the Indian quick-commerce boom (Blinkit, Zepto), he saw it coming and didn't build. He sees brewing.affairs the same way — early, real, and time-sensitive. The wave forming now is the collapse of trust in mass media, the rise of independent journalism, and the growing consumer appetite for intentional, non-algorithmic media consumption. This project is an attempt to act on pattern recognition before the window closes.

---

## The Core Problem

**For readers:** The news is broken — not because there isn't enough of it, but because there's too much, too generic, and too misaligned with individual lives. A professional in Toronto working in design and finance doesn't want crime stories from across the country and celebrity gossip mixed into their morning. They want news that sits at the intersection of their world. Every existing product — apps, newsletters, aggregators — gives them an infinite scroll that rewards compulsion, not comprehension. There is no product that treats them like an adult with specific interests and delivers a bounded, coherent, daily read.

**For journalists:** Independent journalism is economically broken. Talented journalists are leaving established outlets, building Substack newsletters, and still struggling to find the right audience. Discovery is entirely dependent on social media virality, existing follower counts, and whether a journalist knows the right people. Quality of work has little to do with reach or income. There is no infrastructure that routes readers to journalists based on genuine taste-matching, and no format that packages independent journalism in a way that feels premium and consistent.

---

# Idea 1: AI-Personalized Newspaper

## What It Is

brewing.affairs is a daily personalized newspaper, delivered as a high-quality PDF, where every page is built specifically for the reader based on their life — the countries they care about, the cities they live in, the industry they work in, the topics they follow, their recreational interests, their reading tone preference, and even their personal occasions (anniversaries, birthdays). It looks and reads exactly like a real newspaper — masthead, sections, opinion, games, tearout journal page — but no two issues are identical.

This is not a news aggregator. It is a daily artifact — something you sit down with, read completely, and put away. The physical newspaper format is not nostalgic branding; it is the product's core differentiator in a world of infinite scroll.

## How It Works

**Step 1 — One-time Profile Setup**  
The reader fills a 9-section intake form: countries and cities they follow, their industry, 5 topics of interest, fun and recreation preferences (movies, podcasts, cricket, series), reading tone (analytical / conversational / mix), time of day (morning or evening), content they want excluded (violence, sensationalism, extreme politics), and special dates (anniversaries, birthdays, work milestones).

**Step 2 — Daily News Fetch (Personalized)**  
The pipeline fetches from 40+ RSS feeds (CBC, NPR, BBC, TOI, TechCrunch, Reuters, The Hindu, Guardian, AP, CNBC, and more) as the primary source — unlimited, real-time, no API cost. On top of this backbone, personalized intersection queries are fired via NewsAPI:

- If a reader selects Toronto + Design industry: the query becomes `"(design OR UX OR branding OR creative) AND (Toronto OR Ontario OR GTA)"` — not generic city headlines.
- If they select India + Economy & Markets: the query becomes `"(finance OR markets OR investment OR economy) AND (India OR Indian)"`.

The result is news that sits at the exact cross of WHERE the reader is and WHAT they care about.

**Step 3 — AI Enrichment**  
Claude (claude-sonnet-4-6) handles three layers of enrichment:
- **Opinion summaries:** For each of the three political leans (left / centre / right), Claude distills the day's top stories into 2-sentence factual summaries, giving the reader a balanced perspective without bias.
- **Recreation recommendations:** If the reader selected Movies, Series, or Podcasts, Claude generates curated recommendations — what to watch this week and why, where to stream it, the genre and rating — based on the reader's stated interests.
- **Special occasion content:** If today (±1 day) matches a saved date, Claude generates a warm occasion opener, 5 gift ideas with price ranges, and 3 things to do in the reader's city for that occasion.

**Step 4 — PDF Generation**  
ReportLab assembles a ~15-page newspaper with the following sections:
- **Front Page** — Masthead ("brewing.affairs"), personalized greeting ("Good morning, Shashank. Here is your world today."), and a 2×2 teaser grid of the day's top stories from the reader's most relevant sections.
- **Country / City Sections** — Each selected country and city gets its own news section with an intersection-aware title: "TORONTO · DESIGN & MARKETS", "INDIA · FINANCE & MARKETS". Lead story with image; up to 7 secondary articles in a 2-column layout.
- **Markets Page** — Live financial indices (S&P 500, TSX, Nifty 50, FTSE, Nikkei), top gainers, small-cap movers, and markets news.
- **Opinion Page** — 3-column left / centre / right layout with colored header bars and Claude-distilled summaries.
- **Sports, Movies & Series, Podcasts** — Sections that only appear if the reader selected them.
- **Special Occasion Page** — Celebration page that appears at the front if today matches a saved date.
- **Games Page** — Sudoku (medium, algorithmically generated) + Word Scramble from that day's headlines.
- **Journal Tearout** — Last page: dotted tear line, date, 22 blank ruled lines for morning notes.

**Step 5 — Delivery**  
Currently: PDF served via web interface, opened directly in browser. Near-term: email delivery. Long-term: physical printing and mailing — the reader receives a real newspaper at their door.

## Target Customer

**Primary:** Professionals aged 28–45 in knowledge work (finance, design, consulting, tech, law) who live internationally (Canada, India, UAE, UK) and feel disconnected from both local and global media. They want something that respects their intelligence, fits their specific context, and can be consumed completely — not grazed endlessly.

**Secondary:** Diaspora communities (Indian-Canadians, Indian-Emiratis, Indian-Brits) who want news from both their home country and current city in one coherent read. They are currently reading 3–4 separate apps and getting incomplete coverage of each.

**Who this is NOT for:** People who want breaking news updates throughout the day, people who consume news casually, people who are happy with their current feed.

## Business Model

| Metric | Value |
|--------|-------|
| Price | ~$15–20/month |
| Cost per issue (API) | ~$0.01–0.02 |
| Cost per customer/month (tech) | ~$0.30–0.60 |
| Gross margin | ~97–98% (before logistics) |
| Physical printing add-on | ~$30–50/month (printing + postage) |

**Unit economics scale well:** `fetch_news.py` runs once globally per day. `generate_pdf.py` personalizes per customer. Adding the 50th customer costs almost the same as adding the 2nd. The architecture is designed for this.

**Revenue at 50 customers (digital):** ~$750–1,000/month at near-zero marginal cost.  
**Revenue at 50 customers (physical):** ~$1,500–2,500/month after logistics. First milestone where the product is meaningfully real.

## Competitive Landscape

| Product | Format | Personalization | Bounded Read | Offline |
|---------|--------|-----------------|--------------|---------|
| Apple News+ | Infinite scroll | Weak | No | Partial |
| Ground News | Feed / app | Bias perspective only | No | No |
| Flipboard | Magazine-style feed | Topic-based | No | No |
| Substack | Newsletter | Writer-selected | Per newsletter | Email |
| Morning Brew | Single newsletter | None | Yes | Email |
| **brewing.affairs** | **Physical newspaper PDF** | **Deep: city × industry × topic** | **Yes — bounded** | **Yes — PDF** |

No existing product combines: (1) newspaper format, (2) deep intersection personalization, (3) a bounded complete read, (4) offline availability, and (5) special occasion intelligence.

## Key Risks

1. **Habit formation** — Readers need to build a morning ritual around the product. Mitigation: physical format and consistent greeting create ritual; email delivery at a fixed time reinforces it.
2. **News API rate limits** — NewsAPI free tier is 100 requests/24h. Current usage: ~34 calls/run, safe for 1–2 customers/day. Upgrade at 25–30 paying customers ($449/month) — already modelled in unit economics.
3. **Content quality variance** — RSS feeds sometimes return incomplete or low-quality articles. Mitigation: VIOLENCE_FILTER drops inappropriate articles; minimum article length checks; image fallbacks.
4. **Logistics complexity for physical delivery** — Printing + mailing at per-customer scale is expensive and operationally complex. Mitigation: launch digital-only, add physical as a premium tier after proving demand.

## What Success Looks Like (12 Months)

- Month 1–2: 5 paying customers (friends, early adopters). Manual Wizard-of-Oz onboarding.
- Month 3–4: 20 customers. Automated onboarding. Email delivery live.
- Month 6: 50 customers. Physical delivery tested with 5 premium subscribers.
- Month 12: 200 customers. Two customer segments clearly defined. Unit economics confirmed. Foundation for Idea 2 begins.

---

# Idea 2: Journalist-Reader Marketplace

## What It Is

brewing.affairs evolves from an AI-curated newspaper into an **aggregator marketplace connecting readers to independent journalists** — the same way Uber connects riders to drivers. Readers discover journalists whose voice and perspective matches their taste. Journalists earn a living publishing independently. The platform is the infrastructure layer that handles discovery, assembly, formatting, delivery, and payment. It takes a percentage.

The format stays identical — a physical newspaper — but the content shifts from AI-generated to journalist-written. The result is **customizable media**: readers assemble their own newspaper from journalists they trust, rather than consuming whatever a mass media institution decides is important.

This is not a newsletter platform. This is not a news aggregator. This is a taste-matched marketplace for journalism, with the physical newspaper as the delivery format and the brand identity.

## How the Reader Side Works

**Page 1 — The Discovery Feed (Taste Profiling)**  
The reader sees a curated feed of articles and content cards — not a timeline, but a structured tasting menu. They like or dislike each piece. Over multiple sessions, this builds a multi-dimensional taste profile:

- **Topic preferences** — which subjects consistently engage them
- **Style preferences** — do they engage more with analytical, data-heavy writing or conversational, narrative-driven writing?
- **Perspective preferences** — which political or philosophical lean do they engage with authentically (not just reactively)?
- **Coverage depth** — do they read quick summaries or long-form investigations to completion?
- **Format preferences** — do they engage with opinion, reported fact, data journalism, or human interest stories?

This is meaningfully richer than topic-based personalization. The goal is to understand not just *what* the reader cares about, but *how they want to think about it*.

**Page 2 — The Journalist Directory (Matched, Not Browsed)**  
Based on the taste profile, the reader sees a ranked list of journalists. Not a full marketplace directory — a short, curated list of journalists who match their profile most closely, updated as the profile evolves. Each journalist has:

- A brief bio (beats, background, style descriptor)
- Their sample paper — a full or partial issue of their work, in the brewing.affairs newspaper format
- A match score and the reasons for it ("You both engage with analytical finance writing from an emerging markets perspective")
- Subscriber count and reader sentiment (not star ratings — more nuanced signals)

**The Sample Paper** is the key mechanic. Before subscribing, the reader reads an actual issue by this journalist, in the exact format they'd receive it. It is the "try before you buy" that makes the marketplace trustworthy rather than purely algorithmic.

**Mix-and-Match Assembly**  
Readers can:
- Subscribe to a journalist entirely — receive their full paper on the journalist's publishing schedule (daily, 3x/week, weekly)
- Cherry-pick sections from multiple journalists — Journalist A's markets column, Journalist B's tech coverage, Journalist C's opinion page — assembled by the platform into a single coherent issue
- Change their assembly at any time — add, remove, swap sections

The assembled paper is delivered in the brewing.affairs design language. Regardless of which journalists contributed, the reader receives one newspaper, one format, one brand. The platform's visual identity provides coherence across multiple editorial voices.

## How the Journalist Side Works

**Onboarding**  
Journalists sign up with a profile: their beats (markets / tech / local / culture / investigation), their style descriptor, their publishing frequency, their geographic focus, and a brief editorial philosophy statement. They publish one sample paper — this is their marketplace listing, the equivalent of an Airbnb host's profile page.

**Publishing Tools**  
The platform provides:
- A structured CMS for writing articles by section type (lead story, secondary, opinion, data brief)
- The same AI tools available in Idea 1 as optional writing aids: live market data, news fetch for research, opinion summarization — not to replace the journalist's voice, but to help them produce a full issue efficiently
- Automated layout, formatting, and PDF generation from their written content
- Delivery infrastructure — the platform handles getting the paper to subscribers

The journalist's job is to write. Everything downstream — design, assembly, formatting, delivery, payments — is handled by the platform.

**Revenue Share**  
When a reader subscribes to a journalist, payments flow through the platform:
- **Journalist:** ~70% of subscription revenue
- **Platform:** ~30%

This mirrors Spotify's split for podcast creators and is more favorable than App Store terms (30/70 reversed). For a journalist with 500 subscribers at $15/month, that's $5,250/month — a viable independent income at a scale that would have been impossible without the platform's discovery and distribution.

## The Aggregator Model (The Uber Analogy in Detail)

**The parallel:**
- Uber matches riders to drivers based on location. Takes ~25% of fare.
- brewing.affairs matches readers to journalists based on taste. Takes ~30% of subscription.
- Both platforms own no inventory (no cars, no journalists). Value is in the matching and the infrastructure.

**Where the analogy breaks:**
- Driving is a commodity. Journalism is authorial. People don't follow a driver — they follow a journalist for their *voice*, their *angle*, their *way of seeing*. The algorithm must therefore capture style and perspective, not just subject matter. Two journalists can cover the same market story in ways that match completely different readers.
- Uber rides are transactional. Journalism is subscriptions. The reader-journalist relationship deepens over time as the reader comes to trust a specific writer. This creates natural retention that ride-sharing doesn't have.

**Where the analogy is exactly right:**
- The platform does not produce content, just as Uber does not own cars.
- The platform's value is entirely in the quality of the match.
- A journalist with 0 followers today can reach 500 readers tomorrow if the algorithm surfaces them correctly — just as a new Uber driver gets their first ride on day one.

**The key difference from Substack:**
Substack is a publishing tool with a payment layer. It has no discovery. If you don't already have an audience, Substack gives you nothing. brewing.affairs is a marketplace — the discovery layer is the entire product. A journalist on brewing.affairs doesn't need a Twitter following; they need to write well for a specific kind of reader.

## The Democratization Mission

This is the "More Perfect Union" layer — the philosophical foundation that can attract not just commercially-motivated journalists but ethically-motivated ones.

Mass media is consolidating. Local journalism is collapsing. The journalists who remain at major outlets are constrained by institutional editorial positions, advertiser relationships, and audience-capture incentives that reward outrage over insight. The journalists who left are scattered across newsletters with limited reach and limited income.

brewing.affairs creates a third path:
- **Independent:** No editorial boss, no advertiser to appease, no platform algorithm to game for virality
- **Discoverable:** Reach is determined by quality and taste-match, not follower count or outlet affiliation
- **Viable:** A journalist can make a real income at 500–1,000 subscribers on a platform where trust and retention are high
- **Formatted:** Their work appears in a premium, consistent format that signals quality to readers — not a plain-text email newsletter competing for inbox attention

The reader benefits symmetrically: they get journalism written by someone whose entire incentive is to write well for a specific kind of reader, with no institutional distortion.

## Revenue Model

**Reader Tiers:**
| Tier | Price | Access |
|------|-------|--------|
| Starter | $12/month | 1 journalist subscription, full paper daily |
| Standard | $20/month | 3 journalist subscriptions, mix-and-match assembly |
| Premium | $30/month | Unlimited mix-and-match + physical printing option |

**Journalist Revenue:**
| Subscribers | Monthly Revenue (to journalist at 70%) |
|------------|---------------------------------------|
| 100 | ~$840–$1,260/month |
| 500 | ~$4,200–$6,300/month |
| 1,000 | ~$8,400–$12,600/month |

**Platform Revenue (30% cut):**
| Active Subscribers (readers) | Monthly Revenue |
|-----------------------------|-----------------|
| 1,000 | ~$6,000–$9,000 |
| 5,000 | ~$30,000–$45,000 |
| 20,000 | ~$120,000–$180,000 |

## Competitive Landscape

| Product | Creator Monetization | Discovery | Format | Mix-and-match |
|---------|---------------------|-----------|--------|----------------|
| Substack | Yes | None | Newsletter | No |
| Medium | Partial | Algorithm | Blog | No |
| Apple News+ | Outlet-level | Editorial | Feed | No |
| The Athletic | Outlet-level | None | Articles | No |
| Ground News | None | Bias lens | Feed | No |
| **brewing.affairs** | **Yes (70/30)** | **Taste algorithm** | **Newspaper** | **Yes** |

## Key Risks

1. **Cold start / chicken-and-egg** — No journalists without readers; no readers without journalists. Mitigation: Idea 1's AI pipeline fills issues while real journalists onboard. Launch with 5–10 handpicked journalists, curate their onboarding manually, prove the reader relationship before building the marketplace infrastructure.
2. **Journalist quality control** — A marketplace with low-quality journalists degrades the brand. Mitigation: Editorial review before listing (human-in-the-loop at launch); reader signal over time replaces manual review.
3. **Publishing frequency mismatch** — A daily newspaper format demands daily content. Most independent journalists cannot publish daily. Mitigation: Platform assembles from a journalist's last 7 days of content into a "paper" — frequency of delivery is daily, but a journalist's publishing cadence can be 3x/week.
4. **Mix-and-match payment complexity** — Micropayments per article are technically and legally complex. Mitigation: V1 is subscription-based (not per-article). Mix-and-match is a discovery and assembly feature; the underlying billing is still per-journalist subscription.
5. **Journalist retention** — If a journalist builds a large subscriber base on the platform, they may leave to go direct. Mitigation: The platform provides irreplaceable value (discovery, design, formatting, payment infrastructure) that is costly to replicate independently. The 70/30 split is designed to make staying clearly preferable to leaving.

## What Success Looks Like (24 Months from Idea 2 Launch)

- Month 1–3: 10 journalists onboarded manually. 50 reader subscribers migrated from Idea 1. Sample papers live. No algorithm yet — manual curation of journalist recommendations.
- Month 4–6: Taste profiling engine live (like/dislike feed). Algorithm surfaces journalist matches based on profile. 200 readers, 25 journalists.
- Month 9: First journalist earns $2,000/month from the platform. This is the proof of concept.
- Month 12: 500 readers, 50 journalists, $10,000 MRR platform revenue. Physical delivery tested.
- Month 24: 2,000 readers, 150 journalists, $40,000 MRR. First journalist earns $10,000/month. Press coverage of the "journalist marketplace" angle. Expansion to physical markets (Toronto, Mumbai, Dubai).

---

# The Overall Arc

## How Idea 1 Becomes the Foundation for Idea 2

Idea 1 is not a prototype to be discarded — it is the bridge:

| Idea 1 Asset | Role in Idea 2 |
|--------------|----------------|
| Intake form + taste profile | Seed data for the matching algorithm |
| PDF pipeline (ReportLab) | Delivery infrastructure journalists use |
| AI news layer | Fills content gaps while journalists onboard |
| Intersection query engine | Powers journalist content classification |
| Design language + brand | Consistent wrapper across all journalist papers |
| First 50 customers | First reader cohort for journalist matching |

**The path:** AI newspaper → Hybrid (AI + handpicked journalists) → Full journalist marketplace

## The Company in One Sentence

brewing.affairs is a taste-matched marketplace for independent journalism, delivered in the format of a physical newspaper — connecting readers who want intentional, personalized media to journalists who want to build a sustainable independent career, with an AI layer that bridges the gap while the marketplace grows.

## What We Are Not

- We are not a news aggregator (we don't scrape and surface existing articles)
- We are not a newsletter platform (we are not a publishing tool for mass audiences)
- We are not a media company (we do not employ journalists or take editorial positions)
- We are not a social network (there is no public feed, no likes, no follower counts visible to others)

## The Question to Validate

**Is there a segment of readers willing to pay $20–30/month for a daily newspaper that is genuinely personalized to their life, written by journalists they've taste-matched with, delivered in a premium format?**

Available signals say yes:
- Morning Brew: 4 million subscribers at $0 (ad-supported) — proves appetite for curated, bounded morning reads
- Substack's top 10 newsletters: collectively earn $25M+/year — proves readers pay for trusted individual voices
- The Athletic: acquired by NYT for $550M — proves sports fans pay for journalist-quality coverage without general news bloat
- Ground News: growing subscriber base — proves readers want perspective-aware news curation
- Physical newspaper resurgence in premium markets (Monocle, The Gentlewoman) — proves format premium at $15–25/copy

brewing.affairs is the intersection of all of these: curated morning read + individual journalist trust + topic personalization + premium format.
