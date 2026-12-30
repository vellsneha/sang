#!/bin/sh
# Read the recorded bot chats from the server (needs CHAT_LOG=true there).
#     deploy/chats.sh opc@SERVER_ADDRESS [YYYY-MM-DD]     (today in India when no date is given)
# That day's voice notes are copied to var/server-audio/ on this computer. Chrome plays them.
set -e
server="$1"
[ -n "$server" ] || { echo "usage: deploy/chats.sh user@server [date]"; exit 1; }
day="${2:-$(TZ=Asia/Kolkata date +%F)}"
case "$day" in *[!0-9-]*) echo "the date looks like 2026-12-30"; exit 1 ;; esac
key="${SANG_SSH_KEY:-$HOME/.ssh/sang_oracle}"
out="$(cd "$(dirname "$0")/.." && pwd)/var/server-audio"
mkdir -p "$out" && chmod 700 "$out"
ssh -i "$key" "$server" "sudo sh -c 'cd /home/opc/sang/var/chatlog/audio 2>/dev/null && ls ${day}_*.ogg 2>/dev/null | tar cf - -T -'" |
  tar xf - -C "$out" 2>/dev/null || true
ssh -i "$key" "$server" "sudo cat sang/var/chatlog/$day.jsonl 2>/dev/null" |
  python3 -c 'import json, sys
for line in sys.stdin:
    m = json.loads(line)
    who = m["name"] if m["from"] == "user" else "Sang"
    text = m["text"].replace("\n", "\n    ")
    line = m["at"][11:] + " [" + m["bot"] + " " + str(m["id"]) + "] " + who + ": " + text
    # Control characters in a message must not reach the terminal.
    print("".join(c for c in line if c == "\n" or c.isprintable()))'
echo "Voice notes are in $out"
