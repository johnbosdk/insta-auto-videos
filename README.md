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
2. Meta for Developers: create an app with the **Instagram** product
   ("API setup with Instagram login"). Add your Instagram account and
   generate an access token with the `instagram_business_basic`,
   `instagram_business_content_publish` and `instagram_business_manage_insights` permissions.
3. GitHub: in this repository go to **Settings → Secrets and variables → Actions → New repository secret**.
   Name it `IG_ACCESS_TOKEN` and paste the token as the value. You never need to change it again.
4. Set `"instagram_connected": true` in `config.json`. Until then nothing is written or posted.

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
