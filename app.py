from flask import Flask
import mysql.connector
from config import DB_CONFIG

app = Flask (__name__)

def conectar():
    return mysql.connector.connect(**DB_CONFIG)

@app.route("/")
def index():
    return """
    <h1>Vitrinei</h1>
    <p>Projeto iniciado com Python, Flask e MySQL.</p>
    <a href="/clientes">Ver clientes cadastrados</a>
    """

@app.route("/cliente")
def listar_clientes():
    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)


        cursor.execute("SELECT * FROM cliente")
        cliente = cursor.fetchall()


        cursor.close()
        conexao.close()


        html = """
        <h1>Clientes Cadastrados</h1>
        <a href="/">Voltar</a>
        <br><br>


        <table border="1" cellpadding="8">
            <tr>
                <th>ID</th>
                <th>CPF</th>
                <th>nome</th>
                <th>telefone</th>
                <th>email</th>
                <th>data_nascimento</th>
            </tr>
        """


        for cliente in clientes:
            html += f"""
            <tr>
                <td>{cliente['id_cliente']}</td>
                <td>{cliente['nome']}</td>
                <td>{cliente['serie']}</td>
                <td>{cliente['turma']}</td>
                <td>{cliente['telefone']}</td>
                <td>{cliente['CPF']}</td>
            </tr>
            """


        html += "</table>"


        return html


    except Exception as erro:
        return f"Erro ao listar clientes: {erro}"

    
if __name__ == "__main__":
    app.run(debug=True)