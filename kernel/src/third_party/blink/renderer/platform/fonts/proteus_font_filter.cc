// Copyright 2026 The Proteus Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "third_party/blink/renderer/platform/fonts/proteus_font_filter.h"

#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "base/containers/flat_map.h"
#include "base/containers/flat_set.h"
#include "base/containers/span.h"
#include "base/no_destructor.h"
#include "base/proteus/proteus_config.h"
#include "base/strings/string_util.h"
#include "third_party/blink/renderer/platform/wtf/text/wtf_string.h"

namespace blink {

namespace {

// Families the browser resolves the CSS generic keywords and its own UI to.
// Always allowed, so ordinary pages render as they would without a font list.
constexpr std::string_view kAlwaysAllowed[] = {
    "serif",      "sans-serif", "sans",        "monospace",
    "cursive",    "fantasy",    "system-ui",   "math",
    "arial",      "times new roman",           "courier new",
    "helvetica",  "times",      "courier",     "ui-sans-serif",
    "ui-serif",   "ui-monospace",              "ui-rounded",
    "emoji",      "fangsong",
};

// The profile's font list in lower case; empty when no list is configured.
const std::vector<std::string>& AllowedFamilies() {
  static const base::NoDestructor<std::vector<std::string>> families([] {
    std::vector<std::string> result;
    for (const std::string& font : base::proteus::GetConfig().fonts) {
      result.push_back(base::ToLowerASCII(font));
    }
    return result;
  }());
  return *families;
}

// Lower-cased family -> its substitutes, as configured by the profile.
using AliasMap = base::flat_map<std::string, std::vector<std::string>>;

const AliasMap& Aliases() {
  static const base::NoDestructor<AliasMap> aliases([] {
    std::vector<AliasMap::value_type> entries;
    for (const base::proteus::FontAlias& alias :
         base::proteus::GetConfig().font_aliases) {
      entries.emplace_back(base::ToLowerASCII(alias.family), alias.substitutes);
    }
    return AliasMap(std::move(entries));
  }());
  return *aliases;
}

const base::flat_set<std::string>& AllowedFamilySet() {
  static const base::NoDestructor<base::flat_set<std::string>> set([] {
    std::vector<std::string> names = AllowedFamilies();
    for (std::string_view name : kAlwaysAllowed) {
      names.emplace_back(name);
    }
    // A family with substitutes is one the profile claims, so it is allowed.
    for (const auto& [family, substitutes] : Aliases()) {
      names.push_back(family);
    }
    return base::flat_set<std::string>(std::move(names));
  }());
  return *set;
}

AtomicString ToAtomic(const std::string& utf8) {
  return AtomicString(String::FromUtf8(base::as_byte_span(utf8)));
}

// Words that name a style of a family rather than a different family. Longer
// words come before their prefixes so the greedy match below takes them whole.
constexpr std::string_view kStyleWords[] = {
    "extralight", "ultralight", "extrabold", "ultrabold", "semibold",
    "demibold",   "hairline",   "regular",   "oblique",   "italic",
    "medium",     "normal",     "light",     "black",     "heavy",
    "roman",      "bold",       "book",      "thin",      "demi",
    "psmt",       "mt",         "ps",
};

// Weight and width words the browser strips from the end of a family name on
// Windows before looking the family up (longer words before their suffixes).
constexpr std::string_view kFamilySuffixWords[] = {
    "ultracondensed", "extracondensed", "semicondensed", "condensed",
    "semiexpanded",   "extraexpanded",  "ultraexpanded", "expanded",
    "extralight",     "ultralight",     "semilight",     "light",
    "extrabold",      "ultrabold",      "demibold",      "semibold",
    "bold",           "thin",           "regular",       "medium",
    "heavy",          "black",
};

// True when |rest|, the part of a font name after its family, consists only of
// style words: "" or " bold italic" or "-boldoblique", but not " mono", which
// would make it the separate family "DejaVu Sans Mono".
bool IsStyleSuffix(std::string_view rest) {
  while (!rest.empty()) {
    if (rest.front() == ' ' || rest.front() == '-') {
      rest.remove_prefix(1);
      continue;
    }
    bool matched = false;
    for (std::string_view word : kStyleWords) {
      if (rest.starts_with(word)) {
        rest.remove_prefix(word.size());
        matched = true;
        break;
      }
    }
    if (!matched) {
      return false;
    }
  }
  return true;
}

// The same for a phone's profile, without the weight words a phone's family
// names do not drop ("Arial Black" is no face of Arial there): what local()
// finds must be what measuring text finds.
constexpr std::string_view kPlainStyleWords[] = {
    "regular", "oblique", "italic", "normal", "roman", "bold", "psmt", "mt", "ps",
};

bool IsPlainStyleSuffix(std::string_view rest) {
  while (!rest.empty()) {
    if (rest.front() == ' ' || rest.front() == '-') {
      rest.remove_prefix(1);
      continue;
    }
    bool matched = false;
    for (std::string_view word : kPlainStyleWords) {
      if (rest.starts_with(word)) {
        rest.remove_prefix(word.size());
        matched = true;
        break;
      }
    }
    if (!matched) {
      return false;
    }
  }
  return true;
}

// Drops one weight or width word from the end of |name| ("corbel light" becomes
// "corbel"). False when it ends in none.
bool DropFamilySuffixWord(std::string& name) {
  for (std::string_view word : kFamilySuffixWords) {
    if (name.size() > word.size() + 1 && name.ends_with(word) &&
        name[name.size() - word.size() - 1] == ' ') {
      name.resize(name.size() - word.size() - 1);
      return true;
    }
  }
  return false;
}

// Number of live generic-family lookups on this thread.
constinit thread_local int g_generic_lookup_depth = 0;

}  // namespace

ProteusGenericFontLookupScope::ProteusGenericFontLookupScope(bool generic)
    : generic_(generic) {
  if (generic_) {
    ++g_generic_lookup_depth;
  }
}

ProteusGenericFontLookupScope::~ProteusGenericFontLookupScope() {
  if (generic_) {
    --g_generic_lookup_depth;
  }
}

// Proteus: see patch 0100. Whether the profile is an Android phone's, whose font
// list (fonts.xml) answers the generic names and a few names of other systems'
// fonts, and no font's own name: three Galaxies did not find Roboto, Noto Sans,
// Noto Serif or Noto Color Emoji by name, nor a family with a style word on the
// end ("Arial Black").
namespace {
bool IsAndroidPhone() {
  const base::proteus::Config& proteus = base::proteus::GetConfig();
  return proteus.active && proteus.mobile && proteus.ua_data &&
         proteus.ua_data->platform == "Android";
}

// Whether the profile is an iPhone's (a phone's without client hints, as Safari
// has none): Safari there did not find "Arial Black" either.
bool IsIphone() {
  const base::proteus::Config& proteus = base::proteus::GetConfig();
  return proteus.active && proteus.mobile && !proteus.ua_data &&
         (proteus.user_agent.find("iPhone") != std::string::npos ||
          proteus.user_agent.find("iPad") != std::string::npos);
}
}  // namespace

bool ProteusIsAppleSystemFontName(const AtomicString& family) {
  if (family.empty() || family[0] != '-' || !IsIphone()) {
    return false;
  }
  const std::string name = base::ToLowerASCII(family.Utf8());
  return name == "-apple-system" || name == "-apple-menu" ||
         name == "-apple-status-bar";
}

bool ProteusIsFontFamilyHidden(const AtomicString& family) {
  if (AllowedFamilies().empty() || family.empty() ||
      g_generic_lookup_depth > 0) {
    return false;
  }
  std::string name = base::ToLowerASCII(family.Utf8());
  // An Android profile claims Noto Color Emoji for its emoji (patch 0064), which
  // are looked up as a generic family's font is; by name a phone has no such
  // family.
  const bool android = IsAndroidPhone();
  if (android && name == "noto color emoji") {
    return true;
  }
  if (AllowedFamilySet().contains(name)) {
    return false;
  }
  // A phone does not drop a style word from a family's name.
  if (android || IsIphone()) {
    return true;
  }
  // The browser itself accepts a family name with a weight or width word on
  // the end ("Corbel Light", "Bahnschrift SemiBold Condensed") by dropping the
  // word and asking for that style of the family. Such a name must be as
  // visible as its family, or measuring text would disagree with local().
  for (int dropped = 0; dropped < 2 && DropFamilySuffixWord(name); ++dropped) {
    if (AllowedFamilySet().contains(name)) {
      return false;
    }
  }
  return true;
}

bool ProteusIsUniqueFontNameHidden(const AtomicString& name) {
  if (AllowedFamilies().empty() || name.empty()) {
    return false;
  }
  // A full font name starts with its family ("Arial Bold"); a PostScript name
  // does so with the spaces removed ("Arial-BoldMT", "DejaVuSans-Bold").
  const std::string full = base::ToLowerASCII(name.Utf8());
  std::string compact_full;
  base::RemoveChars(full, " ", &compact_full);
  // A phone's profile: as measuring text finds them (patch 0100), local() finds
  // no Noto Color Emoji on Android and no family with a weight word on the end.
  const bool android = IsAndroidPhone();
  const bool phone = android || IsIphone();
  if (android && compact_full.starts_with("notocoloremoji")) {
    return true;
  }
  auto style_suffix = [phone](std::string_view rest) {
    return phone ? IsPlainStyleSuffix(rest) : IsStyleSuffix(rest);
  };
  for (const std::string& family : AllowedFamilySet()) {
    std::string compact_family;
    base::RemoveChars(family, " ", &compact_family);
    if (full.starts_with(family) &&
        style_suffix(std::string_view(full).substr(family.size()))) {
      return false;
    }
    if (compact_full.starts_with(compact_family) &&
        style_suffix(
            std::string_view(compact_full).substr(compact_family.size()))) {
      return false;
    }
  }
  return true;
}

Vector<AtomicString> ProteusFontFamilySubstitutes(const AtomicString& family) {
  Vector<AtomicString> result;
  if (Aliases().empty() || family.empty()) {
    return result;
  }
  // "Segoe UI Light" is a face of Segoe UI that Windows answers to as a family.
  // Where the family is a stand-in there is no such face, and the name got
  // nothing: a page measuring text did not find a font that local() found. The
  // name is drawn with what its family is drawn with.
  std::string name = base::ToLowerASCII(family.Utf8());
  auto it = Aliases().find(name);
  for (int dropped = 0;
       it == Aliases().end() && dropped < 2 && DropFamilySuffixWord(name);
       ++dropped) {
    it = Aliases().find(name);
  }
  if (it != Aliases().end()) {
    for (const std::string& substitute : it->second) {
      result.push_back(ToAtomic(substitute));
    }
  }
  return result;
}

Vector<AtomicString> ProteusUniqueFontNameSubstitutes(const AtomicString& name) {
  Vector<AtomicString> result;
  if (Aliases().empty() || name.empty()) {
    return result;
  }
  const std::string original = name.Utf8();
  const std::string full = base::ToLowerASCII(original);
  // The plain face of each stand-in, tried after the styled ones.
  Vector<AtomicString> plain;
  for (const auto& [family, substitutes] : Aliases()) {
    if (!full.starts_with(family)) {
      continue;
    }
    // Keep the style part ("" or " Bold Italic") and put it on the substitute.
    const std::string_view style =
        std::string_view(original).substr(family.size());
    if (!IsStyleSuffix(std::string_view(full).substr(family.size()))) {
      continue;
    }
    for (const std::string& substitute : substitutes) {
      result.push_back(ToAtomic(substitute + std::string(style)));
      // A font's full name is often its family and "Regular" ("Arimo Regular"),
      // so the family alone names no face, and a stand-in need not have the
      // face asked for ("Arimo Light"). A font the profile has must still be
      // found by local(), as it is found by measuring.
      plain.push_back(ToAtomic(substitute + " Regular"));
      if (!style.empty()) {
        plain.push_back(ToAtomic(substitute));
      }
    }
  }
  for (const AtomicString& face : plain) {
    result.push_back(face);
  }
  return result;
}

}  // namespace blink
