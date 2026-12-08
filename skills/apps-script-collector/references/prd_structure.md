# PRD structure and exception rules (reference)

PRD documents made with this skill follow the 6-section structure below exactly. The reader does not know code, so write everything in everyday language and put column and field mappings in tables.

## The 6 PRD sections

1. **Goal** - data accumulates in the sheet one row at a time at a fixed time, with no human involvement. State the success criterion in one sentence (for example: "every weekday at 4 p.m., exactly one row of prices accumulates for each symbol").
2. **Sheet layout (tabs, columns)** - one data tab per symbol (8 header columns), a log tab (time, symbol, level, details), and a scratch tab for calculation. Table of each column's name and meaning.
3. **Collection rules** - data source (`GOOGLEFINANCE("EXCHANGE:TICKER", attribute)`), the fields and their GOOGLEFINANCE names (close=price, change %=changepct, open=priceopen, high=high, low=low, volume=volume), date format (YYYY-MM-DD), storage (one row per symbol per day, saved as fixed values, not formulas).
4. **Automatic run** - a time-driven trigger runs it daily at a fixed time (default: after market close). The script registers the trigger itself. Duplicate prevention is in the exception section.
5. **Exception handling** - the 7 rules below (keep the wording).
6. **What I must do myself** - create the sheet -> set the time zone -> paste the code -> approve permissions -> turn on the automatic run -> check the next day. Only the human steps, in order.

## The 7 exception rules (must be 100% reflected in the code)

1. **When values are late, wait and retry.** A GOOGLEFINANCE value may still be calculating (`Loading...`) right after execution. Do not treat that as failure; wait briefly and read again. If it is still empty after several retries, then log it. -> Code: the retry loop in `fetchQuote_` (`MAX_TRIES`, `WAIT_MS`).

2. **Derive the change from the change percent.** Some markets (Korean stocks, for example) do not return the previous close directly. Calculate from close and change percent: previous close = close / (1 + change% / 100), change = close - previous close. -> Code: the change calculation in `collectAll_`.

3. **Do not fail a whole row when some fields are empty.** If only one field (volume, say) is missing, save the rest normally and log only the empty fields. -> Code: per-field `isNum_` check, blanks, and the missing-fields log.

4. **Skip weekends, holidays, and dates already saved (duplicates).** Skip days the market is closed, and do not add today's row again if it is already saved. -> Code: `isWeekend_`, `isHoliday_`, `hasDate_`.

5. **Setting up the automatic run several times must not create duplicates.** Before creating a trigger, check whether the same trigger exists; if it does, do not create another. -> Code: `hasTrigger_` check, then `ensureTrigger_`.

6. **Create sheets, tabs, and headers if they are missing.** The script creates missing symbol tabs, the log tab, and headers automatically. -> Code: `ensureAllSheets_`, `getOrCreateDataSheet_`, `ensureHeader_`.

7. **Log every error in a separate 'Log' tab.** Not only value failures, calculation failures, and mid-run errors, but also normal runs and skips, so the sheet alone shows what happened. -> Code: `log_(symbol, level, details)`.
