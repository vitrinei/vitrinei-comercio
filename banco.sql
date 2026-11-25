CREATE USER IF NOT EXISTS 'vitrinei'@'localhost' IDENTIFIED BY 'projeto1';


CREATE DATABASE IF NOT EXISTS vitrinei;

USE vitrinei;

GRANT ALL PRIVILEGES
ON vitrinei.*
TO 'vitrinei'@'localhost';

FLUSH PRIVILEGES;

CREATE TABLE IF NOT EXISTS cliente(
id_cliente int auto_increment primary key,
CPF varchar (14) not null,
nome varchar(100) not null,
telefone varchar(20) not null,
email varchar(100) not null,
data_nascimento date);

select * from cliente;

CREATE TABLE IF NOT EXISTS produtos (
id_produto int auto_increment primary key,
validade date not null,
tipo varchar (20) not null,
informacoes varchar(100) not null,
preco DECIMAL(10,2) not null,
quantidade DECIMAL(10,3),
unidade_medida VARCHAR(20),
custo_material DECIMAL(10,2) DEFAULT 0,
mao_de_obra DECIMAL(10,2) DEFAULT 0,
percentual_lucro DECIMAL(6,2) DEFAULT 0
);

select * from produtos;

CREATE TABLE IF NOT EXISTS funcionario(
id_funcionario int auto_increment primary key,
nome varchar (100) not null,
cargo varchar (50) NOT NULL DEFAULT 'Vendedor',
salario DECIMAL(10,2) NOT NULL DEFAULT 0,
telefone varchar(20) not null,
email varchar(100) not null,
CPF varchar (30) not null);

CREATE TABLE IF NOT EXISTS vendas (
    id_venda INT AUTO_INCREMENT PRIMARY KEY,
    id_vendedor INT NOT NULL,
    id_cliente INT NOT NULL,
    descricao_venda VARCHAR(255) NOT NULL,
    quantidade INT NOT NULL DEFAULT 1,
    valor DECIMAL(10,2) NOT NULL,
    data_venda DATE NOT NULL,
    status VARCHAR(20) NOT NULL,
    FOREIGN KEY (id_vendedor) REFERENCES funcionario(id_funcionario) ON DELETE CASCADE,
    FOREIGN KEY (id_cliente) REFERENCES cliente(id_cliente) ON DELETE CASCADE
);


select * from funcionario;

CREATE TABLE IF NOT EXISTS despesas(
id_despesas int auto_increment primary key,
descricao varchar (100) not null,
valor DECIMAL(10,2) not null,
data_emissao date,
data_vencimento date,
status varchar (20) not null,
mensal TINYINT(1) NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS usuario (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    cnpj VARCHAR(18) NOT NULL,
    endereco VARCHAR(100) NOT NULL,
    cep VARCHAR(9) NOT NULL,
    numero VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    senha VARCHAR(100) NOT NULL
    ,UNIQUE KEY uq_usuario_email (email)
);



---------------------------------------------------------------------------
-- Compatibilidade com bancos criados pelas versões anteriores do projeto.
USE vitrinei;

-- Tabela Cliente
CREATE TABLE IF NOT EXISTS cliente (
    id_cliente INT AUTO_INCREMENT PRIMARY KEY,
    CPF VARCHAR(14) NOT NULL,
    nome VARCHAR(100) NOT NULL,
    telefone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    data_nascimento DATE
);

-- Tabela Produtos (preco alterado para DECIMAL)
CREATE TABLE IF NOT EXISTS produtos (
    id_produto INT AUTO_INCREMENT PRIMARY KEY,
    validade DATE NOT NULL,
    tipo VARCHAR(20) NOT NULL,
    informacoes VARCHAR(100) NOT NULL,
    preco DECIMAL(10,2) NOT NULL
);

INSERT INTO produtos (validade, tipo, informacoes, preco)
SELECT '2026-12-31', 'Alimento', 'Pacote de Arroz 5kg', 25.90
WHERE NOT EXISTS (SELECT 1 FROM produtos WHERE informacoes='Pacote de Arroz 5kg');
INSERT INTO produtos (validade, tipo, informacoes, preco)
SELECT '2027-06-15', 'Bebida', 'Suco Natural de Laranja 1L', 8.50
WHERE NOT EXISTS (SELECT 1 FROM produtos WHERE informacoes='Suco Natural de Laranja 1L');
INSERT INTO produtos (validade, tipo, informacoes, preco)
SELECT '2028-01-10', 'Limpeza', 'Detergente Neutro 500ml', 3.20
WHERE NOT EXISTS (SELECT 1 FROM produtos WHERE informacoes='Detergente Neutro 500ml');

-- Tabela Funcionario
CREATE TABLE IF NOT EXISTS funcionario (
    id_funcionario INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    cargo VARCHAR(50) NOT NULL DEFAULT 'Vendedor',
    salario DECIMAL(10,2) NOT NULL DEFAULT 0,
    telefone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    CPF VARCHAR(30) NOT NULL
);

-- Correção: INSERT direcionado para 'funcionario'
INSERT INTO funcionario (nome, telefone, email, CPF)
SELECT 'Pedro Santos', '(11) 91234-5678', 'pedro.contratado@email.com', '12345678901'
WHERE NOT EXISTS (SELECT 1 FROM funcionario WHERE email='pedro.contratado@email.com');
INSERT INTO funcionario (nome, telefone, email, CPF)
SELECT 'Ana Paula', '(21) 98888-7777', 'ana.paula@email.com', '98765432100'
WHERE NOT EXISTS (SELECT 1 FROM funcionario WHERE email='ana.paula@email.com');

-- Tabela Despesas (valor alterado para DECIMAL)
CREATE TABLE IF NOT EXISTS despesas (
    id_despesas INT AUTO_INCREMENT PRIMARY KEY,
    descricao VARCHAR(100) NOT NULL,
    valor DECIMAL(10,2) NOT NULL,
    data_emissao DATE,
    data_vencimento DATE,
    status VARCHAR(20) NOT NULL,
    mensal TINYINT(1) NOT NULL DEFAULT 0
);

----------------------------------------------------------------------------------------------------
/*
{% extends "base.html" %}


{% block conteudo %}

    <h1>Produto</h1>
    
    <h2>Produtos amostrados</h2>

    <table>
        <thead>

        <th>validade</th>
        <th>tipo</th>
        <th>informações</th>
        <th>preço</th>

        </thead>
    </table>
</body>

{% endblock %}
*/

-- Materiais usados na produção e na prestação de serviços.
CREATE TABLE IF NOT EXISTS materiais (
    id_material INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    quantidade_estoque DECIMAL(10,3) NOT NULL DEFAULT 0,
    unidade VARCHAR(20) NOT NULL,
    custo_unitario DECIMAL(10,2) NOT NULL DEFAULT 0
);

-- Guarda os materiais e quantidades usados na composição de cada serviço.
CREATE TABLE IF NOT EXISTS produto_materiais (
    id_produto_material INT AUTO_INCREMENT PRIMARY KEY,
    id_produto INT NOT NULL,
    id_material INT NOT NULL,
    quantidade DECIMAL(10,3) NOT NULL,
    custo_unitario DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (id_produto) REFERENCES produtos(id_produto) ON DELETE CASCADE,
    FOREIGN KEY (id_material) REFERENCES materiais(id_material)
);

-- Atualiza instalações existentes sem substituir nem apagar dados.
ALTER TABLE produtos MODIFY validade DATE NULL;
ALTER TABLE produtos MODIFY preco DECIMAL(10,2) NOT NULL;

SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'quantidade');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN quantidade DECIMAL(10,3) NULL', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'unidade_medida');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN unidade_medida VARCHAR(20) NULL', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'custo_material');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN custo_material DECIMAL(10,2) DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'mao_de_obra');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN mao_de_obra DECIMAL(10,2) DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'percentual_lucro');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN percentual_lucro DECIMAL(6,2) DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'funcionario' AND COLUMN_NAME = 'cargo');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE funcionario ADD COLUMN cargo VARCHAR(50) NOT NULL DEFAULT ''Vendedor''', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'funcionario' AND COLUMN_NAME = 'salario');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE funcionario ADD COLUMN salario DECIMAL(10,2) NOT NULL DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'despesas' AND COLUMN_NAME = 'mensal');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE despesas ADD COLUMN mensal TINYINT(1) NOT NULL DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'vendas' AND COLUMN_NAME = 'quantidade');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE vendas ADD COLUMN quantidade INT NOT NULL DEFAULT 1', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;


-- Campos para preço sugerido, taxas, estoque físico e custo/lucro registrados nas vendas.
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'custo_unitario');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN custo_unitario DECIMAL(10,2) NOT NULL DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'taxa_percentual');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN taxa_percentual DECIMAL(6,2) NOT NULL DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'produtos' AND COLUMN_NAME = 'estoque');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE produtos ADD COLUMN estoque DECIMAL(10,3) NOT NULL DEFAULT 0', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'vendas' AND COLUMN_NAME = 'custo_total');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE vendas ADD COLUMN custo_total DECIMAL(10,2) NULL DEFAULT NULL', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;
SET @coluna = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'vendas' AND COLUMN_NAME = 'taxas_total');
SET @ddl = IF(@coluna = 0, 'ALTER TABLE vendas ADD COLUMN taxas_total DECIMAL(10,2) NULL DEFAULT NULL', 'SELECT 1');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;


-- Itens individuais de cada venda; o resumo continua na tabela vendas.
CREATE TABLE IF NOT EXISTS venda_itens (
    id_venda_item INT AUTO_INCREMENT PRIMARY KEY,
    id_venda INT NOT NULL,
    id_produto INT NULL,
    nome_produto VARCHAR(100) NOT NULL,
    quantidade INT NOT NULL,
    preco_unitario DECIMAL(10,2) NOT NULL,
    subtotal DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (id_venda) REFERENCES vendas(id_venda) ON DELETE CASCADE
);
