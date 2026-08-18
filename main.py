from fastapi import FastAPI, Request, HTTPException
import logging
from sheets import get_client
import gspread

app = FastAPI(title="Smet Sync Webhook Server")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants for column indices (assuming UUID is column A, so everything shifts by 1)
# 1-indexed for gspread
UUID_COL = 1
BLOCK_COL = 9    # I - "Какой блок делает" (was H)
STATUS_COL = 10  # J - "Статус" (was I)

BLOCK_NAMES = ["Склад", "Декораторы", "Закупки", "Поиск промежуточная", "Поиск конечная"]

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Smet Sync Server is running"}

@app.post("/webhook")
async def handle_webhook(request: Request):
    try:
        data = await request.json()
        logger.info(f"Received webhook: {data}")
        
        spreadsheet_id = data.get("spreadsheet_id")
        uuid_val = data.get("uuid")
        row_data = data.get("row_data", [])
        row_index = data.get("row")
        sheet_name = data.get("sheet_name")
        
        gc = get_client()
        source_sh = gc.open_by_key(spreadsheet_id)
        
        # If no UUID, generate one and write it back to the source sheet
        if not uuid_val:
            import uuid
            uuid_val = str(uuid.uuid4())
            logger.info(f"No UUID found for row {row_index}, generating new one: {uuid_val}")
            
            # Write back to source sheet
            source_ws = source_sh.worksheet(sheet_name)
            source_ws.update_cell(row_index, UUID_COL, uuid_val)
            
            # Make sure row_data has the UUID if it was empty
            if not row_data:
                row_data = [uuid_val]
            else:
                row_data[0] = uuid_val
                
        title = source_sh.title
        
        # Determine if source is Main or Block
        is_main = "Сметы_основная" in title
        
        event_name = title.split("::")[0].strip()
        
        if is_main:
            # Sync FROM Main TO Block
            # Which block?
            if len(row_data) >= BLOCK_COL:
                target_block = row_data[BLOCK_COL - 1].strip()
                if target_block in BLOCK_NAMES:
                    target_title = f"{event_name} :: {target_block}"
                    try:
                        target_sh = gc.open(target_title)
                        sync_to_target(target_sh, data.get("sheet_name"), uuid_val, row_data)
                    except gspread.exceptions.SpreadsheetNotFound:
                        logger.error(f"Target block spreadsheet not found: {target_title}")
        else:
            # Sync FROM Block TO Main
            target_title = f"{event_name} :: Сметы_основная"
            try:
                target_sh = gc.open(target_title)
                sync_to_target(target_sh, data.get("sheet_name"), uuid_val, row_data)
            except gspread.exceptions.SpreadsheetNotFound:
                logger.error(f"Main spreadsheet not found: {target_title}")

        return {"status": "success", "processed": True}
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        raise HTTPException(status_code=400, detail=str(e))

def sync_to_target(target_sh, sheet_name, uuid_val, row_data):
    """Finds row by UUID in target sheet and updates it, or appends it."""
    # Try to get the same worksheet name, or fallback to first sheet
    try:
        ws = target_sh.worksheet(sheet_name)
    except gspread.exceptions.WorksheetNotFound:
        # If sheet doesn't exist in block, create it or use first
        ws = target_sh.sheet1
        
    cell = ws.find(uuid_val, in_column=UUID_COL)
    if cell is None:
        # Append new row
        ws.append_row(row_data)
        logger.info(f"Appended new row in {target_sh.title} for UUID {uuid_val}")
    else:
        # Update existing row. We pad row_data if needed.
        # batch_update or update
        ws.update(f'A{cell.row}', [row_data])
        logger.info(f"Updated row {cell.row} in {target_sh.title} for UUID {uuid_val}")

