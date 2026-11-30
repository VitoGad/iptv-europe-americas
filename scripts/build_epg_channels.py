#!/usr/bin/env python3
"""Build an iptv-org EPG map only for selected countries in the generated M3U.

Country membership is read from the country/genre group-title values, e.g.
'Italy | News'. The flat 'All Channels' group is deliberately ignored
because it does not retain country information. EPG source mappings are then
matched by exact tvg-id / xmltv_id as required by iptv-org/epg.
"""
from pathlib import Path
import argparse
import re
import xml.etree.ElementTree as ET


def get_playlist_ids(path: Path, countries: set[str]) -> set[str]:
    ids = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("#EXTINF:"):
            continue
        group_match = re.search(r'\bgroup-title="([^"]*)"', line, re.I)
        id_match = re.search(r'\btvg-id="([^"]*)"', line, re.I)
        if not group_match or not id_match:
            continue
        group_parts = [part.strip().casefold() for part in group_match.group(1).split("|")]
        # New country/genre groups put the country first (e.g. Italy | News).
        # Also accept the previous region/country/genre format for compatibility.
        # The separate All Channels group is ignored.
        if group_parts and (group_parts[0] in countries or
                            (len(group_parts) >= 2 and group_parts[1] in countries)):
            channel_id = id_match.group(1).strip()
            if channel_id:
                ids.add(channel_id)
    return ids


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--playlist", required=True)
    parser.add_argument("--epg-repo", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--countries", nargs="+", default=["Italy", "Brazil"],
        help="Country names to include in EPG mapping (default: Italy Brazil)",
    )
    args = parser.parse_args()

    playlist = Path(args.playlist)
    epg_repo = Path(args.epg_repo)
    output = Path(args.output)
    selected_countries = {country.strip().casefold() for country in args.countries}
    playlist_ids = get_playlist_ids(playlist, selected_countries)
    if not playlist_ids:
        raise SystemExit(
            "No tvg-id values found in the selected country groups: "
            + ", ".join(args.countries)
        )

    mapping_files = list((epg_repo / "sites").rglob("*.channels.xml"))
    if not mapping_files:
        raise SystemExit("No *.channels.xml mapping files found in the EPG checkout.")

    root = ET.Element("channels")
    seen = set()
    matched_ids = set()
    count = 0

    for mapping_file in mapping_files:
        try:
            doc = ET.parse(mapping_file)
        except ET.ParseError:
            print(f"WARNING: Invalid XML skipped: {mapping_file}")
            continue

        for channel in doc.getroot().iter("channel"):
            xmltv_id = (channel.get("xmltv_id") or "").strip()
            if not xmltv_id or xmltv_id not in playlist_ids:
                continue

            # Keep separate provider/site mappings, but avoid exact repeats.
            key = (channel.get("site"), channel.get("site_id"),
                   channel.get("xmltv_id"), channel.get("lang"),
                   channel.get("feed"))
            if key in seen:
                continue
            seen.add(key)

            copied = ET.SubElement(root, "channel", dict(channel.attrib))
            copied.text = channel.text
            for child in list(channel):
                copied.append(child)
            matched_ids.add(xmltv_id)
            count += 1

    if count == 0:
        raise SystemExit(
            "No EPG mappings matched playlist tvg-id values for the selected countries. "
            "Check the playlist IDs and current iptv-org EPG channel maps."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)

    print("EPG countries:", ", ".join(args.countries))
    print(f"Playlist tvg-id values in selected countries: {len(playlist_ids)}")
    print(f"Matched channel IDs with at least one EPG source: {len(matched_ids)}")
    print(f"Distinct EPG source mappings: {count}")
    print(f"IDs without a supported EPG mapping: {len(playlist_ids - matched_ids)}")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
