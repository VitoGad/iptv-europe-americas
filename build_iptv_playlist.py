#!/usr/bin/env python3
"""Build a combined IPTV-org M3U grouped by region, country and genre.

The country/genre section uses group-title values like:
  Europe | Italy | News
  Europe | Italy | Sports

A second "All Channels" section repeats each source entry once in one flat
searchable group. No source entries or repeated URLs are deduplicated. If a
channel has multiple genres, its country-section entry appears in each genre;
the flat All Channels section contains one copy per original source entry.
"""
from urllib.request import Request, urlopen
from pathlib import Path
import json
import re
import time

API_BASE = "https://iptv-org.github.io/api/"
PLAYLIST_BASE = "https://iptv-org.github.io/iptv/countries/"
REGION_CODES = [("Europe", "EUR"), ("North America", "NORAM"), ("South America", "SOUTHAM")]
OUT = Path(__file__).resolve().parent.parent / "public" / "playlist.m3u"
USER_AGENT = "Mozilla/5.0 (compatible; IPTV-Playlist-Builder/3.0)"


def download(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=90) as response:
        return response.read().decode("utf-8-sig", errors="replace")


def parse_playlist(text):
    metadata, extra_tags = None, []
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("#EXTINF:"):
            metadata, extra_tags = line, []
        elif metadata and line.startswith("#"):
            extra_tags.append(line)
        elif metadata and line and not line.startswith("#"):
            yield metadata, list(extra_tags), line
            metadata, extra_tags = None, []


def attr(extinf, name):
    match = re.search(r'\b' + re.escape(name) + r'="([^"]*)"', extinf, re.IGNORECASE)
    return match.group(1) if match else ""


def set_group_title(extinf, group):
    escaped = group.replace('"', "'")
    if re.search(r'\bgroup-title="[^"]*"', extinf, re.IGNORECASE):
        return re.sub(
            r'\bgroup-title="[^"]*"',
            lambda _: f'group-title="{escaped}"',
            extinf,
            count=1,
            flags=re.IGNORECASE,
        )
    comma = extinf.find(",")
    return extinf[:comma] + f' group-title="{escaped}"' + extinf[comma:] if comma >= 0 else extinf


def main():
    print("Downloading IPTV-org metadata (countries, regions, channels and categories)...")
    try:
        countries = json.loads(download(API_BASE + "countries.json"))
        regions = json.loads(download(API_BASE + "regions.json"))
        channels = json.loads(download(API_BASE + "channels.json"))
        categories = json.loads(download(API_BASE + "categories.json"))
    except Exception as exc:
        raise SystemExit(f"Could not download IPTV-org metadata: {exc}")

    country_by_code = {item["code"]: item for item in countries}
    region_by_code = {item["code"].upper(): item for item in regions}
    channel_by_id = {item["id"]: item for item in channels}
    category_name = {item["id"]: item["name"] for item in categories}

    selected_countries, seen = [], set()
    for region_label, region_code in REGION_CODES:
        region = region_by_code.get(region_code)
        if not region:
            print(f"WARNING: Region {region_code} not found")
            continue
        for code in region.get("countries", []):
            country = country_by_code.get(code)
            if country and code not in seen:
                selected_countries.append((region_label, country))
                seen.add(code)

    if not selected_countries:
        raise SystemExit("No countries found for the selected regions.")

    # Country/genre entries may expand one source row into several genre groups.
    genre_entries = []
    # Flat section keeps exactly one row for every source row fetched per country.
    flat_entries = []
    for index, (region_label, country) in enumerate(selected_countries, 1):
        country_name = country["name"]
        country_code = country["code"].lower()
        print(f"[{index}/{len(selected_countries)}] Downloading {country_name} ({country_code})...")
        try:
            source = download(PLAYLIST_BASE + country_code + ".m3u")
        except Exception as exc:
            print(f"  WARNING: Skipping {country_name}: {exc}")
            continue

        source_count = 0
        for metadata, tags, stream_url in parse_playlist(source):
            source_count += 1
            flat_entries.append((set_group_title(metadata, "All Channels"), tags, stream_url))

            channel_id = attr(metadata, "tvg-id")
            channel = channel_by_id.get(channel_id, {})
            genre_ids = channel.get("categories") or []
            genres = sorted({category_name.get(g, g.replace("_", " ").title()) for g in genre_ids if g})
            if not genres:
                genres = ["Other"]

            # Preserve multi-category membership: same stream can appear in
            # more than one genre group. No URL-based or row-based deduplication.
            for genre in genres:
                group = f"{region_label} | {country_name} | {genre}"
                genre_entries.append((set_group_title(metadata, group), tags, stream_url))

        print(f"  Source entries: {source_count}")
        time.sleep(0.05)

    if not flat_entries:
        raise SystemExit("No channels downloaded; no output file created.")

    with OUT.open("w", encoding="utf-8", newline="\n") as output:
        output.write("#EXTM3U\n")
        for group_entries in (genre_entries, flat_entries):
            for metadata, tags, stream_url in group_entries:
                output.write(metadata + "\n")
                for tag in tags:
                    output.write(tag + "\n")
                output.write(stream_url + "\n")

    print("\nPlaylist created:", OUT)
    print("Countries included:", len(selected_countries))
    print("Country/genre entries:", len(genre_entries))
    print("All Channels entries:", len(flat_entries))
    print("Total M3U entries:", len(genre_entries) + len(flat_entries))
    print("Duplicate source rows/URLs removed: 0")
    print("Note: EPG is separate; keep tvg-id values intact and add an XMLTV source in Smarters.")


if __name__ == "__main__":
    main()
