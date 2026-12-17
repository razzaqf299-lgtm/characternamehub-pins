# Daily Pinterest pin run — characternamehub.com

Each daily run makes **6 pins** for 6 different tool pages (5 per day until 2026-12-08; Hamza raised it to 6 from 2026-12-09) and publishes them through
**Pinterest RSS auto-publish** (Metricool's free plan stops at 20 pins/month, so it is no longer used). The first campaign ran Nov 17 – Dec 16, 2026 (154 pins). Hamza extended it by **30 days** (Dec 17, 2026 – Jan 15, 2027, UTC run dates, 6 pins a day), so it now ends at **334 pins** (154 + 6 × 30).

Never pin test designs.

**Unique URLs first, then weekly repeats (Hamza's rule since 2026-12-17):**
1. Pin every never-pinned URL in `queue.txt` (queue order) before any repeat.
2. Only when the queue has **no never-pinned URL left** may an already-pinned URL be pinned again, and
   **at most once a week**: its most recent pin must be at least 7 days before today. Repeats are taken in
   queue (demand) order among the URLs that are eligible.
3. URLs in `state/skip.txt` are never pinned. A URL never appears twice in one day.
`check_urls.py` enforces this at two points (steps 2 and 11). If it prints "URL RULE BROKEN", drop that
URL, take the next one from `python3 check_urls.py --pick`, and never override the check.

## 0. Setup
```bash
git clone --depth 1 https://github.com/razzaqf299-lgtm/characternamehub-pins pins && cd pins
npm install --silent            # jsdom for extract.js
pip install pillow --break-system-packages -q 2>/dev/null || true
export CF_ACCOUNT=...  CF_TOKEN=...   # from the scheduled task's instructions
```
Publishing: each Pinterest board has an RSS feed `feeds/<slug>.xml` in this repo (map in `feeds/boards.json`).
Hamza's site serves them at `https://characternamehub.com/pin-feeds/<slug>.xml` (WPCode snippet in
`wordpress/`), and Pinterest Settings > Auto-publish turns every new feed item into a Pin within ~24 hours.

## 1. Check the campaign
Read `state/log.json` (a list of posted pins). Stop and report "campaign finished" if it already has
334 entries or today's UTC date is after 2027-01-15 (if fewer than 6 slots remain below 334, make only that many). Skip any URL listed in `state/skip.txt`.

## 2. Pick 6 URLs
Run `python3 check_urls.py --pick 6`. It prints the day's 6 URLs by the rule above: never-pinned queue
URLs first (in queue order), and only when those run out, weekly repeats (marked `# REPEAT`). "Already
pinned" means any URL in `state/log.json`, any `<link>` in `feeds/*.xml` or any `Link` in `csv/*.csv`
(compared lowercased, no trailing slash, ignoring the `/fantasy-character-names/` prefix); `state/skip.txt`
URLs are never pinned. Then run `python3 check_urls.py URL1 ... URL6`; it must print OK.
If a page fails (404, or it redirects to a page that is already pinned), add it to `state/skip.txt` and pick
again. If even repeats cannot fill 6 slots, make fewer and report it.

**Repeat pins** (only after the never-pinned URLs run out) must be a fresh pin, never the old image: a new
painting with a different scene or pose, a different adjective in the title and a rewritten description.
Log them with `"repeat": true` and mention them in the report.

**Pinterest demand comes first (Hamza's rule since 2026-12-06).** `queue.txt` is ordered by expected
Pinterest demand, so taking URLs in queue order already prioritizes it. Top: fantasy aesthetics,
writers' OC and title tools, D&D races and classes, and the big Pinterest fandoms (fairy, mermaid, angel/demon,
Hazbin Hotel, Harry Potter, Warrior Cats, Wings of Fire, anime, Pokemon, cozy games). Plus the near-empty
Pokemon and Dragon boards. Middle: the other tools. Bottom: shooters, esports, mobile-game clans, gamertags and
usernames, which have little Pinterest audience. Never skip down the queue for variety, and when a new tool
is added to `queue.txt`, insert it at the place its Pinterest demand deserves (not at the end).

**Christmas elf focus (Hamza's rule since 2026-12-09).** Elf pins have good demand and low competition
before Christmas, so every never-pinned elf tool (high elf, moon elf, Sindarin, blood elf, Bosmer…) sits at
the top of `queue.txt` and goes out first. If a new elf page appears on the site (check the sitemap at
`https://characternamehub.com/sitemap_index.xml` for "elf"/"elven" URLs not yet in the queue, log, skip list,
feeds or CSVs), insert it at the top too. Never-pinned URLs still come first: an elf URL that was already pinned only
comes back under the weekly-repeat rule, and when the unused elf tools run out, continue in normal queue order. For elf
paintings, prefer a wintry setting (snowy forest, frost, warm lantern light) so the pins feel seasonal, while
keeping the elf itself instantly recognizable (pointed ears, elven clothing).

**Redirects:** some old URLs 301-redirect to a different page (e.g. `haif-elf` → `half-elf`). A redirect
target of an already-pinned URL counts as already pinned; add it to `state/skip.txt`.

## 3. Prepare each tool
```bash
python3 prep.py URL state/data/SLUG.json
```
Gives the H1, `number` (stated number on the page, else the rounded count of unique names the
generator really produces, else 500+), and 12 male / 12 female names when the tool splits by gender.
Numbers never use commas (1800+, not 1,800+).

### List-pin names (Hamza's rule since 2026-12-17)
Hamza's audit found list pins with robotic names (Tiller Miller, Dice Venom / Jazz Venom / Ruby Venom,
Vajros / Vajren / Vajrah). The 12 + 12 names in `state/data/SLUG.json` are a random sample and must NOT
go on a pin as they are. For the day's list pin:
```bash
node extract.js pages/SLUG.html 250 > work/SLUG.pool.json     # many real names from the generator
python3 name_check.py --pick work/SLUG.pool.json --out work/SLUG.names.json
```
Then read the 24 names yourself and swap anything that still looks machine-made: a plain English word
or two glued together (Voltwire, Sanction), a pun on a phrase (Poppy Fields), technique or place names
mixed into a person list, or a name that doesn't fit the tool's world. Swap only for other names from
the same pool, keep names to 16 characters or less so the columns stay readable, and run
`python3 name_check.py --spec work/SLUG.spec.json` on the compose spec; it must print OK. If `--pick`
reports that the pool is too small (stem-built generators like Klingon or Draenei), put
`"name_check": {"cross": false, "titles": [...]}` in the spec as its doc explains. Use the big-number
heading (`"split_heading": true`) on list pins.

## 4. Choose the layout: 5 text overlays + 1 name list per day (Hamza's rule since 2026-12-09)
Hamza's outbound clicks come mostly from the **text overlay** design (`character` layout), so every
day has **exactly 1 `list` pin and 5 `character` pins**. Do not decide by tool type alone.
- **character (text overlay), 5 per day.** A painting of the subject, instantly recognizable at
  first glance, with the big glowing number, NAMES heading and WITH MEANINGS line. For people, races
  and classes (elf, fairy, witch, paladin…), paint one full-body character of that kind. For creatures,
  paint the creature. For places and groups (kingdom, city, guild, gang, ship, planet), paint the place
  or the group. For title or username tools, paint a fitting scene. Franchise tools follow the rule in
  step 5: an original figure or scene that evokes the genre, never the copyrighted characters.
- **list (Male and Female name columns), exactly 1 per day.** Pick it from the day's tools that have
  real male/female names (`has_gender_split` true). Prefer the one whose names are its main appeal and
  whose subject is hardest to paint well. A franchise tool (Harry Potter, Hazbin Hotel, anime, a game
  race) is ideal, because its characters cannot be painted anyway. The background is a painted scene of
  that world with no people in it.
- If none of the day's 6 tools has a gender split, make all 6 text overlays and say so in the report.
  Never swap in another URL just to get a list pin.

## 5. Generate the painting (free tier: FLUX.2 klein 9B)
```bash
python3 gen.py @cf/black-forest-labs/flux-2-klein-9b work/SLUG.jpg "PROMPT" 864 1536
```
If the daily free allocation is used up (HTTP 429), fall back to `@cf/black-forest-labs/flux-2-klein-4b`.
Prompt rules:
- Start with the subject, described so it is **recognizable at first glance** (signature features:
  ears, skin, horns, wings, weapons, outfit), **full body** for characters/creatures, face clearly lit.
- Add the setting, lighting and mood that fit the lore.
- Composition: subject in the middle and lower two-thirds; **top third darker and uncluttered** for the title.
  For list backgrounds: no people, even and darker lighting, no bright center hotspot.
- End with the style block: *Masterful realistic classical oil painting on canvas, fantasy realism like
  the great fantasy oil painters: lifelike anatomy and textures, dramatic chiaroscuro lighting, rich deep
  colors, visible brushstrokes, impasto and canvas texture. Not cartoon, not anime, not 3D render, not
  digital illustration, no text, no letters.*
Look at the image (downscale and Read it). Regenerate once if the subject is not recognizable, is cut
off, has extra limbs/garbled anatomy, or contains text.

**Franchise tools (Pokemon, Star Wars, anime, games…):** never paint copyrighted characters, creatures,
logos or exact costumes. Paint an original scene that evokes the genre instead (a cozy hometown for a
Pokemon town tool, an original robot for a mech tool, a generic hooded figure for a space-knight tool).

## 6. Compose the pin (1080×1920)
Write a spec JSON and run `python3 compose.py spec.json`:
```json
{"layout":"character","image":"work/SLUG.jpg","out":"pins/DATE/SLUG.png","number":"1400+",
 "subject":"Dragon","noun":"Names","accent":"#FFD9A8","glow":"#B3400F"}
{"layout":"list","image":"work/SLUG.jpg","out":"pins/DATE/SLUG.png","number":"2300+",
 "subject":"Dark Elf","accent":"#D9C8FF","male":[12 names],"female":[12 names]}
```
- `subject` = short creature/tool name from the H1 (e.g. "Dark Elf", "Fantasy Kingdom").
  `noun` defaults to "Names"; use "Titles", "Techniques" etc. only when that is what the tool makes.
- Heading colors must suit the painting (`accent` = heading color, `glow` = glow color for character layout).
- Look at the result (downscale and Read it): text readable, heading not covering the face, names fit,
  and every name on a list pin reads like a real name (see "List-pin names" in step 3).

## 7. Upload
Copy the PNG to `pins/DATE/SLUG.png` in this repo, commit and push. The public link is
`https://raw.githubusercontent.com/razzaqf299-lgtm/characternamehub-pins/main/pins/DATE/SLUG.png`
— check it returns HTTP 200 before scheduling.

## 8. Pick the feed (board)
Read `feeds/boards.json` and choose the ONE feed whose `use_for` best fits the tool. Only these 6 feeds
are connected in Pinterest; never invent a new feed slug. Never put an unrelated tool on a topic feed
(e.g. Jedi or titles are NOT dragon names; Dragon Age is a game -> `game-anime-names`).

**CSV board for elf tools:** in the bulk-upload CSV, elf tools go on Hamza's existing **Elf Name Ideas** board
(Bosmer and other wood-elf tools on **Wood Elf Names**). Those boards have no feed, so record the item in the
`fantasy-character-names` feed and log `board` as the CSV board name.

**Every feed must contain at least one item** (Pinterest will not connect an empty feed). Before picking
the day's URLs, check each feed in `feeds/boards.json`; for every feed with 0 items, pick the first unused
queue URL that fits it and make that pin too, even if the day then has more than 6 pins (max 7).

## 9. Title and description
- **Title:** `NUMBER ADJECTIVE SUBJECT Names With Meanings` — e.g. *2300+ Mysterious Dark Elf Names
  With Meanings*. Adjective fits the lore. Never use the words "name generator".
- **Description:** 1–2 short sentences (~150–220 characters), inspiring, saying what names they will
  get, the key features (filters, meanings, pronunciation…) and what to do (pick options, tap Generate).

## 10. Publish via the feed
```bash
python3 feeds.py add FEED_SLUG --title "TITLE" --desc "DESCRIPTION" --link TOOL_URL --image RAW_IMAGE_URL
```
Then commit and push (the image, the feed file, and the log together). Pinterest picks up new items
within ~24 hours and publishes them on the feed's board, oldest first. Do not use Metricool any more.

## Replacing a pin (re-made pins)
When Hamza asks for a pin to be re-made (e.g. after an audit), make a fresh pin for the same URL
(new painting, new title adjective, rewritten description), save it as `pins/DATE/SLUG-v2.png`, put it
in `csv/replacements/DATE.csv` (not in `csv/`, so it is not counted as a new campaign pin) and record it
in `state/replacements.json` with the title and image of the pin it replaces. `check_urls.py` counts
replacement dates for the weekly-repeat rule. Tell Hamza which old pins to delete on Pinterest.

## 11. Log and report
Before committing a bulk-upload CSV, run `python3 check_urls.py --csv csv/DATE.csv`. It must print OK,
meaning every link is either never pinned before or a weekly repeat allowed by the rule above.
Append to `state/log.json`: {date, url, slug, layout, number, title, board, feed, image_url, route: "rss"}.
Commit and push. Check that `https://characternamehub.com/pin-feeds/FEED_SLUG.xml` returns HTTP 200 and
contains the new item (if it returns 404, the WPCode snippet is not active yet — the items are still saved
in the repo and will publish once it is). Then send a short report: the 6 titles, boards, and any problems
(generator failures, fallback model, feed URL not reachable).
