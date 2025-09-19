
import sqlite3

DB_FILE = "oficina.db"

# (A função init_db e a maioria das outras permanecem as mesmas)
def init_db():
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("PRAGMA foreign_keys = ON")
        # (As definições das tabelas clientes, veiculos, servicos, despesas continuam aqui...)
        cur.execute('''
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, cpf TEXT UNIQUE,
                logradouro TEXT, numero TEXT, bairro TEXT, cidade TEXT, estado TEXT
            )
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS veiculos (
                id INTEGER PRIMARY KEY AUTOINCREMENT, placa TEXT NOT NULL UNIQUE, modelo TEXT,
                fabricante TEXT, ano TEXT, cliente_id INTEGER,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id)
            )
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS servicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT, veiculo_id INTEGER NOT NULL, descricao TEXT,
                valor_pecas REAL DEFAULT 0, valor_mao_de_obra REAL DEFAULT 0,
                valor_total REAL DEFAULT 0, data_servico TEXT, observacao TEXT,
                FOREIGN KEY (veiculo_id) REFERENCES veiculos (id) ON DELETE CASCADE
            )
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS despesas (
                id INTEGER PRIMARY KEY AUTOINCREMENT, descricao TEXT NOT NULL, valor REAL NOT NULL,
                data_despesa TEXT, categoria TEXT
            )
        ''')
# SINCRONIZAÇÃO COM A NUVEM 
def sincronizar_bancos_de_dados(db_local_path, db_nuvem_path):
    """
    Sincroniza dois bancos de dados, mesclando registros únicos de um para o outro.
    A lógica é baseada em chaves únicas (CPF para clientes, Placa para veículos).
    """
    contagem = {"clientes": 0, "veiculos": 0, "servicos": 0, "despesas": 0}
    
    # Conecta aos dois bancos de dados
    con_local = sqlite3.connect(db_local_path)
    con_nuvem = sqlite3.connect(db_nuvem_path)
    con_local.row_factory = sqlite3.Row
    con_nuvem.row_factory = sqlite3.Row
    
    cur_local = con_local.cursor()
    cur_nuvem = con_nuvem.cursor()

    # --- FUNÇÕES AUXILIARES PARA A MESCLAGEM ---
    def obter_todos(cursor, tabela, chave_unica):
        return {row[chave_unica]: dict(row) for row in cursor.execute(f"SELECT * FROM {tabela} WHERE {chave_unica} IS NOT NULL AND {chave_unica} != ''").fetchall()}

    def transferir_cliente(cliente_dados, cur_destino):
        cur_destino.execute("""
            INSERT INTO clientes (nome, cpf, logradouro, numero, bairro, cidade, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (cliente_dados['nome'], cliente_dados['cpf'], cliente_dados['logradouro'], cliente_dados['numero'], cliente_dados['bairro'], cliente_dados['cidade'], cliente_dados['estado']))
        return cur_destino.lastrowid

    def transferir_veiculo(veiculo_dados, cur_destino, id_cliente_destino):
        cur_destino.execute("""
            INSERT INTO veiculos (placa, modelo, fabricante, ano, cliente_id)
            VALUES (?, ?, ?, ?, ?)
        """, (veiculo_dados['placa'], veiculo_dados['modelo'], veiculo_dados['fabricante'], veiculo_dados['ano'], id_cliente_destino))
        return cur_destino.lastrowid
        
    def transferir_servicos(id_veiculo_origem, cur_origem, id_veiculo_destino, cur_destino):
        servicos_transferidos = 0
        cur_origem.execute("SELECT * FROM servicos WHERE veiculo_id = ?", (id_veiculo_origem,))
        for servico in cur_origem.fetchall():
            cur_destino.execute("INSERT INTO servicos (veiculo_id, descricao, valor_pecas, valor_mao_de_obra, valor_total, data_servico, observacao) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (id_veiculo_destino, servico['descricao'], servico['valor_pecas'], servico['valor_mao_de_obra'], servico['valor_total'], servico['data_servico'], servico['observacao']))
            servicos_transferidos += 1
        return servicos_transferidos

    #  LÓGICA DE SINCRONIZAÇÃO
    try:
        # 1. Carrega todos os dados em memória para comparação
        clientes_local = obter_todos(cur_local, "clientes", "cpf")
        clientes_nuvem = obter_todos(cur_nuvem, "clientes", "cpf")
        veiculos_local = obter_todos(cur_local, "veiculos", "placa")
        veiculos_nuvem = obter_todos(cur_nuvem, "veiculos", "placa")

        # 2. Transfere da NUVEM para o LOCAL
        for cpf, cliente_nuvem in clientes_nuvem.items():
            if cpf not in clientes_local:
                transferir_cliente(cliente_nuvem, cur_local)
                contagem["clientes"] += 1
        
        for placa, veiculo_nuvem in veiculos_nuvem.items():
            if placa not in veiculos_local:
                cliente_nuvem = next((c for c in clientes_nuvem.values() if c['id'] == veiculo_nuvem['cliente_id']), None)
                if cliente_nuvem:
                    cur_local.execute("SELECT id FROM clientes WHERE cpf = ?", (cliente_nuvem['cpf'],))
                    cliente_local_row = cur_local.fetchone()
                    if cliente_local_row:
                        id_veiculo_novo = transferir_veiculo(veiculo_nuvem, cur_local, cliente_local_row['id'])
                        contagem["veiculos"] += 1
                        contagem["servicos"] += transferir_servicos(veiculo_nuvem['id'], cur_nuvem, id_veiculo_novo, cur_local)

        # 3. Transfere do LOCAL para a NUVEM
        clientes_local = obter_todos(cur_local, "clientes", "cpf") # Recarrega dados locais
        veiculos_local = obter_todos(cur_local, "veiculos", "placa")

        for cpf, cliente_local in clientes_local.items():
            if cpf not in clientes_nuvem:
                transferir_cliente(cliente_local, cur_nuvem)
        
        for placa, veiculo_local in veiculos_local.items():
            if placa not in veiculos_nuvem:
                cur_local.execute("SELECT * FROM clientes WHERE id = ?", (veiculo_local['cliente_id'],))
                cliente_local_origem = cur_local.fetchone()
                if cliente_local_origem:
                    cur_nuvem.execute("SELECT id FROM clientes WHERE cpf = ?", (cliente_local_origem['cpf'],))
                    cliente_nuvem_row = cur_nuvem.fetchone()
                    if cliente_nuvem_row:
                        id_veiculo_novo = transferir_veiculo(veiculo_local, cur_nuvem, cliente_nuvem_row['id'])
                        transferir_servicos(veiculo_local['id'], cur_local, id_veiculo_novo, cur_nuvem)

        # 4. Sincroniza Despesas (simples, apenas adiciona se não existir)
        cur_nuvem.execute("SELECT * FROM despesas")
        despesas_nuvem = cur_nuvem.fetchall()
        for despesa in despesas_nuvem:
            cur_local.execute("SELECT id FROM despesas WHERE data_despesa = ? AND descricao = ? AND valor = ?", (despesa['data_despesa'], despesa['descricao'], despesa['valor']))
            if not cur_local.fetchone():
                cur_local.execute("INSERT INTO despesas (descricao, valor, data_despesa, categoria) VALUES (?, ?, ?, ?)", (despesa['descricao'], despesa['valor'], despesa['data_despesa'], despesa['categoria']))
                contagem["despesas"] += 1
        
        cur_local.execute("SELECT * FROM despesas")
        despesas_local = cur_local.fetchall()
        for despesa in despesas_local:
            cur_nuvem.execute("SELECT id FROM despesas WHERE data_despesa = ? AND descricao = ? AND valor = ?", (despesa['data_despesa'], despesa['descricao'], despesa['valor']))
            if not cur_nuvem.fetchone():
                cur_nuvem.execute("INSERT INTO despesas (descricao, valor, data_despesa, categoria) VALUES (?, ?, ?, ?)", (despesa['descricao'], despesa['valor'], despesa['data_despesa'], despesa['categoria']))

    finally:
        # Garante que as alterações sejam salvas e as conexões fechadas
        con_local.commit()
        con_nuvem.commit()
        con_local.close()
        con_nuvem.close()

    return contagem

# GERENCIAR DESPESAS 

def adicionar_despesa(descricao, valor, data_despesa, categoria):
    """Adiciona um novo registro de despesa."""
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("INSERT INTO despesas (descricao, valor, data_despesa, categoria) VALUES (?, ?, ?, ?)",
                    (descricao, valor, data_despesa, categoria))

def listar_despesas_por_periodo(data_inicio, data_fim):
    """Lista todas as despesas dentro de um período de datas."""
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        # A data precisa estar no formato AAAA-MM-DD para o SQLite comparar corretamente
        cur.execute("SELECT * FROM despesas WHERE date(data_despesa) BETWEEN date(?) AND date(?) ORDER BY data_despesa DESC",
                    (data_inicio, data_fim))
        return cur.fetchall()
        
# --- FUNÇÃO ATUALIZADA PARA BUSCAR ENTRADAS (SERVIÇOS) ---

def listar_servicos_por_periodo(data_inicio, data_fim):
    """Lista todos os serviços (entradas) dentro de um período, juntando nome do cliente."""
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        # A data precisa estar no formato AAAA-MM-DD
        cur.execute("""
            SELECT s.data_servico, s.descricao, s.valor_total, c.nome as nome_cliente, v.placa
            FROM servicos s
            JOIN veiculos v ON s.veiculo_id = v.id
            JOIN clientes c ON v.cliente_id = c.id
            WHERE date(s.data_servico) BETWEEN date(?) AND date(?)
            ORDER BY s.data_servico DESC
        """, (data_inicio, data_fim))
        return cur.fetchall()


# (O restante do arquivo continua o mesmo, mas está incluído abaixo para garantir a integridade)

def deletar_veiculo(veiculo_id: int):
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("PRAGMA foreign_keys = ON")
        cur.execute("DELETE FROM veiculos WHERE id = ?", (veiculo_id,))

def adicionar_ou_buscar_cliente(nome: str, cpf: str, logradouro: str, numero: str, bairro: str, cidade: str, estado: str):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        if cpf:
            cur.execute("SELECT id FROM clientes WHERE cpf = ?", (cpf,))
            row = cur.fetchone()
            if row: return row['id']
        cur.execute("SELECT id FROM clientes WHERE nome = ?", (nome,))
        row = cur.fetchone()
        if row: return row['id']
        cur.execute("INSERT INTO clientes (nome, cpf, logradouro, numero, bairro, cidade, estado) VALUES (?, ?, ?, ?, ?, ?, ?)", (nome, cpf, logradouro, numero, bairro, cidade, estado))
        return cur.lastrowid

def buscar_cliente_por_id(cliente_id: int):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
        return cur.fetchone()

def atualizar_dados_cliente(cliente_id: int, nome: str, cpf: str, logradouro: str, numero: str, bairro: str, cidade: str, estado: str):
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("UPDATE clientes SET nome = ?, cpf = ?, logradouro = ?, numero = ?, bairro = ?, cidade = ?, estado = ? WHERE id = ?", (nome, cpf, logradouro, numero, bairro, cidade, estado, cliente_id))

def listar_todos_clientes():
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("SELECT * FROM clientes ORDER BY nome")
        return cur.fetchall()

def adicionar_veiculo(placa, modelo, fabricante, ano, cliente_id):
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        try:
            cur.execute("INSERT INTO veiculos (placa, modelo, fabricante, ano, cliente_id) VALUES (?, ?, ?, ?, ?)", (placa.upper(), modelo, fabricante, ano, cliente_id))
            return True, "Veículo adicionado com sucesso!"
        except sqlite3.IntegrityError:
            return False, "Erro: A placa do veículo já existe."

def buscar_veiculo_por_id(veiculo_id: int):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("""
            SELECT v.id, v.placa, v.modelo, v.fabricante, v.ano, c.id as cliente_id, c.nome as proprietario, c.cpf, c.logradouro, c.numero, c.bairro, c.cidade, c.estado
            FROM veiculos v JOIN clientes c ON v.cliente_id = c.id WHERE v.id = ?
        """, (veiculo_id,))
        return cur.fetchone()

def buscar_veiculo_por_placa(placa: str):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("""
            SELECT v.id, v.placa, v.modelo, v.fabricante, v.ano, c.nome as proprietario
            FROM veiculos v JOIN clientes c ON v.cliente_id = c.id WHERE v.placa = ?
        """, (placa.upper(),))
        return cur.fetchone()

def buscar_veiculos_por_proprietário(nome_proprietario: str):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("""
            SELECT v.id, v.placa, v.modelo, c.nome as proprietario
            FROM veiculos v JOIN clientes c ON v.cliente_id = c.id WHERE c.nome LIKE ?
        """, ('%' + nome_proprietario + '%',))
        return cur.fetchall()

def listar_todos_veiculos():
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("""
            SELECT v.id, v.placa, v.modelo, c.nome as proprietario
            FROM veiculos v JOIN clientes c ON v.cliente_id = c.id ORDER BY v.placa
        """)
        return cur.fetchall()

def listar_servicos_do_veiculo(veiculo_id: int):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("SELECT * FROM servicos WHERE veiculo_id = ? ORDER BY data_servico DESC", (veiculo_id,))
        return cur.fetchall()

def calcular_total_gasto_veiculo(veiculo_id: int):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("SELECT SUM(valor_total) as total FROM servicos WHERE veiculo_id = ?", (veiculo_id,))
        resultado = cur.fetchone()
        return resultado['total'] if resultado and resultado['total'] is not None else 0

def adicionar_servico_a_veiculo(veiculo_id, descricao, valor_pecas, valor_mao_de_obra, data_servico, observacao):
    valor_total = valor_pecas + valor_mao_de_obra
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("INSERT INTO servicos (veiculo_id, descricao, valor_pecas, valor_mao_de_obra, valor_total, data_servico, observacao) VALUES (?, ?, ?, ?, ?, ?, ?)", (veiculo_id, descricao, valor_pecas, valor_mao_de_obra, valor_total, data_servico, observacao))

def atualizar_veiculo(veiculo_id: int, modelo: str, fabricante: str, ano: str):
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("UPDATE veiculos SET modelo = ?, fabricante = ?, ano = ? WHERE id = ?", (modelo, fabricante, ano, veiculo_id))

def buscar_servico_por_id(servico_id: int):
    with sqlite3.connect(DB_FILE) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("SELECT * FROM servicos WHERE id = ?", (servico_id,))
        return cur.fetchone()

def atualizar_servico(servico_id: int, dados: tuple):
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("UPDATE servicos SET descricao = ?, valor_pecas = ?, valor_mao_de_obra = ?, valor_total = ?, data_servico = ?, observacao = ? WHERE id = ?", dados + (servico_id,))

def deletar_servico(servico_id: int):
    with sqlite3.connect(DB_FILE) as con:
        cur = con.cursor()
        cur.execute("DELETE FROM servicos WHERE id = ?", (servico_id,))