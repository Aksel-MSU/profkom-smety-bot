// This script should be added to the Google Spreadsheet via Extensions -> Apps Script
// Set up an installable "On edit" trigger for the `onEditTrigger` function.

const WEBHOOK_URL = "https://your-server-url.com/webhook"; // REPLACE THIS LATER

function onEditTrigger(e) {
  if (!e) return;
  
  const sheet = e.source.getActiveSheet();
  const range = e.range;
  const row = range.getRow();
  
  // We need to capture the UUID of the row. Let's assume UUID is always in Column A (index 1)
  const uuidCell = sheet.getRange(row, 1);
  const uuid = uuidCell.getValue();
  
  // Get all values for this row (assuming max 20 columns for now)
  const maxCols = sheet.getLastColumn();
  let rowData = [];
  if (maxCols > 0) {
    rowData = sheet.getRange(row, 1, 1, maxCols).getValues()[0];
  }
  
  const payload = {
    "spreadsheet_id": e.source.getId(),
    "sheet_name": sheet.getName(),
    "row": row,
    "col": range.getColumn(),
    "old_value": e.oldValue,
    "new_value": e.value,
    "uuid": uuid,
    "row_data": rowData
  };
  
  const options = {
    "method": "post",
    "contentType": "application/json",
    "payload": JSON.stringify(payload)
  };
  
  try {
    UrlFetchApp.fetch(WEBHOOK_URL, options);
  } catch (err) {
    Logger.log("Error sending webhook: " + err);
  }
}

