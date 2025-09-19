# app_ui.py
import customtkinter as ctk
from tkinter import messagebox, simpledialog, filedialog
import webbrowser
import datetime
from datetime import date, timedelta
import database
import gdrive_service
import os

class AppUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.default_title = "Sistema Oficina - Mecânica RW"
        self.title(self.default_title)
        self.geometry("950x700")
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        self._frame_principal = ctk.CTkFrame(self)
        self._frame_principal.pack(fill="both", expand=True, padx=10, pady=10)
        self.mostrar_tela_principal()
    
    def _limpar_frame(self):
        for widget in self._frame_principal.winfo_children():
            widget.destroy()

    def _formatar_data_automaticamente(self, event):
        widget = event.widget
        texto_atual = widget.get()
        texto_limpo = "".join(filter(str.isdigit, texto_atual))
        texto_formatado = ""
        if len(texto_limpo) > 0: texto_formatado += texto_limpo[:2]
        if len(texto_limpo) > 2: texto_formatado += "/" + texto_limpo[2:4]
        if len(texto_limpo) > 4: texto_formatado += "/" + texto_limpo[4:8]
        widget.delete(0, "end"); widget.insert(0, texto_formatado)

    def _forcar_maiusculas(self, event):
        widget = event.widget
        texto_atual = widget.get()
        widget.delete(0, "end"); widget.insert(0, texto_atual.upper())

    def mostrar_tela_principal(self):
        self._limpar_frame()
        ctk.CTkLabel(self._frame_principal, text="Menu Principal", font=("Roboto", 24, "bold")).pack(pady=20, padx=10)
        ctk.CTkButton(self._frame_principal, text="Gerenciar Clientes", height=40, width=300, command=self.mostrar_tela_gerenciar_clientes).pack(pady=12)
        ctk.CTkButton(self._frame_principal, text="Gerenciar Veículos", height=40, width=300, command=self.mostrar_tela_busca_veiculos).pack(pady=12)
        ctk.CTkButton(self._frame_principal, text="Fluxo de Caixa / Relatórios", height=40, width=300, command=self.mostrar_tela_relatorios).pack(pady=12)
        
        frame_nuvem = ctk.CTkFrame(self._frame_principal, fg_color="transparent"); frame_nuvem.pack(pady=20)
        
        ctk.CTkButton(frame_nuvem, text="Sincronizar com a Nuvem", height=40, command=self.sincronizar_com_nuvem).pack(side="left", padx=10)
        ctk.CTkButton(frame_nuvem, text="Forçar Upload", command=self.salvar_na_nuvem).pack(side="left", padx=10)
        ctk.CTkButton(frame_nuvem, text="Forçar Download", command=self.restaurar_da_nuvem).pack(side="left", padx=10)
        ctk.CTkButton(frame_nuvem, text="Desconectar", command=self.fazer_logout).pack(side="left", padx=10)
        
        ctk.CTkButton(self._frame_principal, text="Sair", height=40, width=250, fg_color="firebrick", hover_color="darkred", command=self.quit).pack(pady=12, side="bottom")

    def sincronizar_com_nuvem(self):
        if not messagebox.askyesno("Confirmar Sincronização", "Este processo irá mesclar os dados deste computador com os dados da nuvem.\n\n- Dados novos na nuvem serão baixados.\n- Dados novos neste PC serão enviados para a nuvem.\n\n Deseja continuar?"):
            return

        self.title(f"{self.default_title} - Sincronizando...")
        db_nuvem_temp = "oficina_nuvem_temp.db"

        sucesso_download, msg_download = gdrive_service.download_database(destination_path=db_nuvem_temp)
        if not sucesso_download:
            if "Nenhum backup encontrado" in msg_download:
                messagebox.showinfo("Primeira Sincronização", "Nenhum backup encontrado na nuvem. Iremos enviar os dados atuais deste computador.")
                self.salvar_na_nuvem()
                return
            else:
                messagebox.showerror("Erro na Sincronização", f"Não foi possível baixar os dados da nuvem.\n\n{msg_download}")
                self.title(self.default_title)
                return
        
        try:
            contagem = database.sincronizar_bancos_de_dados(database.DB_FILE, db_nuvem_temp)
            
            sucesso_upload, msg_upload = gdrive_service.upload_database()
            if not sucesso_upload:
                messagebox.showerror("Erro na Sincronização", f"A mesclagem local foi bem-sucedida, mas não foi possível enviar os dados atualizados para a nuvem.\n\n{msg_upload}")
            else:
                relatorio = (
                    "Sincronização concluída com sucesso!\n\n"
                    f"Novos clientes adicionados: {contagem['clientes']}\n"
                    f"Novos veículos adicionados: {contagem['veiculos']}\n"
                    f"Novos serviços adicionados: {contagem['servicos']}\n"
                    f"Novas despesas adicionadas: {contagem['despesas']}\n"
                )
                messagebox.showinfo("Sucesso", relatorio)
                self.mostrar_tela_principal()

        except Exception as e:
            messagebox.showerror("Erro Crítico na Mesclagem", f"Ocorreu um erro durante a mesclagem dos dados.\n\n{e}")
        
        finally:
            if os.path.exists(db_nuvem_temp):
                os.remove(db_nuvem_temp)
            self.title(self.default_title)

    def mostrar_tela_relatorios(self):
        self._limpar_frame()
        ctk.CTkLabel(self._frame_principal, text="Fluxo de Caixa e Relatórios", font=("Roboto", 24, "bold")).pack(pady=10)
        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=10, pady=5)
        frame_display = ctk.CTkFrame(self._frame_principal); frame_display.pack(fill="x", padx=10, pady=10)
        lbl_periodo = ctk.CTkLabel(frame_display, text="Período: Nenhum selecionado", font=("Roboto", 16)); lbl_periodo.pack()
        lbl_entradas = ctk.CTkLabel(frame_display, text="Total de Entradas: R$ 0.00", font=("Roboto", 18, "bold"), text_color="green"); lbl_entradas.pack()
        lbl_saidas = ctk.CTkLabel(frame_display, text="Total de Saídas: R$ 0.00", font=("Roboto", 18, "bold"), text_color="red"); lbl_saidas.pack()
        lbl_lucro = ctk.CTkLabel(frame_display, text="Lucro/Prejuízo: R$ 0.00", font=("Roboto", 20, "bold")); lbl_lucro.pack()
        frame_detalhes = ctk.CTkFrame(self._frame_principal); frame_detalhes.pack(fill="both", expand=True, padx=10, pady=5)
        frame_detalhes.grid_columnconfigure(0, weight=1); frame_detalhes.grid_columnconfigure(1, weight=1); frame_detalhes.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(frame_detalhes, text="Detalhes das Entradas (Serviços)", font=("Roboto", 16)).grid(row=0, column=0, padx=5)
        scroll_entradas = ctk.CTkScrollableFrame(frame_detalhes); scroll_entradas.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        ctk.CTkLabel(frame_detalhes, text="Detalhes das Saídas (Despesas)", font=("Roboto", 16)).grid(row=0, column=1, padx=5)
        scroll_saidas = ctk.CTkScrollableFrame(frame_detalhes); scroll_saidas.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)

        def atualizar_display(periodo_txt, data_inicio, data_fim):
            servicos = database.listar_servicos_por_periodo(data_inicio, data_fim)
            despesas = database.listar_despesas_por_periodo(data_inicio, data_fim)
            total_entradas = sum(s['valor_total'] for s in servicos)
            total_saidas = sum(d['valor'] for d in despesas)
            lucro = total_entradas - total_saidas
            lbl_periodo.configure(text=f"Período: {periodo_txt}")
            lbl_entradas.configure(text=f"Total de Entradas: R$ {total_entradas:.2f}")
            lbl_saidas.configure(text=f"Total de Saídas: R$ {total_saidas:.2f}")
            lbl_lucro.configure(text=f"Lucro/Prejuízo: R$ {lucro:.2f}", text_color="green" if lucro >= 0 else "red")
            for widget in scroll_entradas.winfo_children(): widget.destroy()
            for s in servicos:
                texto = f"{s['data_servico']} - {s['nome_cliente']} ({s['placa']})\n{s['descricao']} | R$ {s['valor_total']:.2f}"
                ctk.CTkLabel(scroll_entradas, text=texto, anchor="w", justify="left").pack(fill="x", pady=2)
            for widget in scroll_saidas.winfo_children(): widget.destroy()
            for d in despesas:
                texto = f"{d['data_despesa']} - {d['categoria']}\n{d['descricao']} | R$ {d['valor']:.2f}"
                ctk.CTkLabel(scroll_saidas, text=texto, anchor="w", justify="left").pack(fill="x", pady=2)

        def ver_hoje():
            hoje = date.today().strftime('%Y-%m-%d'); atualizar_display("Hoje", hoje, hoje)
        def ver_semana():
            hoje = date.today(); inicio_semana = hoje - timedelta(days=hoje.weekday()); atualizar_display("Esta Semana", inicio_semana.strftime('%Y-%m-%d'), hoje.strftime('%Y-%m-%d'))
        def ver_mes():
            hoje = date.today(); inicio_mes = hoje.replace(day=1); atualizar_display("Este Mês", inicio_mes.strftime('%Y-%m-%d'), hoje.strftime('%Y-%m-%d'))

        ctk.CTkButton(frame_botoes, text="Hoje", command=ver_hoje).pack(side="left", padx=5)
        ctk.CTkButton(frame_botoes, text="Esta Semana", command=ver_semana).pack(side="left", padx=5)
        ctk.CTkButton(frame_botoes, text="Este Mês", command=ver_mes).pack(side="left", padx=5)
        ctk.CTkButton(frame_botoes, text="Lançar Nova Despesa", command=self.mostrar_tela_adicionar_despesa).pack(side="right", padx=5)
        ctk.CTkButton(frame_botoes, text="« Voltar ao Menu", fg_color="gray", command=self.mostrar_tela_principal).pack(side="right", padx=5)
    
    def mostrar_tela_adicionar_despesa(self):
        self._limpar_frame()
        ctk.CTkLabel(self._frame_principal, text="Lançar Nova Despesa", font=("Roboto", 22)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        ctk.CTkLabel(scroll_frame, text="Data da Despesa (AAAA-MM-DD)", anchor="w").pack(fill="x")
        entry_data = ctk.CTkEntry(scroll_frame, placeholder_text="Data de hoje"); entry_data.insert(0, date.today().strftime('%Y-%m-%d')); entry_data.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(scroll_frame, text="Descrição*", anchor="w").pack(fill="x")
        entry_desc = ctk.CTkEntry(scroll_frame); entry_desc.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(scroll_frame, text="Valor (R$)*", anchor="w").pack(fill="x")
        entry_valor = ctk.CTkEntry(scroll_frame); entry_valor.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(scroll_frame, text="Categoria", anchor="w").pack(fill="x")
        categorias = ["COMPRA DE PEÇAS", "CONTAS FIXAS", "IMPOSTOS", "SALÁRIOS", "MARKETING", "OUTROS"]
        combo_categoria = ctk.CTkComboBox(scroll_frame, values=categorias); combo_categoria.set(categorias[0]); combo_categoria.pack(fill="x", pady=(0, 10))

        def salvar():
            try:
                desc, valor_str = entry_desc.get(), entry_valor.get().replace(',', '.')
                if not desc or not valor_str: messagebox.showerror("Erro", "Descrição e Valor são obrigatórios."); return
                valor, data_despesa = float(valor_str), entry_data.get()
                datetime.datetime.strptime(data_despesa, '%Y-%m-%d')
                database.adicionar_despesa(desc, valor, data_despesa, combo_categoria.get())
                messagebox.showinfo("Sucesso", "Despesa registrada com sucesso!")
                self.mostrar_tela_relatorios()
            except ValueError: messagebox.showerror("Erro de Formato", "O valor deve ser um número e a data deve estar no formato AAAA-MM-DD.")
            except Exception as e: messagebox.showerror("Erro", f"Ocorreu um erro: {e}")

        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_botoes, text="Salvar Despesa", command=salvar).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Cancelar", fg_color="gray", command=self.mostrar_tela_relatorios).pack(side="right", expand=True, padx=5)

    def mostrar_tela_gerenciar_clientes(self):
        self._limpar_frame()
        ctk.CTkLabel(self._frame_principal, text="Gerenciador de Clientes", font=("Roboto", 24, "bold")).pack(pady=10)
        frame_acoes = ctk.CTkFrame(self._frame_principal, fg_color="transparent"); frame_acoes.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(frame_acoes, text="Cadastrar Novo Cliente", command=self.mostrar_tela_cadastro_cliente).pack(side="left")
        ctk.CTkButton(frame_acoes, text="« Voltar ao Menu", command=self.mostrar_tela_principal).pack(side="right")
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        clientes = database.listar_todos_clientes()
        if not clientes: ctk.CTkLabel(scroll_frame, text="Nenhum cliente cadastrado.").pack(pady=20)
        else:
            for cliente in clientes:
                texto = f"Nome: {cliente['nome']} | CPF: {cliente['cpf']}"
                ctk.CTkButton(scroll_frame, text=texto, anchor="w", command=lambda c_id=cliente['id']: self.mostrar_tela_edicao_cliente(c_id, on_close=self.mostrar_tela_gerenciar_clientes)).pack(fill="x", pady=3)

    def mostrar_tela_cadastro_cliente(self, on_close=None):
        on_close = on_close or self.mostrar_tela_gerenciar_clientes
        self._limpar_frame()
        ctk.CTkLabel(self._frame_principal, text="Cadastrar Novo Cliente", font=("Roboto", 22)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        campos = {"nome": "Nome*", "cpf": "CPF (somente números)", "logradouro": "Logradouro (Rua, Av...)", "numero": "Número", "bairro": "Bairro", "cidade": "Cidade", "estado": "Estado (Ex: MG)"}
        entradas = {}
        for chave, texto in campos.items():
            ctk.CTkLabel(scroll_frame, text=texto, anchor="w").pack(fill="x")
            entradas[chave] = ctk.CTkEntry(scroll_frame)
            if chave in ["nome", "logradouro", "bairro", "cidade", "estado"]: entradas[chave].bind("<KeyRelease>", self._forcar_maiusculas)
            entradas[chave].pack(fill="x", pady=(0, 10))
            if chave == "estado": entradas[chave].configure(width=2)
        def salvar():
            nome = entradas['nome'].get()
            if not nome: messagebox.showerror("Erro", "O nome é obrigatório."); return
            cliente_id = database.adicionar_ou_buscar_cliente(nome, entradas['cpf'].get(), entradas['logradouro'].get(), entradas['numero'].get(), entradas['bairro'].get(), entradas['cidade'].get(), entradas['estado'].get())
            if cliente_id: messagebox.showinfo("Sucesso", "Cliente cadastrado com sucesso!"); on_close()
            else: messagebox.showerror("Erro", "Não foi possível cadastrar o cliente.")
        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_botoes, text="Salvar Cliente", command=salvar).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Cancelar", fg_color="gray", command=on_close).pack(side="right", expand=True, padx=5)

    def mostrar_tela_edicao_cliente(self, cliente_id, on_close):
        self._limpar_frame()
        cliente = database.buscar_cliente_por_id(cliente_id)
        if not cliente: messagebox.showerror("Erro", "Cliente não encontrado."); on_close(); return
        ctk.CTkLabel(self._frame_principal, text=f"Editando Cliente: {cliente['nome']}", font=("Roboto", 22)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        campos = {"nome": "Nome*", "cpf": "CPF", "logradouro": "Logradouro", "numero": "Número", "bairro": "Bairro", "cidade": "Cidade", "estado": "Estado"}
        entradas = {}
        for chave, texto in campos.items():
            ctk.CTkLabel(scroll_frame, text=texto, anchor="w").pack(fill="x")
            entradas[chave] = ctk.CTkEntry(scroll_frame)
            entradas[chave].insert(0, cliente[chave] or "")
            if chave in ["nome", "logradouro", "bairro", "cidade", "estado"]: entradas[chave].bind("<KeyRelease>", self._forcar_maiusculas)
            entradas[chave].pack(fill="x", pady=(0, 10))
            if chave == "estado": entradas[chave].configure(width=2)
        def salvar():
            nome = entradas['nome'].get()
            if not nome: messagebox.showerror("Erro", "O nome é obrigatório."); return
            database.atualizar_dados_cliente(cliente_id, nome, entradas['cpf'].get(), entradas['logradouro'].get(), entradas['numero'].get(), entradas['bairro'].get(), entradas['cidade'].get(), entradas['estado'].get())
            messagebox.showinfo("Sucesso", "Dados do cliente atualizados!")
            on_close()
        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_botoes, text="Salvar Alterações", command=salvar).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Cancelar", fg_color="gray", command=on_close).pack(side="right", expand=True, padx=5)

    def mostrar_tela_busca_veiculos(self, veiculos_encontrados=None):
        self._limpar_frame()
        ctk.CTkLabel(self._frame_principal, text="Gerenciador de Veículos", font=("Roboto", 24, "bold")).pack(pady=10)
        frame_acoes_topo = ctk.CTkFrame(self._frame_principal, fg_color="transparent"); frame_acoes_topo.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(frame_acoes_topo, text="Cadastrar Novo Veículo", command=self.mostrar_tela_cadastro_veiculo).pack(side="left")
        ctk.CTkButton(frame_acoes_topo, text="« Voltar ao Menu", command=self.mostrar_tela_principal).pack(side="right")
        frame_busca = ctk.CTkFrame(self._frame_principal); frame_busca.pack(fill="x", padx=10, pady=10)
        entry_busca_placa = ctk.CTkEntry(frame_busca, placeholder_text="Buscar por Placa")
        entry_busca_placa.pack(side="left", fill="x", expand=True, padx=(0, 5))
        def buscar_por_placa():
            placa = entry_busca_placa.get()
            if not placa: return
            veiculo = database.buscar_veiculo_por_placa(placa)
            if veiculo: self.mostrar_tela_detalhes_veiculo(veiculo['id'])
            else: messagebox.showinfo("Não Encontrado", f"Nenhum veículo com a placa {placa.upper()}.")
        ctk.CTkButton(frame_busca, text="Buscar Placa", width=120, command=buscar_por_placa).pack(side="left", padx=5)
        entry_busca_proprietario = ctk.CTkEntry(frame_busca, placeholder_text="Buscar por Nome do Proprietário")
        entry_busca_proprietario.pack(side="left", fill="x", expand=True, padx=(10, 5))
        def buscar_por_proprietario():
            veiculos = database.buscar_veiculos_por_proprietário(entry_busca_proprietario.get())
            self.mostrar_tela_busca_veiculos(veiculos_encontrados=veiculos)
        ctk.CTkButton(frame_busca, text="Buscar Proprietário", width=150, command=buscar_por_proprietario).pack(side="left", padx=5)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        lista_veiculos = veiculos_encontrados if veiculos_encontrados is not None else database.listar_todos_veiculos()
        if not lista_veiculos: ctk.CTkLabel(scroll_frame, text="Nenhum veículo encontrado.").pack(pady=20)
        else:
            for v in lista_veiculos:
                texto = f"Placa: {v['placa']} | Modelo: {v['modelo']} | Proprietário: {v['proprietario']}"
                ctk.CTkButton(scroll_frame, text=texto, anchor="w", command=lambda v_id=v['id']: self.mostrar_tela_detalhes_veiculo(v_id)).pack(fill="x", pady=3)

    def mostrar_tela_cadastro_veiculo(self):
        toplevel = ctk.CTkToplevel(self); toplevel.title("Selecionar Cliente"); toplevel.geometry("500x400"); toplevel.transient(self); toplevel.grab_set()
        ctk.CTkLabel(toplevel, text="Selecione um Cliente para o Novo Veículo", font=("Roboto", 16)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(toplevel); scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        clientes = database.listar_todos_clientes()
        def selecionar_cliente(cliente_id):
            toplevel.destroy()
            self._mostrar_form_cadastro_veiculo(cliente_id)
        if not clientes: ctk.CTkLabel(scroll_frame, text="Nenhum cliente cadastrado.").pack(pady=10)
        else:
            for cliente in clientes:
                texto = f"Nome: {cliente['nome']} | CPF: {cliente['cpf']}"
                ctk.CTkButton(scroll_frame, text=texto, anchor="w", command=lambda c_id=cliente['id']: selecionar_cliente(c_id)).pack(fill="x", pady=3)
        def cadastrar_novo_cliente_e_selecionar():
            toplevel.destroy()
            self.mostrar_tela_cadastro_cliente(on_close=self.mostrar_tela_busca_veiculos)
            messagebox.showinfo("Próximo Passo", "Após cadastrar o novo cliente, por favor, clique em 'Cadastrar Novo Veículo' novamente para selecioná-lo.")
        ctk.CTkButton(toplevel, text="Cadastrar Novo Cliente (se não estiver na lista)", command=cadastrar_novo_cliente_e_selecionar).pack(pady=10)

    def _mostrar_form_cadastro_veiculo(self, cliente_id):
        self._limpar_frame()
        cliente = database.buscar_cliente_por_id(cliente_id)
        ctk.CTkLabel(self._frame_principal, text=f"Cadastrando Veículo para: {cliente['nome']}", font=("Roboto", 22)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        campos_veiculo = {"placa": "Placa*", "modelo": "Modelo", "fabricante": "Fabricante", "ano": "Ano"}
        entradas = {}
        for chave, texto in campos_veiculo.items():
            ctk.CTkLabel(scroll_frame, text=texto, anchor="w").pack(fill="x")
            entradas[chave] = ctk.CTkEntry(scroll_frame)
            if chave in ["placa", "modelo", "fabricante"]: entradas[chave].bind("<KeyRelease>", self._forcar_maiusculas)
            entradas[chave].pack(fill="x", pady=(0, 10))
        def salvar():
            placa = entradas['placa'].get()
            if not placa: messagebox.showerror("Erro", "A placa é obrigatória."); return
            sucesso, msg = database.adicionar_veiculo(placa, entradas['modelo'].get(), entradas['fabricante'].get(), entradas['ano'].get(), cliente_id)
            if sucesso: messagebox.showinfo("Sucesso", msg); self.mostrar_tela_busca_veiculos()
            else: messagebox.showerror("Erro", msg)
        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_botoes, text="Salvar Veículo", command=salvar).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Cancelar", fg_color="gray", command=self.mostrar_tela_busca_veiculos).pack(side="right", expand=True, padx=5)
    
    def mostrar_tela_detalhes_veiculo(self, veiculo_id):
        self._limpar_frame()
        veiculo = database.buscar_veiculo_por_id(veiculo_id)
        if not veiculo: messagebox.showerror("Erro", "Veículo não encontrado."); self.mostrar_tela_busca_veiculos(); return
        total_gasto = database.calcular_total_gasto_veiculo(veiculo_id)
        frame_superior = ctk.CTkFrame(self._frame_principal); frame_superior.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(frame_superior, text=f"Histórico Completo do Veículo - Placa: {veiculo['placa']}", font=("Roboto", 20, "bold")).pack(side="left", expand=True)
        ctk.CTkButton(frame_superior, text="« Voltar", command=self.mostrar_tela_busca_veiculos).pack(side="right")
        frame_conteudo = ctk.CTkFrame(self._frame_principal); frame_conteudo.pack(fill="both", expand=True, padx=10, pady=10)
        frame_dados = ctk.CTkFrame(frame_conteudo, width=350); frame_dados.pack(side="left", fill="y", padx=10, pady=5); frame_dados.pack_propagate(False)
        ctk.CTkLabel(frame_dados, text="Dados do Cliente", font=("Roboto", 16, "underline")).pack(anchor="w", pady=5, padx=5)
        endereco_partes = [veiculo['logradouro'], veiculo['numero'], veiculo['bairro'], f"{veiculo['cidade']}-{veiculo['estado']}"]
        endereco_formatado = ", ".join(p for p in endereco_partes if p and p != '-')
        detalhes_cliente = {"Nome": veiculo['proprietario'], "CPF": veiculo['cpf'], "Endereço": endereco_formatado}
        for chave, valor in detalhes_cliente.items(): ctk.CTkLabel(frame_dados, text=f"{chave}: {valor or 'Não informado'}", font=("Roboto", 14), anchor="w", justify="left").pack(fill="x", padx=5, pady=2)
        ctk.CTkButton(frame_dados, text="Editar Dados do Cliente", command=lambda: self.mostrar_tela_edicao_cliente(veiculo['cliente_id'], on_close=lambda: self.mostrar_tela_detalhes_veiculo(veiculo_id))).pack(pady=10)
        ctk.CTkLabel(frame_dados, text="Dados do Veículo", font=("Roboto", 16, "underline")).pack(anchor="w", pady=(15,5), padx=5)
        detalhes_veiculo = {"Placa": veiculo['placa'], "Modelo": veiculo['modelo'], "Fabricante": veiculo['fabricante'], "Ano": veiculo['ano']}
        for chave, valor in detalhes_veiculo.items(): ctk.CTkLabel(frame_dados, text=f"{chave}: {valor}", font=("Roboto", 14), anchor="w").pack(fill="x", padx=5, pady=2)
        frame_botoes_veiculo = ctk.CTkFrame(frame_dados, fg_color="transparent"); frame_botoes_veiculo.pack(pady=10, fill="x")
        ctk.CTkButton(frame_botoes_veiculo, text="Alterar Dados do Veículo", command=lambda: self.mostrar_tela_edicao_veiculo(veiculo_id)).pack(side="left", expand=True, padx=5)
        def excluir_veiculo():
            if messagebox.askyesno("Confirmar Exclusão", f"ATENÇÃO!\n\nTem certeza que deseja excluir o veículo de placa {veiculo['placa']} e todo o seu histórico?", icon='warning'):
                database.deletar_veiculo(veiculo_id)
                messagebox.showinfo("Sucesso", f"Veículo {veiculo['placa']} e seu histórico foram excluídos.")
                self.mostrar_tela_busca_veiculos()
        ctk.CTkButton(frame_botoes_veiculo, text="Excluir Veículo", fg_color="firebrick", command=excluir_veiculo).pack(side="right", expand=True, padx=5)
        ctk.CTkLabel(frame_dados, text="GASTO TOTAL DO VEÍCULO:", font=("Roboto", 14, "bold")).pack(pady=(20, 0))
        ctk.CTkLabel(frame_dados, text=f"R$ {total_gasto:.2f}", font=("Roboto", 28, "bold"), text_color="#2ECC71").pack()
        ctk.CTkButton(frame_dados, text="🖨️ Gerar Relatório", command=lambda: self.gerar_relatorio_veiculo(veiculo_id)).pack(pady=15)
        frame_servicos = ctk.CTkFrame(frame_conteudo); frame_servicos.pack(side="right", fill="both", expand=True, padx=10, pady=5)
        ctk.CTkLabel(frame_servicos, text="Histórico de Serviços (Clique para Editar/Excluir)", font=("Roboto", 16, "underline")).pack(anchor="w", pady=5)
        ctk.CTkButton(frame_servicos, text="+ Adicionar Novo Serviço a Este Veículo", command=lambda: self.mostrar_tela_adicionar_servico(veiculo_id)).pack(fill="x", pady=10)
        scroll_servicos = ctk.CTkScrollableFrame(frame_servicos); scroll_servicos.pack(fill="both", expand=True)
        servicos = database.listar_servicos_do_veiculo(veiculo_id)
        if not servicos: ctk.CTkLabel(scroll_servicos, text="Nenhum serviço registrado.").pack(pady=20)
        else:
            for s in servicos:
                texto_servico = f"Data: {s['data_servico']} | Serviço: {s['descricao']} | Total: R$ {s['valor_total']:.2f}"
                ctk.CTkButton(scroll_servicos, text=texto_servico, anchor="w", fg_color="gray", command=lambda s_id=s['id']: self.mostrar_tela_edicao_servico(s_id)).pack(fill="x", pady=3)

    def mostrar_tela_adicionar_servico(self, veiculo_id):
        self._limpar_frame()
        veiculo = database.buscar_veiculo_por_id(veiculo_id)
        ctk.CTkLabel(self._frame_principal, text=f"Adicionar Serviço para: {veiculo['placa']} - {veiculo['modelo']}", font=("Roboto", 22)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        campos = {"data_servico": "Data (AAAA-MM-DD)*", "descricao": "Descrição do Serviço*", "valor_pecas": "Valor das Peças (R$)", "valor_mao_de_obra": "Valor Mão de Obra (R$)", "observacao": "Observações"}
        entradas = {}
        for chave, texto in campos.items():
            ctk.CTkLabel(scroll_frame, text=texto, anchor="w").pack(fill="x")
            entradas[chave] = ctk.CTkEntry(scroll_frame)
            if chave == "data_servico": entradas[chave].insert(0, date.today().strftime('%Y-%m-%d'))
            entradas[chave].pack(fill="x", pady=(0, 10))
        def salvar():
            try:
                descricao, data_servico = entradas['descricao'].get(), entradas['data_servico'].get()
                if not descricao or not data_servico: messagebox.showerror("Erro", "Data e Descrição do serviço são obrigatórios."); return
                datetime.datetime.strptime(data_servico, '%Y-%m-%d')
                pecas = float(entradas['valor_pecas'].get().replace(',', '.') or "0")
                mao_obra = float(entradas['valor_mao_de_obra'].get().replace(',', '.') or "0")
                database.adicionar_servico_a_veiculo(veiculo_id, descricao, pecas, mao_obra, data_servico, entradas['observacao'].get())
                messagebox.showinfo("Sucesso", "Serviço adicionado com sucesso!")
                self.mostrar_tela_detalhes_veiculo(veiculo_id)
            except ValueError: messagebox.showerror("Erro de Formato", "O valor deve ser um número e a data deve estar no formato AAAA-MM-DD.")
            except Exception as e: messagebox.showerror("Erro", f"Ocorreu um erro: {e}")
        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_botoes, text="Salvar Serviço", command=salvar).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Cancelar", fg_color="gray", command=lambda: self.mostrar_tela_detalhes_veiculo(veiculo_id)).pack(side="right", expand=True, padx=5)
    
    def mostrar_tela_edicao_veiculo(self, veiculo_id):
        self._limpar_frame()
        veiculo = database.buscar_veiculo_por_id(veiculo_id)
        if not veiculo: messagebox.showerror("Erro", "Veículo não encontrado."); self.mostrar_tela_principal(); return
        ctk.CTkLabel(self._frame_principal, text=f"Editando Dados do Veículo: {veiculo['placa']}", font=("Roboto", 22)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        campos = {"placa": "Placa (Não editável)", "modelo": "Modelo", "fabricante": "Fabricante", "ano": "Ano"}
        entradas = {}
        for chave, texto in campos.items():
            ctk.CTkLabel(scroll_frame, text=texto, anchor="w").pack(fill="x")
            entradas[chave] = ctk.CTkEntry(scroll_frame)
            entradas[chave].insert(0, veiculo[chave] or "")
            if chave == 'placa': entradas[chave].configure(state="disabled")
            if chave in ["modelo", "fabricante"]: entradas[chave].bind("<KeyRelease>", self._forcar_maiusculas)
            entradas[chave].pack(fill="x", pady=(0, 10))
        def salvar():
            modelo, fabricante, ano = entradas['modelo'].get(), entradas['fabricante'].get(), entradas['ano'].get()
            database.atualizar_veiculo(veiculo_id, modelo, fabricante, ano)
            messagebox.showinfo("Sucesso", "Dados do veículo atualizados com sucesso!")
            self.mostrar_tela_detalhes_veiculo(veiculo_id)
        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_botoes, text="Salvar Alterações", command=salvar).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Cancelar", fg_color="gray", command=lambda: self.mostrar_tela_detalhes_veiculo(veiculo_id)).pack(side="right", expand=True, padx=5)

    def mostrar_tela_edicao_servico(self, servico_id):
        self._limpar_frame()
        servico = database.buscar_servico_por_id(servico_id)
        if not servico: messagebox.showerror("Erro", "Serviço não encontrado."); self.mostrar_tela_principal(); return
        veiculo = database.buscar_veiculo_por_id(servico['veiculo_id'])
        ctk.CTkLabel(self._frame_principal, text=f"Editando Serviço (ID: {servico_id}) para o Veículo {veiculo['placa']}", font=("Roboto", 22)).pack(pady=10)
        scroll_frame = ctk.CTkScrollableFrame(self._frame_principal); scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        campos = {"data_servico": "Data (AAAA-MM-DD)*", "descricao": "Descrição do Serviço*", "valor_pecas": "Valor das Peças (R$)", "valor_mao_de_obra": "Valor Mão de Obra (R$)", "observacao": "Observações"}
        entradas = {}
        for chave, texto in campos.items():
            ctk.CTkLabel(scroll_frame, text=texto, anchor="w").pack(fill="x")
            entradas[chave] = ctk.CTkEntry(scroll_frame)
            entradas[chave].insert(0, servico[chave] if servico[chave] is not None else "")
            entradas[chave].pack(fill="x", pady=(0, 10))
        def salvar_edicao():
            try:
                descricao, data_servico = entradas['descricao'].get(), entradas['data_servico'].get()
                if not descricao or not data_servico: messagebox.showerror("Erro", "Data e Descrição são obrigatórios."); return
                datetime.datetime.strptime(data_servico, '%Y-%m-%d')
                pecas = float(entradas['valor_pecas'].get().replace(',', '.') or "0")
                mao_obra = float(entradas['valor_mao_de_obra'].get().replace(',', '.') or "0")
                total = pecas + mao_obra
                dados_atualizados = (descricao, pecas, mao_obra, total, data_servico, entradas['observacao'].get())
                database.atualizar_servico(servico_id, dados_atualizados)
                messagebox.showinfo("Sucesso", "Serviço atualizado com sucesso!")
                self.mostrar_tela_detalhes_veiculo(servico['veiculo_id'])
            except ValueError: messagebox.showerror("Erro de Formato", "Valor deve ser número e Data deve ser AAAA-MM-DD.")
            except Exception as e: messagebox.showerror("Erro", f"Ocorreu um erro: {e}")
        def deletar():
            if messagebox.askyesno("Confirmar Exclusão", f"Tem certeza que deseja DELETAR este serviço?\n\n'{servico['descricao']}'\n\nEsta ação não pode ser desfeita."):
                database.deletar_servico(servico_id)
                messagebox.showinfo("Sucesso", "Serviço deletado com sucesso.")
                self.mostrar_tela_detalhes_veiculo(servico['veiculo_id'])
        frame_botoes = ctk.CTkFrame(self._frame_principal); frame_botoes.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_botoes, text="Salvar Alterações", command=salvar_edicao).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Excluir Serviço", fg_color="firebrick", hover_color="darkred", command=deletar).pack(side="left", expand=True, padx=5)
        ctk.CTkButton(frame_botoes, text="Cancelar", fg_color="gray", command=lambda: self.mostrar_tela_detalhes_veiculo(servico['veiculo_id'])).pack(side="right", expand=True, padx=5)

    def salvar_na_nuvem(self):
        self.title(f"{self.default_title} - Sincronizando...")
        sucesso, mensagem = gdrive_service.upload_database()
        if sucesso: messagebox.showinfo("Google Drive", mensagem)
        else: messagebox.showerror("Google Drive - Erro", mensagem)
        self.title(self.default_title)
        
    def restaurar_da_nuvem(self):
        if not messagebox.askyesno("Atenção!", "Restaurar um backup da nuvem irá substituir TODOS os dados locais.\n\nTem certeza que deseja continuar?"): return
        self.title(f"{self.default_title} - Restaurando...")
        sucesso, mensagem = gdrive_service.download_database()
        if sucesso: messagebox.showinfo("Google Drive", mensagem); self.mostrar_tela_principal()
        else: messagebox.showerror("Google Drive - Erro", mensagem)
        self.title(self.default_title)

    def fazer_logout(self):
        if messagebox.askyesno("Confirmar Logout", "Tem certeza que deseja desconectar sua conta do Google Drive?"):
            if gdrive_service.logout(): messagebox.showinfo("Logout", "Você foi desconectado com sucesso.")
            else: messagebox.showinfo("Logout", "Nenhuma conta estava conectada.")

    def gerar_relatorio_veiculo(self, veiculo_id):
        veiculo = database.buscar_veiculo_por_id(veiculo_id)
        servicos = database.listar_servicos_do_veiculo(veiculo_id)
        total_gasto = database.calcular_total_gasto_veiculo(veiculo_id)
        try:
            filepath = filedialog.asksaveasfilename(defaultextension=".html", filetypes=[("Arquivo HTML", "*.html"), ("Todos os arquivos", "*.*")], initialfile=f"historico_veiculo_{veiculo['placa']}.html", title="Salvar Relatório Como...")
            if not filepath: return
        except Exception as e: messagebox.showerror("Erro", f"Não foi possível abrir a janela para salvar o arquivo.\nErro: {e}"); return
        
        endereco_partes = [veiculo['logradouro'], veiculo['numero'], veiculo['bairro'], f"{veiculo['cidade']}-{veiculo['estado']}"]
        endereco_formatado = ", ".join(p for p in endereco_partes if p and p != '-')
        
        html_content = f"""
        <!DOCTYPE html><html lang="pt-br"><head><meta charset="UTF-8"><title>Histórico do Veículo {veiculo['placa']}</title>
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;700&display=swap');
                body {{ font-family: 'Roboto', sans-serif; margin: 25px; color: #333; }} .container {{ max-width: 800px; margin: auto; border: 1px solid #ccc; padding: 20px; border-radius: 8px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }}
                h1, h2 {{ color: #0056b3; border-bottom: 2px solid #eee; padding-bottom: 10px; }} table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }} th {{ background-color: #f2f2f2; }}
                .total {{ font-size: 1.2em; font-weight: bold; text-align: right; margin-top: 20px; }} .footer {{ text-align: center; color: #777; font-size: 0.8em; margin-top: 30px; }}
            </style></head><body><div class="container"><h1>Relatório de Manutenção - {self.default_title}</h1>
                <h2>Veículo: {veiculo['modelo']} ({veiculo['fabricante']}) - Placa: {veiculo['placa']}</h2>
                <p><strong>Proprietário:</strong> {veiculo['proprietario']} | <strong>CPF:</strong> {veiculo['cpf']}</p>
                <p><strong>Endereço:</strong> {endereco_formatado}</p>
                <p><strong>Ano:</strong> {veiculo['ano']}</p><h2>Histórico de Serviços</h2>
                <table><thead><tr><th>Data</th><th>Descrição do Serviço</th><th>Observações</th><th>Valor (R$)</th></tr></thead><tbody>
        """
        if not servicos: html_content += '<tr><td colspan="4" style="text-align:center;">Nenhum serviço registrado.</td></tr>'
        else:
            for s in servicos: html_content += f"""<tr><td>{s['data_servico']}</td><td>{s['descricao']}</td><td>{s['observacao']}</td><td>{s['valor_total']:.2f}</td></tr>"""
        html_content += f"""</tbody></table><div class="total">Valor Total Gasto: R$ {total_gasto:.2f}</div><div class="footer">Relatório gerado em {datetime.datetime.now().strftime("%d/%m/%Y às %H:%M:%S")}</div></div></body></html>"""
        try:
            with open(filepath, "w", encoding="utf-8") as f: f.write(html_content)
            messagebox.showinfo("Sucesso", f"Relatório salvo com sucesso em:\n{filepath}"); webbrowser.open(filepath)
        except Exception as e: messagebox.showerror("Erro ao Salvar", f"Não foi possível salvar o relatório.\nErro: {e}")