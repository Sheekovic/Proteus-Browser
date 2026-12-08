# Troubleshooting

**Windows says it protected my PC.** Nothing is code-signed yet. Choose *More info*,
then *Run anyway*.

**On Linux the browser will not start, and the script mentions a sandbox.** Ubuntu
23.10 and later restrict user namespaces. Run the command the script names once:
`sudo ./linux-sandbox.sh --install`.

**"Port 5310 is used by another program."** Another Proteus (or another program)
holds the port. Close it, or start Proteus with `--port <n>`.

**A profile does not start: "Could not find out where the proxy comes out".** The
proxy did not answer, or refused the login. Use *Check the proxy*. To start anyway
without matching, untick *Match … to where the proxy comes out* for that profile.

**"… told the address of the proxy but not its time zone".** Without it the browser
would show your computer's time zone. Give the profile a time zone, or untick matching.

**WebRTC calls do not connect behind a proxy.** They need UDP. Behind a SOCKS5 proxy
that relays UDP they connect (kernel newer than 0.1.8); an HTTP proxy, or a SOCKS5 one
without UDP, carries none. Ask your provider whether the proxy supports UDP ASSOCIATE.
The same goes for HTTP/3: without UDP through the proxy, sites are reached over
ordinary connections.

**"From my Chrome" fails with "Chrome is open".** Close every Google Chrome window
(and its background apps in the tray), then try again.

**A site breaks in one profile only.** Check **Advanced → What sites may measure**: a
*blocked* surface breaks some sites. Also check the launch arguments.

**The update bar says an update did not take.** See `update/apply.log` in the data
folder (`%APPDATA%\Proteus` or `~/.proteus`).

**A site flags the profile.** Open **•••** → *What sites read* for that site, and file a
[detection report](https://github.com/Sheekovic/Proteus-Browser/issues/new?template=detection_report.yml)
with it. Remove anything private first.
