// Copyright 2026 The Proteus Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef BASE_PROTEUS_PROTEUS_CONFIG_H_
#define BASE_PROTEUS_PROTEUS_CONFIG_H_

#include <stdint.h>

#include <optional>
#include <string>
#include <utility>
#include <vector>

#include "base/base_export.h"

namespace base::proteus {

// --proteus-config=<path>: JSON profile configuration. Read once by the browser
// process, which is the only process allowed to touch the file system.
BASE_EXPORT extern const char kConfigFileSwitch[];

// --proteus-config-data=<base64 JSON>: the same configuration, handed by the
// browser process to every child process it launches.
BASE_EXPORT extern const char kConfigDataSwitch[];

// One entry of a User-Agent Client Hints brand list, e.g. {"Chromium", "158"}.
struct BASE_EXPORT UaBrand {
  std::string brand;
  std::string version;
};

// User-Agent Client Hints: navigator.userAgentData and the Sec-CH-UA-* headers.
struct BASE_EXPORT UaData {
  UaData();
  UaData(const UaData&);
  UaData& operator=(const UaData&);
  ~UaData();

  // The browser's brand name, e.g. "Google Chrome". When set (together with
  // |full_version|), the brand lists are generated the way a branded browser of
  // that version builds them - including the GREASE entry and the ordering,
  // both of which change with every major version - and |brands| /
  // |full_version_list| are ignored.
  std::string brand;

  std::vector<UaBrand> brands;             // Sec-CH-UA
  std::vector<UaBrand> full_version_list;  // Sec-CH-UA-Full-Version-List
  std::string full_version;
  std::string platform;          // "Windows", "macOS", "Linux", ...
  std::string platform_version;  // "15.0.0"
  std::string architecture;      // "x86", "arm"
  std::string bitness;           // "64"
  std::string model;
  bool mobile = false;
  bool wow64 = false;
};

// A font family and the families that may stand in for it, in order of preference.
struct BASE_EXPORT FontAlias {
  FontAlias();
  FontAlias(const FontAlias&);
  FontAlias& operator=(const FontAlias&);
  ~FontAlias();

  std::string family;
  std::vector<std::string> substitutes;
};

// A name the profile's browser has and the kernel does not, and what kind of thing
// it is there, in the letters a reading of that browser gives (the manager's
// tools/surface-page.html): "m2" a method that names two arguments, "a" a value that
// can be read, "A" one that can also be set, "c16" the constant 16, and for a member
// of the global object also "=name": another name for what `name` is.
struct BASE_EXPORT AddedMember {
  AddedMember();
  AddedMember(const AddedMember&);
  AddedMember& operator=(const AddedMember&);
  ~AddedMember();

  std::string name;
  std::string shape;
};

// An interface the profile's browser has and the kernel does not: its name, the
// interface it inherits from, how many arguments its constructor names, what its
// objects are tagged as, and its members and static members. There are no objects of
// it; a page finds the interface and what it has, as it finds one it cannot use.
struct BASE_EXPORT AddedInterface {
  AddedInterface();
  AddedInterface(const AddedInterface&);
  AddedInterface& operator=(const AddedInterface&);
  ~AddedInterface();

  std::string name;
  std::string parent;
  std::string tag;
  int length = 0;
  std::vector<AddedMember> members;
  std::vector<AddedMember> statics;
};

// One entry of speechSynthesis.getVoices().
struct BASE_EXPORT Voice {
  Voice();
  Voice(const Voice&);
  Voice& operator=(const Voice&);
  ~Voice();

  std::string name;
  std::string lang;       // BCP 47 tag, e.g. "en-US"
  bool local = true;      // localService
  bool is_default = false;
  // voiceURI. Chrome's is the voice's name, which is what an empty value gives;
  // Safari's is an address of its own ("com.apple.voice.compact.en-US.Samantha").
  std::string uri;
};

// window.screen and the device-width / device-height media features, in CSS
// pixels.
struct BASE_EXPORT ScreenData {
  ScreenData();
  ScreenData(const ScreenData&);
  ScreenData& operator=(const ScreenData&);
  ~ScreenData();

  int width = 0;
  int height = 0;
  int avail_width = 0;
  int avail_height = 0;
  int color_depth = 24;
  // Where the work area starts from the top: the height of a Mac's menu bar.
  int avail_top = 0;
  // What the one screen of a profile says of itself to a page that was allowed
  // to ask (getScreenDetails()): its name, which on a real machine is the
  // monitor's model, and whether it is built in, as a laptop's or a phone's is.
  std::string label;
  bool internal = false;
  // Device pixels to a CSS pixel, as the profile's system shows things: what
  // devicePixelRatio says, and the scale pages are laid out at. The window is
  // still drawn at the machine's scale. 0 means the machine's. Not for phone
  // profiles, whose page area is emulated with a ratio of its own.
  double pixel_ratio = 0;
  // What the screen shows, for the dynamic-range and color-gamut media features:
  // 1 a high dynamic range, 0 not, and the gamut 0 sRGB, 1 P3, 2 Rec. 2020. -1
  // means the system the profile claims decides (patch 0042), as for a phone
  // whose screen was not read.
  int dynamic_range = -1;
  int color_gamut = -1;
};

// Per-profile identity settings. Every field is optional; an absent field means
// "report the real value of this machine".
struct BASE_EXPORT Config {
  Config();
  Config(const Config&);
  Config& operator=(const Config&);
  ~Config();

  // True when a configuration was supplied and parsed successfully.
  bool active = false;

  // Stable per-profile seed for deterministic noise.
  uint64_t seed = 0;

  // navigator.hardwareConcurrency
  std::optional<int> hardware_concurrency;

  // navigator.deviceMemory, in GiB.
  std::optional<double> device_memory;

  // performance.memory.jsHeapSizeLimit, in bytes: what V8 sets aside for a page's
  // script on the profile's device (an Android phone's, from its memory; patch 0086).
  // Absent means the machine's.
  std::optional<uint64_t> js_heap_size_limit;

  // WebGPU limits of the profile's card, by their names in GPUSupportedLimits
  // (maxInterStageShaderVariables, ...): an adapter states the smaller of each and
  // the machine's (patch 0090). A phone's, as it was read. Empty means the machine's.
  std::vector<std::pair<std::string, uint64_t>> webgpu_limits;

  // WebGPU features of the profile's card, by their names in GPUFeatureName
  // ("shader-f16", ...): an adapter states only those of the machine's that are
  // among them (patch 0104). A phone's, as it was read. Empty means the machine's.
  std::vector<std::string> webgpu_features;

  // navigator.userAgent and the User-Agent request header. Empty means real.
  std::string user_agent;

  // navigator.platform, e.g. "Win32", "MacIntel", "Linux x86_64". Empty means
  // real.
  std::string navigator_platform;

  // User-Agent Client Hints. Absent means real.
  std::optional<UaData> ua_data;

  // Screen geometry. Absent means real.
  std::optional<ScreenData> screen;

  // Preferred languages, most preferred first, comma separated ("de-DE,de,en").
  // Drives navigator.languages and the Accept-Language header. Empty means
  // real.
  std::string accept_languages;

  // IANA time zone id ("America/New_York"). Empty means real.
  std::string timezone;

  // Font families a page may find installed. Any other installed family is
  // hidden from font-family matching and local() sources. Empty means "all
  // fonts on this machine".
  std::vector<std::string> fonts;

  // A folder of font files that count as installed for this profile, beside the
  // machine's own: the fonts that come with Proteus (the claimed system's own
  // where they may be passed on, and stand-ins with the same measures for the
  // others). The list above still decides which of them a page finds. Empty
  // means none.
  std::string font_dir;

  // Stand-ins for fonts the profile claims but the machine may lack. When a
  // family named here is not installed, the first installed substitute is used
  // in its place, so the family is still found. An installed family always
  // wins over its substitutes.
  std::vector<FontAlias> font_aliases;

  // What the profile's browser has and the kernel does not, given to every page
  // (kernel patch 0040): interfaces, parents before their children, and members
  // of the global object.
  std::vector<AddedInterface> added_interfaces;
  std::vector<AddedMember> added_globals;

  // Names the claimed system answers to with a face of its own, whether or not
  // a font of that name is installed: Android has no Arial and draws "Arial"
  // with Roboto. Name and face; the face is used when it is installed.
  std::vector<std::pair<std::string, std::string>> font_answers;

  // When true, WebRTC may only send traffic through the configured proxy: no
  // direct UDP leaves the machine, so neither a STUN server nor the page can
  // learn the real public or local address.
  bool webrtc_proxy_only = false;

  // Public address to show in WebRTC, normally the proxy's exit address. With
  // |webrtc_proxy_only|, a page then sees the ICE candidates an ordinary browser
  // behind that address would produce (an mDNS host candidate and, when it
  // configured a STUN or TURN server, a server-reflexive one carrying this
  // address) while still no direct UDP leaves the machine. Empty means "show
  // no candidates".
  std::string webrtc_public_ip;

  // A port on 127.0.0.1 where the manager relays UDP through the profile's SOCKS5
  // proxy (UDP ASSOCIATE), 0 for none. With it every WebRTC datagram travels
  // through the proxy, wrapped as SOCKS5 wraps UDP, and none leaves directly
  // (patch 0071): the address sites learn is the proxy's, found the ordinary way.
  int webrtc_udp_relay_port = 0;

  // The same relay's port for HTTP/3, 0 for none. With it a request that may use
  // QUIC behind the profile's SOCKS5 proxy does, through the relay, the proxy finding
  // the site by its name as it does for TCP; no QUIC datagram leaves directly, and no
  // name is looked up on this machine for it (patch 0073).
  int quic_udp_relay_port = 0;

  // Whether canvas readbacks (2D and WebGL) carry seed-derived noise.
  bool canvas_noise = false;

  // Whether offline audio renders carry seed-derived noise.
  bool audio_noise = false;

  // Whether what canvas_noise / audio_noise would touch is withheld instead: a
  // canvas readback of drawn text or 3D comes back blank, an offline render
  // silent. The profile's owner chose that; it implies the matching *_noise, so
  // the same places are reached.
  bool canvas_block = false;
  bool audio_block = false;

  // Whether a page keeps the focus while it is shown, whether or not its window
  // has the system's focus (patch 0079). A profile driven by a script, or one of
  // many side by side, would otherwise be a page that is clicked and typed into
  // while it says it has no focus. A hidden page (a tab behind another) still
  // loses it, as it does in any browser.
  bool keep_focus = false;

  // WEBGL_debug_renderer_info strings. Empty means "report the real GPU".
  std::string webgl_vendor;
  std::string webgl_renderer;

  // What the graphics card named above can do, as WebGL reports it; index 0 is for
  // WebGL 1 contexts and 1 for WebGL 2. Unset means "report the real GPU".
  struct WebGLCaps {
    // getParameter() results by parameter name (a GL enum): one number, or the
    // numbers of an array result. Used only where the real result has that shape.
    std::vector<std::pair<uint32_t, std::vector<double>>> params;
    // The extensions that card offers. With |has_extensions| set, extensions not
    // listed are neither reported nor handed out; listed ones the real GPU lacks
    // stay unavailable.
    bool has_extensions = false;
    std::vector<std::string> extensions;
    // getShaderPrecisionFormat() results: 36 numbers, for the vertex then the
    // fragment shader, for low/medium/high float then low/medium/high int, each
    // as range minimum, range maximum, precision. Empty means the real ones.
    std::vector<int> shader_precision;
  };
  WebGLCaps webgl_caps[2];

  // GPUAdapterInfo.vendor / .architecture ("intel" / "gen-12lp"), which must
  // agree with the WebGL strings. Empty means "report the real GPU".
  std::string webgpu_vendor;
  std::string webgpu_architecture;

  // The speech synthesis voices to report; they differ by operating system.
  // Empty means "report this machine's voices".
  std::vector<Voice> voices;

  // The position navigator.geolocation reports once a site is allowed to ask,
  // in degrees and metres. When set, the machine's own location services are
  // never consulted. Unset means stock behaviour.
  // Phone profile. When set, every page is laid out and reported as on a phone
  // of this size: mobile viewport rules, touch input with |max_touch_points|
  // fingers, the screen from |screen|, a view of |mobile_view_*| CSS pixels at
  // |mobile_device_scale_factor| device pixels each, no plugins.
  bool mobile = false;
  int mobile_max_touch_points = 5;
  double mobile_device_scale_factor = 2.0;
  int mobile_view_width = 0;
  int mobile_view_height = 0;
  // Phones other than Android ones keep the built-in PDF viewer plugins.
  bool mobile_pdf_viewer = false;
  // The phone has a pen besides its touch screen (a Galaxy S Ultra's S Pen):
  // (any-pointer: fine) matches (patch 0093).
  bool mobile_pen = false;

  // Identity of a browser from another vendor. |vendor| replaces
  // navigator.vendor when not empty. |hidden_members| lists, per interface
  // name ("Navigator", "WorkerNavigator", ...), members that browser does not
  // have; they are removed from the interface in every script context. The
  // interface name "globalThis" stands for the global object itself, whose
  // members are the interfaces (EyeDropper) and the window's own functions
  // (showOpenFilePicker); there a name ending in * removes every member that
  // starts with what is before it.
  // |client_hints| false sends no client hint request headers at all and
  // |chrome_object| false leaves pages without window.chrome.
  struct HiddenMembers {
    std::string interface_name;
    std::vector<std::string> members;
  };
  std::string vendor;
  std::vector<HiddenMembers> hidden_members;
  // More ways to name what is removed (patch 0031):
  //  - "window" and "worker" are the global object of a page and of a worker
  //    alone, for what that browser has in one and not in the other;
  //  - an interface name with a dot after it ("Iterator.") is the interface
  //    object itself, where its static members are.
  // A constant cannot be removed once it is there, so the ones named here
  // (|loose_constants|: every hidden member written in capitals) are installed
  // removable everywhere, and |kept_constants| lists, per interface, those that
  // stay: there they are made fixed again, as a constant is.
  std::vector<std::string> loose_constants;
  std::vector<HiddenMembers> kept_constants;
  bool client_hints = true;
  bool chrome_object = true;

  // The network handshake of that other browser: with |safari_transport| the
  // TLS ClientHello and the opening of an HTTP/2 connection are the ones Safari
  // sends (measured from Safari on an iPhone), not Chrome's. A site that
  // compares the handshake with the User-Agent otherwise sees Chrome under a
  // Safari name. Read in the network process.
  bool safari_transport = false;

  // The microphones, cameras and speakers of the profile's machine, in the order
  // enumerateDevices() lists them; index 0 is audio input, 1 video input and 2
  // audio output. With |has_media_devices| set, a page learns which kinds exist
  // from these lists and, once it was allowed to use a kind, reads these labels
  // instead of the names of this machine's hardware. |id| is "default" or
  // "communications" for the entries an operating system adds for its chosen
  // device, and empty for a device itself.
  // For a camera, |width| and |height| are the largest picture it gives: a
  // stand-in camera offers the usual sizes up to that one (0: the size of a
  // computer's camera, or of a phone's).
  struct MediaDevice {
    std::string label;
    std::string id;
    int width = 0;
    int height = 0;
  };
  bool has_media_devices = false;
  std::vector<MediaDevice> media_devices[3];

  // What navigator.getBattery() reports, in place of this machine's battery: a
  // laptop's real charge would otherwise be the same, and change the same way,
  // in every profile running on it. |battery_level| is from 0 to 1. A battery
  // that is not charging loses |battery_drain_per_hour| of its charge every hour
  // counted from |battery_at|, in seconds since the Unix epoch.
  bool has_battery = false;
  bool battery_charging = true;
  double battery_level = 1;
  double battery_drain_per_hour = 0;
  double battery_at = 0;

  // navigator.connection.type and .downlinkMax (megabits per second, 0 for
  // "unlimited"), which only a phone's browser has. Empty means the browser
  // does not have them, as on a desktop computer.
  std::string connection_type;
  double connection_downlink_max = 0;

  // The line of the profile's device, told instead of what is measured (patch
  // 0049): a round trip in milliseconds and a speed in kilobits per second, of
  // a connection Chrome calls "4g". 0 means what is measured is told.
  int connection_rtt_ms = 0;
  int connection_downlink_kbps = 0;

  // What a page reads as the user's choice between a light and a dark look
  // (prefers-color-scheme), in place of this machine's setting (patch 0053):
  // "light" or "dark". Empty means the machine's.
  std::string color_scheme;

  bool has_geolocation = false;
  double geolocation_latitude = 0;
  double geolocation_longitude = 0;
  double geolocation_accuracy = 0;

  // The source JSON as it is forwarded to child processes: deflated, in base64.
  std::string serialized;
};

// Returns the configuration of the current process. Parsed on first use and
// immutable afterwards; safe to call from any thread.
BASE_EXPORT const Config& GetConfig();

}  // namespace base::proteus

#endif  // BASE_PROTEUS_PROTEUS_CONFIG_H_
