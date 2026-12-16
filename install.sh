#!/bin/bash
# Contest Clock: link the widget into Übersicht, then do a first check.
cd "$(dirname "$0")" || exit 1

WIDGETS="$HOME/Library/Application Support/Übersicht/widgets"
mkdir -p "$WIDGETS"
ln -sfn "$PWD/ubersicht/contest-clock.widget" "$WIDGETS/contest-clock.widget"
echo "Linked widget into: $WIDGETS"

/usr/bin/python3 backend/contests.py --max-age 0 --print
echo
echo "If the card does not show: Übersicht menu bar icon > Refresh All Widgets"
