---
name: auramaxxing-app
description: Use when changing, extending, debugging or republishing the Auramaxxing 26/27 snowboard crew app (index.html, the claude.ai artifact), or when answering questions about the crew's 2026–27 Indy Pass season plan, aura scoring, GPX logic or the app's data.
---

# Auramaxxing 26/27: app + season plan

A friends league for 5 snowboarders from Framingham, MA, riding the 2026–27 Indy Pass season. One self-contained HTML file (`index.html`) published as a claude.ai artifact. Every change must keep the look, voice, data shape and scoring identical unless the owner explicitly asks to change them.

- Live artifact: https://claude.ai/artifact/PAD7zRAThgF7YamFsMcaYF · slug `b37236c7-9bd2-4172-aee6-e48e889e4f30` · title `Auramaxxing 26/27`
- Repo: `index.html` (the app), `tests/e2e.py` (must pass: owner, friend join, GPX/photo/summary, save collision, view-only friend via entry code, refused save via live relay, help demo), `tests/data/` (Ragged + Pats sample GPX, photo; regenerate with `tests/make_sample_gpx.py ragged|pats`), `skills/auramaxxing-app/SKILL.md` (this file)

## Golden rules
1. **One file, no build step.** HTML + CSS + vanilla JS in `index.html`. No frameworks. Fonts only from Google Fonts (Big Shoulders Display + Inter). No remote images; the artifact CSP blocks them.
2. **Never change scoring, the data shape or the db rules silently.** These are the league's rules. Change them only when the owner asks, and say so in the commit or PR.
3. **Escape everything from shared data.** Use the `esc()` helper for any rider value (name, summary, ids) placed in HTML strings. Photo ids go through `encodeURIComponent`.
4. **Phone first.** Test at 360–390px wide. Tap targets ≥44px, inputs 16px, nothing wider than the screen.
5. **Run `python tests/e2e.py` before publishing.** If you change scoring or DAYS, update the expected numbers in the test in the same change.
6. **Republish to the same slug** (never create a new artifact). The link is already shared with the crew.
7. **The repo never holds the crew's real league data** (names, summaries, photo ids). `index.html` in git carries a placeholder `league-state`. **⚠️ Carry the live league data over on every code publish.** The scores live *inside the page* in `<script type="application/json" id="league-state">`. Before publishing a code change, `read_artifact` the live page, copy its `league-state` JSON into your `index.html`, then publish. Publishing the repo copy as-is would roll back everyone's scores to the repo snapshot.

## Season plan (single source of truth = the Plan tab)
Indy Pass: 2 free days per resort, 25% off a 3rd. Indy Base blackout windows 2026–27: **Dec 19–Jan 3, Jan 16–18, Feb 13–15** (Indy+ has none).

| # | Date | Resort | Drive | Reservation | Base blackout |
|---|---|---|---|---|---|
| 1 | Sun Dec 13 | Ragged Mountain, NH | ~1h45 | Not needed (check in at Guest Services) | Not a holiday |
| 2 | Sun Dec 20 | Waterville Valley, NH | ~2h15 | — | Clear (no Indy blackouts) |
| — | Dec 21–Jan 3 | Holiday blackout, no trips | | | |
| 3 | Sat Jan 9 | Berkshire East, MA | ~1h50 | Required | Clear |
| — | Sat Jan 16 | MLK rest week / rain-out backup | | | |
| 4 | Sat Jan 23 | Pats Peak, NH | ~1h15 | Required | Clear |
| 5 | Sat–Sun Jan 30–31 | Smugglers' Notch, VT (overnight #1, both Indy days) | ~3h45 | Required | Clear |
| 6 | Sat Feb 6 | Cannon, NH | ~2h30 | Encouraged | Not posted |
| — | Feb 13–19 | Presidents' + MA vacation rest week / backup | | | |
| 7 | Sat Feb 20 | Catamount, NY | ~2h30 | Required | Clear |
| 8 | Sat Feb 27 | Magic Mountain, VT | ~2h45 | Required | Not posted |
| 9 | Fri–Sat Mar 5–6 | Loveland, CO (overnight #2, fly BOS→DEN; backup Jay Peak VT Mar 6–7) | fly | — | Not posted |
| 10 | Sat Mar 13 | Black Mountain, NH (finale + awards) | ~2h50 | — | Not posted |

Change log: Dec 13 moved from Pats Peak to Ragged (crew decision), and Pats took Ragged's Jan 23 slot. Backups: Bousquet MA (no blackouts, no reservation), Mohawk CT, Tenney, McIntyre, Dartmouth Skiway NH, West Mountain NY, Bolton Valley VT. Allied (25% off, not free): Gore, Belleayre, Whiteface.
Weather: strong El Niño, so New England is milder and mixed and Colorado is snowier. Swap rules: rain/thaw → snowmaking resorts (Pats, Ragged, Berkshire East, Waterville); 8"+ up north → move Magic/Cannon earlier; below 0°F + wind → Cannon to Waterville/Ragged; ice storm → next rest week.
The Plan tab states decisions only: no version history, no "what changed" notes, no options left open. To change the plan, edit the `#v-plan` markup and keep `DAYS` (below) in sync.

## Scoring (league rules from the owner; all points are "aura")
| Event | Aura |
|---|---|
| Showed up at the resort | +100 |
| Missed a resort day | −100 |
| Green run | +20 each |
| Blue run | +30 each |
| Black ◆ run | +40 each |
| Double black ◆◆ and above | +50 each |
| Stunt captured on camera | +100 each |
| Lift fall | −5 each |
| Lift fall captured on camera | −10 each |

- **GPX overrides manual** for attendance and the 4 run-difficulty counts. With no GPX, manual entries count. Stunts and lift falls are **always manual**. Implemented in `eff(e)` → `dayScore(e)` → `seasonScore(r)`.
- **Aura of the Day:** the highest `dayScore` among riders who went (ties share). The crew buys the winner's chosen drink (beer/coffee/chai) on the next resort day. `dayWinners(id)`.
- Rank titles come from **leaderboard place**, not aura ranges (`RANKS`, `rankOf`): #1 Certified Auramaxxer, #2 Main Character, #3 Aura Farmer, #4 Side Character, #5 NPC. Ties share the higher place (competition ranking: 1,2,2,4). Home shows the aura needed to pass the next rider, or the lead when you're #1.
- Each overnight day is its own resort day → 12 resort days in `DAYS` (d1–d12).

## Snowmaxxing story card (`drawCard` / `openCard`)
- A 1080×1920 PNG drawn on a canvas, sized for Instagram Stories. It shows: header (SNOW**MAXXING** 26/27), the resort in large display type, the date (+ GPX-verified), the day's photo (cover-cropped in a rounded frame, or the drawn mountain scene if there's no photo), corner badges that keep the photo clear (emoji + name bottom-left, `+N AURA` bottom-right), a gold "👑 AURA OF THE DAY" pill for winners, chips for stunts / GPX vertical ft / missed only (**no run counts** on the card, by request), the summary in a pink-barred quote (≤5 lines, ellipsis), the **day leaderboard** (top 5, my row highlighted), and the footer "snowboarding league".
- It opens automatically after **Save summary** (flash `{card:dayId}` survives the save reload). The **✨ Snowmaxxing card** button in the Log opens it any time. "Next photo" cycles through the day's photos.
- Saving goes through the `downloads` capability (`dl.save({filename:"snowmaxxing-<resort>-<date>.png", data: blob})`). In the Claude iOS app that opens the share sheet. Without the capability, the fallback is a long-press on the preview image.
- Photos load from the same origin (`/_blob/<id>`), so the canvas isn't tainted. Fonts are awaited with `document.fonts.load` before drawing.

## GPX logic (`parseGpx`)
- Reads `<trkpt>` lat/lon/ele/time, sorted by time. Elevation is smoothed with a ±3-point moving average.
- Runs are found with 25 m hysteresis (peak → trough). A run counts if it drops ≥40 m.
- Difficulty comes from the steepest sustained pitch over ≥50 m horizontal: <18% green, 18–30% blue, 30–45% black, ≥45% double black.
- Top speed in mph, ignoring >85 mph spikes. Vertical in ft.
- Day match is by local date; location must be within 12 km of the day's resort coordinates. d10/d11 accept Loveland, Jay or Greek Peak coordinates. 03-05 → d10, 03-07 → d11, 03-06 → d11 only if d10 already holds a 03-05 GPX.
- Only the summary is saved, never the file: `gpx:{ok,n:{g,b,k,d},runs,vft,mi,top,date,at}`.

## Data model (stored inside the page)
Why: claude.ai doesn't let people *outside the owner's account* write saved `db` data, so friends' saves were refused. Email invitees with **Can edit** *can* publish new versions of the page, so the league state is embedded in the HTML and every save republishes the page.
```html
<script type="application/json" id="league-state">{"v":1,"riders":{ "<userId>": {...} }}</script>   <!-- '<' written as \u003c -->
```
```js
riders[userId] = {                               // userId = await claude.use("user").id()
  name, emoji, drink: "beer"|"coffee"|"chai", joined, updated,
  prep: { p1:true, ... },                       // ready-to-ride checklist (PREP)
  days: { d1: { st:"went"|"missed", g,b,k,d,s,f,c,   // manual counts (s=stunts, f=lift falls, c=falls on camera)
                gpx:{...}, photos:[{id}], summary } }
}
```
Save flow (`/* ===== save ===== */`):
- `queueSave()` debounces 1.5s and stashes my edit in `sessionStorage` (`auraPending`). `publishNow()` fetches the page's own source (`index.html`, else `location.href`), swaps the JSON in `league-state` (`buildDoc`), and calls `art.publish(html)`. Every open view reloads to the new version.
- After a reload, `resume()` re-applies my stashed edit if the page's copy is older (a `conflict` from someone else's save at the same moment) and republishes, up to 3 tries. Flash messages (welcome, saved) survive the reload via `auraFlash`.
- Joins and saves are **never** shown as successful until the publish goes through. Refusals or failures never lose data: `goPending()` keeps the entry on the phone and switches to pending sync.
- The summary saves on Save, or when the textarea loses focus. It doesn't save per keystroke, because each save reloads the page.
- Modes: `live` (user + artifact capability, `canEdit()` not false), `pending` (signed-in friends whose access can't publish, or whose publish was refused), `local` (opened as a file: offline preview, localStorage `crewLeagueLocal2`).
- **Pending sync (friends without publish rights):** they can still join and log. Their rider is kept in localStorage `auraPendingRider` and marked "⏳ pending sync". It reaches the page by either of two routes:
  1. **Live relay:** a friend broadcasts their rider through `room.presence({aura:{id,r}})`. When the **owner** has the app open at the same time, `room.onPeers` → `absorb()` merges any newer entries and publishes.
  2. **Entry code:** Profile → "Copy my entry code" (`AURA1.` + base64 JSON `{id,r}`). The owner pastes it into the Aura tab → "Commissioner: import entry codes".
  Every incoming rider passes through `clean()` (whitelists fields, clamps numbers, ≤5 photos, ≤600-char summary) before it's merged. Once the page holds a copy at least as new, the friend's pending flag clears on reload.
- Join entry points: the top-right chip (`#gear`), the Home card `#hJoin`, and the Log card `#logJoin`. All three show in `live`, `pending` and `local` modes.
- Scroll position: every save reloads the page, so the scroll position is remembered continuously in sessionStorage (`auraScroll`) and restored after a reload on the same tab (`restoreScroll`, also re-run once the rider loads). Switching tabs still starts at the top.
- Debugging: `window.__aura` is a read-only view of `mode`, `me`, `riderIds`, `pendingMine`, `access` and `saving`.
- No user identity → a random `anon_…` id in localStorage `auraLocalId`. The status line and Profile show access diagnostics (`access`).
- Each client changes only its own rider by convention. Only the owner sees "Remove rider".
- The legacy `db` collection `riders` is unused now (it held NamSnow, which was migrated into the page).

Capability declaration (keep exactly unless asked):
```json
{"artifact":{}, "user":{}, "assets":{"upload":"interact"}, "room":{}, "downloads":true,
 "db":{"rules":[{"path":"riders","read":"view","write":"owner"},{"path":"riders/{self}","read":"view","write":"interact"}]}}
```
The artifact's sharing is **public** (anyone with the link can view). Tool calls that publish or declare need `shared_live:"public"` and `artifact_title:"Auramaxxing 26/27"`. Friends must be invited **by email with Can edit** to save. Photos: ≤5 per day, downscaled client-side to 1600px JPEG, uploaded with `assets.upload`, served at `/_blob/<id>`.

## App structure
Hash routes, one `<section class="view" id="v-…">` each: `#home`, `#plan`, `#log`, `#gpx`, `#league` (nav label "Aura"), `#gear` (profile + checklist), `#help` (how it works + demo day). The bottom nav holds 5 tabs: Home, Plan, Log, GPX, Aura. Help is reached from the `?` button and the Home card. Old `#aura` links redirect to `#league`.
- Log entries unlock at **7:00 AM local** on the day's date (`openAt`, `isOpen`) and stay open after.
- Key constants at the top of the main script: `MAX, SHARE_URL, EMOJI, DRINKS, DAYS, LV, MAN, PREP, TIERS, HYPE_UP, HYPE_DN`.
- Render functions: `renderHome, renderLog, renderLeague, renderGear, renderGpx, renderDemo`. `renderAll()` runs after every data change. `renderLog` skips while the summary textarea has focus.

## Design system (match it exactly)
- Night-mountain theme. Tokens are in `:root`: `--bg #060a14`, `--ink #eef4ff`, `--muted #8d9bb8`, `--ice #5ee7ff` (primary), `--pink #ff4f9a` (accent), `--gold #ffd34d` (winners), `--acc #b49bff` (overnights/demo), `--good #46e08a`, `--bad #ff6b6b`. Trail colours: `--lg` green, `--lb` blue, `--lk` black (white-ish), `--ld` double black (pink).
- Type: `.disp` / h1 / h2 use Big Shoulders Display 800–900 in UPPERCASE. Body is Inter 16px. Big numbers (scores, counts) use the display font.
- Components to reuse instead of inventing: `.card`, `.btn` (`.pink`, `.ghost`), `.pill` (`.good .warn .bad .ice .acc`), `.stat`, `.row` (leaderboard), `.st` + `.ctr` (counter rows), `.seg` (went/missed), `.days` (day chips), `.it` (checklist item), `.recap`, `.trip` (plan schedule), `.empty`, `.toast`, `confetti()`.
- Voice: playful, friend-group, Gen-Z aura slang ("aura secured", "the chairlift humbled you"), but every instruction is clear and literal. Emojis are used sparingly as markers (🏂 📡 📸 👑). Respect `prefers-reduced-motion`.

## Workflow for an editor
1. Read this skill and `index.html`. Make the change in `index.html` only.
2. `python tests/e2e.py` (serves pages over local HTTP; `file://` loses sessionStorage on reload), then also look at the page at 390px (Playwright screenshot) for anything visual.
3. **Merge the live data first:** `read_artifact` the slug, copy the `league-state` JSON block into your `index.html`, then rerun the test. Republish to slug `b37236c7-9bd2-4172-aee6-e48e889e4f30` (`publish_files` with `as: "index.html"`, `base_version` from `get_artifact`, `shared_live:"public"`, `artifact_title:"Auramaxxing 26/27"`). If you add a capability, declare it first (whole declaration, see above), then publish.
4. Commit to the repo with a short message describing the change for the crew.
5. Never wipe or rewrite riders' data. A data migration means editing the embedded `league-state` JSON from the *live* page, never from an old repo copy.
