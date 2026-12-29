#!/bin/bash
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
flags=(-Isrc -O3 -DNDEBUG -msimd128)
for f in src/*.c;do
 emcc "${flags[@]}" -std=gnu11 -c "$f" -o "$d/$(basename "$f").o"
done
em++ "${flags[@]}" -std=c++17 src/whisper.cpp bridge.cpp "$d"/*.o -sENVIRONMENT=worker -sMODULARIZE=1 -sEXPORT_NAME=WhisperCore -sALLOW_MEMORY_GROWTH=1 -sFILESYSTEM=0 -sEXPORTED_FUNCTIONS='["_malloc","_free"]' -sEXPORTED_RUNTIME_METHODS='["UTF8ToString"]' -sSTACK_SIZE=8388608 -sSINGLE_FILE=1 -o ../ui/whisper.js
