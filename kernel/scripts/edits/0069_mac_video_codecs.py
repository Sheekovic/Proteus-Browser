"""Applies the in-place edit of patch 0069 to a Chromium checkout: a Mac profile's
WebRTC video codecs have a Mac's shape.

RTCRtpSender.getCapabilities("video") and every offer list the codecs the graphics
card encodes, with the levels the card's encoder reports. Google Chrome on a Mac
(Apple silicon, macOS 26.6) was read to list H.264 High at level 5.2
(profile-level-id 640034) and H.265 Main at level 6.2 (level-id 186), and no H.265
Main 10: Chrome's Mac encoder reports fixed sizes, the same on every Apple-silicon
Mac. A Mac profile on a Windows machine with a card listed that card's own: H.264
High at 5.1, H.265 at 6.0 and H.265 Main 10, which no Mac shows.

For a Mac profile the levels of what the machine encodes are now a Mac's, and H.265
Main 10 is not offered. A codec the machine does not encode is not added: offering
it would promise a call that then cannot send.
usage: 0069_mac_video_codecs.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
FACTORY = "third_party/blink/renderer/platform/peerconnection/rtc_video_encoder_factory.cc"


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


edit(
    FACTORY,
    '#include "base/location.h"\n',
    '#include "base/location.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    FACTORY,
    "SupportedFormats GetSupportedFormatsInternal(\n",
    "// Proteus: see patch 0069. A Mac profile's codecs have a Mac's levels, and no\n"
    "// H.265 Main 10, as Google Chrome on an Apple-silicon Mac lists them.\n"
    "void ProteusMacFormats(SupportedFormats& formats) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.mobile ||\n"
    "      !proteus.navigator_platform.starts_with(\"Mac\")) {\n"
    "    return;\n"
    "  }\n"
    "  for (size_t i = formats.sdp_formats.size(); i-- > 0;) {\n"
    "    webrtc::SdpVideoFormat& format = formats.sdp_formats[i];\n"
    "    if (format.name == webrtc::kH264CodecName) {\n"
    "      const std::optional<webrtc::H264ProfileLevelId> id =\n"
    "          webrtc::ParseSdpForH264ProfileLevelId(format.parameters);\n"
    "      if (id && id->profile == webrtc::H264Profile::kProfileHigh) {\n"
    "        const std::optional<std::string> mac_id =\n"
    "            webrtc::H264ProfileLevelIdToString(webrtc::H264ProfileLevelId(\n"
    "                id->profile, webrtc::H264Level::kLevel5_2));\n"
    "        if (mac_id) {\n"
    "          format.parameters[webrtc::kH264FmtpProfileLevelId] = *mac_id;\n"
    "        }\n"
    "      }\n"
    "    }\n"
    "#if BUILDFLAG(RTC_USE_H265)\n"
    "    if (format.name == webrtc::kH265CodecName) {\n"
    "      if (formats.profiles[i] == media::HEVCPROFILE_MAIN10) {\n"
    "        formats.profiles.erase(formats.profiles.begin() + i);\n"
    "        formats.sdp_formats.erase(formats.sdp_formats.begin() + i);\n"
    "        formats.min_resolutions.erase(formats.min_resolutions.begin() + i);\n"
    "        formats.max_resolutions.erase(formats.max_resolutions.begin() + i);\n"
    "        continue;\n"
    "      }\n"
    "      format.parameters[webrtc::kH265FmtpLevelId] =\n"
    "          webrtc::H265LevelToString(webrtc::H265Level::kLevel6_2);\n"
    "    }\n"
    "#endif  // BUILDFLAG(RTC_USE_H265)\n"
    "  }\n"
    "}\n"
    "\n"
    "SupportedFormats GetSupportedFormatsInternal(\n",
)

edit(
    FACTORY,
    "  DCHECK_EQ(supported_formats.profiles.size(),\n"
    "            supported_formats.sdp_formats.size());\n"
    "  DCHECK_EQ(supported_formats.profiles.size(),\n"
    "            supported_formats.min_resolutions.size());\n",
    "  ProteusMacFormats(supported_formats);  // Proteus: see patch 0069.\n"
    "\n"
    "  DCHECK_EQ(supported_formats.profiles.size(),\n"
    "            supported_formats.sdp_formats.size());\n"
    "  DCHECK_EQ(supported_formats.profiles.size(),\n"
    "            supported_formats.min_resolutions.size());\n",
)
