# Why do saved clothes stay unbought?

By Soumay Chugh

People save clothes on Myntra and then don't buy them. I wanted to know why, and what would help without offering a discount.

**Short answer:** price is the first reason people give. But 11 of the 12 people I interviewed said they pay more, or would, for the option they trust, such as one with good reviews or a brand they know. So I'd put proof next to the saved item: buyers' photos, advice on the size, and whether it can be returned.

**[Read the research](https://ai-discovery-engine-rose.vercel.app/)** or **[open the demo](https://ai-discovery-engine-rose.vercel.app/wishlist_mvp.html)**. The products and numbers in the demo are made up.

[![The research page: 36 hearts, one for each person in the survey, with 31 filled in for those who looked for answers outside the app](src/phase_03/web/img/page.jpg)](https://ai-discovery-engine-rose.vercel.app/)

## What I found

| What I did | What it showed |
|---|---|
| **Survey** of 36 people who use a wishlist | 20 still wanted the last thing they had saved. 16 were held back by price, and 10 by doubt about the fit, the quality or the look. 31 looked for answers outside the app. |
| **12 phone interviews** | All but one said they pay more, or would, to be sure of what they're getting. |
| **1,111 public reviews** from Google Play, the App Store and Reddit | 383 describe a problem, mostly with delivery, returns and support. Only 4 mention the wishlist. |

The sources disagreed, and that was the useful part. Reviews show what goes wrong after people order. The survey and the calls show what stops them before they order. From reviews alone, I'd have worked on delivery.

## How far to trust it

- The survey and the calls were with people I could reach, friends included. They show what to look into, not how common it is.
- On the calls I asked directly whether people had paid more for better reviews. That kind of question invites a yes.
- An AI model sorted the reviews by topic. Claude, another AI, read 60 of them and agreed with the complaint label on 59.
- The demo hasn't been tested with shoppers yet.

## What I corrected in December 2026

The first version had mistakes that changed what it said:

- 190 of its 1,367 reviews were comments on YouTube videos that had nothing to do with Myntra. Another 66 were off topic, adverts, bots or empty. [data/removed.csv](data/removed.csv) lists all 256 with the reason.
- It called quality the biggest complaint, but most of those reviews were praise. Delivery and returns are the biggest.
- It said 42% of people bought from a competitor. The survey shows that 15 of 36 bought something similar, and it never asked where.
- Its dashboard showed figures that didn't come from the data, such as a revenue estimate. They're gone.

## Run it

The page, the search and the demo need no keys:

```bash
git clone https://github.com/SoumayLightRay/AI-Discovery-Engine.git
cd AI-Discovery-Engine
python3 -m http.server 8000 --directory src/phase_03/web
```

Then open http://localhost:8000.

To also get short AI summaries of what a search finds, you need a [Groq](https://console.groq.com) key:

```bash
pip install -r requirements.txt
cp .env.example .env            # then put your key in .env
python src/phase_03/server.py   # then open http://localhost:3000
```

## What's in here

| Where | What |
|---|---|
| [src/phase_03/web](src/phase_03/web) | The page, the search and the demo, in plain HTML, CSS and JavaScript |
| [data](data) | The reviews and their topics, what was removed and why, and the survey answers |
| [docs](docs) | [Survey results](docs/survey.md), [interview notes](docs/interviews) and the [September version](docs/archive-2026-09) |
| [src/phase_01](src/phase_01), [src/phase_02](src/phase_02) | Downloading and cleaning the reviews, sorting them by topic and counting them |
| [tests](tests) | Checks that the numbers on the page and in this file match the data |

The raw download isn't here, because the Reddit posts came with usernames.

## Who did what

I ran the survey and the calls. The model gpt-oss-120b sorted the reviews by topic. Claude helped with the code, the data cleaning and the write-up.

I made this for the NextLeap product management fellowship in August and September 2026. It isn't connected with Myntra.
