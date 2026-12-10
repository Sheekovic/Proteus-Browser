"""Applies the in-place edit of patch 0104 to a Chromium checkout: a profile's WebGPU
adapter states only the features its card was read to have.

adapter.features, the list of optional abilities a card has, was the machine's for
every profile but for the three compression formats patch 0058 takes from a desktop
card. A phone's card has fewer: an iPhone (Safari 27.2, read 2026-12-10) stated 21,
among them none of a desktop card's dual-source-blending, subgroups or
chromium-experimental-* ones that Chrome on a Windows machine states.

The profile can now give its card's features (webgpuFeatures in the config, by their
names in GPUFeatureName): an adapter states only those of the machine's that are among
them, and a device cannot be asked for with another, as with a card that lacks it.
Only taken away: a feature the machine's card lacks is not claimed (an iPhone's ASTC
and ETC2), as a page that asks for it would be refused.

And patch 0090's limits: an adapter stated the smaller of the card's and the machine's
for every limit, which for the two alignments (minUniformBufferOffsetAlignment,
minStorageBufferOffsetAlignment) is the stronger claim, not the weaker: an iPhone's 32
under a machine's 256 would have told a page it may use 32, and a device asked for with
it would be refused. For a limit whose name begins with "min" the larger is stated now.

And Safari names an iPhone's card in adapter.info's device and description as well
("apple", like its vendor and architecture), where an iPhone profile's were empty.
usage: 0104_a_phones_webgpu_features.py <chromium-src-dir>   (after 0058 and 0090)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
ADAPTER = "third_party/blink/renderer/modules/webgpu/gpu_adapter.cc"
LIMITS = "third_party/blink/renderer/modules/webgpu/gpu_supported_limits.cc"
INFO = "third_party/blink/renderer/modules/webgpu/gpu_adapter_info.cc"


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
    ADAPTER,
    "    auto feature_name_enum_optional =\n"
    "        GPUSupportedFeatures::ToV8FeatureNameEnum(f);\n"
    "    if (feature_name_enum_optional) {\n"
    "      features->AddFeatureName(\n"
    "          V8GPUFeatureName(feature_name_enum_optional.value()));\n",
    "    auto feature_name_enum_optional =\n"
    "        GPUSupportedFeatures::ToV8FeatureNameEnum(f);\n"
    "    // Proteus: see patch 0104. Only the features of the profile's card.\n"
    "    if (feature_name_enum_optional && proteus.active &&\n"
    "        !proteus.webgpu_features.empty()) {\n"
    "      const std::string_view name =\n"
    "          V8GPUFeatureName(feature_name_enum_optional.value()).AsCStr();\n"
    "      bool on_card = false;\n"
    "      for (const std::string& card_feature : proteus.webgpu_features) {\n"
    "        if (card_feature == name) {\n"
    "          on_card = true;\n"
    "          break;\n"
    "        }\n"
    "      }\n"
    "      if (!on_card) {\n"
    "        continue;\n"
    "      }\n"
    "    }\n"
    "    if (feature_name_enum_optional) {\n"
    "      features->AddFeatureName(\n"
    "          V8GPUFeatureName(feature_name_enum_optional.value()));\n",
)

edit(
    LIMITS,
    "  // Proteus: see patch 0090. The smaller of each limit of the profile's card\n"
    "  // and the machine's.\n",
    "  // Proteus: see patches 0090 and 0104. The weaker of each limit of the\n"
    "  // profile's card and the machine's: the smaller, but for an alignment (a\n"
    "  // name beginning with \"min\"), where it is the larger.\n",
)
edit(
    LIMITS,
    "    if (limits_.name != UndefinedLimitValue<T>() &&                \\\n"
    "        static_cast<uint64_t>(limits_.name) > card_value) {        \\\n",
    "    if (limits_.name != UndefinedLimitValue<T>() &&                \\\n"
    "        (limit_name.starts_with(\"min\")                             \\\n"
    "             ? static_cast<uint64_t>(limits_.name) < card_value     \\\n"
    "             : static_cast<uint64_t>(limits_.name) > card_value)) { \\\n",
)
edit(
    INFO,
    "// Proteus: |real| unless the profile overrides this field.\n",
    "// Proteus: see patch 0104. For an iPhone's profile (a phone's without client\n"
    "// hints, as Safari has none) that names its card, that name, as Safari gives\n"
    "// it for the device and the description too; |real| otherwise.\n"
    "static String ProteusSafariAdapterField(const String& real) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || proteus.ua_data ||\n"
    "      proteus.webgpu_vendor.empty()) {\n"
    "    return real;\n"
    "  }\n"
    "  return String::FromUtf8(base::as_byte_span(proteus.webgpu_vendor));\n"
    "}\n"
    "\n"
    "// Proteus: |real| unless the profile overrides this field.\n",
)
edit(
    INFO,
    "      device_(device),\n"
    "      description_(description),\n",
    "      device_(ProteusSafariAdapterField(device)),\n"
    "      description_(ProteusSafariAdapterField(description)),\n",
)
