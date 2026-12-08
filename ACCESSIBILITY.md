# Accessibility

Proteus should be usable by everyone who manages profiles with it. This page says
what we aim for, what works today, what does not yet, and how to tell us about a
barrier.

## What we aim for

The manager's window (the profile list, the editor, Settings) should be fully usable
with a keyboard alone, with a screen reader, at large text sizes, and in both light
and dark appearance, following the
[Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/) at level AA.

## What works today

- **Keyboard**: every control is a native button, field or list, reachable with Tab
  and used with Enter or Space. Dialogs close with Escape.
- **Labels**: form fields carry visible labels, and buttons that show only an icon
  have a spoken name.
- **Appearance**: the window follows the system's light or dark setting, and its
  colours keep readable contrast in both.
- **Zoom**: the window can be zoomed with Ctrl and + / −, and its layout reflows to
  a narrow width.
- **Everything has an API**: every action of the window can also be done through the
  local HTTP API or by an AI assistant (see [`guide/api.md`](guide/api.md)), for people
  who prefer a command line or a script.

## Known limitations

- The window has not yet been tested end to end with each major screen reader
  (NVDA, JAWS, Narrator, Orca). Some status changes, such as a profile starting,
  may not be announced.
- Some notices disappear after a few seconds; they are repeated in the profile's
  details, but a slow reader may miss them in passing.
- Profile browsers are Chromium windows: their accessibility is Chromium's own, and
  a profile's claimed screen size and scale can make page text smaller than the
  machine's setting.

## Supported environments

Windows 10 and 11 and Linux desktops, with the screen readers and zoom those systems
provide. The manager window is drawn by the Proteus kernel itself.

## Reporting a barrier

Open an issue with the *Bug report* form and put "Accessibility:" at the start of the
title. Say what you were trying to do, what assistive technology you use, and where
it went wrong. Barriers are treated as bugs, not as feature requests.
