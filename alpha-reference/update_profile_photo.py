import base64
import json
import sqlite3
import os

DB_PATH = "sandhi.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def update_client_photo(client_id, image_path):
    if not os.path.exists(image_path):
        print(f"Error: Image file not found at {image_path}")
        return

    # Read image and base64 encode
    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
    
    # Prepend data URI header
    mime_type = "image/jpeg" # Assuming JPEG
    base64_data_uri = f"data:{mime_type};base64,{encoded_string}"

    conn = get_db()
    c = conn.cursor()

    try:
        # Fetch client's existing profile
        c.execute('SELECT profile FROM clients WHERE id = ?', (client_id,))
        row = c.fetchone()
        
        if row:
            profile = json.loads(row['profile']) if row['profile'] else {}
            profile['photo'] = base64_data_uri # Add or update the photo
            
            # Update client record with new profile JSON
            c.execute('UPDATE clients SET profile = ? WHERE id = ?', (json.dumps(profile), client_id))
            conn.commit()
            print(f"Successfully updated photo for client ID {client_id} from {image_path}")
        else:
            print(f"Client with ID {client_id} not found.")
    except Exception as e:
        print(f"Error updating client photo: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    client_id = 1 # Griffyn Hancock's ID
    image_path = "Photos/Griffyn.jpeg"
    update_client_photo(client_id, image_path)
