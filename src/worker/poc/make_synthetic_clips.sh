#!/bin/sh
# Generates the nine synthetic smoke-test clips with the macOS voices Milena (ru) and Aru (kk).
# These clips are synthetic speech, not real sales calls. They only check that the
# pipeline runs end to end. Real measurements use the team recordings (manifest_team.csv).
set -e
cd "$(dirname "$0")"
mkdir -p clips
python3 - <<'EOF' > clips/_lines.tsv
import csv
for r in csv.DictReader(open("manifest_synthetic.csv", encoding="utf-8")):
    voice = "Milena" if r["language"] == "ru" else "Aru"
    print(f'{r["clip_id"]}\t{voice}\t{r["reference"]}')
EOF
while IFS="$(printf '\t')" read -r clip voice text; do
  say -v "$voice" --file-format=WAVE --data-format=LEI16@16000 -o "clips/$clip.wav" "$text"
  echo "created clips/$clip.wav"
done < clips/_lines.tsv
rm clips/_lines.tsv
