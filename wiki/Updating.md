# Updating

A release folder updates itself, when you say so.

1. At each start, and once a day while it runs, the manager asks GitHub which release
   is the newest (one small request, made by the manager itself and never through a
   profile's proxy).
2. When there is a newer one, a bar at the top of the window offers **Update**.
   Nothing is downloaded before you press it.
3. The file is fetched and its SHA-256 compared with the release's list of checksums,
   whose signature is checked against the key a signed release brings.
4. Proteus closes, puts in the new kernel, manager and Node.js, and opens again.
   Profiles and settings are not in the program folder and stay as they are.

**Running profiles**: the bar says how many are open. Updating closes them first, as
**Stop** does (their data kept), then puts the new version in.

The version you run is shown at the foot of the side bar.

- Turn the asking off under **Settings**; *Check for a newer version* there still asks
  when pressed.
- A folder run from the repository (or the `dist` folder made from it) is not a
  release and does not update this way.
- If an update did not take, `update/apply.log` in the data folder says what happened.

Details: [guide/updates.md](https://github.com/Sheekovic/Proteus-Browser/blob/kernel-and-manager/guide/updates.md).
