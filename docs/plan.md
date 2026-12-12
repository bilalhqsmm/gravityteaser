# Gravity Teaser: master plan (v2, 12 Dec 2026)
Details: [research-decisions.md](research-decisions.md), viral research [live-research.md](live-research.md).
Keep this file updated when the user decides something.

## Brand / goal
- Name: Gravity Teaser, username @gravityteaser on all platforms (backup: Physics Payoff).
- Profile pic: neon rings + white ball dropping in gap + gold trophy core.
- Platforms: TikTok, YouTube Shorts, Facebook Page (reach/test). NO Instagram.
- Goal now = growth; audience = high-RPM (USA main, then UK, CA, AU). English only, no voice.

## Volume / length / timing
- 3 videos/day, 6h gap. PKT 6 PM, 12 AM, 6 AM (= US ET 8 AM, 2 PM, 8 PM).
- TikTok: 1 LONG (61-66s, random length, 3 rounds) + 2 SHORT (28-36s). Long one counts for Creator Rewards.
- YouTube + FB: all 3 SHORT (28-36s). Long video's best round/final cut can be the short version.
- Slot rule: best/strongest format at 6 AM PKT. Long TikTok video at 6 AM PKT (US prime time).
- Timing test: first 14 days log views per slot; if one slot underperforms 2 weeks, shift it ±2h.

## Visual rules
- HD max: 1080x1920 min, high bitrate, 60fps preferred.
- Animation BIG (near full width), vertically centred safe zone; small text may sit under UI.
- Look: black bg, neon, big centred shape, short yellow/white CAPS text top. Signature: same small logo watermark + consistent counter font/progress bar on every video so feed recognizes the brand.
- Motion from frame 1, no intro.

## Curiosity structure (core rule)
- Goal object visible from frame 1 (trophy/core/jar/flag). Question hook text 0-1s, 3-6 words.
- On-screen counter always (TRIES 3 / BALL 9 / ROUND 2/3).
- Escalation: each attempt leaves mark/wall, gets closer; pace speeds up; payoff only at end; surprise twist last 10-20%.
- LONG (61s+) = 3 rounds, each harder, each with mini payoff (~20s each), round 3 biggest payoff. Round label on screen so it never drags.
- End: freeze on result 1s + "Did you guess right?" for comments. Optionally seamless loop to start (replays).

## Format mix (rotate, no 2 same back-to-back)
| Format | Hook | Twist rule (required) |
|---|---|---|
| Counter / tries (top) | Wait for the one that makes it | dead balls become walls, gap shrinks |
| Country battle (top) | Which country wins? | USA/UK/CA/AU + others flags, comeback/elimination |
| Big number | 1 Ball vs 1,000,000 | underdog wins sometimes |
| Race | Which color wins? | power-ups/eliminations, lead changes, no obvious winner |
| Escape / break | Can it escape? | ONLY with counter or regenerating rings; plain escape is saturated |
| Seasonal fill | Will it fill the tree? | Christmas/New Year in Dec-Jan, then other holidays |
- Weekly: 50% top two formats, 50% others/new tests. Kill format weak 2 weeks, double winners.

## Text
- Titles: question + number, e.g. "Can 1 Ball Reach the Trophy? (Try 9)", "USA vs UK vs Canada: Who Survives?", "1 Ball vs 1,000,000". YT <60 chars.
- Hashtags 3-5: #satisfying #physics #simulation #oddlysatisfying + 1 format tag (+#shorts on YT). No #fyp.
- Keyword also in on-screen text. Pin a comment-bait question ("Pick your colour before it starts").

## Sound
- Own code SFX (bounce/pop, pitch rises with tension) + optional royalty-free bed (Pixabay). Option: bounces play a melody. No copyright/trending songs. TikTok: original audio.

## Originality (avoid reused/unoriginal flags)
- Every video new scenario/twist, seed, colours, length, music, hook text. Never same file twice on a platform.

## Generator
- code/pp.py "Which ball makes it?" (counter format: red = dead, dead balls plug the red, twist: dead balls revive into the trophy). `--scan N --lo --hi` finds seeds whose win time fits; prefer a "SO CLOSE" near-miss before the win.
- Metricool brand "Gravity Teaser" id 8789719 (Facebook + TikTok connected; YouTube pending). Media = raw GitHub URL of this repo.

## Weekly tracking (Sunday)
- Per platform: views, retention/finish %, YT viewed-vs-swiped (>70%), % USA/UK views, followers, best/worst 3 by format + slot, TikTok qualified (1min+) views.
