# Security policy

## Supported versions

Only the [latest release](https://github.com/Sheekovic/Proteus-Browser/releases/latest)
gets security fixes. The manager offers each new release in a bar at the top of its
window and updates itself, and the
kernel follows the Chromium version most users run; please update before reporting.

## Reporting a vulnerability

**Do not open a public issue for a security problem.** Report it privately through
[GitHub's private vulnerability reporting](https://github.com/Sheekovic/Proteus-Browser/security/advisories/new).

Please include:

- the Proteus version (shown at the foot of the manager's side bar) and your system;
- what an attacker can do, and what they need to be able to do it;
- steps to reproduce, or a proof of concept;
- whether you want to be credited, and how.

You can expect an acknowledgement within a week, and a plan or a fix as soon as the
problem is understood. Please give us reasonable time to release a fix before you
publish anything.

## In scope

- **The manager's API** answers only on `127.0.0.1` and refuses requests from web
  pages. A way for a website, or another machine, to drive it is a vulnerability.
- **Stored secrets.** Proxy passwords are sealed with a key the operating system
  protects. A way to read them without that key is a vulnerability.
- **Leaks of the real machine** past a profile's protection: the real IP address
  through WebRTC or DNS while a proxy is set, the real time zone or location while
  the profile claims another.
- **Profile files** (`.proteus` exports and imports): a crafted file that writes
  outside its profile, or runs code, is a vulnerability.
- **Updates**: anything that lets an update be replaced or tampered with.
- Security bugs in the kernel's own patches. A vulnerability in Chromium itself goes
  to [Chromium's security team](https://www.chromium.org/Home/chromium-security/reporting-security-bugs/);
  we follow their fixes.

## Not security problems

- A site or test page **telling a profile from a real browser** is a detection
  problem, not a security one: open a *Detection report* issue.
- Problems that need someone who already controls the user's account or machine.
- An exported `.proteus` file contains the proxy password in readable form, as the
  export says: keep such files private.
