---
name: apps-script-collector
description: "Builds, without the user writing code, a system that collects data such as stock prices, exchange rates, or indexes into Google Sheets every day using Apps Script. Use for requests like \"collect stock data automatically in Google Sheets\", \"gather daily prices with Apps Script\", \"accumulate closing prices with GOOGLEFINANCE\", \"build a no-code collector\", \"make a PRD and Apps Script code\". Use it whenever the user wants no-code automation that periodically appends data to a sheet, even if they never say \"PRD\" or \"Apps Script\". Outputs, in order: a PRD document, paste-ready Apps Script code, and an install guide listing only what the user must do. (If the goal is a chatbot summary alert, a periodic briefing skill fits better.)"
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# Building an Apps Script data collector

## What this skill does

Designs and implements, with only Google Sheets and Apps Script, an automatic collector that appends data to a sheet at a fixed time every day with no human involvement. Stock prices are the typical target, but anything `GOOGLEFINANCE` can return (stock prices, indexes, exchange rates) works with the same frame.

The target user usually **does not know code.** So the result must be "copy, paste, done", and every explanation must be in everyday language. Minimize jargon; when you must use a term, explain it briefly.

## Configure before first use

| Item | What to decide |
|---|---|
| Market and symbols | The shipped template uses two Korea Exchange stocks (`KRX:005930`, `KRX:000660`) as tested example values. Replace `SYMBOLS` with your own symbols in `EXCHANGE:TICKER` form, for example `NASDAQ:GOOGL`. |
| Collection time | `TRIGGER_HOUR` in the sheet's time zone. Pick a time safely after your market closes (the example: 4 p.m. for a market that closes at 3:30 p.m.). |
| Sheet time zone | The sheet's time zone (File -> Settings) must match the market's, or the trigger hour means a different local time. |
| Holidays | Fill `HOLIDAYS` with your market's holidays in `YYYY-MM-DD` form. |
| Labels | Tab names, headers, and menu labels are in English in the template. Translate them if your users read another language. |

## Three outputs (always in this order)

1. **PRD document** (`chapN_PRD.md` or a name the user gives) - a plan that fixes what will be built.
2. **Paste-ready Apps Script code** (`.gs`) - one paste creates the tabs, symbols, and automatic run by itself.
3. **Install and run guide** (`.md`) - a short guide listing, in order, only what the user does.

Each step must reflect the previous one exactly. In particular, **every exception rule in the PRD must be 100% reflected in the code**, and every menu item and behavior in the code must be explained in the install guide. The three documents must never contradict each other.

## Step 1: Take the input (what, where, when)

Before starting, fix these three. If the user already said them, do not ask again; use them. Ask only for what is missing. If the user appears to be away (a scheduled run, for example), choose reasonable defaults and state those assumptions at the top of the documents.

- **What (items to collect)**: the symbols/targets and the fields. Stock default: close, change, change percent, open, high, low, volume, date.
- **Where (data source)**: by default `GOOGLEFINANCE("EXCHANGE:TICKER", attribute)`. Other markets and currencies differ only in the code format.
- **When (run time)**: by default after market close, safely after the closing time in the sheet's time zone.

## Step 2: Write the PRD

Read `references/prd_structure.md` and follow its structure. The PRD always has these 6 sections: goal / sheet layout (tabs, columns) / collection rules / automatic run / exception handling / what I must do myself.

**The exception section must contain all 7 rules** (text and reasons in `references/prd_structure.md`): retry when values are late, derive the change from the change percent, do not fail a whole row when some fields are empty, skip weekends, holidays, and duplicate dates, prevent duplicate triggers, create sheets/tabs/headers automatically, log every error in a 'Log' tab.

The reader does not know code, so write in everyday language and put column layouts and field mappings in tables. `references/prd_example.md` is a finished example for two stocks; read it as a format reference.

## Step 3: Generate the Apps Script code

`references/apps_script_template.gs` is a finished template. Based on it, change only `SYMBOLS`, the headers, `TRIGGER_HOUR`, and similar settings to match the target, source, and time from step 1. The template already satisfies:

- **Done with one paste**: refresh the sheet and a `Stock Collector` menu appears at the top; `1. Initial setup` alone creates the tabs, headers, and automatic run.
- **Four menu items**: 1. Initial setup / 2. Collect now / 3. Turn auto-run on/off / 4. Diagnose.
- **All 7 exception rules are in the code** (template comments show which function holds which rule).

`GOOGLEFINANCE` is a cell function, so Apps Script cannot call it directly. The template writes the formulas into a hidden scratch tab, lets the sheet calculate them, and reads them back with retries until values appear (`fetchQuote_`). Keep this pattern.

## Step 4: Write the install and run guide

Follow `references/install_guide_template.md`. Write **only what the user does**, in order, briefly. Do not leave out: setting the sheet's time zone to the market's (so the trigger hour is the intended local time), pasting the whole code, refreshing and checking the menu, approving permissions in `1. Initial setup`, and verifying with `2. Collect now`. Include what the four menu items are for and "if values look wrong, check the Log tab".

## Delivery

Deliver the three files to the user, and save them in the user's project folder if one is connected. At the end, give one caution: the code has been written but not run here, so after pasting, run `2. Collect now` and check the Log tab to see whether the market returns `changepct` (change percent) for your symbols. A "Change %" blank warning means it does not, and the Change column cannot be derived.
