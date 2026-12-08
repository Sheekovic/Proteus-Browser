# Automation

Everything the window does, a program can do. The manager listens on
`http://127.0.0.1:5310` only, with no login: do not expose that port to others.

## The JSON API

```bash
curl -X POST http://127.0.0.1:5310/api/profiles -H 'Content-Type: application/json' \
     -d '{"name": "Shop account", "os": "windows"}'
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/start -H 'Content-Type: application/json' -d '{}'
```

`GET /api` lists every route. The full guide, with every route by example:
[guide/api.md](https://github.com/Sheekovic/Proteus-Browser/blob/kernel-and-manager/guide/api.md).

Inside a running profile: open tabs, navigate, read text, run a script, take a
screenshot, read and set cookies, and **click, type and scroll as a hand does**: the
pointer travels a curved way, keys go down one by one, the wheel turns in notches, all
as trusted browser input.

## Puppeteer, Playwright, Selenium

Every running profile has a DevTools endpoint. A fixed address that starts the
profile if needed:

```js
const address = 'ws://127.0.0.1:5310/api/profiles/<id>/cdp?start=1';

// Puppeteer: defaultViewport null keeps the profile's window size
const browser = await puppeteer.connect({ browserWSEndpoint: address, defaultViewport: null });

// Playwright: use the existing context, which has the profile's cookies
const browser = await chromium.connectOverCDP(address);
const page = await browser.contexts()[0].newPage();
```

Connect to the running browser; never launch a new one. Read from pages rather than
calling their own functions. Selenium uses the bundled ChromeDriver; see
[guide/automation.md](https://github.com/Sheekovic/Proteus-Browser/blob/kernel-and-manager/guide/automation.md).

## AI assistants (MCP)

The same abilities are MCP tools (`list_profiles`, `create_profile`, `start_profile`,
`open_tab`, `page_text`, `click`, `type`, `scroll`, `screenshot`, …):

- over HTTP: `http://127.0.0.1:5310/mcp` (the manager must be running);
- as a program, for example with Claude Code:
  `claude mcp add proteus -- node <Proteus folder>/manager/src/mcp-stdio.ts`

The repository also carries an assistant skill,
[`.claude/skills/proteus/SKILL.md`](https://github.com/Sheekovic/Proteus-Browser/blob/kernel-and-manager/.claude/skills/proteus/SKILL.md),
that teaches an assistant the API and its rules.

## On a server

Where a machine has no graphics card, the kernel draws in software, so pages still
find the WebGL and WebGPU of the card a profile claims. On a Linux server without a
screen, a profile starts without a window and keeps a computer's mouse.
