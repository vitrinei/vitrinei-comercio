from flask import Flask, render_template, request, redirect, session, flash
import mysql.connector
from config import DB_CONFIG

app = Flask(__name__)
# A secret_key é obrigatória para usar session e flash no Flask
app.secret_key = "chave_super_secreta_vitrinei" 

def conectar():
    return mysql.connector.connect(**DB_CONFIG)

# ==========================================
# ROTAS DE NAVEGAÇÃO PRINCIPAL E PAINEL
# ==========================================

@app.route("/")
def inicio():
    # Se o usuário já estiver logado, manda ele direto pro painel interno
    if session.get('logado'):
        return redirect("/painel")
    # Se não estiver logado, mostra a tela bonita de boas-vindas
    return render_template("inicio.html")

@app.route("/sobre")
def sobre():
    return render_template("sobre.html")

@app.route("/painel")
def painel():
    # Protege a página: se não estiver logado, chuta de volta pro login
    if not session.get('logado'):
        return redirect("/login")
    return render_template("index.html")

# ==========================================
# ROTAS DE CLIENTES
# ==========================================

@app.route("/clientes")
def listar_clientes():
    # Protege a rota para só quem está logado ver os clientes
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

        # Envia a mensagem de sucesso para a próxima tela
        flash("Cadastro feito com sucesso! Faça login para entrar.")
        return redirect("/login")
    
    except Exception as erro:
        return f"Erro ao cadastrar usuário: {erro}"

@app.route("/login")
def tela_login():
    return render_template("login.html")

@app.route("/login/autenticar", methods=["POST"])
def autenticar_login():
    email = request.form["email"]
    senha = request.form["senha"]
    
    # Futuramente: Substituir por um SELECT no banco para verificar se a senha está correta.
    # Por enquanto, vamos simular que o login deu certo para gerar o perfil na tela:
    session['logado'] = True
    session['email'] = email
    session['nome'] = "Empresa Teste" # Depois puxaremos o nome real do banco

    # Redireciona para o painel interno agora
    return redirect("/painel")

@app.route("/logout")
def logout():
    session.clear() # Limpa o perfil
    return redirect("/")

@app.route("/planos")
def planos():
    return render_template("planos.html")

@app.route("/afiliados")
def afiliados():
    return render_template("afiliados.html")

@app.route("/reviews")
def reviews():
    return render_template("reviews.html")

if __name__ == "__main__":
    app.run(debug=True)