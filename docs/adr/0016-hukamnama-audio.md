---
title: "ADR-0016: The Hukamnama may carry SGPC's recording, kept in our own bucket, behind one switch"
description: "The owner's decision to copy SGPC's daily Hukamnama audio and play it from our own storage without a written licence, its risk, how a wrong recording is kept out, and how all of it is removed."
sidebar:
  order: 16
---
# ADR-0016: The Hukamnama may carry SGPC's recording, kept in our own bucket, behind one switch

**Status:** accepted (2026-12-24), decided by the owner. The switch is **off** everywhere today.
It replaces one line of [ADR-0015](0015-hukamnama-meaning-layer.md), "SGPC's … audio … linked,
never copied", for the Hukamnama recording only. The viakhya and the katha are still linked, never
copied.

**Context.** Readers of the day's Hukamnama also want to hear it. SGPC publishes an MP3 for each day
on hs.sgpc.net, usually some minutes after the text, and sometimes replaces it. Playing it from
SGPC's server would send every listener's address there and stop working whenever that server does.
No written permission to copy or redistribute the recordings is held.

**Decision.**
- The owner has decided to **copy each published day's recording to our own bucket and serve it from
  there**, without written permission. The owner's judgment is that SGPC does not mind the audio
  being downloaded and wants Gurbani spread.
- The recording is **SGPC's own file, byte for byte**, always shown with "Recording: SGPC, Sri
  Amritsar". It is never edited, cut, joined or described as ours.
- **One switch, `HUKAMNAMA_AUDIO`** (the Hukamnama service's environment). Off, no answer names a
  recording and the edge serves none, even if the files are still in the bucket.
- **The text always comes first.** The recording is fetched in its own thread after a day is
  published. It cannot delay, change or stop the text or a notification, and a day whose recording is
  missing or refused is simply a day without audio.
- **Wrong is worse than missing.** The address is built from the day's own date. A file is refused
  when it is still being uploaded, is not MPEG audio from end to end, has an implausible size or
  length, or is identical to another day's recording. Nobody listens to it before it is served, so
  a recording SGPC itself mislabels would be served as SGPC published it.
- It covers the daily Hukamnama only: not the katha, nor any other SGPC audio.

**Consequences.**
- **This is a risk the owner has accepted, stated plainly:** the recordings would be copied and
  redistributed without a licence. If SGPC objects, the switch stops them the same day,
  `audio delete-all` deletes every copy, and that is the whole remedy on offer. A player may keep a
  file it already has for up to a day.
- `audio hide <date>` withdraws one day and deletes its files.
- The public API gains an optional `audio` block and one route. Clients must treat it as optional
  on every read, because it can be withdrawn.
- Before the switch is turned on in production: this record and the `NOTICE.md` section are merged,
  the app's and the website's privacy pages are read again, and a real recording has been played from
  staging on a device.
