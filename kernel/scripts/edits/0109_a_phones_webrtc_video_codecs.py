"""Applies the in-place edits of patch 0109 to a Chromium checkout: an Android profile's
WebRTC video codecs have a phone's shape.

RTCRtpSender.getCapabilities("video"), RTCRtpReceiver.getCapabilities("video") and
every offer list the codecs the browser sends and receives: the software ones, then
those of the machine's video hardware, with the levels its encoder reports. Three
Galaxies (S25 Ultra, S26 Ultra, Z Fold7, Chrome 158, read 2026-12-10) list the same:

  sending     VP9 profile 0 only; H.264 High at level 5.2 (640034); H.265 Main at
              level 5.1 (level-id 153); no H.265 Main 10
  receiving   VP9 profiles 0, 1 and 3 among the software codecs, profile 2 after
              them among the hardware ones (before H.264 High); H.265 Main at
              level 5 (level-id 150), Main 10 at 6 (180)

An S25 Ultra profile on Windows with an NVIDIA card listed VP9 profile 2 among the
codecs it sends (this machine's libvpx has high bit depth, Android's has not), H.264
High at 5.1, H.265 Main and Main 10 at 6, and received VP9 profile 2 among the
software codecs and H.265 Main at 6.

For an Android profile the levels of what the machine encodes are now a phone's
(rtc_video_encoder_factory.cc, beside patch 0069's Mac levels), H.265 Main 10 and VP9
profile 2 are not offered for sending, and the codecs received are listed in a
phone's order with a phone's H.265 Main level (video_codec_factory.cc). Nothing the
machine cannot send or receive is added: offering it would promise a call that then
cannot run; a lower level than the machine's only asks for less.
usage: 0109_a_phones_webrtc_video_codecs.py <chromium-src-dir>   (after 0069)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
ENCODERS = "third_party/blink/renderer/platform/peerconnection/rtc_video_encoder_factory.cc"
ADAPTERS = "third_party/blink/renderer/platform/peerconnection/video_codec_factory.cc"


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


# The machine's encoders: a phone's levels, and no H.265 Main 10.
edit(
    ENCODERS,
    "SupportedFormats GetSupportedFormatsInternal(\n",
    "// Proteus: see patch 0109. An Android profile's hardware codecs have a phone's\n"
    "// levels, and no H.265 Main 10, as three Galaxies list them.\n"
    "void ProteusAndroidFormats(SupportedFormats& formats) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || !proteus.ua_data ||\n"
    '      proteus.ua_data->platform != "Android") {\n'
    "    return;\n"
    "  }\n"
    "  for (size_t i = formats.sdp_formats.size(); i-- > 0;) {\n"
    "    webrtc::SdpVideoFormat& format = formats.sdp_formats[i];\n"
    "    if (format.name == webrtc::kH264CodecName) {\n"
    "      const std::optional<webrtc::H264ProfileLevelId> id =\n"
    "          webrtc::ParseSdpForH264ProfileLevelId(format.parameters);\n"
    "      if (id && id->profile == webrtc::H264Profile::kProfileHigh) {\n"
    "        const std::optional<std::string> phone_id =\n"
    "            webrtc::H264ProfileLevelIdToString(webrtc::H264ProfileLevelId(\n"
    "                id->profile, webrtc::H264Level::kLevel5_2));\n"
    "        if (phone_id) {\n"
    "          format.parameters[webrtc::kH264FmtpProfileLevelId] = *phone_id;\n"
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
    "          webrtc::H265LevelToString(webrtc::H265Level::kLevel5_1);\n"
    "    }\n"
    "#endif  // BUILDFLAG(RTC_USE_H265)\n"
    "  }\n"
    "}\n"
    "\n"
    "SupportedFormats GetSupportedFormatsInternal(\n",
)

edit(
    ENCODERS,
    "  ProteusMacFormats(supported_formats);  // Proteus: see patch 0069.\n",
    "  ProteusMacFormats(supported_formats);  // Proteus: see patch 0069.\n"
    "  ProteusAndroidFormats(supported_formats);  // Proteus: see patch 0109.\n",
)

# Software and hardware together: what a phone sends and receives, in its order.
edit(
    ADAPTERS,
    '#include "base/strings/string_util.h"\n',
    '#include "base/strings/string_util.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    ADAPTERS,
    "std::vector<webrtc::SdpVideoFormat> MergeFormats(\n",
    "// Proteus: see patch 0109.\n"
    "bool ProteusAndroidProfile() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && proteus.mobile && proteus.ua_data &&\n"
    '         proteus.ua_data->platform == "Android";\n'
    "}\n"
    "\n"
    "bool ProteusIsVp9Profile2(const webrtc::SdpVideoFormat& format) {\n"
    "  if (!base::EqualsCaseInsensitiveASCII(format.name, webrtc::kVp9CodecName)) {\n"
    "    return false;\n"
    "  }\n"
    '  const auto profile = format.parameters.find("profile-id");\n'
    '  return profile != format.parameters.end() && profile->second == "2";\n'
    "}\n"
    "\n"
    "// A phone's libvpx sends VP9 profile 0 only.\n"
    "void ProteusPhoneSendFormats(std::vector<webrtc::SdpVideoFormat>& formats) {\n"
    "  if (ProteusAndroidProfile()) {\n"
    "    std::erase_if(formats, ProteusIsVp9Profile2);\n"
    "  }\n"
    "}\n"
    "\n"
    "// A phone receives VP9 profile 2 with its hardware, listed before H.264 High,\n"
    "// and asks for H.265 Main at level 5.\n"
    "void ProteusPhoneReceiveFormats(std::vector<webrtc::SdpVideoFormat>& formats) {\n"
    "  if (!ProteusAndroidProfile()) {\n"
    "    return;\n"
    "  }\n"
    "  const auto vp9 =\n"
    "      std::find_if(formats.begin(), formats.end(), ProteusIsVp9Profile2);\n"
    "  if (vp9 != formats.end()) {\n"
    "    webrtc::SdpVideoFormat moved = *vp9;\n"
    "    formats.erase(vp9);\n"
    "    const auto high = std::find_if(\n"
    "        formats.begin(), formats.end(),\n"
    "        [](const webrtc::SdpVideoFormat& format) {\n"
    "          if (!base::EqualsCaseInsensitiveASCII(format.name,\n"
    "                                                webrtc::kH264CodecName)) {\n"
    "            return false;\n"
    "          }\n"
    "          const auto id =\n"
    "              format.parameters.find(webrtc::kH264FmtpProfileLevelId);\n"
    "          return id != format.parameters.end() &&\n"
    '                 id->second.starts_with("64");\n'
    "        });\n"
    "    formats.insert(high, std::move(moved));\n"
    "  }\n"
    "  for (webrtc::SdpVideoFormat& format : formats) {\n"
    "    if (!base::EqualsCaseInsensitiveASCII(format.name,\n"
    "                                          webrtc::kH265CodecName)) {\n"
    "      continue;\n"
    "    }\n"
    "    const auto profile = format.parameters.find(webrtc::kH265FmtpProfileId);\n"
    '    if (profile != format.parameters.end() && profile->second == "1") {\n'
    '      format.parameters[webrtc::kH265FmtpLevelId] = "150";\n'
    "    }\n"
    "  }\n"
    "}\n"
    "\n"
    "std::vector<webrtc::SdpVideoFormat> MergeFormats(\n",
)

edit(
    ADAPTERS,
    "  std::vector<webrtc::SdpVideoFormat> GetSupportedFormats() const override {\n"
    "    std::vector<webrtc::SdpVideoFormat> software_formats =\n"
    "        software_encoder_factory_.GetSupportedFormats();\n"
    "    return hardware_encoder_factory_\n"
    "               ? MergeFormats(software_formats,\n"
    "                              hardware_encoder_factory_->GetSupportedFormats())\n"
    "               : software_formats;\n"
    "  }\n",
    "  std::vector<webrtc::SdpVideoFormat> GetSupportedFormats() const override {\n"
    "    std::vector<webrtc::SdpVideoFormat> software_formats =\n"
    "        software_encoder_factory_.GetSupportedFormats();\n"
    "    std::vector<webrtc::SdpVideoFormat> formats =\n"
    "        hardware_encoder_factory_\n"
    "            ? MergeFormats(software_formats,\n"
    "                           hardware_encoder_factory_->GetSupportedFormats())\n"
    "            : software_formats;\n"
    "    ProteusPhoneSendFormats(formats);  // Proteus: see patch 0109.\n"
    "    return formats;\n"
    "  }\n",
)

edit(
    ADAPTERS,
    "  std::vector<webrtc::SdpVideoFormat> GetSupportedFormats() const override {\n"
    "    std::vector<webrtc::SdpVideoFormat> software_formats =\n"
    "        software_decoder_factory_.GetSupportedFormats();\n"
    "    return hardware_decoder_factory_\n"
    "               ? MergeFormats(software_formats,\n"
    "                              hardware_decoder_factory_->GetSupportedFormats())\n"
    "               : software_formats;\n"
    "  }\n",
    "  std::vector<webrtc::SdpVideoFormat> GetSupportedFormats() const override {\n"
    "    std::vector<webrtc::SdpVideoFormat> software_formats =\n"
    "        software_decoder_factory_.GetSupportedFormats();\n"
    "    std::vector<webrtc::SdpVideoFormat> formats =\n"
    "        hardware_decoder_factory_\n"
    "            ? MergeFormats(software_formats,\n"
    "                           hardware_decoder_factory_->GetSupportedFormats())\n"
    "            : software_formats;\n"
    "    ProteusPhoneReceiveFormats(formats);  // Proteus: see patch 0109.\n"
    "    return formats;\n"
    "  }\n",
)
