# Proxies

Each profile can have its own proxy: **HTTP** or **SOCKS5**, with or without a user
name and password. Host names are resolved at the proxy, not on your computer.

## Check before use

**•••** → *Check the proxy* (or `POST /api/proxy/check`) reports where the proxy
comes out (address, country, time zone) and how long the answer took, or why it
failed.

## Matching the browser to the exit

With **Match time zone, languages, location and WebRTC address to where the proxy
comes out** ticked (the default), the exit is looked up before each start and the
profile becomes a browser of that place:

- **time zone**: the exit's;
- **languages**: those of a Chrome installed in that country's language;
- **location**: the exit's position, for sites you allow to ask;
- **WebRTC**: the exit's address.

A value you set yourself stays. A profile whose exit's time zone nobody can tell does
not start, rather than show your computer's.

**A proxy that changes its exit takes the running profile with it**: the open pages
get the new place's clock, languages, position and WebRTC address, without a
restart. A profile that came out at the same address twice starts without waiting for
the lookup, and checks it while the browser comes up.

## WebRTC

WebRTC never reveals your computer's address while a profile is *protected* (the
default):

- **Behind a SOCKS5 proxy that relays UDP** (UDP ASSOCIATE, which many SOCKS5
  proxies offer): the profile's WebRTC traffic goes through the proxy. STUN finds the
  proxy's address the real way, and calls and data channels connect. The manager
  checks at each start whether the proxy relays UDP (the same relay carries HTTP/3,
  below). On Windows such a profile runs
  without the sandbox of the browser's network process, which may not hand UDP to
  the manager; the pages keep their sandbox. *Needs a kernel newer than 0.1.8.*
- **Behind an HTTP proxy, or a SOCKS5 one without UDP**: no UDP leaves the computer at
  all, and WebRTC shows a made-up public candidate with the exit's address.
- **Without a proxy**: WebRTC shows your own public address, as any browser would.

Set WebRTC to *Unprotected* only if you need stock browser behaviour.

## HTTP/3

Chrome uses HTTP/3 (QUIC, over UDP) on many sites, but never behind a proxy, so a
proxied browser that never does is a sign of the proxy. Behind a SOCKS5 proxy that
relays UDP, a profile uses HTTP/3 where a site offers it, through the proxy: the proxy
finds the site by its name, as it does for ordinary connections, so no name is looked
up on your computer, and nothing goes around the proxy. When the proxy relays UDP
badly, the page goes on over an ordinary connection, as Chrome's does where QUIC is
blocked. Safari profiles do without HTTP/3, as Safari behind a proxy does. *Needs a
kernel newer than 0.1.8.*

## HTTP/3

A browser behind an HTTP or SOCKS proxy does not use HTTP/3 (QUIC), in Proteus as in
Google Chrome, so nothing differs there.

## Saved passwords

Proxy passwords are stored sealed in the profile's file, with a key your system
protects (DPAPI on Windows). An exported `.proteus` file holds the password readable:
keep such files private.

## One proxy, one profile

Sites link profiles that come out at the same address. The bulk form refuses to share
a proxy between profiles unless you tick that you want to.
