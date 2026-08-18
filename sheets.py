import gspread
import os
import uuid
import logging

logger = logging.getLogger(__name__)

# Replace 'credentials.json' with the path to your service account key file
CREDENTIALS_FILE = 'credentials.json'

import json

def get_client():
    """Initializes and returns a gspread client."""
    # First, try to load from Environment Variable (for cloud deployment)
    creds_env = os.environ.get("GOOGLE_CREDENTIALS_JSON")
    if creds_env:
        try:
            creds_dict = json.loads(creds_env)
            return gspread.service_account_from_dict(creds_dict)
        except json.JSONDecodeError:
            logger.error("Failed to parse GOOGLE_CREDENTIALS_JSON environment variable.")
            
    # Fallback to local file
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError(f"Missing credentials. Either set GOOGLE_CREDENTIALS_JSON env var or place {CREDENTIALS_FILE} here.")
    return gspread.service_account(filename=CREDENTIALS_FILE)

def setup_new_event(event_name: str, admin_emails: list[str]):
    """
    Creates a new set of spreadsheets for an event.
    (In a full implementation, you'd use Google Drive API to put them in a folder).
    """
    gc = get_client()
    
    # 1. Create Main Spreadsheet
    main_name = f"{event_name} :: Сметы_основная"
    main_sh = gc.create(main_name)
    logger.info(f"Created main sheet: {main_name} ({main_sh.id})")
    
    # 2. Create Block Spreadsheets
    blocks = ["Склад", "Декораторы", "Закупки", "Поиск промежуточная", "Поиск конечная"]
    block_sheets = {}
    
    for block in blocks:
        b_name = f"{event_name} :: {block}"
        b_sh = gc.create(b_name)
        block_sheets[block] = b_sh.id
        logger.info(f"Created block sheet: {b_name} ({b_sh.id})")
        
        # Share with admins
        for email in admin_emails:
            b_sh.share(email, perm_type='user', role='writer')
            
    # Share main sheet
    for email in admin_emails:
        main_sh.share(email, perm_type='user', role='writer')

    # TODO: Add headers to sheets (UUID, Item, Quantity, Block, Status, etc.)
    
    return {
        "main_sheet_id": main_sh.id,
        "block_sheets": block_sheets
    }

def add_uuid_to_new_rows(sheet_id: str, worksheet_name: str):
    """
    Scans a worksheet for rows without a UUID and adds one.
    This could be called when a webhook detects a new row.
    """
    gc = get_client()
    sh = gc.open_by_key(sheet_id)
    ws = sh.worksheet(worksheet_name)
    
    # Assuming UUID is in column A (index 1)
    # This is just an example logic
    records = ws.get_all_values()
    updates = []
    
    for i, row in enumerate(records):
        if i == 0: continue # Skip header
        if not row or not row[0]: # If UUID is missing
            new_uuid = str(uuid.uuid4())
            updates.append({
                'range': f'A{i+1}',
                'values': [[new_uuid]]
            })
            
    if updates:
        ws.batch_update(updates)
        logger.info(f"Added {len(updates)} UUIDs to {worksheet_name}")

def sync_row_by_uuid(source_sheet_id: str, dest_sheet_id: str, uuid_val: str, row_data: list):
    """
    Finds a row by UUID in the destination sheet and updates it, 
    or appends a new row if it doesn't exist.
    """
    gc = get_client()
    dest_sh = gc.open_by_key(dest_sheet_id)
    dest_ws = dest_sh.sheet1 # Assuming first sheet for block
    
    # Find row by UUID
    try:
        cell = dest_ws.find(uuid_val, in_column=1)
        # Update existing row
        dest_ws.update(f'A{cell.row}', [row_data])
        logger.info(f"Updated row {cell.row} in {dest_sh.title} for UUID {uuid_val}")
    except gspread.exceptions.CellNotFound:
        # Append new row
        dest_ws.append_row(row_data)
        logger.info(f"Appended new row in {dest_sh.title} for UUID {uuid_val}")
