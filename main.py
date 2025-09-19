# main.py (Versão Final com Lógica de Restauração)
import customtkinter as ctk
import database
from app_ui import AppUI
import gdrive_service # Importamos o serviço do Drive
import os # Importamos para verificar a existência de arquivos
from tkinter import messagebox, Tk # Usamos o messagebox do tkinter para a pergunta inicial

DB_FILE = "oficina.db"

def main():
    """Função principal que inicia a aplicação."""
    
    # Lógica de verificação ANTES de iniciar a interface principal
    if not os.path.exists(DB_FILE):
        # Cria uma janela raiz temporária para o messagebox e a esconde
        root = Tk()
        root.withdraw()
        
        resposta = messagebox.askyesno(
            title="Backup Encontrado?",
            message="Nenhum banco de dados local foi encontrado.\n\nDeseja tentar restaurar o último backup salvo no Google Drive?"
        )
        
        if resposta: # Se o usuário clicar 'Sim'
            print("Tentando restaurar do Google Drive...")
            sucesso, msg = gdrive_service.download_database()
            if sucesso:
                messagebox.showinfo("Sucesso", "Backup restaurado com sucesso!")
            else:
                messagebox.showwarning("Falha na Restauração", f"Não foi possível restaurar o backup.\nMotivo: {msg}\n\nUm novo banco de dados vazio será criado.")
        
        root.destroy() # Destrói a janela temporária

    # Garante que o banco de dados e as tabelas existam
    # Se o download funcionou, ele apenas confirma. Se não, ele cria um novo.
    database.init_db()
    
    # Cria e inicia a aplicação principal
    app = AppUI()
    app.mainloop()

if __name__ == "__main__":
    main()