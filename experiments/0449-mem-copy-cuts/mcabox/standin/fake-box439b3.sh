#!/usr/bin/env bash
# Stand-in for exp 0439's box439b3.sh, for dry_mcachain.sh only. It checks the pins the chain hands over against the
# files, as the real script does, makes two "binaries" that hold the md5 of what they were "built" from, and prints the
# lines the chain reads. The two lines below are the real script's, so that fixbox448c.py changes exactly two lines.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); N=$HERE/new; B=$HERE/be; E=${E_DIR:?}; S=$E/src
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
stop() { echo "box439b2 STOP: $*"; exit 1; }
: "${BASE_PINS:?}" "${NEW_PINS:?}" "${BE_PINS:?}"
echo "shared before: $BASE_PINS"
for p in $NEW_PINS; do [ "$(m8 "$N/${p%%=*}")" = "${p#*=}" ] || stop "new/${p%%=*} is not ${p#*=}"; done
for p in $BE_PINS; do [ "$(m8 "$B/${p%%=*}")" = "${p#*=}" ] || stop "be/${p%%=*} is not ${p#*=}"; done
rm -rf "$S"; mkdir -p "$S/kyty/src/libs" "$S/kyty/src/bc5" "$S/backend/src" "$S/backend/include/bc5" "$E/normal" "$E/lean" || stop mkdir
cp "$N/bc5LleAgc.cpp" "$S/kyty/src/libs/" || stop copy
true \
    && for u in ${EXTRA_KY:-}; do cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done \
    && cp "$B/src/direct.cpp" "$B/src/full_state.cpp" "$B/src/policy.cpp" "$S/backend/src/" || stop "copy the kit"
# every header the unit and the backend units name must have been handed over: the stand-in's only "compile"
for h in $(grep -ho '#include "bc5/mca[^"]*"\|#include "bc5/acb_once.hpp"' "$S/kyty/src/libs/bc5LleAgc.cpp" "$S"/backend/src/*.cpp | sed 's/.*bc5\/\(.*\)"/\1/' | sort -u); do
    [ -f "$S/kyty/src/bc5/$h" ] && [ -f "$S/backend/include/bc5/$h" ] || stop "the header $h was not handed over (EXTRA_HDR: ${EXTRA_HDR:-})"
done
words=$(cat "$S/kyty/src/libs/bc5LleAgc.cpp" "$S"/backend/src/*.cpp "$S"/backend/include/bc5/mca*.hpp "$S"/backend/include/bc5/acb_once.hpp 2> /dev/null | grep -o '"BC5_MCA_[A-Z_]*"' | tr -d '"' | sort -u | tr '\n' ' ' | sed 's/ $//')
for w in $words; do case " ${EXTRA_GAINED:-} " in *" $w "*) ;; *) stop "gained $w, which is not in EXTRA_GAINED" ;; esac; done
sum=$(cat "$S/kyty/src/libs/bc5LleAgc.cpp" "$S"/backend/src/*.cpp | md5sum | cut -c1-8)
for v in normal lean; do
    printf '%s\n' "#!/bin/false" "stand-in $v binary of $sum" > "$E/$v/kyty_emulator"; chmod +x "$E/$v/kyty_emulator"
    echo "$v $(m8 "$E/$v/kyty_emulator"): words 311 -> $((311 + $(echo $words | wc -w))), +[$words] -[]"
done
echo "private normal $(m8 "$E/normal/kyty_emulator"), lean $(m8 "$E/lean/kyty_emulator"), archive ${sum}"
echo "shared after: $BASE_PINS: unchanged"
