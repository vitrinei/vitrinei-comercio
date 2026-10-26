from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from config import DB_CONFIG

app = Flask(__name__)
app.secret_key = "chave_super_secreta_vitrinei" 

def conectar():
    return mysql.connector.connect(**DB_CONFIG)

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

@app.route("/painel")
def painel():
    if not session.get('logado'):
        return redirect("/login")
    return render_template("index.html")

# ==========================================
# ROTAS DE CLIENTES
# ==========================================

@app.route("/clientes")
def listar_clientes():
    if not session.get('logado'):
        return redirect("/login")

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("SELECT * FROM cliente")
        clientes = cursor.fetchall()

        cursor.close()
        conexao.close()

        html = """
        <h1>Clientes Cadastrados</h1>
        <a href="/clientes/novo">Cadastrar Novo Cliente</a>
        <br><br>
        <a href="/painel">Voltar ao Painel</a>
        <br><br>
        <table border="1" cellpadding="8">
            <tr>
                <th>ID</th>
                <th>CPF</th>
                <th>Nome</th>
                <th>Telefone</th>
                <th>Email</th>
                <th>Data de Nascimento</th>
            </tr>
        """
        
        for cliente in clientes:
            data_raw = cliente.get('data_nascimento')
            data_formatada = data_raw.strftime('%d/%m/%Y') if data_raw else ''

            html += f"""
            <tr>
                <td>{cliente.get('id_cliente', '')}</td>
                <td>{cliente.get('cpf', '')}</td>
                <td>{cliente.get('nome', '')}</td>
                <td>{cliente.get('telefone', '')}</td>
                <td>{cliente.get('email', '')}</td>
                <td>{data_formatada}</td>
            </tr>
            """

        html += "</table>"
        return html

    except Exception as erro:
        return f"Erro ao listar clientes: {erro}"

@app.route("/clientes/novo")
def formulario_cliente():
    if not session.get('logado'):
        return redirect("/login")

    return """
    <h1>Cadastrar Cliente</h1>
    <form method="POST" action="/cliente/cadastrar">
        <label>CPF:</label><br>
        <input type="text" name="cpf" required><br><br>
        <label>Nome:</label><br>
        <input type="text" name="nome" required><br><br>
        <label>Telefone:</label><br>
        <input type="text" name="telefone" required><br><br>
        <label>Email:</label><br>
        <input type="email" name="email"><br><br>
        <button type="submit">Salvar</button>
    </form>
    <br>
    <a href="/clientes">Voltar para lista</a>
    """

@app.route("/cliente/cadastrar", methods=["POST"]) 
def cadastrar_cliente():
    try:
        cpf = request.form["cpf"]
        nome = request.form["nome"]
        telefone = request.form["telefone"]
        email = request.form["email"]

        conexao = conectar()
        cursor = conexao.cursor()

        sql = """INSERT INTO cliente (cpf, nome, telefone, email)
                 VALUES (%s, %s, %s, %s)"""
        valores = (cpf, nome, telefone, email)

        cursor.execute(sql, valores)
        conexao.commit()
        cursor.close()
        conexao.close()

        return redirect("/clientes")
    except Exception as erro:
        return f"Erro ao cadastrar cliente: {erro}"

# ==========================================
# ROTAS DE USUÁRIO / AUTENTICAÇÃO
# ==========================================

@app.route("/cadastro")
def tela_cadastro():
    return render_template("cadastro.html")

@app.route("/Usuario/cadastrar", methods=["POST"])
def cadastrar_usuario():
    try:
        nome = request.form["nome"]
        cnpj = request.form["cnpj"]
        endereco = request.form["endereco"]
        numero = request.form["numero"]
        cep = request.form["cep"]
        email = request.form["email"]
        senha = request.form["senha"]

        conexao = conectar()
        cursor = conexao.cursor()

        sql = """INSERT INTO usuario (nome, cnpj, endereco, cep, numero, email, senha)
                 VALUES (%s, %s, %s, %s, %s, %s, %s)"""
        valores = (nome, cnpj, endereco, cep, numero, email, senha)

        cursor.execute(sql, valores)
        conexao.commit()
        cursor.close()
        conexao.close()

        flash("Cadastro feito com sucesso! Faça login para entrar.")
        return redirect("/login")
    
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
            c.nome AS nome_cliente
        FROM vendas v
        INNER JOIN cliente c ON v.id_cliente = c.id_cliente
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
        id_vendedor = request.form["id_vendedor"]
        id_cliente = request.form["id_cliente"]
        descricao_venda = request.form["descricao_venda"]
        valor = request.form["valor"]
        data_venda = request.form["data_venda"]
        status = request.form["status"]

        query = """
            INSERT INTO vendas (id_vendedor, id_cliente, descricao_venda, valor, data_venda, status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (id_vendedor, id_cliente, descricao_venda, valor, data_venda, status))
        conexao.commit()
        
        cursor.close()
        conexao.close()

        return redirect(url_for("tela_vendas"))

    # Requisição GET (AQUI ONDE MUDA)
    cursor.execute("SELECT id_vendedor, nome_vendedor AS nome FROM vendedor")
    vendedores = cursor.fetchall()

    cursor.execute("SELECT id_cliente, nome FROM cliente")
    clientes = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template("registrar_vendas.html", vendedores=vendedores, clientes=clientes)


if __name__ == "__main__":
    app.run(debug=True)