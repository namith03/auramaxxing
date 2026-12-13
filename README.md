# Auramaxxing 26/27 🏂

The crew's snowboard season app: the locked 2026–27 Indy Pass plan, a 5-rider aura league, Slopes GPX verification, daily photos and summaries for the end-of-season collage.

**Live app:** https://claude.ai/artifact/PAD7zRAThgF7YamFsMcaYF (sign in with claude.ai; ask the owner for access to interact)

## What's here
| Path | What it is |
|---|---|
| `index.html` | The whole app: one self-contained HTML file, no build step |
| `skills/auramaxxing-app/SKILL.md` | Claude skill with the plan, scoring rules, data model, design system and publish workflow. Load it before editing so changes stay consistent. |
| `tests/e2e.py` | Playwright end-to-end check (mocks claude.ai's db/user/assets) |
| `tests/data/` | Sample Pats Peak GPX + sample photo |
| `tests/make_sample_gpx.py` | Regenerates the sample GPX |

## Hack on it
```bash
open index.html                 # runs in "offline preview" (saves to this browser only)
pip install playwright && playwright install chromium
python tests/e2e.py             # must print "e2e OK"
```
The league data lives **inside the page** (`<script id="league-state">`). Each save republishes the page through claude.ai's artifact runtime (`window.claude.use("artifact" | "user" | "assets")`), so saving only works on the published link. Friends whose claude.ai access can't publish still play: their entries wait on their phone (⏳ pending sync) and reach the page when the owner has the app open (live relay), or via an entry code the owner imports.

> ⚠️ **Before publishing a code change, copy the live page's `league-state` JSON into `index.html`.** The repo copy holds only a placeholder league (no real crew data is committed), and publishing it as-is would wipe the crew's scores.

## Changing the app
1. Load the skill (`skills/auramaxxing-app/SKILL.md`) in Claude, or read it yourself.
2. Edit `index.html`, run `python tests/e2e.py`, and check it at phone width.
3. Open a PR. After merge, the owner (or an Editor) merges in the live `league-state`, then republishes `index.html` to the same artifact slug so the crew's link never changes.

League rules (aura): show up +100 · miss −100 · green +20 · blue +30 · black +40 · double black+ +50 · stunt on camera +100 · lift fall −5 · on camera −10. A GPX upload overrides manual attendance and run counts. Day winner gets a beer, coffee or chai on the next trip.
