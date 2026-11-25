from flask import Flask, render_template, request, redirect, url_for, session, flash
from decimal import Decimal
from datetime import date
import mysql.connector
from config import DB_CONFIG

app = Flask(__name__)
app.secret_key = "chave_super_secreta_vitrinei" 

def conectar():
    return mysql.connector.connect(**DB_CONFIG)


def preparar_schema():
    """Adiciona colunas novas de forma idempotente sem apagar dados existentes."""
    migracoes = (
        ("produtos", "quantidade", "ALTER TABLE produtos ADD COLUMN quantidade DECIMAL(10,3) NULL"),
        ("produtos", "unidade_medida", "ALTER TABLE produtos ADD COLUMN unidade_medida VARCHAR(20) NULL"),
        ("produtos", "custo_material", "ALTER TABLE produtos ADD COLUMN custo_material DECIMAL(10,2) DEFAULT 0"),
        ("produtos", "mao_de_obra", "ALTER TABLE produtos ADD COLUMN mao_de_obra DECIMAL(10,2) DEFAULT 0"),
        ("produtos", "percentual_lucro", "ALTER TABLE produtos ADD COLUMN percentual_lucro DECIMAL(6,2) DEFAULT 0"),
        ("produtos", "custo_unitario", "ALTER TABLE produtos ADD COLUMN custo_unitario DECIMAL(10,2) NOT NULL DEFAULT 0"),
        ("produtos", "taxa_percentual", "ALTER TABLE produtos ADD COLUMN taxa_percentual DECIMAL(6,2) NOT NULL DEFAULT 0"),
        ("produtos", "estoque", "ALTER TABLE produtos ADD COLUMN estoque DECIMAL(10,3) NOT NULL DEFAULT 0"),
        ("funcionario", "cargo", "ALTER TABLE funcionario ADD COLUMN cargo VARCHAR(50) NOT NULL DEFAULT 'Vendedor'"),
        ("funcionario", "salario", "ALTER TABLE funcionario ADD COLUMN salario DECIMAL(10,2) NOT NULL DEFAULT 0"),
        ("despesas", "mensal", "ALTER TABLE despesas ADD COLUMN mensal TINYINT(1) NOT NULL DEFAULT 0"),
        ("vendas", "quantidade", "ALTER TABLE vendas ADD COLUMN quantidade INT NOT NULL DEFAULT 1"),
        ("vendas", "custo_total", "ALTER TABLE vendas ADD COLUMN custo_total DECIMAL(10,2) NULL DEFAULT NULL"),
        ("vendas", "taxas_total", "ALTER TABLE vendas ADD COLUMN taxas_total DECIMAL(10,2) NULL DEFAULT NULL"),
    )
    conexao = conectar()
    cursor = conexao.cursor()
    try:
        cursor.execute("""CREATE TABLE IF NOT EXISTS materiais (
            id_material INT AUTO_INCREMENT PRIMARY KEY,
            nome VARCHAR(100) NOT NULL,
            quantidade_estoque DECIMAL(10,3) NOT NULL DEFAULT 0,
            unidade VARCHAR(20) NOT NULL,
            custo_unitario DECIMAL(10,2) NOT NULL DEFAULT 0
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS produto_materiais (
            id_produto_material INT AUTO_INCREMENT PRIMARY KEY,
            id_produto INT NOT NULL,
            id_material INT NOT NULL,
            quantidade DECIMAL(10,3) NOT NULL,
            custo_unitario DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (id_produto) REFERENCES produtos(id_produto) ON DELETE CASCADE,
            FOREIGN KEY (id_material) REFERENCES materiais(id_material)
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS venda_itens (
            id_venda_item INT AUTO_INCREMENT PRIMARY KEY,
            id_venda INT NOT NULL,
            id_produto INT NULL,
            nome_produto VARCHAR(100) NOT NULL,
            quantidade INT NOT NULL,
            preco_unitario DECIMAL(10,2) NOT NULL,
            subtotal DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (id_venda) REFERENCES vendas(id_venda) ON DELETE CASCADE
        )""")
        for tabela, coluna, comando in migracoes:
            cursor.execute(f"SHOW COLUMNS FROM `{tabela}` LIKE %s", (coluna,))
            if cursor.fetchone() is None:
                cursor.execute(comando)
                print(f"Banco atualizado: coluna {tabela}.{coluna} criada.")
        cursor.execute("SHOW INDEX FROM `usuario` WHERE Key_name = %s", ("uq_usuario_email",))
        if cursor.fetchone() is None:
            cursor.execute("SELECT 1 FROM usuario GROUP BY LOWER(TRIM(email)) HAVING COUNT(*) > 1 LIMIT 1")
            if cursor.fetchone() is None:
                cursor.execute("CREATE UNIQUE INDEX uq_usuario_email ON usuario (email)")
            else:
                print("Índice único de email não criado: existem emails duplicados na tabela usuario.")
        cursor.execute("SHOW COLUMNS FROM `produtos` LIKE %s", ("validade",))
        validade = cursor.fetchone()
        if validade and str(validade[2]).upper() == "NO":
            cursor.execute("ALTER TABLE produtos MODIFY validade DATE NULL")
        conexao.commit()
    finally:
        cursor.close()
        conexao.close()


def digitos(value):
    return "".join(filter(str.isdigit, value or ""))


def formatar_cpf(value):
    numero = digitos(value)
    if len(numero) != 11:
        raise ValueError("O CPF deve conter exatamente 11 números.")
    return f"{numero[:3]}.{numero[3:6]}.{numero[6:9]}-{numero[9:]}"


def formatar_cnpj(value):
    numero = digitos(value)
    if len(numero) != 14:
        raise ValueError("O CNPJ deve conter exatamente 14 números.")
    return f"{numero[:2]}.{numero[2:5]}.{numero[5:8]}/{numero[8:12]}-{numero[12:]}"


def formatar_telefone(value):
    numero = digitos(value)
    if numero.startswith("55") and len(numero) in (12, 13):
        numero = numero[2:]
    if len(numero) not in (10, 11):
        raise ValueError("O telefone deve conter DDD e 8 ou 9 números.")
    ddd, telefone = numero[:2], numero[2:]
    if len(telefone) == 9:
        return f"+55 ({ddd}) {telefone[:5]}-{telefone[5:]}"
    return f"+55 ({ddd}) {telefone[:4]}-{telefone[4:]}"

# ==========================================
# ROTAS DE NAVEGAÇÃO PRINCIPAL E PAINEL
# ==========================================

@app.route("/")
def inicio():
    if session.get('logado'):
        return redirect("/painel")
    return render_template("inicio.html")

@app.route("/sobre")
def sobre():
    return render_template("sobre.html")

@app.route("/planos")
def planos():
    return render_template("planos.html")

@app.route("/afiliados")
def afiliados():
    return render_template("afiliados.html")

@app.route("/reviews")
def reviews():
    return render_template("reviews.html")

@app.route("/painel")
def painel():
    if not session.get('logado'):
        return redirect("/login")

    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) AS total FROM vendas")
    quantidade_vendas = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM cliente")
    quantidade_clientes = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM produtos")
    quantidade_produtos = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM despesas")
    quantidade_gastos = cursor.fetchone()["total"]
    cursor.execute("SELECT COALESCE(SUM(valor), 0) AS total FROM vendas WHERE status <> 'Cancelada'")
    faturamento_total = Decimal(str(cursor.fetchone()["total"] or 0))
    cursor.execute("SELECT COALESCE(SUM(valor), 0) AS total FROM despesas")
    total_contas = Decimal(str(cursor.fetchone()["total"] or 0))
    cursor.execute("""SELECT COALESCE(SUM(valor), 0) AS total FROM despesas
        WHERE mensal = 1 OR COALESCE(data_vencimento, data_emissao) IS NULL
        OR (YEAR(COALESCE(data_vencimento, data_emissao)) = YEAR(CURDATE())
        AND MONTH(COALESCE(data_vencimento, data_emissao)) = MONTH(CURDATE()))""")
    contas_do_mes = Decimal(str(cursor.fetchone()["total"] or 0))
    cursor.execute("SELECT COALESCE(SUM(salario), 0) AS total FROM funcionario")
    salarios_mensais = Decimal(str(cursor.fetchone()["total"] or 0))
    cursor.execute("""SELECT COALESCE(SUM(valor), 0) AS total FROM vendas
        WHERE status <> 'Cancelada' AND YEAR(data_venda) = YEAR(CURDATE())
        AND MONTH(data_venda) = MONTH(CURDATE())""")
    faturamento_mes = Decimal(str(cursor.fetchone()["total"] or 0))
    cursor.execute("""SELECT COALESCE(SUM(CASE WHEN custo_total IS NOT NULL AND taxas_total IS NOT NULL
        THEN valor-custo_total-taxas_total ELSE 0 END),0) AS total
        FROM vendas WHERE status <> 'Cancelada' AND YEAR(data_venda)=YEAR(CURDATE()) AND MONTH(data_venda)=MONTH(CURDATE())""")
    lucro_vendas_mes = Decimal(str(cursor.fetchone()["total"] or 0))
    cursor.execute("""SELECT COALESCE(SUM(valor),0) AS total FROM vendas
        WHERE status='Concluída' AND data_venda >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH)""")
    receita_ultimos_tres_meses = Decimal(str(cursor.fetchone()["total"] or 0))
    media_receita_mensal = receita_ultimos_tres_meses / Decimal("3")
    cursor.execute("""SELECT COALESCE(SUM(valor),0) AS total FROM despesas
        WHERE mensal=1 OR (status <> 'Pago' AND (COALESCE(data_vencimento,data_emissao) IS NULL
        OR COALESCE(data_vencimento,data_emissao) <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)))""")
    contas_proximos_30_dias = Decimal(str(cursor.fetchone()["total"] or 0))
    previsao_caixa_30_dias = media_receita_mensal - contas_proximos_30_dias - salarios_mensais
    cursor.execute("""SELECT informacoes, estoque FROM produtos WHERE tipo <> 'Serviço' AND estoque <= 5 ORDER BY estoque, informacoes LIMIT 5""")
    estoque_produtos_baixo = cursor.fetchall()
    cursor.execute("""SELECT nome, quantidade_estoque AS estoque, unidade FROM materiais
        WHERE quantidade_estoque <= 5 ORDER BY quantidade_estoque, nome LIMIT 5""")
    estoque_materiais_baixo = cursor.fetchall()
    cursor.execute("""SELECT informacoes,tipo,preco,custo_unitario,custo_material,mao_de_obra,taxa_percentual
        FROM produtos WHERE preco > 0 ORDER BY informacoes""")
    produtos_margem = cursor.fetchall()
    cursor.close(); conexao.close()

    lucro_estimado_mes = lucro_vendas_mes - contas_do_mes - salarios_mensais
    produto_melhor_margem = None
    for item in produtos_margem:
        custo = Decimal(str(item["custo_material"] or 0)) + Decimal(str(item["mao_de_obra"] or 0)) if item["tipo"] == "Serviço" else Decimal(str(item["custo_unitario"] or 0))
        preco = Decimal(str(item["preco"] or 0))
        taxas = preco * Decimal(str(item["taxa_percentual"] or 0)) / Decimal("100")
        lucro_unitario = preco - custo - taxas
        if produto_melhor_margem is None or lucro_unitario > produto_melhor_margem["lucro"]:
            produto_melhor_margem = {"nome": item["informacoes"], "lucro": lucro_unitario}
    estatisticas = {
        "vendas": quantidade_vendas, "clientes": quantidade_clientes,
        "produtos": quantidade_produtos, "gastos": quantidade_gastos,
        "faturamento_total": faturamento_total, "total_contas": total_contas,
        "contas_do_mes": contas_do_mes, "salarios_mensais": salarios_mensais,
        "lucro_estimado_mes": lucro_estimado_mes,
        "previsao_caixa_30_dias": previsao_caixa_30_dias,
        "media_receita_mensal": media_receita_mensal,
        "contas_proximos_30_dias": contas_proximos_30_dias,
        "estoque_produtos_baixo": estoque_produtos_baixo,
        "estoque_materiais_baixo": estoque_materiais_baixo,
        "produto_melhor_margem": produto_melhor_margem,
    }
    return render_template("index.html", estatisticas=estatisticas)

# ==========================================
# ROTAS DE CLIENTES# ==========================================
# ROTAS DE CLIENTES
# ==========================================

@app.route("/clientes")
def listar_clientes():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT id_cliente, cpf, nome, telefone, email, data_nascimento FROM cliente ORDER BY id_cliente DESC")
    clientes = cursor.fetchall()
    cursor.close()
    conexao.close()
    return render_template("cliente.html", clientes=clientes)

@app.route("/clientes/novo")
def formulario_cliente():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    return render_template("cliente_form.html", cliente=None)

@app.route("/cliente/cadastrar", methods=["POST"])
def cadastrar_cliente():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    try:
        cpf = formatar_cpf(request.form.get("cpf"))
        telefone = formatar_telefone(request.form.get("telefone"))
    except ValueError as erro:
        flash(str(erro))
        return redirect(url_for("formulario_cliente"))
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute(
        "INSERT INTO cliente (cpf, nome, telefone, email, data_nascimento) VALUES (%s, %s, %s, %s, %s)",
        (cpf, request.form["nome"].strip(), telefone, request.form.get("email", "").strip(), request.form.get("data_nascimento") or None)
    )
    conexao.commit()
    cursor.close()
    conexao.close()
    flash("Cliente cadastrado.")
    return redirect(url_for("listar_clientes"))

@app.route("/clientes/<int:id_cliente>/editar", methods=["GET", "POST"])
def editar_cliente(id_cliente):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)
    if request.method == "POST":
        try:
            cpf = formatar_cpf(request.form.get("cpf"))
            telefone = formatar_telefone(request.form.get("telefone"))
        except ValueError as erro:
            cursor.close(); conexao.close()
            flash(str(erro))
            return redirect(url_for("editar_cliente", id_cliente=id_cliente))
        cursor.execute(
            "UPDATE cliente SET cpf=%s, nome=%s, telefone=%s, email=%s, data_nascimento=%s WHERE id_cliente=%s",
            (cpf, request.form["nome"].strip(), telefone, request.form.get("email", "").strip(), request.form.get("data_nascimento") or None, id_cliente)
        )
        conexao.commit()
        cursor.close(); conexao.close()
        flash("Cliente atualizado.")
        return redirect(url_for("listar_clientes"))
    cursor.execute("SELECT * FROM cliente WHERE id_cliente=%s", (id_cliente,))
    cliente = cursor.fetchone()
    cursor.close(); conexao.close()
    if not cliente:
        return redirect(url_for("listar_clientes"))
    return render_template("cliente_form.html", cliente=cliente)

@app.route("/clientes/<int:id_cliente>/excluir", methods=["POST"])
def excluir_cliente(id_cliente):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT COUNT(*) FROM vendas WHERE id_cliente=%s", (id_cliente,))
    if cursor.fetchone()[0]:
        cursor.close(); conexao.close()
        flash("Este cliente tem vendas vinculadas e não pode ser excluído para preservar o histórico.")
        return redirect(url_for("listar_clientes"))
    cursor.execute("DELETE FROM cliente WHERE id_cliente=%s", (id_cliente,))
    conexao.commit()
    cursor.close(); conexao.close()
    flash("Cliente excluído.")
    return redirect(url_for("listar_clientes"))

# ==========================================
# ROTAS DE FUNCIONÁRIOS# ==========================================
# ROTAS DE FUNCIONÁRIOS
# ==========================================

@app.route("/funcionarios")
def listar_funcionarios():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT id_funcionario, nome, cargo, telefone, email, CPF, salario FROM funcionario ORDER BY nome")
    funcionarios = cursor.fetchall()
    cursor.close(); conexao.close()
    return render_template("funcionarios.html", funcionarios=funcionarios)

@app.route("/funcionarios/novo", methods=["GET", "POST"])
def novo_funcionario():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    if request.method == "POST":
        try:
            cpf = formatar_cpf(request.form.get("cpf"))
            telefone = formatar_telefone(request.form.get("telefone"))
        except ValueError as erro:
            flash(str(erro))
            return redirect(url_for("novo_funcionario"))
        conexao = conectar(); cursor = conexao.cursor()
        cursor.execute(
            "INSERT INTO funcionario (nome, cargo, telefone, email, CPF, salario) VALUES (%s, %s, %s, %s, %s, %s)",
            (request.form["nome"].strip(), request.form["cargo"], telefone, request.form["email"].strip(), cpf, request.form["salario"])
        )
        conexao.commit(); cursor.close(); conexao.close()
        flash("Funcionário cadastrado.")
        return redirect(url_for("listar_funcionarios"))
    return render_template("funcionario_form.html", funcionario=None)

@app.route("/funcionarios/<int:id_funcionario>/editar", methods=["GET", "POST"])
def editar_funcionario(id_funcionario):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    if request.method == "POST":
        try:
            cpf = formatar_cpf(request.form.get("cpf"))
            telefone = formatar_telefone(request.form.get("telefone"))
        except ValueError as erro:
            cursor.close(); conexao.close(); flash(str(erro))
            return redirect(url_for("editar_funcionario", id_funcionario=id_funcionario))
        cursor.execute(
            "UPDATE funcionario SET nome=%s, cargo=%s, telefone=%s, email=%s, CPF=%s, salario=%s WHERE id_funcionario=%s",
            (request.form["nome"].strip(), request.form["cargo"], telefone, request.form["email"].strip(), cpf, request.form["salario"], id_funcionario)
        )
        conexao.commit(); cursor.close(); conexao.close()
        flash("Funcionário atualizado.")
        return redirect(url_for("listar_funcionarios"))
    cursor.execute("SELECT * FROM funcionario WHERE id_funcionario=%s", (id_funcionario,))
    funcionario = cursor.fetchone()
    cursor.close(); conexao.close()
    if not funcionario:
        return redirect(url_for("listar_funcionarios"))
    return render_template("funcionario_form.html", funcionario=funcionario)

@app.route("/funcionarios/<int:id_funcionario>/excluir", methods=["POST"])
def excluir_funcionario(id_funcionario):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor()
    cursor.execute("SELECT COUNT(*) FROM vendas WHERE id_vendedor=%s", (id_funcionario,))
    if cursor.fetchone()[0]:
        cursor.close(); conexao.close()
        flash("Este funcionário tem vendas vinculadas e não pode ser excluído para preservar o histórico.")
        return redirect(url_for("listar_funcionarios"))
    cursor.execute("DELETE FROM funcionario WHERE id_funcionario=%s", (id_funcionario,))
    conexao.commit(); cursor.close(); conexao.close()
    flash("Funcionário excluído.")
    return redirect(url_for("listar_funcionarios"))

# ==========================================
# ROTAS DE USUÁRIO / AUTENTICAÇÃO# ==========================================
# ROTAS DE USUÁRIO / AUTENTICAÇÃO
# ==========================================

@app.route("/cadastro")
def tela_cadastro():
    return render_template("cadastro.html")

@app.route("/Usuario/cadastrar", methods=["POST"])
def cadastrar_usuario():
    try:
        nome = request.form["nome"]
        try:
            cnpj = formatar_cnpj(request.form.get("cnpj"))
            numero = formatar_telefone(request.form.get("numero"))
        except ValueError as erro:
            flash(str(erro))
            return redirect(url_for("tela_cadastro"))
        endereco = request.form["endereco"]
        cep = "".join(filter(str.isdigit, request.form.get("cep", "")))
        if len(cep) != 8:
            flash("Digite um CEP válido com 8 números.")
            return redirect(url_for("tela_cadastro"))
        email = request.form["email"].strip().lower()
        senha = request.form["senha"]

        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("SELECT id_usuario FROM usuario WHERE LOWER(TRIM(email)) = %s LIMIT 1", (email,))
        if cursor.fetchone():
            cursor.close()
            conexao.close()
            flash("Este e-mail já está sendo utilizado. Tente outro e-mail ou faça login.")
            return redirect(url_for("tela_cadastro"))

        sql = """INSERT INTO usuario (nome, cnpj, endereco, cep, numero, email, senha)
                 VALUES (%s, %s, %s, %s, %s, %s, %s)"""
        valores = (nome, cnpj, endereco, cep, numero, email, senha)

        cursor.execute(sql, valores)
        conexao.commit()
        cursor.close()
        conexao.close()

        flash("Cadastro feito com sucesso! Faça login para entrar.")
        return redirect("/login")
    
    except mysql.connector.IntegrityError as erro:
        if "email" in str(erro).lower() or getattr(erro, "errno", None) == 1062:
            flash("Este e-mail já está sendo utilizado. Tente outro e-mail ou faça login.")
            return redirect(url_for("tela_cadastro"))
        return f"Erro ao cadastrar usuário: {erro}"
    except Exception as erro:
        return f"Erro ao cadastrar usuário: {erro}"

@app.route("/login")
def tela_login():
    return render_template("login.html")

@app.route("/login/autenticar", methods=["POST"])
def autenticar_login():
    email = request.form.get("email")
    senha = request.form.get("senha")

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)
        
        sql = "SELECT id_usuario, nome, email FROM usuario WHERE email = %s AND senha = %s"
        cursor.execute(sql, (email, senha))
        usuario = cursor.fetchone()

        cursor.close()
        conexao.close()

        if usuario:
            session['logado'] = True
            session['nome'] = usuario['nome']
            return redirect("/painel")
        else:
            flash("E-mail ou senha incorretos!")
            return redirect("/login")

    except Exception as erro:
        return f"Erro ao autenticar: {erro}"

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("tela_login"))

# ==========================================
# ROTAS DE PRODUTOS
# ==========================================

@app.route("/produtos")
def listar_produtos():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT id_produto,validade,tipo,informacoes,preco,quantidade,unidade_medida,estoque,custo_unitario,custo_material,mao_de_obra,taxa_percentual FROM produtos ORDER BY id_produto DESC")
    produtos = cursor.fetchall()
    cursor.close(); conexao.close()
    return render_template("produtos.html", produtos=produtos)


def persistir_produto(cursor, form, id_produto=None):
    nome = form["informacoes"].strip()
    categoria = form["tipo"]
    validade = form.get("validade") or None
    quantidade = form.get("quantidade") or None
    unidade = form.get("unidade_medida") or None
    estoque = Decimal(str(form.get("estoque") or 0)) if categoria != "Serviço" else Decimal("0")
    custo_unitario = Decimal(str(form.get("custo_unitario") or 0)) if categoria != "Serviço" else Decimal("0")
    mao_de_obra = Decimal(str(form.get("mao_de_obra") or 0)) if categoria == "Serviço" else Decimal("0")
    percentual_lucro = Decimal(str(form.get("percentual_lucro") or 0))
    taxa_percentual = Decimal(str(form.get("taxa_percentual") or 0))
    if percentual_lucro < 0 or taxa_percentual < 0 or taxa_percentual >= 100:
        raise ValueError("Informe margens válidas e uma taxa menor que 100%.")
    if estoque < 0 or custo_unitario < 0 or mao_de_obra < 0:
        raise ValueError("Estoque e custos não podem ser negativos.")

    custo_material = Decimal("0.00")
    materiais_usados = []
    if categoria == "Serviço":
        for id_material, quantidade_material in zip(form.getlist("material_id"), form.getlist("material_quantidade")):
            if not id_material or not quantidade_material:
                continue
            quantidade_material = Decimal(str(quantidade_material))
            if quantidade_material <= 0:
                continue
            cursor.execute("SELECT custo_unitario FROM materiais WHERE id_material=%s", (id_material,))
            material = cursor.fetchone()
            if material:
                custo = Decimal(str(material["custo_unitario"] or 0))
                custo_material += custo * quantidade_material
                materiais_usados.append((int(id_material), quantidade_material, custo))
        quantidade, unidade, validade = 1, "serviço", None
        custo_base = custo_material + mao_de_obra
    else:
        custo_base = custo_unitario
    if form.get("usar_preco_sugerido") == "1":
        preco = (custo_base * (Decimal("1") + percentual_lucro / Decimal("100")) / (Decimal("1") - taxa_percentual / Decimal("100"))).quantize(Decimal("0.01"))
    else:
        preco = Decimal(str(form.get("preco") or 0)).quantize(Decimal("0.01"))
        if preco < 0:
            raise ValueError("O preço de venda não pode ser negativo.")
    values = (validade, categoria, nome, preco, quantidade, unidade, custo_material, mao_de_obra,
              percentual_lucro, custo_unitario, taxa_percentual, estoque)
    if id_produto is None:
        cursor.execute("""INSERT INTO produtos (validade,tipo,informacoes,preco,quantidade,unidade_medida,
            custo_material,mao_de_obra,percentual_lucro,custo_unitario,taxa_percentual,estoque)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", values)
        id_produto = cursor.lastrowid
    else:
        cursor.execute("""UPDATE produtos SET validade=%s,tipo=%s,informacoes=%s,preco=%s,quantidade=%s,
            unidade_medida=%s,custo_material=%s,mao_de_obra=%s,percentual_lucro=%s,custo_unitario=%s,
            taxa_percentual=%s,estoque=%s WHERE id_produto=%s""", values + (id_produto,))
        cursor.execute("DELETE FROM produto_materiais WHERE id_produto=%s", (id_produto,))
    for id_material, qtd, custo in materiais_usados:
        cursor.execute("INSERT INTO produto_materiais (id_produto,id_material,quantidade,custo_unitario) VALUES (%s,%s,%s,%s)",
                       (id_produto, id_material, qtd, custo))
    return categoria


@app.route("/produtos/novo", methods=["GET", "POST"])
def novo_produto():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    if request.method == "POST":
        try:
            categoria = persistir_produto(cursor, request.form)
            conexao.commit()
        except (ValueError, ArithmeticError) as erro:
            conexao.rollback(); cursor.close(); conexao.close()
            flash(str(erro))
            return redirect(url_for("novo_produto"))
        cursor.close(); conexao.close()
        flash("Serviço e preço com taxas calculados." if categoria == "Serviço" else "Produto e preço sugerido cadastrados.")
        return redirect(url_for("listar_produtos"))
    cursor.execute("SELECT id_material,nome,unidade,custo_unitario FROM materiais ORDER BY nome")
    materiais = cursor.fetchall()
    cursor.close(); conexao.close()
    return render_template("produto_form.html", produto=None, materiais=materiais, composicao=[], usar_preco_sugerido=True)

@app.route("/produtos/<int:id_produto>/editar", methods=["GET", "POST"])
def editar_produto(id_produto):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    if request.method == "POST":
        try:
            categoria = persistir_produto(cursor, request.form, id_produto)
            conexao.commit()
        except (ValueError, ArithmeticError) as erro:
            conexao.rollback(); cursor.close(); conexao.close()
            flash(str(erro))
            return redirect(url_for("editar_produto", id_produto=id_produto))
        cursor.close(); conexao.close()
        flash("Serviço e preço com taxas recalculados." if categoria == "Serviço" else "Produto e preço atualizado.")
        return redirect(url_for("listar_produtos"))
    cursor.execute("SELECT * FROM produtos WHERE id_produto=%s", (id_produto,))
    produto = cursor.fetchone()
    if not produto:
        cursor.close(); conexao.close(); return redirect(url_for("listar_produtos"))
    cursor.execute("SELECT id_material,nome,unidade,custo_unitario FROM materiais ORDER BY nome")
    materiais = cursor.fetchall()
    cursor.execute("SELECT id_material,quantidade FROM produto_materiais WHERE id_produto=%s", (id_produto,))
    composicao = cursor.fetchall()
    custo_existente = (Decimal(str(produto["custo_material"] or 0)) + Decimal(str(produto["mao_de_obra"] or 0))) if produto["tipo"] == "Serviço" else Decimal(str(produto.get("custo_unitario") or 0))
    cursor.close(); conexao.close()
    return render_template("produto_form.html", produto=produto, materiais=materiais, composicao=composicao, usar_preco_sugerido=custo_existente > 0)

@app.route("/produtos/<int:id_produto>/excluir", methods=["POST"])
def excluir_produto(id_produto):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor()
    cursor.execute("DELETE FROM produtos WHERE id_produto=%s", (id_produto,))
    conexao.commit(); cursor.close(); conexao.close()
    flash("Produto ou serviço excluído.")
    return redirect(url_for("listar_produtos"))

@app.route("/materiais")
def listar_materiais():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT id_material,nome,quantidade_estoque,unidade,custo_unitario FROM materiais ORDER BY nome")
    materiais = cursor.fetchall()
    cursor.close(); conexao.close()
    return render_template("materiais.html", materiais=materiais)

@app.route("/materiais/novo", methods=["GET", "POST"])
def novo_material():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    if request.method == "POST":
        conexao = conectar(); cursor = conexao.cursor()
        cursor.execute("INSERT INTO materiais (nome,quantidade_estoque,unidade,custo_unitario) VALUES (%s,%s,%s,%s)",
            (request.form["nome"].strip(),request.form["quantidade_estoque"],request.form["unidade"],request.form["custo_unitario"]))
        conexao.commit(); cursor.close(); conexao.close()
        flash("Material cadastrado.")
        return redirect(url_for("listar_materiais"))
    return render_template("material_form.html", material=None)

@app.route("/materiais/<int:id_material>/editar", methods=["GET", "POST"])
def editar_material(id_material):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    if request.method == "POST":
        cursor.execute("UPDATE materiais SET nome=%s,quantidade_estoque=%s,unidade=%s,custo_unitario=%s WHERE id_material=%s",
            (request.form["nome"].strip(),request.form["quantidade_estoque"],request.form["unidade"],request.form["custo_unitario"],id_material))
        conexao.commit(); cursor.close(); conexao.close()
        flash("Material atualizado.")
        return redirect(url_for("listar_materiais"))
    cursor.execute("SELECT * FROM materiais WHERE id_material=%s", (id_material,)); material = cursor.fetchone()
    cursor.close(); conexao.close()
    if not material: return redirect(url_for("listar_materiais"))
    return render_template("material_form.html", material=material)

@app.route("/materiais/<int:id_material>/excluir", methods=["POST"])
def excluir_material(id_material):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor()
    cursor.execute("SELECT COUNT(*) FROM produto_materiais WHERE id_material=%s", (id_material,))
    if cursor.fetchone()[0]:
        cursor.close(); conexao.close(); flash("O material está associado a um serviço e não pode ser excluído.")
        return redirect(url_for("listar_materiais"))
    cursor.execute("DELETE FROM materiais WHERE id_material=%s", (id_material,))
    conexao.commit(); cursor.close(); conexao.close()
    flash("Material excluído.")
    return redirect(url_for("listar_materiais"))

# ==========================================
# ROTAS DE GASTOS / DESPESAS# ==========================================
# ROTAS DE GASTOS / DESPESAS
# ==========================================

@app.route("/gastos")
def listar_gastos():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT id_despesas,descricao,valor,data_emissao,data_vencimento,status,mensal FROM despesas ORDER BY id_despesas DESC")
    gastos = cursor.fetchall()
    cursor.close(); conexao.close()
    return render_template("gastos.html", gastos=gastos)

@app.route("/gastos/novo", methods=["GET", "POST"])
def novo_gasto():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    if request.method == "POST":
        conexao = conectar(); cursor = conexao.cursor()
        cursor.execute("INSERT INTO despesas (descricao,valor,data_emissao,data_vencimento,status,mensal) VALUES (%s,%s,%s,%s,%s,%s)",
            (request.form["descricao"].strip(),request.form["valor"],request.form.get("data_emissao") or None,request.form.get("data_vencimento") or None,request.form["status"],1 if request.form.get("mensal") else 0))
        conexao.commit(); cursor.close(); conexao.close()
        flash("Conta ou gasto cadastrado.")
        return redirect(url_for("ver_contas"))
    return render_template("gasto_form.html", gasto=None)

@app.route("/gastos/<int:id_despesas>/editar", methods=["GET", "POST"])
def editar_gasto(id_despesas):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    if request.method == "POST":
        cursor.execute("UPDATE despesas SET descricao=%s,valor=%s,data_emissao=%s,data_vencimento=%s,status=%s,mensal=%s WHERE id_despesas=%s",
            (request.form["descricao"].strip(),request.form["valor"],request.form.get("data_emissao") or None,request.form.get("data_vencimento") or None,request.form["status"],1 if request.form.get("mensal") else 0,id_despesas))
        conexao.commit(); cursor.close(); conexao.close()
        flash("Conta ou gasto atualizado.")
        return redirect(url_for("ver_contas"))
    cursor.execute("SELECT * FROM despesas WHERE id_despesas=%s", (id_despesas,)); gasto=cursor.fetchone()
    cursor.close(); conexao.close()
    if not gasto: return redirect(url_for("ver_contas"))
    return render_template("gasto_form.html", gasto=gasto)

@app.route("/gastos/<int:id_despesas>/excluir", methods=["POST"])
def excluir_gasto(id_despesas):
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor()
    cursor.execute("DELETE FROM despesas WHERE id_despesas=%s", (id_despesas,))
    conexao.commit(); cursor.close(); conexao.close()
    flash("Conta ou gasto excluído.")
    return redirect(url_for("ver_contas"))

# ==========================================
# CONTAS E RESUMO DE GASTOS# ==========================================
# CONTAS E RESUMO DE GASTOS
# ==========================================

@app.route("/contas")
def ver_contas():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))
    conexao = conectar(); cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT id_despesas,descricao,valor,data_emissao,data_vencimento,status,mensal FROM despesas ORDER BY data_vencimento IS NULL,data_vencimento,id_despesas DESC")
    contas = cursor.fetchall()
    cursor.close(); conexao.close()
    total_gastos = sum((Decimal(str(c.get("valor") or 0)) for c in contas), Decimal("0.00"))
    total_aberto = sum((Decimal(str(c.get("valor") or 0)) for c in contas if (c.get("status") or "").casefold() != "pago"), Decimal("0.00"))
    total_pago = sum((Decimal(str(c.get("valor") or 0)) for c in contas if (c.get("status") or "").casefold() == "pago"), Decimal("0.00"))
    atrasadas = sum(1 for c in contas if (c.get("status") or "").casefold() in ("atrasado", "atrasada"))
    mensal = sum((Decimal(str(c.get("valor") or 0)) for c in contas if c.get("mensal")), Decimal("0.00"))
    return render_template("contas.html", contas=contas,total_gastos=total_gastos,total_aberto=total_aberto,total_pago=total_pago,quantidade_atrasadas=atrasadas,total_mensal=mensal)

# ==========================================
# ROTAS DE VENDAS# ==========================================
# RELATÓRIOS GRÁFICOS
# ==========================================

@app.route("/relatorios")
def relatorios():
    if not session.get('logado'):
        return redirect(url_for("tela_login"))

    hoje = date.today()
    meses = []
    for distancia in range(11, -1, -1):
        indice = hoje.year * 12 + hoje.month - 1 - distancia
        ano, mes0 = divmod(indice, 12)
        meses.append((ano, mes0 + 1))
    anos = list(range(hoje.year - 4, hoje.year + 1))
    indices_meses = {periodo: i for i, periodo in enumerate(meses)}
    indices_anos = {ano: i for i, ano in enumerate(anos)}
    faturamento_mensal = [0.0] * 12
    lucro_mensal = [0.0] * 12
    unidades_mensais = [0] * 12
    vendas_mensais = [0] * 12
    faturamento_anual = [0.0] * len(anos)
    lucro_anual = [0.0] * len(anos)
    unidades_anuais = [0] * len(anos)
    vendas_anuais = [0] * len(anos)

    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT data_venda, valor, quantidade, status, custo_total, taxas_total FROM vendas WHERE data_venda >= %s", (date(anos[0], 1, 1),))
    for venda in cursor.fetchall():
        if (venda.get("status") or "").casefold() == "cancelada":
            continue
        data_venda = venda["data_venda"]
        valor = float(venda.get("valor") or 0)
        unidades = int(venda.get("quantidade") or 1)
        lucro = None
        if venda.get("custo_total") is not None and venda.get("taxas_total") is not None:
            lucro = valor - float(venda["custo_total"]) - float(venda["taxas_total"])
        idx = indices_meses.get((data_venda.year, data_venda.month))
        if idx is not None:
            faturamento_mensal[idx] += valor
            if lucro is not None:
                lucro_mensal[idx] += lucro
            unidades_mensais[idx] += unidades
            vendas_mensais[idx] += 1
        idx_ano = indices_anos.get(data_venda.year)
        if idx_ano is not None:
            faturamento_anual[idx_ano] += valor
            if lucro is not None:
                lucro_anual[idx_ano] += lucro
            unidades_anuais[idx_ano] += unidades
            vendas_anuais[idx_ano] += 1

    contas_mensais = [0.0] * 12
    contas_anuais = [0.0] * len(anos)
    cursor.execute("SELECT valor, mensal, data_emissao, data_vencimento FROM despesas")
    for conta in cursor.fetchall():
        valor = float(conta.get("valor") or 0)
        data_inicio = conta.get("data_emissao") or conta.get("data_vencimento")
        mensal = bool(conta.get("mensal"))
        if mensal:
            inicio = (data_inicio.year, data_inicio.month) if data_inicio else (hoje.year, hoje.month)
            for idx, periodo in enumerate(meses):
                if inicio <= periodo <= (hoje.year, hoje.month):
                    contas_mensais[idx] += valor
            for idx, ano in enumerate(anos):
                primeiro_mes = inicio[1] if inicio[0] == ano else 1 if inicio[0] < ano else 13
                ultimo_mes = hoje.month if ano == hoje.year else 12 if ano < hoje.year else 0
                if primeiro_mes <= ultimo_mes:
                    contas_anuais[idx] += valor * (ultimo_mes - primeiro_mes + 1)
        else:
            periodo = (data_inicio.year, data_inicio.month) if data_inicio else (hoje.year, hoje.month)
            idx = indices_meses.get(periodo)
            if idx is not None:
                contas_mensais[idx] += valor
            idx_ano = indices_anos.get(periodo[0])
            if idx_ano is not None:
                contas_anuais[idx_ano] += valor

    cursor.close(); conexao.close()
    nomes_meses = ("Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez")
    dados = {
        "mensal": {
            "labels": [f"{nomes_meses[mes - 1]}/{str(ano)[-2:]}" for ano, mes in meses],
            "faturamento": [round(v, 2) for v in faturamento_mensal],
            "lucro": [round(v, 2) for v in lucro_mensal],
            "contas": [round(v, 2) for v in contas_mensais],
            "unidades": unidades_mensais,
            "vendas": vendas_mensais,
        },
        "anual": {
            "labels": [str(ano) for ano in anos],
            "faturamento": [round(v, 2) for v in faturamento_anual],
            "lucro": [round(v, 2) for v in lucro_anual],
            "contas": [round(v, 2) for v in contas_anuais],
            "unidades": unidades_anuais,
            "vendas": vendas_anuais,
        },
    }
    return render_template("relatorios.html", dados=dados)

# ==========================================
# ROTAS DE VENDAS
# ==========================================

@app.route("/vendas")
def tela_vendas():
    if not session.get('logado'):
        flash("Faça login para acessar esta página.")
        return redirect(url_for("tela_login"))

    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)
    
    query = """
        SELECT 
            v.id_venda,
            v.descricao_venda,
            v.valor,
            v.data_venda,
            v.status,
            v.quantidade,
            v.custo_total,
            v.taxas_total,
            c.nome AS nome_cliente,
            f.nome AS nome_vendedor
        FROM vendas v
        INNER JOIN cliente c ON v.id_cliente = c.id_cliente
        INNER JOIN funcionario f ON v.id_vendedor = f.id_funcionario
    """
    cursor.execute(query)
    vendas = cursor.fetchall()
    
    cursor.close()
    conexao.close()
    
    return render_template("vendas.html", vendas=vendas)

@app.route("/registrar-vendas", methods=["GET", "POST"])
def registrar_vendas():
    if not session.get('logado'):
        flash("Faça login para acessar esta página.")
        return redirect(url_for("tela_login"))

    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)

    if request.method == "POST":
        try:
            ids_produto = request.form.getlist("id_produto")
            quantidades = request.form.getlist("quantidade")
            if not ids_produto or len(ids_produto) != len(quantidades):
                raise ValueError("Adicione pelo menos um produto ou serviço à venda.")
            id_vendedor = int(request.form["id_vendedor"])
            id_cliente = int(request.form["id_cliente"])
            data_venda = request.form["data_venda"]
            status = request.form["status"]
            if status not in ("Concluída", "Pendente", "Cancelada"):
                raise ValueError("Selecione um status válido para a venda.")

            itens = []
            total_venda = Decimal("0.00")
            custo_total_venda = Decimal("0.00")
            taxas_total_venda = Decimal("0.00")
            quantidade_total = 0
            estoque_produtos_reservado = {}
            estoque_materiais_reservado = {}

            for id_produto_form, quantidade_form in zip(ids_produto, quantidades):
                id_produto = int(id_produto_form)
                quantidade = int(quantidade_form)
                if quantidade < 1:
                    raise ValueError("A quantidade de cada item deve ser maior que zero.")
                cursor.execute("SELECT * FROM produtos WHERE id_produto=%s FOR UPDATE", (id_produto,))
                produto = cursor.fetchone()
                if not produto:
                    raise ValueError("Um dos produtos selecionados não é válido.")

                quantidade_decimal = Decimal(quantidade)
                categoria_servico = produto["tipo"] == "Serviço"
                custo_unitario = (Decimal(str(produto["custo_material"] or 0)) + Decimal(str(produto["mao_de_obra"] or 0))) if categoria_servico else Decimal(str(produto["custo_unitario"] or 0))
                composicao = []
                if status != "Cancelada" and categoria_servico:
                    cursor.execute("""SELECT pm.id_material,pm.quantidade,m.nome,m.quantidade_estoque
                        FROM produto_materiais pm JOIN materiais m ON m.id_material=pm.id_material
                        WHERE pm.id_produto=%s FOR UPDATE""", (id_produto,))
                    composicao = cursor.fetchall()
                    for material in composicao:
                        requerido = Decimal(str(material["quantidade"])) * quantidade_decimal
                        reservado = estoque_materiais_reservado.get(material["id_material"], Decimal("0"))
                        disponivel = Decimal(str(material["quantidade_estoque"])) - reservado
                        if disponivel < requerido:
                            raise ValueError(f"Estoque insuficiente de {material['nome']}. Necessário: {requerido}; disponível: {disponivel}.")
                        estoque_materiais_reservado[material["id_material"]] = reservado + requerido
                elif status != "Cancelada":
                    reservado = estoque_produtos_reservado.get(id_produto, Decimal("0"))
                    disponivel = Decimal(str(produto["estoque"] or 0)) - reservado
                    if disponivel < quantidade_decimal:
                        raise ValueError(f"Estoque insuficiente de {produto['informacoes']}. Necessário: {quantidade_decimal}; disponível: {disponivel}.")
                    estoque_produtos_reservado[id_produto] = reservado + quantidade_decimal

                preco_unitario = Decimal(str(produto["preco"])).quantize(Decimal("0.01"))
                subtotal = (preco_unitario * quantidade_decimal).quantize(Decimal("0.01"))
                custo_item = (custo_unitario * quantidade_decimal).quantize(Decimal("0.01"))
                taxas_item = (subtotal * Decimal(str(produto["taxa_percentual"] or 0)) / Decimal("100")).quantize(Decimal("0.01"))
                total_venda += subtotal
                custo_total_venda += custo_item
                taxas_total_venda += taxas_item
                quantidade_total += quantidade
                itens.append({"produto": produto, "quantidade": quantidade, "preco": preco_unitario,
                              "subtotal": subtotal, "servico": categoria_servico, "composicao": composicao})

            descricao_venda = ", ".join(f"{item['produto']['informacoes']} (x{item['quantidade']})" for item in itens)
            cursor.execute("""INSERT INTO vendas
                (id_vendedor,id_cliente,descricao_venda,valor,data_venda,status,quantidade,custo_total,taxas_total)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (id_vendedor,id_cliente,descricao_venda[:255],total_venda,data_venda,status,quantidade_total,custo_total_venda,taxas_total_venda))
            id_venda = cursor.lastrowid

            for item in itens:
                produto = item["produto"]
                cursor.execute("""INSERT INTO venda_itens
                    (id_venda,id_produto,nome_produto,quantidade,preco_unitario,subtotal)
                    VALUES (%s,%s,%s,%s,%s,%s)""",
                    (id_venda,produto["id_produto"],produto["informacoes"],item["quantidade"],item["preco"],item["subtotal"]))
                if status != "Cancelada":
                    quantidade_decimal = Decimal(item["quantidade"])
                    if item["servico"]:
                        for material in item["composicao"]:
                            requerido = Decimal(str(material["quantidade"])) * quantidade_decimal
                            cursor.execute("UPDATE materiais SET quantidade_estoque=quantidade_estoque-%s WHERE id_material=%s", (requerido, material["id_material"]))
                    else:
                        cursor.execute("UPDATE produtos SET estoque=estoque-%s WHERE id_produto=%s", (quantidade_decimal, produto["id_produto"]))
            conexao.commit()
        except (ValueError, ArithmeticError, KeyError) as erro:
            conexao.rollback(); cursor.close(); conexao.close()
            flash(str(erro))
            return redirect(url_for("registrar_vendas"))
        cursor.close(); conexao.close()
        flash("Venda registrada; estoque e custos atualizados." if status != "Cancelada" else "Venda cancelada registrada sem movimentar estoque.")
        return redirect(url_for("tela_vendas"))

    cursor.execute("SELECT id_funcionario AS id_vendedor, nome FROM funcionario WHERE cargo = %s ORDER BY nome", ("Vendedor",))
    vendedores = cursor.fetchall()
    cursor.execute("SELECT id_cliente, nome FROM cliente ORDER BY nome")
    clientes = cursor.fetchall()
    cursor.execute("""SELECT id_produto,informacoes,preco,tipo,estoque,custo_unitario,custo_material,mao_de_obra,taxa_percentual,
        CASE WHEN tipo='Serviço' THEN COALESCE(custo_material,0)+COALESCE(mao_de_obra,0) ELSE COALESCE(custo_unitario,0) END AS custo_estimado
        FROM produtos ORDER BY informacoes""")
    produtos = cursor.fetchall()
    cursor.close(); conexao.close()
    return render_template("registrar_vendas.html", vendedores=vendedores, clientes=clientes, produtos=produtos)

if __name__ == "__main__":
    preparar_schema()
    app.run(debug=True)
