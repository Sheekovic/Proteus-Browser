// A prompt to paste into an AI assistant, shown in Settings: where the Proteus skill
// is on this computer, how to reach the manager, and what Proteus gives a script that
// drives a profile. GET /api/ai-prompt.

import { access } from 'node:fs/promises';
import { dirname, join } from 'node:path';

export interface AiPrompt {
  /** The skill's SKILL.md on this computer, or null where it is not there. */
  skillPath: string | null;
  prompt: string;
}

/** Where the skill is: next to the manager in a Proteus folder, or in the repository. */
export async function findSkill(managerDir: string): Promise<string | null> {
  for (const place of [join(managerDir, '..', 'skill', 'proteus', 'SKILL.md'), join(managerDir, '..', '.claude', 'skills', 'proteus', 'SKILL.md')]) {
    try {
      await access(place);
      return place;
    } catch {
      // Not here; the next place.
    }
  }
  return null;
}

/**
 * The prompt. `origin` is how the manager is reached (http://127.0.0.1:5310);
 * `kernelPath` the kernel program, whose folder holds Proteus's chromedriver.
 */
export function aiPrompt(origin: string, skillPath: string | null, kernelPath: string): AiPrompt {
  const windows = /\.exe$/i.test(kernelPath) || /^[A-Za-z]:[\\/]/.test(kernelPath);
  const driver = kernelPath === '' ? '(the kernel folder)' : join(dirname(kernelPath), windows ? 'chromedriver.exe' : 'chromedriver');
  const skill = skillPath === null
    ? 'The Proteus skill is not on this computer; its text is in the Proteus repository at .claude/skills/proteus/SKILL.md (github.com/Sheekovic/Proteus-Browser).'
    : `Read the Proteus skill first and follow it: ${skillPath}\n` +
      `(To have it everywhere, copy its folder, ${dirname(skillPath)}, to ~/.claude/skills/ for Claude Code, or give the file to your assistant as instructions.)`;
  const prompt = `You can drive Proteus, an anti-detect browser running on this computer. Every Proteus profile is a separate device as far as websites can tell: its own browser identity, screen, graphics card, fonts, time zone, cookies and proxy.

${skill}

How to reach it
- The manager's HTTP API: ${origin}/api (GET ${origin}/api/health says whether it runs; GET ${origin}/api lists the routes). No login; it answers only on this computer.
- MCP: ${origin}/mcp (29 tools: profiles, proxies, devices, and the browser itself: tabs, navigate, page text, click, type, scroll, evaluate, screenshot, cookies).

What Proteus gives automation
- One DevTools address per profile that never changes: ws://${origin.replace(/^https?:\/\//, '')}/api/profiles/<id>/cdp?start=1 (?start=1 starts a stopped profile). Use it with Puppeteer: puppeteer.connect({ browserWSEndpoint: address, defaultViewport: null }); with Playwright: chromium.connectOverCDP(address), then use browser.contexts()[0] (a new context would have none of the profile's cookies).
- Input a hand's way on that address: the library's clicks travel there on a curved path at a human speed, the button is held for a moment, keys and filled text are typed at an uneven human pace (page.fill and insertText included). It only takes longer; add ?hand=0 to the address to turn it off.
- Selenium: use Proteus's own driver, ${driver}, with the running profile's debuggerUrl (from POST ${origin}/api/profiles/<id>/start) as debugger_address. It leaves none of the cdc_ names the stock chromedriver does.
- Nothing of the driving shows: navigator.webdriver is false, no switches of a driven browser are used, the debugger reads nothing a page logs, and code you run in a page (page.evaluate and the like) is not in the stack or the caller of the page's functions.
- Profiles side by side stay real: a window under another stays shown, runs at full speed and keeps the focus; only a tab behind another tab is hidden, as in any browser.
- The manager's own click, type and scroll (API routes and MCP tools) move as a hand does too, and take a CSS selector or a point.

Good practice
- Keep the window as it is (defaultViewport: null); do not set a user agent, viewport or locale yourself: the profile has them.
- Read from a page rather than calling into it, and wait as a person would between pages.
- Stop profiles with POST ${origin}/api/profiles/<id>/stop when done.`;
  return { skillPath, prompt };
}
