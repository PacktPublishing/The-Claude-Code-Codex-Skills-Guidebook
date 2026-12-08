/*
 * Stock price collector (Google Sheets + Apps Script)
 * Implements the PRD built with the apps-script-collector skill.
 *
 * > How to use: copy this whole file, paste it into the Apps Script editor, and save.
 *   Then go back to the sheet and refresh; a 'Stock Collector' menu appears at the top.
 *   Click Menu -> 1. Initial setup once, and the tabs, headers, and automatic run are created by themselves.
 *
 * * To change or add symbols, edit only the SYMBOLS list below.
 * * To skip public holidays, add 'YYYY-MM-DD' entries to the HOLIDAYS list below.
 * * Set the sheet's time zone (File -> Settings) to your market's time zone.
 */

// ===== Settings =================================================

// Symbols to collect: name = tab name, code = GOOGLEFINANCE symbol in EXCHANGE:TICKER form.
// Example values (Korea Exchange). Replace with your own, e.g. { name: 'Alphabet', code: 'NASDAQ:GOOGL' }.
var SYMBOLS = [
  { name: 'Samsung Electronics', code: 'KRX:005930' },
  { name: 'SK hynix',            code: 'KRX:000660' }
];

// Data tab headers (PRD section 2)
var HEADERS = ['Date', 'Close', 'Change', 'Change %', 'Open', 'High', 'Low', 'Volume'];

// Log tab
var LOG_SHEET   = 'Log';
var LOG_HEADERS = ['Time', 'Symbol', 'Level', 'Details'];

// Scratch tab for calculating values - hidden because nobody needs to look at it
var SCRATCH_SHEET = '_scratch';

// Function the automatic trigger calls (used to prevent duplicates)
var TRIGGER_HANDLER = 'dailyCollect';
var TRIGGER_HOUR    = 16; // 4 p.m. in the sheet's time zone (pick a time after your market closes)

// Retry rule for late values (PRD exception 1)
var MAX_TRIES = 8;      // maximum retries
var WAIT_MS   = 1500;   // wait per try (ms)

// Public holidays (PRD exception 4). Add 'YYYY-MM-DD' here as needed.
var HOLIDAYS = [
  // e.g. '2026-01-01', '2026-12-25'
];

// ===== Menu =====================================================

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('Stock Collector')
    .addItem('1. Initial setup', 'menuSetup')
    .addItem('2. Collect now', 'menuCollectNow')
    .addSeparator()
    .addItem('3. Turn auto-run on / off', 'menuToggleAuto')
    .addItem('4. Diagnose', 'menuDiagnose')
    .addToUi();
}

// 1. Initial setup: create tabs and headers + register the automatic run (once is enough)
function menuSetup() {
  ensureAllSheets_();
  var created = ensureTrigger_();
  log_('System', 'Info', 'Initial setup done. Auto-run ' + (created ? 'registered' : 'was already registered') + '.');
  SpreadsheetApp.getActiveSpreadsheet().toast(
    'Tabs and headers are ready, and the daily automatic run is on.', 'Initial setup done', 5);
}

// 2. Collect now: collect today's prices once, immediately
function menuCollectNow() {
  var n = collectAll_();
  SpreadsheetApp.getActiveSpreadsheet().toast(
    n + ' symbol(s) processed. See the Log tab for details.', 'Collection done', 5);
}

// 3. Toggle the automatic run on/off
function menuToggleAuto() {
  var ui = SpreadsheetApp.getUi();
  if (hasTrigger_()) {
    removeTriggers_();
    log_('System', 'Info', 'Auto-run turned off.');
    ui.alert('Auto-run is off.\nClick this menu again to turn it back on.');
  } else {
    ensureAllSheets_();
    ensureTrigger_();
    log_('System', 'Info', 'Auto-run turned on. (daily at ' + TRIGGER_HOUR + ':00)');
    ui.alert('Auto-run is on.\nIt collects automatically every day at ' + TRIGGER_HOUR + ':00.');
  }
}

// 4. Diagnose: check the state and report the result
function menuDiagnose() {
  var lines = [];

  // 1) Check tabs
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  for (var i = 0; i < SYMBOLS.length; i++) {
    var ok = !!ss.getSheetByName(SYMBOLS[i].name);
    lines.push('- ' + SYMBOLS[i].name + ' tab: ' + (ok ? 'present' : 'missing'));
  }
  lines.push('- Log tab: ' + (ss.getSheetByName(LOG_SHEET) ? 'present' : 'missing'));

  // 2) Check the automatic run
  lines.push('- Auto-run (' + TRIGGER_HOUR + ':00): ' + (hasTrigger_() ? 'on' : 'off'));

  // 3) Actually fetch one symbol to check the connection
  var test = SYMBOLS[0];
  var q = fetchQuote_(test.code);
  var priceOk = isNum_(q.price);
  lines.push('- Price feed (' + test.name + ' close): ' + (priceOk ? 'OK (' + q.price + ')' : 'no value - try again shortly'));

  var msg = lines.join('\n');
  log_('System', 'Info', 'Diagnose run:\n' + msg);
  SpreadsheetApp.getUi().alert('Diagnose result', msg, SpreadsheetApp.getUi().ButtonSet.OK);
}

// ===== Automatic run entry point ================================

// Function the trigger calls every day at TRIGGER_HOUR
function dailyCollect() {
  ensureAllSheets_();
  collectAll_();
}

// ===== Core collection logic ====================================

// Loop over all symbols and append one row of today's prices each. Returns the number processed.
function collectAll_() {
  var today = new Date();

  // PRD exception 4: skip everything on weekends and holidays
  if (isWeekend_(today)) {
    log_('System', 'Skipped', 'Weekend - not collecting.');
    return 0;
  }
  if (isHoliday_(today)) {
    log_('System', 'Skipped', 'Public holiday - not collecting.');
    return 0;
  }

  var dateStr = formatDate_(today);
  var count = 0;

  for (var i = 0; i < SYMBOLS.length; i++) {
    var sym = SYMBOLS[i];
    try {
      var sheet = getOrCreateDataSheet_(sym.name);

      // PRD exception 4: if today's date is already saved, it is a duplicate, so skip
      if (hasDate_(sheet, dateStr)) {
        log_(sym.name, 'Skipped', dateStr + ' is already saved.');
        count++;
        continue;
      }

      // Fetch the quote (PRD exception 1: retry when values are late)
      var q = fetchQuote_(sym.code);

      // Each field: the value if numeric, otherwise blank (PRD exception 3: a few blanks do not fail the row)
      var price  = isNum_(q.price)      ? q.price      : '';
      var pct    = isNum_(q.changepct)  ? q.changepct  : '';
      var open   = isNum_(q.priceopen)  ? q.priceopen  : '';
      var high   = isNum_(q.high)       ? q.high       : '';
      var low    = isNum_(q.low)        ? q.low        : '';
      var volume = isNum_(q.volume)     ? q.volume     : '';

      // PRD exception 2: derive the change from the change percent (some markets do not return the previous close)
      // previous close = close / (1 + change% / 100),  change = close - previous close
      var change = '';
      if (isNum_(q.price) && isNum_(q.changepct)) {
        var prevClose = q.price / (1 + q.changepct / 100);
        change = Math.round(q.price - prevClose);
      }

      // Append one row: [date, close, change, change %, open, high, low, volume]
      sheet.appendRow([dateStr, price, change, pct, open, high, low, volume]);

      // If some fields are blank, log only which ones (the row is already saved)
      var missing = [];
      if (price  === '') missing.push('Close');
      if (change === '' && price !== '') missing.push('Change (no change %)');
      if (pct    === '') missing.push('Change %');
      if (open   === '') missing.push('Open');
      if (high   === '') missing.push('High');
      if (low    === '') missing.push('Low');
      if (volume === '') missing.push('Volume');

      if (missing.length === 0) {
        log_(sym.name, 'Info', dateStr + ' saved. Close ' + price);
      } else {
        log_(sym.name, 'Warning', dateStr + ' saved (some blanks): ' + missing.join(', '));
      }
      count++;

    } catch (e) {
      // PRD exception 7: every error goes to the Log tab. One symbol failing does not stop the next.
      log_(sym.name, 'Error', String(e && e.message ? e.message : e));
    }
  }
  return count;
}

// Put GOOGLEFINANCE formulas in the scratch tab, let them calculate, and read them with retries until values appear
function fetchQuote_(code) {
  var ss  = SpreadsheetApp.getActiveSpreadsheet();
  var tmp = getScratchSheet_(ss);
  var attrs = ['price', 'changepct', 'priceopen', 'high', 'low', 'volume'];

  // Write six GOOGLEFINANCE formulas side by side in row 1 of the scratch tab
  for (var i = 0; i < attrs.length; i++) {
    tmp.getRange(1, i + 1).setFormula(
      '=GOOGLEFINANCE("' + code + '","' + attrs[i] + '")');
  }

  var result = {};
  for (var t = 0; t < MAX_TRIES; t++) {
    SpreadsheetApp.flush();     // force the formulas to actually calculate
    Utilities.sleep(WAIT_MS);   // wait a moment for values to appear
    var row = tmp.getRange(1, 1, 1, attrs.length).getValues()[0];

    var stillLoading = false;
    result = {};
    for (var j = 0; j < attrs.length; j++) {
      var v = row[j];
      result[attrs[j]] = v;
      // still loading or an error: retry
      if (v === 'Loading...' || v === '#N/A' || v === '' || v === null) {
        stillLoading = true;
      }
    }
    if (!stillLoading) break;   // stop once every value is in
  }

  // Clear the scratch formulas (so they do not affect the next run)
  tmp.getRange(1, 1, 1, attrs.length).clearContent();
  return result;
}

// ===== Sheets, tabs, headers (PRD exception 6: create them if missing) =====

function ensureAllSheets_() {
  for (var i = 0; i < SYMBOLS.length; i++) {
    getOrCreateDataSheet_(SYMBOLS[i].name);
  }
  getOrCreateLogSheet_();
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  getScratchSheet_(ss);
}

function getOrCreateDataSheet_(name) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = ss.getSheetByName(name);
  if (!sheet) sheet = ss.insertSheet(name);
  ensureHeader_(sheet, HEADERS);
  return sheet;
}

function getOrCreateLogSheet_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = ss.getSheetByName(LOG_SHEET);
  if (!sheet) sheet = ss.insertSheet(LOG_SHEET);
  ensureHeader_(sheet, LOG_HEADERS);
  return sheet;
}

// Fill the header (row 1) if it is empty
function ensureHeader_(sheet, headers) {
  var first = sheet.getRange(1, 1).getValue();
  if (first === '' || first === null) {
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
    sheet.getRange(1, 1, 1, headers.length).setFontWeight('bold');
    sheet.setFrozenRows(1);
  }
}

// Scratch tab for calculation (hidden)
function getScratchSheet_(ss) {
  var tmp = ss.getSheetByName(SCRATCH_SHEET);
  if (!tmp) {
    tmp = ss.insertSheet(SCRATCH_SHEET);
    tmp.hideSheet();
  }
  return tmp;
}

// ===== Automatic run trigger (PRD exception 5: no duplicates) =====

function hasTrigger_() {
  var triggers = ScriptApp.getProjectTriggers();
  for (var i = 0; i < triggers.length; i++) {
    if (triggers[i].getHandlerFunction() === TRIGGER_HANDLER) return true;
  }
  return false;
}

// Create a trigger only if none exists. Returns true if one was created.
function ensureTrigger_() {
  if (hasTrigger_()) return false;
  ScriptApp.newTrigger(TRIGGER_HANDLER)
    .timeBased()
    .atHour(TRIGGER_HOUR)
    .everyDays(1)
    .create();
  return true;
}

function removeTriggers_() {
  var triggers = ScriptApp.getProjectTriggers();
  for (var i = 0; i < triggers.length; i++) {
    if (triggers[i].getHandlerFunction() === TRIGGER_HANDLER) {
      ScriptApp.deleteTrigger(triggers[i]);
    }
  }
}

// ===== Log (PRD exception 7: record every situation in the Log tab) =====

function log_(symbol, level, message) {
  try {
    var sheet = getOrCreateLogSheet_();
    var now = formatDateTime_(new Date());
    sheet.appendRow([now, symbol, level, message]);
  } catch (e) {
    // If even logging fails, leave it only in the editor's execution log
    Logger.log('Log failed: ' + e);
  }
}

// ===== Small helpers ============================================

function isNum_(v) {
  return typeof v === 'number' && isFinite(v);
}

function isWeekend_(d) {
  var day = d.getDay(); // 0=Sun, 6=Sat
  return day === 0 || day === 6;
}

function isHoliday_(d) {
  return HOLIDAYS.indexOf(formatDate_(d)) !== -1;
}

// Whether the date already exists in column A of a tab
function hasDate_(sheet, dateStr) {
  var last = sheet.getLastRow();
  if (last < 2) return false; // header only
  var col = sheet.getRange(2, 1, last - 1, 1).getValues();
  for (var i = 0; i < col.length; i++) {
    if (formatCell_(col[i][0]) === dateStr) return true;
  }
  return false;
}

// Format a date as YYYY-MM-DD in the sheet's time zone
function formatDate_(d) {
  var tz = SpreadsheetApp.getActiveSpreadsheet().getSpreadsheetTimeZone();
  return Utilities.formatDate(d, tz, 'yyyy-MM-dd');
}

function formatDateTime_(d) {
  var tz = SpreadsheetApp.getActiveSpreadsheet().getSpreadsheetTimeZone();
  return Utilities.formatDate(d, tz, 'yyyy-MM-dd HH:mm:ss');
}

// Column A may hold a Date object or a string; convert safely to a string
function formatCell_(v) {
  if (v instanceof Date) return formatDate_(v);
  return String(v).trim();
}
