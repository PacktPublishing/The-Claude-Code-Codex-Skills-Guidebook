# Stock price collector - PRD (product requirements document)

Document: chap5_PRD.md
Date: 2026-07-10
Stack: Google Sheets + Apps Script
Symbols: Samsung Electronics, SK hynix (Korea Exchange; example values)
Automatic run: daily at 4 p.m. (after market close, sheet time zone = market time zone)

---

## 1. Goal

Every day after the market closes, prices for Samsung Electronics and SK hynix accumulate in a Google Sheet automatically, with no human involvement.

- Prices come directly from the `GOOGLEFINANCE` function inside Google Sheets. No external program or paid data service.
- Every day at 4 p.m., Apps Script runs by itself and appends that day's row to each data tab.
- Each day, yesterday's row stays and today's row is added, so a dated record keeps accumulating.
- Someone who does not know code can open the sheet and see each symbol's price history as a table.

Success criterion: with nobody clicking anything, exactly one row of that day's prices accumulates for each symbol every weekday at 4 p.m.

---

## 2. Sheet layout (tabs, columns)

One Google Sheet holds three kinds of tabs (the name tags at the bottom).

### 2-1. Data tabs - `Samsung Electronics`, `SK hynix`

One tab per symbol. Each tab has the 8 columns below. Row 1 is the header; dated records accumulate below it, one row each.

| Column | Header | Description |
|------|-----------|------|
| A | Date | Price date (e.g. 2026-07-10) |
| B | Close | Last trade price of the day |
| C | Change | Amount up or down from the previous close |
| D | Change % | Percent change from the previous day |
| E | Open | Opening price of the day |
| F | High | Highest price of the day |
| G | Low | Lowest price of the day |
| H | Volume | Number of shares traded that day |

### 2-2. Log tab - `Log`

Records when the automatic run happened and whether there was a problem. To find a cause, look only at this tab.

| Column | Header | Description |
|------|-----------|------|
| A | Time | Date and time of the record |
| B | Symbol | Which symbol was being processed |
| C | Level | One of Info / Warning / Error |
| D | Details | A human-readable description of what happened |

### 2-3. Symbol list (optional)

To make adding symbols easy later, keep symbol names and codes in one place. This stage covers only two symbols: Samsung Electronics (`KRX:005930`) and SK hynix (`KRX:000660`).

---

## 3. Collection rules

What to fetch, from where, and how.

- **Data source**: every price comes from the sheet's `GOOGLEFINANCE("EXCHANGE:TICKER", attribute)` function.
  - Samsung Electronics = `KRX:005930`
  - SK hynix = `KRX:000660`
- **Fields** and their GOOGLEFINANCE names:
  - Close = `price` (latest trade price)
  - Change % = `changepct` (percent change from the previous day)
  - Open = `priceopen`
  - High = `high`
  - Low = `low`
  - Volume = `volume`
- **Change** is not returned directly by GOOGLEFINANCE for these stocks, so the script calculates it from change % and close. (Calculation rule in section 5.)
- **Date** is the day the script runs, always in `YYYY-MM-DD` format (e.g. 2026-07-10).
- **Storage**: one row per symbol per day. After fetching, save the numbers as fixed values, not formula results, so yesterday's record keeps yesterday's values when prices change.
- **Location**: append a new row at the bottom of each symbol's data tab.

---

## 4. Automatic run

- Use an Apps Script **time-driven trigger** to run the collection function automatically **every day around 4 p.m.** (This market closes at 3:30 p.m., so 4 p.m. is after values settle.)
- The script registers the trigger itself. Nobody has to click a run button each time.
- When it runs, the script goes through each symbol, fetches prices, appends that day's row to each tab, and records the result in the log tab.
- The duplicate-trigger rule is in section 5.

---

## 5. Exception handling

The script must follow these rules.

1. **When values are late, wait and retry.** A GOOGLEFINANCE value may still be calculating (`Loading...`) right after execution. Do not treat that as failure; wait briefly and read again. If it is still empty after several retries, then log it.

2. **Derive the change from the change percent.** These stocks do not return the previous close directly, so the change cannot be fetched. Calculate it from close and change percent instead.
   - Previous close = close / (1 + change% / 100)
   - Change = close - previous close
   - So as long as change % and close are fine, the script fills in the change by itself.

3. **Do not fail a whole row when some fields are empty.** If only volume is missing, for example, save the other values (close, open, and so on) normally. Leave the empty cell blank and log only which field was empty. Do not throw away a whole day's record because of one field.

4. **Skip weekends, holidays, and dates already saved (duplicates).** Skip days the market is closed, such as Saturday and Sunday. If today's date is already saved in that symbol's tab, skip instead of adding it again (so the same date never appears twice). Log the "skipped" reason too.

5. **Setting up the automatic run several times must not create duplicates.** Before creating a trigger, check whether the same trigger is already registered. If it is, do not create a new one. That way, running setup several times still runs the script once at 4 p.m., and no day gets two rows.

6. **Create sheets, tabs, and headers if they are missing.** If a symbol tab (Samsung Electronics, SK hynix) or the log tab is missing at run time, the script creates it. If a header row is empty, it fills in the column names defined in section 2. It must work without anyone drawing a table first.

7. **Log every error in a separate 'Log' tab.** Values that never arrived, failed calculations, problems midway: record every situation in the log tab. Record normal runs too ("saved symbol X at time Y"), so the sheet alone shows what happened.

---

## 6. What I must do myself

The script handles the code, but a person has to do some one-time preparation. Do it in order.

1. **Create a new Google Sheet.** In Google Drive, create a blank spreadsheet and give it a recognizable name (e.g. "Stock price collector"). No need to create tabs or tables (the script does it). Set its time zone to the market's time zone in File -> Settings.

2. **Open Apps Script.** In that sheet, click `Extensions -> Apps Script` in the top menu to open the script editor.

3. **Paste the code from the next step.** Paste the script code created in the next step into the editor and save. (This stage's output is this PRD only; there is no code yet.)

4. **Approve permissions (once).** The first time the script runs, Google asks whether to allow it to access the sheet. Approve with your account. Without this approval, the automatic run cannot work.

5. **Run the trigger registration.** Run the function that registers the trigger once (explained in the next step). From then on it runs automatically every day at 4 p.m.

6. **Check the next day.** The day after registering, check by eye that a new row appeared in each symbol tab and a normal record is in the log tab. If values look wrong, find the cause in the log tab.

In short, a person does "create the sheet -> paste the code -> approve permissions -> turn on the automatic run once", and after that the sheet fills itself.
