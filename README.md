# IPTV Europe & Americas — automatic playlist + EPG

This repository builds and publishes one combined M3U playlist for Europe,
North America and South America, plus an XMLTV programme guide.

## What it publishes

After the first successful GitHub Actions run, GitHub Pages publishes:

- `playlist.m3u` — country and genre groups, plus a separate flat `All Channels` group.
- `guide.xml` — XMLTV EPG.
- `guide.xml.gz` — compressed XMLTV EPG.

The playlist deliberately retains repeated stream URLs and source rows. A stream
may appear in more than one genre group, and every original playlist row is
also repeated in the flat `All Channels` group.

## EPG coverage and seven-day window

The workflow checks the current `iptv-org/epg` repository for its supported
`*.channels.xml` mappings, then keeps mappings whose `xmltv_id` matches a
`tvg-id` in this playlist. It runs the upstream EPG grabber with `--days=7`.

**Seven days is the requested maximum window, not a guarantee.** The actual
schedule depends on each broadcaster/EPG source. Channels with no matching
supported guide source will still be in the playlist but will have no EPG data.
The workflow logs how many playlist IDs have a guide mapping.

## Create your free hosted playlist

1. Create a **public** GitHub repository, for example `iptv-europe-americas`.
2. Upload all files and folders from this project to the repository's root.
3. In GitHub, open **Settings → Pages**.
4. Under **Build and deployment → Source**, choose **GitHub Actions**.
5. Open **Actions → Build IPTV playlist and EPG → Run workflow**.
6. Wait for the workflow to finish successfully. It also runs daily at 02:30 UTC.

Public repositories are recommended because GitHub Pages is available for free
public repositories. The playlist and guide URLs will be public.

## Your URLs

Replace `YOUR_GITHUB_USERNAME` with your GitHub username and
`YOUR_REPOSITORY` with the repository name:

```text
https://YOUR_GITHUB_USERNAME.github.io/YOUR_REPOSITORY/playlist.m3u
https://YOUR_GITHUB_USERNAME.github.io/YOUR_REPOSITORY/guide.xml
https://YOUR_GITHUB_USERNAME.github.io/YOUR_REPOSITORY/guide.xml.gz
```

Use the first URL as the M3U playlist in IPTV Smarters Pro. Add the second URL
as the EPG/XMLTV URL. If your Smarters version supports compressed XMLTV, you
can try the `.gz` URL instead.

## Updating

The GitHub Actions workflow rebuilds the playlist and guide every day. You can
also run it manually from the Actions tab. Both devices should use the same
stable URLs; you do not need to re-import a local M3U file after each update.

## Important notes

- This uses publicly listed IPTV-org streams and EPG sources; it does not provide
  paid subscriptions or guarantee that any stream is online or available in
  every country.
- EPG matching depends on exact channel IDs (`tvg-id` / XMLTV `xmltv_id`).
- A supported EPG mapping does not guarantee that the source will return data
  on every run.
- GitHub scheduled workflows can start later than their requested cron time.
- The workflow clones the current `iptv-org/epg` default branch, so its source
  mappings and dependencies may change over time.
