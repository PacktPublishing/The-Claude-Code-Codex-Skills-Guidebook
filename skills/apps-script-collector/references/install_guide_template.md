# Install and run guide (only what you do)

The code is ready. Follow these 6 steps and you are done; after that, the sheet fills itself every day at the set time.

1. **Create a new Google Sheet**
   In Google Drive, create a blank spreadsheet. Any name works (for example "Stock price collector"). No need to draw a table; the code creates it.

2. **Check the time zone (so the run time is your market's local time)**
   In the sheet menu `File -> Settings`, set the time zone to **your market's time zone** and save.

3. **Paste the code**
   In the sheet, open `Extensions -> Apps Script`. Delete whatever is in the editor, **paste the whole content** of the `.gs` file you received, and **save** (disk icon).

4. **Go back to the sheet and refresh**
   Refresh the sheet tab in your browser; a new **`Stock Collector`** menu appears at the top.

5. **Click 1. Initial setup once**
   Click `Stock Collector -> 1. Initial setup`. The first time, Google asks for permission; **allow** it with your account. This one click creates the tabs, headers, and automatic run.

6. **Check with 2. Collect now**
   Click `Stock Collector -> 2. Collect now` and see whether a row appears right away. If each symbol's tab gets today's row and the `Log` tab says "saved", it works.

From then on, it collects automatically every day at the set time with no further action.

---

## Menu items

- **1. Initial setup** - creates the tabs and headers and turns on the daily automatic run. Click it once at the start.
- **2. Collect now** - collects one row of today's prices immediately, without waiting.
- **3. Turn auto-run on / off** - pause or resume the daily automatic collection.
- **4. Diagnose** - checks whether the tabs, automatic run, and price feed are working and shows the result. If something looks wrong, click this first.

## Good to know

- When values look wrong or empty, the **`Log` tab** says why.
- **Weekends, holidays**, and **dates already saved** are skipped automatically. Clicking 1. Initial setup several times does not create duplicate automatic runs.
- **To change or add symbols**, add `{ name: 'tab name', code: 'EXCHANGE:TICKER' }` to the `SYMBOLS` list at the top of the code.
- **To skip public holidays**, add dates like `'2026-01-01'` to the `HOLIDAYS` list at the top of the code.
