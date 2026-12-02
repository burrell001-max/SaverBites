#!/usr/bin/env bash
# Waits out translation-provider rate limiting, then fills missing dictionary
# entries until every language is complete.
set -u
cd "$(dirname "$0")/.." || exit 1

LOG="i18n/_fill.log"
: > "$LOG"

for attempt in $(seq 1 60); do
  probe=$(curl -s --max-time 20 "https://clients5.google.com/translate_a/t?client=dict-chrome-ex&sl=en&tl=pt&q=Home" 2>/dev/null)
  case "$probe" in
    \[*)
      : ;;
    *)
      echo "[$(date +%H:%M:%S)] attempt $attempt: provider still blocking, waiting" >> "$LOG"
      sleep 180
      continue
      ;;
  esac

  echo "[$(date +%H:%M:%S)] attempt $attempt: provider reachable, translating" >> "$LOG"
  python tools/translate_clients5.py >> "$LOG" 2>&1

  missing=$(python - <<'PY'
import json, os
root = os.path.join(os.path.dirname(os.path.abspath("tools")), "i18n")
source = json.load(open(os.path.join("i18n", "_source.json"), encoding="utf-8"))
total = 0
for lang in ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]:
    path = os.path.join("i18n", lang + ".json")
    if not os.path.exists(path):
        total += len(source)
        continue
    data = json.load(open(path, encoding="utf-8"))
    total += sum(1 for item in source if item not in data)
print(total)
PY
)
  echo "[$(date +%H:%M:%S)] missing entries after run: $missing" >> "$LOG"
  if [ "$missing" = "0" ]; then
    echo "[$(date +%H:%M:%S)] COMPLETE" >> "$LOG"
    exit 0
  fi
  sleep 180
done

echo "[$(date +%H:%M:%S)] gave up after 60 attempts" >> "$LOG"
