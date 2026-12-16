# insta-auto-videos

A free, automatic system for daily informational Instagram Reels.

- **Every morning**, a scheduled Claude task follows [`WRITER.md`](WRITER.md).
  It finds today's trending topics, researches them and writes the day's
  scripts into `queue/`.
- **Every hour**, GitHub Actions ([`post.yml`](.github/workflows/post.yml))
  checks for a script whose time has come. It makes the video (AI voice,
  captions, graphics and generated music) and posts it through Instagram's
  official API.
- **Every day**, [`insights.yml`](.github/workflows/insights.yml) collects
  views, reach and watch time into `stats/summary.json`, which the writer
  uses to adjust topics, language, posting times and how many videos to post.
  This job also keeps the Instagram token renewed.

It costs nothing: GitHub Actions is free for public repositories, the voice
model (Kokoro) is open source, and the music is generated, so there are no
licences to worry about.

## One-time setup

1. Instagram: use a **Creator** or **Business** account.
2. Meta for Developers (new apps use **Unified login**): create an app with the
   "Manage messaging & content on Instagram" use case, linked to your business portfolio.
   Add the permissions `instagram_basic`, `instagram_content_publish` and `instagram_manage_insights`,
   create a Facebook Login for Business configuration (system-user token, never expires,
   Instagram account required, those three permissions), add your Instagram account as an
   **Instagram Tester** and accept the invite, then in **API setup with Unified login → Generate
   access tokens → Add account** create the token. (Older apps with an `IG...` Instagram-login token
   work too; the code detects which kind it has.)
3. GitHub: in this repository go to **Settings → Secrets and variables → Actions → New repository secret**.
   Name it `IG_ACCESS_TOKEN` and paste the token as the value. You never need to change it again.
4. Set `"instagram_connected": true` in `config.json`. Until then nothing is written or posted.

## Voices and music (free tools)

Each video uses one voice; videos take turns through `voice.rotation` in `pipeline/tts.py`
(Amazon Polly Arjun, three free Chatterbox voices by Resemble AI, MIT, and Kokoro). Svara-TTS
(`pipeline/venv_voice.py`) was tried and taken out: it misspoke words in a real video. When the
listen-back check hears unclear words, voices that vary per take (Chatterbox) re-record that scene up to
3 times and keep the clearest take. A voice that isn't
set up is skipped, and if a voice fails part-way the whole video is redone with the next one. Set
`"voice": "polly"` (or another name) in a script to force one. Compare voices with the "Free voice lab"
workflow (results on the `voice-lab` branch).

Background music is the mild generated beat, quiet under the voice. The full-song library in
`assets/music/` (made with ACE-Step 1.5, MIT, by the "Free music lab" workflow) is switched off because
it sounded too loud over the voice; `"music_library": true` in `config.json` turns it back on.

## Backup writer (no Claude needed)

Claude writes the day's scripts at 06:38 IST. If no scripts for today are in `queue/` by 07:50 IST
(for example because the Claude subscription ended), `.github/workflows/backup-writer.yml` writes
them with Google's free Gemini API: topics from Google Trends and Wikipedia's most-read list, facts
only from the Wikipedia article, visuals from the ready-made 3D worlds in `pipeline/backup_templates.py`
plus up to three free-licence photos of the subject itself, picked while writing (the Wikipedia
article's own main picture first, every photo licence-checked on Wikimedia Commons, a different one
per scene). It never writes the day's scripts before 07:30 IST, even if a delayed timer starts it
early, so Claude's writer always goes first. It needs one repository secret, `GEMINI_WRITER_KEY` (a free key from
aistudio.google.com). Do not name it `GEMINI_API_KEY`: that name switches the video voice to Gemini.
Switch it off with `"backup_writer": {"enabled": false}` in `config.json`. Test it any time from the
Actions tab ("Backup script writer", Run workflow, dry run on).

## Controls

| What | How |
|---|---|
| Pause everything | set `"paused": true` in `config.json` |
| Videos per day | `ramp` in `config.json` (the writer steps up 3 → 5 → 7 → 10 while the account looks healthy) |
| Hard daily limit | `max_posts_per_day` (never above 10) |
| Test without posting | Actions → *Post due videos* → Run workflow → tick *Render only* |

## Folders

- `queue/` — scripts waiting to be posted
- `posted/` — what was posted, with the Instagram link
- `failed/` — scripts that were rejected or failed 3 times, with the reason
- `stats/` — daily numbers and follower history
- `state/` — the encrypted renewed token (unreadable without your secret)
- `samples/` — example scripts

## Run locally

```bash
pip install -r requirements.txt && python pipeline/get_models.py
python pipeline/render.py samples/sample-en.json      # -> out/sample-en-plane-windows.mp4
```

## Copyright and licences

Everything in each video is either made by this project or used under a licence that allows it:

| Part | Source | Licence |
|---|---|---|
| Script, captions, on-screen text | written fresh for every video | original |
| Voice | Kokoro AI voice model | Apache-2.0 |
| Music and sound effects | generated in code (`pipeline/render.py`), no recordings | original |
| Fonts | Archivo Black, Poppins, Noto Sans Devanagari | SIL Open Font License |
| Emoji | Noto Color Emoji | SIL Open Font License |
| Photos | Wikimedia Commons | CC0, public domain or CC BY only |

**Photo safety checks** (`pipeline/images.py`). A photo is rejected if:
- its licence is share-alike, GFDL, non-commercial or no-derivatives,
- the file page lists extra restrictions (trademark, personality rights),
- it was uploaded less than 30 days ago,
- its name suggests a logo, poster, screenshot, cover, film still, cartoon or artwork.

Each posted video gets a credits page in `credits/` (title, author, source, licence link,
changes made), and the caption links to it.

## Timer (AWS)

GitHub often skips scheduled runs, so an AWS Lambda function (`pipeline/aws_timer.py`, CloudFormation stack `insta-post-timer`) starts the workflows on time through EventBridge Scheduler. It needs a fine-grained GitHub key (Actions: read and write, this repository only) saved in AWS Systems Manager Parameter Store as `/insta-auto-videos/github-token`. Free within AWS free usage.
