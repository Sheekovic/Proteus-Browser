<?php
// Keeps the readings people donate from the reading page (docs/reading.html), for the
// build server to pull (release/pull-readings.sh). Served at
// https://proteus-browser.com/readings/ with .htaccess beside it.
//
// POST reading            the reading's JSON, at most MAX_BYTES. Kept as
//                         readings/<day>/<browser>_<system>_<device>_<random>.json in
//                         STORE (the names from the reading itself), and nothing else is kept:
//                         not the sender's address, not a header, not the time of day.
// GET  list?after=<key>   the keys kept after <key>, oldest first, for the puller;
// GET  get?key=<key>      one reading. Both want "Authorization: Bearer <token>", the token
//                         being the one line of STORE/pull-token (made on the server,
//                         never in the repository).
//
// STORE is beside public_html, where the web does not reach. A donated reading is
// anyone's word: it is stored, never used as it comes. Proteus takes nothing from one
// until it has been looked at and agrees with others.

const MAX_BYTES = 4 * 1024 * 1024;
// The most readings kept in one day, so that a flood fills nothing.
const DAILY_LIMIT = 300;
// What every reading of the page holds; anything else is turned away.
const REQUIRED = ['navigator', 'uaData', 'shapes', 'machine'];
// Only the reading page may send readings from a browser.
const ALLOWED_ORIGINS = ['https://sheekovic.github.io', 'https://proteus-browser.com'];
define('STORE', dirname(__DIR__, 2) . '/proteus-readings');

function reply(int $status, array $body): void {
  http_response_code($status);
  header('Content-Type: application/json');
  echo json_encode($body, JSON_UNESCAPED_SLASHES);
  exit;
}

// A part of a file name made from what the sender wrote: letters, digits and the
// characters in $keep only, so nothing in it can reach another folder.
function part($text, int $most = 24, string $keep = '.'): string {
  $text = preg_replace('/[^A-Za-z0-9' . preg_quote($keep, '/') . ']+/', '', is_string($text) ? $text : '');
  return substr(trim($text, '.-'), 0, $most);
}

// browser-version_system-version-arch_device: what the reading says it was read in,
// so a folder of readings can be sorted by eye. It is the sender's word, like the rest.
function name_of(array $reading): string {
  $ua = is_array($reading['uaData'] ?? null) ? $reading['uaData'] : [];
  $high = is_array($ua['high'] ?? null) ? $ua['high'] : [];
  $nav = is_array($reading['navigator'] ?? null) ? $reading['navigator'] : [];
  $agent = is_string($nav['userAgent'] ?? null) ? $nav['userAgent'] : '';
  $browser = $version = '';
  $list = $high['fullVersionList'] ?? $ua['brands'] ?? [];
  foreach ((is_array($list) ? $list : []) as $b) {
    $brand = is_array($b) && is_string($b['brand'] ?? null) ? $b['brand'] : '';
    if ($brand === '' || stripos($brand, 'not') !== false) continue;
    if ($brand === 'Chromium' && $browser !== '') continue;
    $browser = $brand;
    $version = is_string($b['version'] ?? null) ? $b['version'] : '';
  }
  if ($browser === '') {
    foreach (['Edg' => 'Edge', 'OPR' => 'Opera', 'Firefox' => 'Firefox', 'Chrome' => 'Chrome', 'Version' => 'Safari'] as $token => $label) {
      if (preg_match('#\b' . $token . '/([0-9.]+)#', $agent, $m)) { $browser = $label; $version = $m[1]; break; }
    }
  }
  $browser = strtolower(str_replace(['Google ', 'Microsoft '], '', $browser));
  $system = part($high['platform'] ?? $ua['platform'] ?? '', 12);
  if ($system === '') {
    foreach (['Windows', 'Android', 'iPhone', 'iPad', 'Mac', 'Linux', 'CrOS'] as $s) {
      if (stripos($agent, $s) !== false) { $system = $s; break; }
    }
  }
  $device = part($high['model'] ?? '', 24, '.-');
  if ($device === '') {
    $forms = is_array($high['formFactors'] ?? null) ? $high['formFactors'] : [];
    $device = part($forms[0] ?? '', 24) ?: (($ua['mobile'] ?? false) === true ? 'Mobile' : 'Desktop');
  }
  $parts = [
    part($browser, 16) . '-' . part($version, 20),
    implode('-', array_filter([part(strtolower($system), 12), part($high['platformVersion'] ?? '', 12), part($high['architecture'] ?? '', 8)])),
    $device,
  ];
  return implode('_', array_map(fn($p) => trim($p, '-') ?: 'unknown', $parts));
}

function keep(): void {
  if ((int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > MAX_BYTES) reply(413, ['kept' => false, 'why' => 'too large']);
  $text = file_get_contents('php://input', false, null, 0, MAX_BYTES + 1);
  if ($text === false || $text === '' || strlen($text) > MAX_BYTES) reply(413, ['kept' => false, 'why' => 'empty or too large']);
  $reading = json_decode($text, true);
  if (!is_array($reading) || array_is_list($reading)) reply(400, ['kept' => false, 'why' => 'not JSON']);
  foreach (REQUIRED as $key) {
    if (!array_key_exists($key, $reading)) reply(400, ['kept' => false, 'why' => 'not a reading of the reading page']);
  }
  $day = gmdate('Y-m-d');
  $folder = STORE . "/readings/$day";
  if (!is_dir($folder) && !mkdir($folder, 0700, true) && !is_dir($folder)) reply(500, ['kept' => false, 'why' => 'cannot keep it now']);
  if (count(glob("$folder/*.json")) >= DAILY_LIMIT) reply(429, ['kept' => false, 'why' => 'enough readings today; try tomorrow']);
  $name = name_of($reading) . '_' . bin2hex(random_bytes(4)) . '.json';
  if (file_put_contents("$folder/$name.part", $text, LOCK_EX) === false || !rename("$folder/$name.part", "$folder/$name")) {
    reply(500, ['kept' => false, 'why' => 'cannot keep it now']);
  }
  reply(200, ['kept' => true]);
}

function pull(string $op): void {
  $secret = trim((string) @file_get_contents(STORE . '/pull-token'));
  $given = $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '';
  if (strlen($secret) < 32 || !hash_equals("Bearer $secret", $given)) reply(401, ['why' => 'no']);
  if ($op === 'list') {
    $after = (string) ($_GET['after'] ?? '');
    $keys = [];
    foreach (glob(STORE . '/readings/*/*.json') as $path) {
      $key = 'readings/' . basename(dirname($path)) . '/' . basename($path);
      if ($key > $after) $keys[] = $key;
    }
    sort($keys, SORT_STRING);
    reply(200, ['keys' => array_slice($keys, 0, 1000), 'more' => count($keys) > 1000]);
  }
  $key = (string) ($_GET['key'] ?? '');
  if (!preg_match('#^readings/\d{4}-\d{2}-\d{2}/[A-Za-z0-9._-]{1,140}\.json$#', $key)) reply(400, ['why' => 'bad key']);
  $path = STORE . '/' . $key;
  if (!is_file($path)) reply(404, ['why' => 'none']);
  header('Content-Type: application/json');
  readfile($path);
  exit;
}

$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if (in_array($origin, ALLOWED_ORIGINS, true)) {
  header("Access-Control-Allow-Origin: $origin");
  header('Access-Control-Allow-Methods: POST');
  header('Access-Control-Allow-Headers: Content-Type');
}
header('Vary: Origin');
$op = (string) ($_GET['op'] ?? '');
$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
if ($op === 'reading' && $method === 'OPTIONS') { http_response_code(204); exit; }
if ($op === 'reading' && $method === 'POST') keep();
if (($op === 'list' || $op === 'get') && $method === 'GET') pull($op);
reply(404, ['why' => 'nothing here']);
