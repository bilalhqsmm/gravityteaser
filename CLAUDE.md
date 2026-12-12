# Gravity Teaser (@gravityteaser): satisfying physics shorts

## Talk to the user
- Reply in **Roman Urdu/Hindi**, very short, simple words. Explain only when asked.
- User voice-types, so text has mistakes: interpret it; if unclear, ask again. Never act while confused.
- Timezone: Asia/Karachi (PKT).
- Don't post/schedule without the user asking. Never push to the old chillpill-videos repo.

## Plan (full details in docs/)
- docs/plan.md = MASTER plan (rules, formats, timing). Keep it updated when the user decides something.
- docs/research-decisions.md = researched decisions (sound, hooks, tags, covers, policies).
- docs/live-research.md = viral videos studied (Dec 2026) and what wins.

## Video rules (short version)
- 1080x1920, 60 fps, high bitrate. Black bg, neon, big centred animation. Motion from frame 1.
- Goal object (trophy/core) visible from frame 1. Question hook text at top (3-6 words, CAPS, yellow).
- Counter always on screen (BALL 7 / ROUND 2/3). Each try gets closer. Payoff + twist at the end.
- End: freeze 1s + "DID YOU GUESS RIGHT?". Watermark @gravityteaser.
- Own synthesized sound only. No copyright songs. English only, no voice.
- Every video: new scenario/seed/colours/length/hook. Never upload the same file twice on a platform.

## Volume / timing
- 3 videos/day, 6h gap: **6 PM, 12 AM, 6 AM PKT** (= US ET 8 AM, 2 PM, 8 PM).
- TikTok: 1 LONG (61-66s, 3 rounds) at 6 AM PKT + 2 SHORT (28-36s).
- YouTube Shorts + Facebook Reels: all 3 SHORT (28-36s).
- Formats rotate, no 2 same back-to-back (counter/tries, country battle USA/UK/CA/AU, big number, race, escape with twist, seasonal fill).

## Render
```bash
pip install numpy pygame   # ffmpeg needed too
cd code
python3 pp.py --scan 6 --lo 22 --hi 28                 # find seeds that win in 22-28s (6 rings)
python3 pp.py --cut short --seeds 59 --theme 11 --palette toxic --out ../videos/001/short.mp4
python3 pp.py --cut long --seeds 88,63,41 --theme 23 --palette ice --out ../videos/001/long.mp4   # rounds 4/5/7 rings
```
- pp.py = "Which ball makes it?" format. cpbase.py = audio/bloom helpers (from the old ChillPill generator).
- Pick seeds with a "SO CLOSE!" near-miss before the win. Short ~34s, long ~62s.
- Check frames before posting: `ffmpeg -ss 10 -i video.mp4 -frames:v 1 f.png`.
- New format = new script in code/, same look (hook top, counter, progress bar, watermark).

## Schedule (Metricool)
- Brand **"Gravity Teaser" blogId 8789719**, timezone Asia/Karachi. Connected: Facebook (1502875792908965), TikTok. YouTube: not yet.
- Push the mp4 to this repo (public), then media = raw URL:
  `https://raw.githubusercontent.com/bilalhqsmm/gravityteaser/main/videos/NNN/FILE.mp4`
- TikTok: `providers:[{network:"tiktok"}]`, `tiktokData.title` is REQUIRED, privacy PUBLIC_TO_EVERYONE.
- Facebook: `facebookData:{type:"REEL", title:"..."}`, firstCommentText = comment bait.
- YouTube (later): `youtubeData:{type:"short", title (<60 chars), madeForKids:false}`, add #shorts.
- Caption: question + 3-5 tags: #satisfying #physics #simulation #oddlysatisfying + 1 format tag. No #fyp.

## Log
- 001 "Which ball makes it?" posted 12 Dec 2026 7:40 AM PKT: TikTok = long 62s, FB = short 34s.
- 002 "Which country wins?" (battle.py, seed 2, AUS wins) scheduled 12 Dec 2026 6 PM PKT: TikTok + FB Reel, short 32s.
- 003 "Which ball gets in?" (pp.py seed 685, 7 rings) scheduled 13 Dec 2026 12 AM PKT: TikTok + FB Reel, short 34s.
- Note: 002/003 media are on branch claude/project-thread-vqm6y5 (raw URL uses that branch), not main.
