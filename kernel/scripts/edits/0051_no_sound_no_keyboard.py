"""Applies the in-place edits of patch 0051 to a Chromium checkout: what a machine
without a sound card, and a Linux machine's keyboard, tell a page.

A profile of a Windows computer on a Linux server was read beside itself on a Windows
desktop, and two readings were the machine's:

- `new AudioContext().sampleRate` was 44,100 and not 48,000. A machine without any
  sound output gives Chrome nothing to ask, and Chrome then takes the parameters it
  keeps for a device that is not there, which are a compact disc's. A profile names
  speakers (enumerateDevices() lists them), so its page now gets what speakers nearly
  always give: 48,000 samples a second, two channels, ten milliseconds.
- `navigator.keyboard.getLayoutMap()` had 49 keys and not 48. Without a window Chrome
  on Linux reads its built-in layout, which has a yen key no US keyboard has, and on
  Linux the key beside the left Shift types "<" where Windows says "\\". A profile
  that claims Windows has the 48 keys of a US keyboard on Windows.
usage: 0051_no_sound_no_keyboard.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
PLATFORM_CC = "content/renderer/renderer_blink_platform_impl.cc"
DEVICE_CC = "content/renderer/media/renderer_webaudiodevice_impl.cc"
LAYOUT_CC ="ui/events/keycodes/dom/dom_keyboard_layout_map_ozone.cc"


def edit(rel, old, new):
    path = SRC / rel
    text = path.read_text(encoding="utf-8")
    if new in text:
        print("already applied:", rel)
        return
    if text.count(old) != 1:
        sys.exit("anchor not found exactly once in %s: %r" % (rel, old))
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    print("edited:", rel)


# 1. The speakers a profile names, where the machine has none.
edit(
    PLATFORM_CC,
    '#include "base/numerics/safe_conversions.h"\n',
    '#include "base/numerics/safe_conversions.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    PLATFORM_CC,
    "  return blink::AudioDeviceFactory::GetInstance()\n"
    "      ->GetOutputDeviceInfo(render_frame->GetWebFrame()->GetLocalFrameToken(),\n"
    "                            std::string())\n"
    "      .output_params();\n",
    "  const media::OutputDeviceInfo info =\n"
    "      blink::AudioDeviceFactory::GetInstance()->GetOutputDeviceInfo(\n"
    "          render_frame->GetWebFrame()->GetLocalFrameToken(), std::string());\n"
    "  // Patch 0051: a machine without sound output answers with the parameters of\n"
    "  // a device that is not there (44,100 samples a second). A profile that names\n"
    "  // speakers answers as speakers do.\n"
    "  if (const base::proteus::Config& config = base::proteus::GetConfig();\n"
    "      config.has_media_devices && !config.media_devices[2].empty() &&\n"
    "      (info.device_status() != media::OUTPUT_DEVICE_STATUS_OK ||\n"
    "       info.output_params().format() == media::AudioParameters::AUDIO_FAKE)) {\n"
    "    return media::AudioParameters(\n"
    "        media::AudioParameters::AUDIO_PCM_LOW_LATENCY,\n"
    "        media::ChannelLayoutConfig::Stereo(), 48000, 480);\n"
    "  }\n"
    "  return info.output_params();\n",
)

# The context itself takes its rate from the sink it was given, which on such a
# machine is the same absent device.
edit(
    DEVICE_CC,
    '#include "base/memory/ptr_util.h"\n',
    '#include "base/memory/ptr_util.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    DEVICE_CC,
    "  original_sink_params_ = device_info.output_params();\n",
    "  original_sink_params_ = device_info.output_params();\n"
    "  // Patch 0051: the parameters of a device that is not there are not what a\n"
    "  // profile's speakers give.\n"
    "  if (const base::proteus::Config& config = base::proteus::GetConfig();\n"
    "      config.has_media_devices && !config.media_devices[2].empty() &&\n"
    "      original_sink_params_.IsValid() &&\n"
    "      (status != media::OUTPUT_DEVICE_STATUS_OK ||\n"
    "       original_sink_params_.format() ==\n"
    "           media::AudioParameters::AUDIO_FAKE)) {\n"
    "    original_sink_params_ = GetFallbackAudioParameters();\n"
    "  }\n",
)

# 2. The keys of a US keyboard on Windows, for a profile that claims Windows.
edit(
    LAYOUT_CC,
    '#include "base/containers/flat_map.h"\n',
    '#include "base/containers/flat_map.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    LAYOUT_CC,
    "  CHECK_EQ(keyboard_layout_index, 0U, base::NotFatalUntil::M163);\n"
    "\n"
    "  ui::KeyboardLayoutEngine* const keyboard_layout_engine =\n",
    "  CHECK_EQ(keyboard_layout_index, 0U, base::NotFatalUntil::M163);\n"
    "\n"
    "  // Patch 0051: Windows gives a US keyboard no yen key, and a backslash for\n"
    "  // the key beside the left Shift.\n"
    '  if (base::proteus::GetConfig().navigator_platform == "Win32") {\n'
    "    if (dom_code == ui::DomCode::INTL_YEN) {\n"
    "      return ui::DomKey::NONE;\n"
    "    }\n"
    "    if (dom_code == ui::DomCode::INTL_BACKSLASH) {\n"
    "      return ui::DomKey::FromCharacter('\\\\');\n"
    "    }\n"
    "  }\n"
    "\n"
    "  ui::KeyboardLayoutEngine* const keyboard_layout_engine =\n",
)
