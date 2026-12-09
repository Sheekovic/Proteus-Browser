<?php
// Keeps the readings people donate from the reading page (docs/reading.html), for the
// build server to pull (release/pull-readings.sh). Served at
// https://proteus-browser.com/readings/ with .htaccess beside it.
//
// POST reading            the reading's JSON, at most MAX_BYTES. Kept as
//                         readings/<day>/<random>.json in STORE, and nothing else is kept:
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
  $bytes = random_bytes(16);
  $bytes[6] = chr((ord($bytes[6]) & 0x0f) | 0x40);
  $bytes[8] = chr((ord($bytes[8]) & 0x3f) | 0x80);
  $name = vsprintf('%s%s-%s-%s-%s-%s%s%s', str_split(bin2hex($bytes), 4)) . '.json';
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
  if (!preg_match('#^readings/\d{4}-\d{2}-\d{2}/[0-9a-f-]{36}\.json$#', $key)) reply(400, ['why' => 'bad key']);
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
