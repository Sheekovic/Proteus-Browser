"""Applies the in-place edit of patch 0070 to a Chromium checkout: a profile keeps a
list of the fingerprinting interfaces each site read.

A profile's owner cannot see what a site measured. Blink already counts, once per
page, each use of the interfaces sites read to tell machines apart (canvas images,
WebGL's parameters, audio rendering, the screen, navigator's fields, devices, local
fonts) and hands those counts to the browser process with the page's load timings.
The page itself is not changed and cannot see any of this.

In the browser process, for an active Proteus profile, the counts that name a
fingerprinting interface are now appended to "Proteus Reads.jsonl" in the profile's
folder, one line per page or frame report: the time, the top site, the frame's
origin and the interfaces read. The manager shows them per site. The file stops
growing at 4 MiB; the manager clears it.

speechSynthesis.getVoices() had no count; it now has one, so voice lists are seen
too.
usage: 0070_fingerprint_reads.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
TRACKER = "components/page_load_metrics/browser/page_load_tracker.cc"
SPEECH = "third_party/blink/renderer/modules/speech/speech_synthesis.cc"

# The counts that name a fingerprinting interface, and the name the file gives each.
READS = [
    ("kCanvasToDataURL", "canvas.toDataURL"),
    ("kCanvasToBlob", "canvas.toBlob"),
    ("kOffscreenCanvasConvertToBlob", "offscreenCanvas.convertToBlob"),
    ("kCanvas2DGetImageData", "canvas.getImageData"),
    ("kCanvas2DMeasureText", "canvas.measureText"),
    ("kCanvas2DIsPointInPath", "canvas.isPointInPath"),
    ("kWebGLRenderingContextGetParameter", "webgl.getParameter"),
    ("kWebGLDebugRendererInfo", "webgl.debugRendererInfo"),
    ("kWebGLRenderingContextGetShaderPrecisionFormat", "webgl.getShaderPrecisionFormat"),
    ("kV8WebGLRenderingContext_GetSupportedExtensions_Method", "webgl.getSupportedExtensions"),
    ("kV8WebGLRenderingContext_GetExtension_Method", "webgl.getExtension"),
    ("kWebGPURequestAdapter", "webgpu.requestAdapter"),
    ("kV8OfflineAudioContext_Constructor", "audio.OfflineAudioContext"),
    ("kOfflineAudioContextStartRendering", "audio.startRendering"),
    ("kAudioContextCreateAnalyser", "audio.createAnalyser"),
    ("kV8AudioBuffer_GetChannelData_Method", "audio.getChannelData"),
    ("kAudioContextBaseLatency", "audio.baseLatency"),
    ("kNavigatorUserAgent", "navigator.userAgent"),
    ("kNavigatorPlatform", "navigator.platform"),
    ("kNavigatorLanguages", "navigator.languages"),
    ("kNavigatorHardwareConcurrency", "navigator.hardwareConcurrency"),
    ("kNavigatorDeviceMemory", "navigator.deviceMemory"),
    ("kNavigatorMaxTouchPoints", "navigator.maxTouchPoints"),
    ("kNavigatorPlugins", "navigator.plugins"),
    ("kNavigatorMimeTypes", "navigator.mimeTypes"),
    ("kNavigatorVendor", "navigator.vendor"),
    ("kNavigatorDoNotTrack", "navigator.doNotTrack"),
    ("kNavigatorUAData_GetHighEntropyValues", "userAgentData.getHighEntropyValues"),
    ("kV8Screen_Width_AttributeGetter", "screen.width"),
    ("kV8Screen_AvailWidth_AttributeGetter", "screen.availWidth"),
    ("kV8Screen_ColorDepth_AttributeGetter", "screen.colorDepth"),
    ("kWindowDevicePixelRatio", "window.devicePixelRatio"),
    ("kScreenOrientationType", "screen.orientation"),
    ("kV8Window_MatchMedia_Method", "window.matchMedia"),
    ("kMediaDevicesEnumerateDevices", "mediaDevices.enumerateDevices"),
    ("kV8HTMLMediaElement_CanPlayType_Method", "media.canPlayType"),
    ("kV8MediaCapabilities_DecodingInfo_Method", "mediaCapabilities.decodingInfo"),
    ("kRTCPeerConnectionConstructorCompliant", "webrtc.RTCPeerConnection"),
    ("kV8Window_QueryLocalFonts_Method", "fonts.queryLocalFonts"),
    ("kV8Element_GetClientRects_Method", "element.getClientRects"),
    ("kV8Range_GetClientRects_Method", "range.getClientRects"),
    ("kSpeechSynthesis_GetVoices_Method", "speechSynthesis.getVoices"),
    ("kBatteryStatusGetBattery", "navigator.getBattery"),
    ("kGetGamepads", "navigator.getGamepads"),
    ("kKeyboardApiGetLayoutMap", "keyboard.getLayoutMap"),
    ("kV8Permissions_Query_Method", "permissions.query"),
    ("kNetInfoEffectiveType", "connection.effectiveType"),
    ("kNetInfoRtt", "connection.rtt"),
    ("kPersistentStorageEstimate", "storage.estimate"),
    ("kDateTimeFormat", "intl.DateTimeFormat"),
]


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
    TRACKER,
    '#include "base/check_op.h"\n',
    '#include "base/check_op.h"\n'
    '#include "base/files/file_util.h"\n'
    '#include "base/json/json_writer.h"\n'
    '#include "base/no_destructor.h"\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/task/sequenced_task_runner.h"\n'
    '#include "base/task/thread_pool.h"\n'
    '#include "base/values.h"\n'
    '#include "content/public/browser/browser_context.h"\n'
    '#include "third_party/blink/public/mojom/use_counter/metrics/web_feature.mojom-shared.h"\n',
)

table = "".join(
    '    {blink::mojom::WebFeature::%s, "%s"},\n' % (feature, name) for feature, name in READS
)

edit(
    TRACKER,
    "void PageLoadTracker::UpdateFeaturesUsage(\n",
    "// Proteus: see patch 0070. The fingerprinting interfaces a page read are kept in\n"
    "// the profile's folder, for the profile's owner to see.\n"
    "namespace {\n"
    "\n"
    "struct ProteusRead {\n"
    "  blink::mojom::WebFeature feature;\n"
    "  const char* name;\n"
    "};\n"
    "\n"
    "constexpr ProteusRead kProteusReads[] = {\n"
    + table +
    "};\n"
    "\n"
    "constexpr int64_t kProteusReadsMaxBytes = 4 * 1024 * 1024;\n"
    "\n"
    "const char* ProteusReadName(const blink::UseCounterFeature& feature) {\n"
    "  if (feature.type() != blink::mojom::UseCounterFeatureType::kWebFeature) {\n"
    "    return nullptr;\n"
    "  }\n"
    "  for (const ProteusRead& read : kProteusReads) {\n"
    "    if (static_cast<blink::UseCounterFeature::EnumValue>(read.feature) ==\n"
    "        feature.value()) {\n"
    "      return read.name;\n"
    "    }\n"
    "  }\n"
    "  return nullptr;\n"
    "}\n"
    "\n"
    "void ProteusAppendReads(const base::FilePath& file, const std::string& line) {\n"
    "  const std::optional<int64_t> size = base::GetFileSize(file);\n"
    "  if (!size) {\n"
    "    base::WriteFile(file, line);\n"
    "    return;\n"
    "  }\n"
    "  if (*size + static_cast<int64_t>(line.size()) > kProteusReadsMaxBytes) {\n"
    "    return;\n"
    "  }\n"
    "  base::AppendToFile(file, line);\n"
    "}\n"
    "\n"
    "void ProteusKeepReads(content::RenderFrameHost* rfh,\n"
    "                      const std::vector<blink::UseCounterFeature>& features) {\n"
    "  if (!base::proteus::GetConfig().active || !rfh) {\n"
    "    return;\n"
    "  }\n"
    "  base::ListValue reads;\n"
    "  for (const blink::UseCounterFeature& feature : features) {\n"
    "    if (const char* name = ProteusReadName(feature)) {\n"
    "      reads.Append(name);\n"
    "    }\n"
    "  }\n"
    "  if (reads.empty()) {\n"
    "    return;\n"
    "  }\n"
    "  content::RenderFrameHost* top = rfh->GetOutermostMainFrame();\n"
    "  base::DictValue entry;\n"
    "  entry.Set(\"t\", static_cast<double>(\n"
    "                      base::Time::Now().InMillisecondsSinceUnixEpoch()));\n"
    "  entry.Set(\"site\", (top ? top : rfh)->GetLastCommittedOrigin().Serialize());\n"
    "  entry.Set(\"frame\", rfh->GetLastCommittedOrigin().Serialize());\n"
    "  entry.Set(\"reads\", std::move(reads));\n"
    "  std::optional<std::string> json = base::WriteJson(entry);\n"
    "  if (!json) {\n"
    "    return;\n"
    "  }\n"
    "  json->push_back('\\n');\n"
    "  static base::NoDestructor<scoped_refptr<base::SequencedTaskRunner>> writer(\n"
    "      base::ThreadPool::CreateSequencedTaskRunner(\n"
    "          {base::MayBlock(), base::TaskPriority::BEST_EFFORT,\n"
    "           base::TaskShutdownBehavior::CONTINUE_ON_SHUTDOWN}));\n"
    "  (*writer)->PostTask(\n"
    "      FROM_HERE,\n"
    "      base::BindOnce(&ProteusAppendReads,\n"
    "                     rfh->GetBrowserContext()->GetPath().Append(\n"
    "                         FILE_PATH_LITERAL(\"Proteus Reads.jsonl\")),\n"
    "                     std::move(*json)));\n"
    "}\n"
    "\n"
    "}  // namespace\n"
    "\n"
    "void PageLoadTracker::UpdateFeaturesUsage(\n",
)

edit(
    TRACKER,
    "    const std::vector<blink::UseCounterFeature>& new_features) {\n"
    "  for (const auto& observer : observers_) {\n"
    "    observer->OnFeaturesUsageObserved(rfh, new_features);\n"
    "  }\n",
    "    const std::vector<blink::UseCounterFeature>& new_features) {\n"
    "  ProteusKeepReads(rfh, new_features);\n"
    "  for (const auto& observer : observers_) {\n"
    "    observer->OnFeaturesUsageObserved(rfh, new_features);\n"
    "  }\n",
)

edit(
    SPEECH,
    "const HeapVector<Member<SpeechSynthesisVoice>>& SpeechSynthesis::getVoices() {\n",
    "const HeapVector<Member<SpeechSynthesisVoice>>& SpeechSynthesis::getVoices() {\n"
    "  // Proteus: see patch 0070. A read of the voice list is counted, so the\n"
    "  // profile's list of fingerprinting reads shows it.\n"
    "  if (GetSupplementable()) {\n"
    "    UseCounter::Count(GetSupplementable(),\n"
    "                      WebFeature::kSpeechSynthesis_GetVoices_Method);\n"
    "  }\n",
)
