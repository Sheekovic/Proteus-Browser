# Moving profiles

## From your own Google Chrome

When creating a profile, tick **From my Chrome**, choose one of your Chrome profiles,
and what to bring: **cookies**, **history**, **bookmarks**.

- Close Google Chrome first: it locks its files while it runs.
- Cookies are read with your Chrome itself (Chrome encrypts them for itself), then set
  in the profile at its next start.
- The profile must be stopped.

Through the API: `GET /api/chrome/profiles`, then
`POST /api/profiles/<id>/from-chrome` with `{"chromeProfile", "cookies", "history", "bookmarks"}`.

Bringing your own cookies links the profile to you, by design: use it for profiles
that are yours.

## Cookies only

**•••** → *Export cookies* saves them as JSON; *Import cookies…* reads JSON or the
Netscape `cookies.txt` format other browsers and extensions export.

## A whole profile in one file

**•••** → **Export the whole profile** saves a `.proteus` file with the profile's
settings, identity and browser data (cookies, storage, history, bookmarks); caches
are left out. **Import a profile…** on the Profiles page makes a new profile from
such a file, here or on another computer.

- The profile must be stopped to export it.
- The file holds the proxy password readable. Keep it private.
- An imported profile is a new profile with the same identity: do not run both
  copies, or sites see one device in two places.
