# gdrive_service.py
import os
import io
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

SCOPES = ["https://www.googleapis.com/auth/drive.appdata"]
TOKEN_FILE = "token.json"
CREDENTIALS_FILE = "credentials.json"

def authenticate():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
    try:
        return build("drive", "v3", credentials=creds)
    except HttpError as error:
        print(f"Ocorreu um erro ao criar o serviço do Drive: {error}")
        return None

def find_file_id(service, filename="oficina.db"):
    try:
        response = service.files().list(q=f"name='{filename}' and 'appDataFolder' in parents", spaces="appDataFolder", fields="files(id, name)").execute()
        return response.get("files", [])[0]["id"] if response.get("files") else None
    except HttpError:
        return None

def upload_database(db_filepath="oficina.db"):
    service = authenticate()
    if not service: return False, "Falha na autenticação com o Google Drive."
    file_id = find_file_id(service)
    file_metadata = {"name": "oficina.db", "parents": ["appDataFolder"]}
    media = MediaFileUpload(db_filepath, mimetype="application/vnd.sqlite3")
    try:
        if file_id:
            service.files().update(fileId=file_id, media_body=media).execute()
            return True, "Backup atualizado na nuvem com sucesso!"
        else:
            service.files().create(body=file_metadata, media_body=media, fields="id").execute()
            return True, "Backup salvo na nuvem com sucesso!"
    except HttpError as error:
        return False, f"Erro ao fazer upload: {error}"

def download_database(destination_path="oficina.db"):
    service = authenticate()
    if not service: return False, "Falha na autenticação com o Google Drive."
    file_id = find_file_id(service)
    if not file_id: return False, "Nenhum backup encontrado na nuvem."
    try:
        request = service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done: _, done = downloader.next_chunk()
        with open(destination_path, "wb") as f: f.write(fh.getvalue())
        return True, "Backup restaurado da nuvem com sucesso!"
    except HttpError as error:
        return False, f"Erro ao baixar: {error}"

def logout():
    try:
        if os.path.exists(TOKEN_FILE):
            os.remove(TOKEN_FILE)
            return True
    except Exception as e:
        print(f"Erro ao tentar apagar o token: {e}")
        return False
    return False