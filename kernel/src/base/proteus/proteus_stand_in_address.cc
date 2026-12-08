// Copyright 2026 The Proteus Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "base/proteus/proteus_stand_in_address.h"

#include <map>
#include <vector>

#include "base/no_destructor.h"
#include "base/synchronization/lock.h"

namespace base::proteus {

namespace {

constexpr uint32_t kFirst = 0xC6120000;  // 198.18.0.0
constexpr uint32_t kMask = 0xFFFE0000;   // /15
// 198.18.0.1 up to 198.19.255.254: neither the range's first nor its last.
constexpr uint32_t kCount = 0x20000 - 2;

struct Table {
  Lock lock;
  std::map<std::string, uint32_t, std::less<>> by_name;
  std::vector<std::string> names;  // names[i] has address kFirst + 1 + i
  uint32_t next = 0;
};

Table& GetTable() {
  static NoDestructor<Table> table;
  return *table;
}

}  // namespace

uint32_t StandInAddressFor(std::string_view host) {
  Table& table = GetTable();
  AutoLock hold(table.lock);
  if (auto found = table.by_name.find(host); found != table.by_name.end()) {
    return found->second;
  }
  const uint32_t index = table.next;
  table.next = (table.next + 1) % kCount;
  if (index < table.names.size()) {
    table.by_name.erase(table.names[index]);
    table.names[index] = std::string(host);
  } else {
    table.names.emplace_back(host);
  }
  const uint32_t address = kFirst + 1 + index;
  table.by_name.emplace(std::string(host), address);
  return address;
}

std::optional<std::string> NameForStandInAddress(uint32_t address) {
  if (!IsStandInAddress(address) || address == kFirst) {
    return std::nullopt;
  }
  const uint32_t index = address - kFirst - 1;
  Table& table = GetTable();
  AutoLock hold(table.lock);
  if (index >= table.names.size()) {
    return std::nullopt;
  }
  return table.names[index];
}

bool IsStandInAddress(uint32_t address) {
  return (address & kMask) == kFirst;
}

}  // namespace base::proteus
