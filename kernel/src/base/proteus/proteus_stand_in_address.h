// Copyright 2026 The Proteus Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef BASE_PROTEUS_PROTEUS_STAND_IN_ADDRESS_H_
#define BASE_PROTEUS_PROTEUS_STAND_IN_ADDRESS_H_

#include <cstdint>
#include <optional>
#include <string>
#include <string_view>

#include "base/base_export.h"

namespace base::proteus {

// HTTP/3 through the profile's relay (patch 0073). Behind a SOCKS5 proxy a site's
// name is found by the proxy, never on this machine; QUIC, though, is given an
// address to send to. Each name is given a stand-in IPv4 address of its own, from
// 198.18.0.0/15 (a range set aside for tests, which no site has), and the UDP
// socket sent to such an address sends the name to the proxy instead.
//
// Addresses are numbers in host order (198.18.0.1 is 0xC6120001). The table holds
// the names of the latest 131,070 addresses given; an older one's address is given
// to a new name.

// The stand-in address of `host`, the same each time it is asked for.
BASE_EXPORT uint32_t StandInAddressFor(std::string_view host);

// The name `address` stands in for, or none when it is not a stand-in given out.
BASE_EXPORT std::optional<std::string> NameForStandInAddress(uint32_t address);

// Whether `address` is in the stand-ins' range, given out or not.
BASE_EXPORT bool IsStandInAddress(uint32_t address);

}  // namespace base::proteus

#endif  // BASE_PROTEUS_PROTEUS_STAND_IN_ADDRESS_H_
