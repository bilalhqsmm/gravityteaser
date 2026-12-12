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
- pp.py = "Which ball makes it?" format (`--goal star` = Christmas star, `--long-rings 4,5,6`). battle.py = country battle (`--names`), `--colors` = color race, `--seeds a,b,c --rings 5,6,7` = 3-round long.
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

## Week 13-19 Dec (videos 004-027, scheduled 12 Dec)
- Slots 13 Dec 6 AM to 19 Dec 12 AM, all 3 networks. TikTok = own post; FB Reel + YT Short = one combined post. 6 AM slot: TikTok long, FB/YT short.
- Rotation: country battle, color race, which ball, Christmas star. Media on branch claude/project-thread-dsnv94.
- 004 2026-12-13 06:00 PKT long 65s: `python3 battle.py --names USA,UK,CAN,AUS,GER,BRA,MEX,FRA --seeds 230,76,17 --rings 5,6,7 --theme 107 --palette ice --hook "WHO GETS THE TROPHY?"`
- 005 2026-12-13 06:00 PKT short 29s: `python3 battle.py --names USA,UK,CAN,AUS,GER,BRA,JPN,FRA --seed 307 --rings 7 --theme 114 --palette grape --hook "WHO REACHES IT FIRST?"`
- 006 2026-12-13 18:00 PKT short 31s: `python3 battle.py --colors --names BLUE,GREEN,PINK,CYAN,ORANGE,PURPLE,WHITE,LIME --seed 269 --rings 7 --theme 121 --palette mint --hook "WHICH COLOR GETS IT?"`
- 007 2026-12-14 00:00 PKT short 32s: `python3 pp.py --cut short --rings 7 --seeds 504 --theme 128 --palette toxic --hook "WHICH TRY MAKES IT?"`
- 008 2026-12-14 06:00 PKT long 64s: `python3 pp.py --goal star --cut long --long-rings 4,5,7 --seeds 590,115,97 --theme 135 --palette mint --hook "GUESS THE STAR BALL"`
- 009 2026-12-14 06:00 PKT short 33s: `python3 pp.py --goal star --cut short --rings 6 --seeds 553 --theme 142 --palette ice --hook "WHO TOUCHES THE STAR?"`
- 010 2026-12-14 18:00 PKT short 34s: `python3 battle.py --names USA,UK,CAN,AUS,GER,BRA,MEX,FRA --seed 168 --rings 7 --theme 149 --palette grape --hook "WHICH COUNTRY WINS?"`
- 011 2026-12-15 00:00 PKT short 34s: `python3 battle.py --colors --names BLUE,GREEN,PINK,CYAN,ORANGE,PURPLE,WHITE,LIME --seed 219 --rings 7 --theme 156 --palette rainbow --hook "PICK A COLOR!"`
- 012 2026-12-15 06:00 PKT long 64s: `python3 pp.py --cut long --long-rings 4,5,6 --seeds 110,496,307 --theme 163 --palette sunset --hook "WHICH BALL WINS?"`
- 013 2026-12-15 06:00 PKT short 34s: `python3 pp.py --cut short --rings 6 --seeds 407 --theme 170 --palette ice --hook "WHICH NUMBER WINS?"`
- 014 2026-12-15 18:00 PKT short 33s: `python3 pp.py --goal star --cut short --rings 7 --seeds 454 --theme 177 --palette gold --hook "WHICH BALL GETS THE STAR?"`
- 015 2026-12-16 00:00 PKT short 29s: `python3 battle.py --names USA,UK,CAN,AUS,JPN,BRA,MEX,GER --seed 221 --rings 7 --theme 184 --palette grape --hook "WHICH FLAG SURVIVES?"`
- 016 2026-12-16 06:00 PKT long 63s: `python3 battle.py --colors --names BLUE,GREEN,PINK,CYAN,ORANGE,PURPLE,WHITE,LIME --seeds 301,223,462 --rings 5,6,7 --theme 191 --palette ocean --hook "WHO WINS THE RACE?"`
- 017 2026-12-16 06:00 PKT short 31s: `python3 battle.py --colors --names BLUE,GREEN,PINK,CYAN,ORANGE,PURPLE,WHITE,LIME --seed 328 --rings 7 --theme 198 --palette sunset --hook "WHICH COLOR WINS?"`
- 018 2026-12-16 18:00 PKT short 33s: `python3 pp.py --cut short --rings 6 --seeds 649 --theme 205 --palette gold --hook "WHICH BALL GETS THERE?"`
- 019 2026-12-17 00:00 PKT short 30s: `python3 pp.py --goal star --cut short --rings 6 --seeds 578 --theme 212 --palette mint --hook "CAN IT REACH THE STAR?"`
- 020 2026-12-17 06:00 PKT long 64s: `python3 battle.py --names USA,UK,CAN,AUS,GER,BRA,JPN,FRA --seeds 374,343,48 --rings 5,6,7 --theme 219 --palette ocean --hook "WHICH COUNTRY MAKES IT?"`
- 021 2026-12-17 06:00 PKT short 34s: `python3 battle.py --names USA,UK,CAN,AUS,JPN,BRA,MEX,GER --seed 215 --rings 7 --theme 226 --palette ice --hook "PICK YOUR COUNTRY!"`
- 022 2026-12-17 18:00 PKT short 33s: `python3 battle.py --colors --names BLUE,GREEN,PINK,CYAN,ORANGE,PURPLE,WHITE,LIME --seed 444 --rings 7 --theme 233 --palette ocean --hook "PICK YOUR COLOR NOW"`
- 023 2026-12-18 00:00 PKT short 31s: `python3 pp.py --cut short --rings 6 --seeds 30 --theme 240 --palette sakura --hook "GUESS THE LUCKY BALL"`
- 024 2026-12-18 06:00 PKT long 63s: `python3 pp.py --goal star --cut long --long-rings 4,5,6 --seeds 32,419,742 --theme 247 --palette ocean --hook "WHICH BALL WINS THE STAR?"`
- 025 2026-12-18 06:00 PKT short 29s: `python3 pp.py --goal star --cut short --rings 7 --seeds 216 --theme 254 --palette gold --hook "WHO WINS CHRISTMAS?"`
- 026 2026-12-18 18:00 PKT short 32s: `python3 battle.py --names USA,UK,CAN,AUS,GER,BRA,MEX,FRA --seed 436 --rings 7 --theme 261 --palette ocean --hook "WHICH FLAG WINS?"`
- 027 2026-12-19 00:00 PKT short 34s: `python3 battle.py --colors --names BLUE,GREEN,PINK,CYAN,ORANGE,PURPLE,WHITE,LIME --seed 181 --rings 7 --theme 268 --palette rainbow --hook "GUESS THE WINNING COLOR"`
