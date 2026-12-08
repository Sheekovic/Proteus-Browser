# FAQ

**Is Proteus free?**
Yes, under the BSD 3-Clause License. The kernel patches modify Chromium, whose own
licences still apply to it.

**Does it send my data anywhere?**
No. Everything stays on your computer. The manager asks GitHub for the newest release
(you can turn that off) and, for a profile with matching on, asks a lookup service
through the profile's proxy where the proxy comes out. Nothing else.

**Does it inject scripts into pages?**
No. The values change inside Chromium where they are computed, so they agree in pages,
frames and workers, and native functions look native.

**Can sites still detect it?**
Some can, in some ways. Everything known is listed in
[Limitations](https://github.com/Sheekovic/Proteus-Browser/blob/kernel-and-manager/guide/limitations.md).
If a site tells a profile apart, a detection report helps fix it.

**Which Chrome version does a profile claim?**
The kernel's own (Chromium 158), so what a profile says and how it shakes hands
agree. The kernel follows the Chrome version most people run.

**Can I use a profile of another system than my computer's?**
Yes. A Mac or Linux profile on Windows works, with that system's fonts drawn by
stand-ins of the right measures. The window frame stays your computer's.

**Can I run many profiles at once?**
Yes; each is a separate browser process. Memory is the limit.

**Is there a Firefox kernel?**
No. iPhone profiles present Safari, on Chromium underneath.

**Is Proteus related to a commercial anti-detect browser?**
No. The patches are original work, and the project contains no code or data from any
commercial product.
