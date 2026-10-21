from flask import Flask
import mysql.connector
from config import DB_CONFIG

app = Flask(__name__)

def conectar():
    return mysql.connector.connect(**DB_CONFIG)

@app.route("/")
def index():
    return """
    <h1>Vitrinei</h1>
    <p>Projeto iniciado com Python, Flask e MySQL.</p>
    <a href="/clientes">Ver clientes cadastrados</a>
    """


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

if __name__ == "__main__":
    app.run(debug=True)