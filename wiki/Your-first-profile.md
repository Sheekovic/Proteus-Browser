# Your first profile

1. Start Proteus ([[Installing]]). Its window opens on the **Profiles** list.
2. Press **New profile**.
3. Give it a name, and choose the **system** it should be: Windows, macOS, Linux,
   Android (Chrome on a phone) or iOS (Safari on an iPhone). The system of the
   computer you run Proteus on looks most natural: another system's fonts are drawn
   with stand-ins.
4. Optionally:
   - choose a **ready-made setup** (an ordinary laptop, desktop or phone) instead of
     a generated device;
   - add a **proxy** (see [[Proxies]]); with *Match … to where the proxy comes out*
     ticked, the time zone, languages, location and WebRTC address follow it;
   - tick **From my Chrome** to bring cookies, history and bookmarks from your own
     Google Chrome (see [[Moving profiles]]);
   - open **Advanced** for hardware, what sites may measure, location, launch
     arguments and notes.
5. Press **Create profile**, then **Start**. A browser window opens: it is that device.

## Check how it looks to a website

Open the project's test page in the profile:
<https://sheekovic.github.io/Proteus-Browser/test.html>

It lists each consistency check sites use and whether it passed.

## What the buttons on a profile do

| Button | |
| --- | --- |
| **Start** / **Stop** | Opens or closes the profile's browser. Stopping keeps cookies and storage. |
| **•••** → *What sites read* | Which fingerprinting interfaces each site measured (see [[What sites measure]]) |
| **•••** → *Edit* | Changes take effect at the next start |
| **•••** → *Duplicate* | Same settings, a new device identity of its own |
| **•••** → *Check the proxy* | Where the proxy comes out, and how fast |
| **•••** → *Export the whole profile* | One `.proteus` file (see [[Moving profiles]]) |
| **•••** → *Export / Import cookies* | Cookies as the files other browsers export |
| **•••** → *Copy DevTools address* | For Puppeteer, Playwright and the like (see [[Automation]]) |
| **•••** → *New identity* | Sites see a different device afterwards |
| **•••** → *Delete* | Removes the profile and its browser data for good |
