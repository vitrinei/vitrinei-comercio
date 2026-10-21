from flask import Flask
import mysql.connector
from config import DB_CONFIG
from flask import Flask, render_template

app = Flask(__name__)

def conectar():
    return mysql.connector.connect(**DB_CONFIG)

@app.route("/")
def index():
    return render_template("inicio.html")


@app.route("/clientes")
def listar_clientes():
    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("SELECT * FROM cliente")
        clientes = cursor.fetchall()

        cursor.close()
        conexao.close()


        html = """
        <h1>Clientes Cadastrados</h1>
       
       <a href="/Cliente/cadastrar">Cadastrar Novo Cliente</a>
        <br><br>
        <a href="/">Voltar</a>
       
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
def formulario_aluno():
    return """
    <h1>Cadastrar Aluno</h1>

    <form method="POST" action="/alunos/cadastrar">
        <label>Nome:</label><br>
        <input type="text" name="cpf" required><br><br>

        <label>Série:</label><br>
        <input type="text" name="nome" required><br><br>

        <label>Turma:</label><br>
        <input type="text" name="telefone" required><br><br>

        <label>Telefone:</label><br>
        <input type="text" name="email"><br><br>

        <button type="submit">Salvar</button>
    </form>

    <br>
    <a href="/alunos">Voltar para lista</a>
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

        return redirect("/cliente")
    except Exception as erro:
        return f"Erro ao cadastrar cliente: {erro}"



if __name__ == "__main__":
    app.run(debug=True)