import sheets
import logging

logging.basicConfig(level=logging.INFO)

def test_connection():
    try:
        gc = sheets.get_client()
        print("✅ Authentication successful! The credentials are valid.")
    except Exception as e:
        print(f"❌ Error authenticating: {e}")

if __name__ == "__main__":
    test_connection()
