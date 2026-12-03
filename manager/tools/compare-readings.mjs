// Lists where two readings of docs/reading.html differ: two machines running the same
// profile, a profile before and after a change, Proteus and Google Chrome.
//
// usage: node compare-readings.mjs <first.json> <second.json> [name of first] [name of second]
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// Every leaf by its path; a list is one leaf, so that an entry more or less shows as
// what was added and removed and not as every later entry having moved.
const flat = (value, path, into) => {
  if (value && typeof value === 'object' && !Array.isArray(value)) {
    for (const key of Object.keys(value)) flat(value[key], path + '/' + key, into);
    if (Object.keys(value).length === 0) into[path] = '{}';
  } else into[path] = value;
  return into;
};

/**
 * The differences as text, and how many readings agree. `skip` leaves out the paths
 * it matches: the readings of the device, when the two browsers are meant to differ there.
 */
export function differences(first, second, firstName, secondName, skip = () => false) {
  const a = flat(first, '', {}), b = flat(second, '', {});
  const width = Math.max(firstName.length, secondName.length) + 1;
  const label = (name) => (name + ':').padEnd(width + 1);
  const lines = [];
  let same = 0;
  for (const key of [...new Set([...Object.keys(a), ...Object.keys(b)])].sort()) {
    if (skip(key)) continue;
    const one = a[key], other = b[key];
    if (JSON.stringify(one) === JSON.stringify(other)) { same++; continue; }
    if (Array.isArray(one) && Array.isArray(other)) {
      const onlyOne = one.filter((entry) => !other.some((x) => JSON.stringify(x) === JSON.stringify(entry)));
      const onlyOther = other.filter((entry) => !one.some((x) => JSON.stringify(x) === JSON.stringify(entry)));
      if (onlyOne.length === 0 && onlyOther.length === 0) lines.push(`${key}\n    same entries, another order\n    ${label(firstName)}${JSON.stringify(one)}\n    ${label(secondName)}${JSON.stringify(other)}`);
      else lines.push(`${key}\n    only ${label(firstName)}${JSON.stringify(onlyOne)}\n    only ${label(secondName)}${JSON.stringify(onlyOther)}`);
      continue;
    }
    lines.push(`${key}\n    ${label(firstName)}${key in a ? JSON.stringify(one) : '(not there)'}\n    ${label(secondName)}${key in b ? JSON.stringify(other) : '(not there)'}`);
  }
  return { same, differ: lines.length, text: [`${same} readings are the same, ${lines.length} differ`, '', ...lines].join('\n') + '\n' };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [firstFile, secondFile, firstName = 'first', secondName = 'second'] = process.argv.slice(2);
  if (!firstFile || !secondFile) { console.error('usage: node compare-readings.mjs <first.json> <second.json> [name of first] [name of second]'); process.exit(2); }
  const read = (file) => JSON.parse(readFileSync(file, 'utf8').replace(/^﻿/, ''));
  process.stdout.write(differences(read(firstFile), read(secondFile), firstName, secondName).text);
}
