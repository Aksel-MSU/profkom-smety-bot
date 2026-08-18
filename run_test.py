import sheets
import requests
import time
import logging

logging.basicConfig(level=logging.INFO)

print("🚀 Начинаем автоматический тест системы...")

# 1. Создаем тестовые таблицы
print("1️⃣ Создаем тестовые таблицы в Google Drive...")
gc = sheets.get_client()

main_title = "Шаблон :: Сметы_основная"
block_title = "Шаблон :: Склад"

try:
    main_sh = gc.open(main_title)
    block_sh = gc.open(block_title)
    
    print(f"\n✅ Таблицы найдены!")
    print(f"🔗 Ссылка на Основную: https://docs.google.com/spreadsheets/d/{main_sh.id}")
    print(f"🔗 Ссылка на Склад: https://docs.google.com/spreadsheets/d/{block_sh.id}\n")
    
except gspread.exceptions.SpreadsheetNotFound:
    print(f"❌ Ошибка: Таблицы не найдены. Пожалуйста, создайте их вручную и выдайте доступ боту.")
    exit(1)

# 2. Добавляем строку в основную таблицу
print("2️⃣ Имитируем действия пользователя (добавляем запрос в основную таблицу)...")
main_ws = main_sh.sheet1
row_data = [
    "", # A: UUID (пустой, сервер должен его сгенерировать)
    "Иван Иванов", # B: Автор
    "Костюм кота", # C: Вещь
    "Для сценки", # D: Описание
    "1", # E: Кол-во
    "шт", # F: Ед. изм.
    "Необходимо", # G
    "20.03.2026", # H
    "Склад", # I (Столбец 9 - Какой блок делает)
    "В обработке" # J (Столбец 10 - Статус)
]
main_ws.append_row(row_data)

# 3. Отправляем фейковый вебхук на наш сервер
print("3️⃣ Отправляем вебхук на локальный сервер (как будто сработал Apps Script)...")
webhook_payload = {
    "spreadsheet_id": main_sh.id,
    "sheet_name": main_ws.title,
    "row": 1,
    "col": 9,
    "old_value": "",
    "new_value": "Склад",
    "uuid": "",
    "row_data": row_data
}

try:
    response = requests.post("http://127.0.0.1:8000/webhook", json=webhook_payload)
    print(f"✅ Ответ сервера: {response.json()}")
    print("\n🎉 Тест завершен! Откройте ссылку на 'Склад' выше и убедитесь, что туда скопировалась строка, а в Основной таблице появился сгенерированный UUID в первом столбце.")
except requests.exceptions.ConnectionError:
    print("\n❌ Ошибка: Сервер не запущен. Пожалуйста, запустите сервер командой:")
    print("source venv/bin/activate && uvicorn main:app --reload")
    print("и запустите этот тест снова.")
