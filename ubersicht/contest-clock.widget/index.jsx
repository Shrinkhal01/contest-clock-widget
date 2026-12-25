// Contest Clock - Übersicht desktop widget
// Every minute: runs contests.py (it asks the internet at most once an hour)
// and redraws the countdowns. No Claude, no Xcode.

import { run } from "uebersicht";

// ---------- settings you may change ----------
const MAX_ROWS = 40; // the card height decides how many are visible
// -------------------------------------------------

// Finds this repo wherever you cloned it: Übersicht reaches the widget through a
// symlink (install.sh makes it), and `cd -P` follows that link back to the real folder.
const FIND_REPO =
  `W=contest-clock.widget; [ -d "$W" ] || W=.; ` +
  `REPO="$(cd -P "$W/../.." 2>/dev/null && pwd)"`;

export const command =
  `${FIND_REPO}; mkdir -p ~/.contest-clock; ` +
  `/usr/bin/python3 "$REPO/backend/contests.py" >/dev/null 2>~/.contest-clock/error.log; ` +
  `cat ~/.contest-clock/contests.json`;

export const refreshFrequency = 60 * 1000; // every minute, so countdowns tick

// Second card in the row, right of Repo Radar. Drag the header to move it.
// Colours = GitHub dark theme, like Repo Radar.
export const className = `
  /* Same grid as the macOS widgets (measured on a 1512 pt screen):
     card width = 20.3vw (one "medium" widget), gap = 1.02vw, left margin = 0.9vw.
     box-sizing: border-box -> width INCLUDES padding + border, like a native widget.
     All three cards share one height, so their tops and bottoms line up. */
  top: calc(36vh - 8px);
  left: calc(0.9vw + max(20.3vw, 300px) + 1.02vw);
  box-sizing: border-box;
  width: max(20.3vw, 300px);
  height: 400px;
  padding: 14px 16px 12px;
  border-radius: 22px;
  background: rgba(13, 17, 23, 0.94);
  border: 1px solid #30363d;
  color: #e6edf3;
  font: 12px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
  box-shadow: 0 8px 24px rgba(1, 4, 9, 0.6);

  .top { display: flex; align-items: center; gap: 10px; cursor: grab; }
  .top:active { cursor: grabbing; }
  .big { font-size: 30px; font-weight: 700; line-height: 1; color: #3fb950; white-space: nowrap; }
  .big.live { color: #ffffff; background: #238636; padding: 4px 10px; border-radius: 10px; font-size: 22px; }
  .title { font-weight: 600; font-size: 14px; color: #e6edf3; }
  .label { color: #7d8590; line-height: 1.35; overflow: hidden; }
  .label .next { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .list { margin-top: 10px; }
  .row { display: flex; align-items: center; gap: 8px; padding: 6px 0;
         border-top: 1px solid #21262d; cursor: pointer; }
  .row:hover .name { text-decoration: underline; }
  .badge { font-size: 10px; font-weight: 700; width: 24px; text-align: center; padding: 1px 0;
           border-radius: 6px; border: 1px solid #30363d; background: #161b22; }
  .info { flex: 1; overflow: hidden; }
  .name { font-weight: 600; color: #4493f8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .when { color: #7d8590; font-size: 10px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .chip { font-size: 11px; font-weight: 500; padding: 0 7px; line-height: 18px;
          border-radius: 2em; border: 1px solid; white-space: nowrap; }
  .chip.live  { color: #ffffff; background: #238636; border-color: rgba(240,246,252,0.1); font-weight: 600; }
  .chip.today { color: #3fb950; background: rgba(46,160,67,0.15); border-color: rgba(46,160,67,0.4); }
  .chip.later { color: #e6edf3; background: #21262d; border-color: #30363d; }

  .foot { margin-top: 8px; padding-top: 8px; border-top: 1px solid #21262d; color: #7d8590; font-size: 10px; }
  .empty { padding: 8px 0; color: #7d8590; }
  [data-clock-root] { height: 100%; display: flex; flex-direction: column; }
  /* The list scrolls (trackpad / mouse wheel). The bottom fades only while
     there is more below, so the last row is clear once you reach it. */
  .list { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden;
          overscroll-behavior: contain; scrollbar-width: thin; }
  .list::-webkit-scrollbar { width: 6px; }
  .list::-webkit-scrollbar-track { background: transparent; }
  .list::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }
  .list::-webkit-scrollbar-thumb:hover { background: #484f58; }
  .list.more { -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 18px), transparent); }
  .foot { margin-top: auto; }
  .grip { position: absolute; right: 7px; bottom: 7px; width: 12px; height: 12px;
          cursor: nwse-resize; opacity: 0.4;
          border-right: 2px solid #7d8590; border-bottom: 2px solid #7d8590; border-radius: 0 0 4px 0; }
  .grip:hover { opacity: 1; }
  .logo { width: 18px; height: 18px; border-radius: 5px; vertical-align: -3px; margin-right: 6px; }
`;

// Platform badge colours (GitHub palette)
const BADGE_COLORS = { CF: "#4493f8", LC: "#d29922", CC: "#a371f7", AC: "#e6edf3" };

// ---------- time helpers ----------

function countdown(seconds) {
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  if (days > 0) return hours > 0 ? days + "d " + hours + "h" : days + "d";
  if (hours > 0) return minutes > 0 ? hours + "h " + minutes + "m" : hours + "h";
  return minutes + "m";
}

function startText(unixSeconds, durationSeconds) {
  const d = new Date(unixSeconds * 1000);
  const day = d.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" });
  const time = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return day + " · " + time + " · " + countdown(durationSeconds);
}

// What the chip on the right says, and its colour
function status(contest, now) {
  const ends = contest.start + contest.duration;
  if (contest.start <= now && now < ends) {
    return { text: "LIVE · " + countdown(ends - now) + " left", kind: "live" };
  }
  const left = contest.start - now;
  return { text: "in " + countdown(left), kind: left < 86400 ? "today" : "later" };
}

// Click a contest -> it opens in your browser
function openContest(url) {
  if (url.indexOf("https://") === 0) {
    run(`open "${url.replace(/"/g, "")}"`);
  }
}

// ---------- dragging (same as Repo Radar, own saved spot) ----------

const POSITION_KEY = "contest-clock-position";
const SIZE_KEY = POSITION_KEY + "-size";

function loadPosition() {
  try {
    return JSON.parse(localStorage.getItem(POSITION_KEY));
  } catch (e) {
    return null;
  }
}

function savePosition(left, top) {
  try {
    localStorage.setItem(POSITION_KEY, JSON.stringify({ left: left, top: top }));
  } catch (e) {}
}

function widgetBox(element) {
  const root = element.closest("[data-clock-root]");
  return root ? root.parentElement : null;
}

function loadSize() {
  try {
    return JSON.parse(localStorage.getItem(SIZE_KEY));
  } catch (e) {
    return null;
  }
}

// Runs every time the card is drawn: put it back at its saved spot and size
function placeAtSavedSpot(rootElement) {
  if (!rootElement) return;
  const box = rootElement.parentElement;
  if (!box) return;
  const saved = loadPosition();
  if (saved) {
    box.style.left = saved.left + "px";
    box.style.top = saved.top + "px";
  }
  const size = loadSize();
  if (size) {
    box.style.width = size.width + "px";
    box.style.height = size.height + "px";
  }
}

// The card you move or resize comes to the front (newer touch = higher layer)
function bringToFront(box) {
  box.style.zIndex = String(Math.floor(Date.now() / 1000) % 1000000);
}

function startDrag(event) {
  const box = widgetBox(event.currentTarget);
  if (!box) return;
  event.preventDefault();
  bringToFront(box);
  const start = box.getBoundingClientRect();
  const mouseX = event.clientX;
  const mouseY = event.clientY;

  function move(e) {
    box.style.left = start.left + (e.clientX - mouseX) + "px";
    box.style.top = start.top + (e.clientY - mouseY) + "px";
  }

  function drop() {
    window.removeEventListener("mousemove", move);
    window.removeEventListener("mouseup", drop);
    const end = box.getBoundingClientRect();
    savePosition(Math.round(end.left), Math.round(end.top));
  }

  window.addEventListener("mousemove", move);
  window.addEventListener("mouseup", drop);
}

function resetPosition(event) {
  try {
    localStorage.removeItem(POSITION_KEY);
    localStorage.removeItem(SIZE_KEY);
  } catch (e) {}
  const box = widgetBox(event.currentTarget);
  if (box) {
    box.style.left = "";
    box.style.top = "";
    box.style.width = "";
    box.style.height = "";
  }
}

// ---------- scrolling ----------
// Adds the bottom fade only when there are more rows below what you can see.
function updateFade(list) {
  if (!list) return;
  const more = list.scrollTop + list.clientHeight < list.scrollHeight - 2;
  list.classList.toggle("more", more);
}

// ---------- resizing: drag the grip in the bottom-right corner ----------
// A bigger card just shows more rows (the list fills whatever height it gets).

const MIN_WIDTH = 240;
const MIN_HEIGHT = 180;

function startResize(event) {
  const box = widgetBox(event.currentTarget);
  if (!box) return;
  event.preventDefault();
  event.stopPropagation();          // don't also start a drag-to-move
  bringToFront(box);

  const start = box.getBoundingClientRect();
  const mouseX = event.clientX;
  const mouseY = event.clientY;

  function move(e) {
    const width = Math.max(MIN_WIDTH, start.width + (e.clientX - mouseX));
    const height = Math.max(MIN_HEIGHT, start.height + (e.clientY - mouseY));
    box.style.width = width + "px";
    box.style.height = height + "px";
    updateFade(box.querySelector(".list"));
  }

  function drop() {
    window.removeEventListener("mousemove", move);
    window.removeEventListener("mouseup", drop);
    const end = box.getBoundingClientRect();
    try {
      localStorage.setItem(SIZE_KEY, JSON.stringify({ width: Math.round(end.width), height: Math.round(end.height) }));
    } catch (e) {}
  }

  window.addEventListener("mousemove", move);
  window.addEventListener("mouseup", drop);
}

// ---------- what gets drawn ----------

export const render = ({ output }) => {
  let report = null;
  try {
    report = JSON.parse(output);
  } catch (e) {
    return (
      <div data-clock-root ref={placeAtSavedSpot}>
        <div className="top" onMouseDown={startDrag} onDoubleClick={resetPosition}>
          <div className="title"><img className="logo" src="contest-clock.widget/icon.png" alt="" onError={(e) => (e.currentTarget.style.display = "none")} />Contest Clock</div>
        </div>
        <div className="foot">Waiting for the first check… (errors go to ~/.contest-clock/error.log)</div>
      </div>
    );
  }

  const now = Date.now() / 1000;
  // drop contests that ended since the last check
  const current = report.contests.filter((c) => c.start + c.duration > now);
  // Marathons (longer than a day, e.g. a 3-week ICPC challenge) go to the bottom
  // and never take the big header, so they don't hide the real contests.
  const normal = current.filter((c) => c.duration <= 86400);
  const marathons = current.filter((c) => c.duration > 86400);
  const contests = normal.concat(marathons);
  const next = normal[0];
  const nextStatus = next ? status(next, now) : null;
  const failed = Object.keys(report.errors || {});

  return (
    <div data-clock-root ref={placeAtSavedSpot}>
      <div className="grip" onMouseDown={startResize} title="Drag to resize" />
      <div className="top" onMouseDown={startDrag} onDoubleClick={resetPosition}
           title="Drag to move · double-click to reset">
        {next && nextStatus.kind === "live" && <div className="big live">LIVE</div>}
        {next && nextStatus.kind !== "live" && <div className="big">{countdown(next.start - now)}</div>}
        <div className="label">
          <div className="title"><img className="logo" src="contest-clock.widget/icon.png" alt="" onError={(e) => (e.currentTarget.style.display = "none")} />Contest Clock</div>
          <div className="next">{next ? next.platform + " · " + next.name : "no contests in the next 14 days"}</div>
        </div>
      </div>

      <div className="list" ref={updateFade} onScroll={(e) => updateFade(e.currentTarget)}>
        {contests.length === 0 && <div className="empty">Nothing scheduled. Time to practise ✓</div>}
        {contests.slice(0, MAX_ROWS).map((c) => {
          const s = status(c, now);
          return (
            <div className="row" key={c.url + c.start} onClick={() => openContest(c.url)} title={c.url}>
              <span className="badge" style={{ color: BADGE_COLORS[c.short] || "#e6edf3" }}>{c.short}</span>
              <div className="info">
                <div className="name">{c.name}</div>
                <div className="when">{startText(c.start, c.duration)}</div>
              </div>
              <span className={"chip " + s.kind}>{s.text}</span>
            </div>
          );
        })}
      </div>

      <div className="foot">
        checked {new Date(report.fetched_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        {"  ·  " + contests.length + " upcoming"}
        {failed.length ? "  ·  offline: " + failed.join(", ") : ""}
      </div>
    </div>
  );
};
