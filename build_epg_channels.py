#!/usr/bin/env python3
"""Build a custom iptv-org EPG channel map for IDs present in our M3U.

Reads every *.channels.xml mapping in a checkout of iptv-org/epg, then keeps
mappings whose xmltv_id is present as tvg-id in the generated playlist.
Distinct EPG source mappings are retained; exact duplicate mappings are skipped.
"""
from pathlib import Path
from urllib.request import Request, urlopen
import argparse
import re
import xml.etree.ElementTree as ET

UA = "Mozilla/5.0 (compatible; IPTV-EPG-Builder/1.0)"

def get_playlist_ids(path: Path) -> set[str]:
    ids = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("#EXTINF:"):
            m = re.search(r'\btvg-id="([^"]+)"', line, re.I)
            if m and m.group(1).strip():
                ids.add(m.group(1).strip())
    return ids

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--playlist", required=True)
    parser.add_argument("--epg-repo", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    playlist = Path(args.playlist)
    epg_repo = Path(args.epg_repo)
    output = Path(args.output)
    playlist_ids = get_playlist_ids(playlist)
    if not playlist_ids:
        raise SystemExit("No tvg-id values were found in the generated M3U.")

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
            "No EPG mappings matched playlist tvg-id values. "
            "Check the playlist IDs and the current iptv-org EPG channel maps."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)

    print(f"Playlist tvg-id values: {len(playlist_ids)}")
    print(f"Matched channel IDs with at least one EPG source: {len(matched_ids)}")
    print(f"Distinct EPG source mappings: {count}")
    print(f"IDs without a supported EPG mapping: {len(playlist_ids - matched_ids)}")
    print(f"Wrote {output}")

if __name__ == "__main__":
    main()
