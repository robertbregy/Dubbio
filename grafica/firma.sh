#!/bin/sh
# Le sorgenti senza firma restano qui. Il sito distribuisce solo le copie firmate.
set -eu
cd "$(dirname "$0")"
for file in battuta-*.jpg
do
    magick "$file" firma.png -gravity southeast -geometry +12+12 -compose over -composite \
        -strip -sampling-factor 4:4:4 -quality 94 -interlace Plane "../dist/media/$file"
done
