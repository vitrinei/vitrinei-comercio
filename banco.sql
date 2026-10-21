CREATE USER 'vitrinei'@'localhost' IDENTIFIED BY 'projeto1';


CREATE DATABASE vitrinei;

USE vitrinei;

GRANT ALL PRIVILEGES
ON vitrinei
TO 'vitrinei'@'localhost';

FLUSH PRIVILEGES;

SHOW DATABASES;

SELECT user FROM mysql.user;

CREATE TABLE cliente(
id_cliente int auto_increment primary key,
CPF varchar (14) not null,
nome varchar(100) not null,
telefone varchar(20) not null,
email varchar(100) not null,
data_nascimento date);

select * from cliente;

CREATE TABLE produtos (
id_produto int auto_increment primary key,
validade date not null,
tipo varchar (20) not null,
informacoes varchar(100) not null,
preco varchar (100) not null
);

INSERT INTO produtos (validade, tipo, informacoes, preco) VALUES
('2026-12-31', 'Alimento', 'Pacote de Arroz 5kg', '25.90'),
('2027-06-15', 'Bebida', 'Suco Natural de Laranja 1L', '8.50'),
('2028-01-10', 'Limpeza', 'Detergente Neutro 500ml', '3.20');

select * from produtos;

CREATE TABLE funcionario(
id_funcionario int auto_increment primary key,
nome varchar (100) not null,
telefone varchar(20) not null,
email varchar(100) not null,
CPF varchar (30) not null);


select * from funcionario;

CREATE TABLE despesas(
id_despesas int auto_increment primary key,
descricao varchar (100) not null,
valor varchar (100) not null,
data_emissao date,
data_vencimento date,
status varchar (20) not null
);

create table cadastro_usuario(
id_usuario int auto_increment primary key,
nome_empresa varchar (100) not null,
nome_proprietario varchar (100) not null,
CNPJ numeric (50) not null,
endereco varchar (100) not null,
CEP numeric (50) not null,
numero numeric (20) not null,
email varchar (100) not null);


---------------------------------------------------------------------------
Rafael-67
CREATE USER IF NOT EXISTS 'vitrinei'@'localhost' IDENTIFIED BY 'projeto1';

CREATE DATABASE IF NOT EXISTS vitrinei;
USE vitrinei;

-- Ajustado 'vitrinei.*'
GRANT ALL PRIVILEGES ON vitrinei.* TO 'vitrinei'@'localhost';
FLUSH PRIVILEGES;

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

INSERT INTO produtos (validade, tipo, informacoes, preco) VALUES
('2026-12-31', 'Alimento', 'Pacote de Arroz 5kg', 25.90),
('2027-06-15', 'Bebida', 'Suco Natural de Laranja 1L', 8.50),
('2028-01-10', 'Limpeza', 'Detergente Neutro 500ml', 3.20);

-- Tabela Funcionario
CREATE TABLE IF NOT EXISTS funcionario (
    id_funcionario INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    telefone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    CPF VARCHAR(30) NOT NULL
);

-- Correção: INSERT direcionado para 'funcionario'
INSERT INTO funcionario (nome, telefone, email, CPF) VALUES
('Pedro Santos', '(11) 91234-5678', 'pedro.contratado@email.com', '12345678901'),
('Ana Paula', '(21) 98888-7777', 'ana.paula@email.com', '98765432100');

-- Tabela Despesas (valor alterado para DECIMAL)
CREATE TABLE IF NOT EXISTS despesas (
    id_despesas INT AUTO_INCREMENT PRIMARY KEY,
    descricao VARCHAR(100) NOT NULL,
    valor DECIMAL(10,2) NOT NULL,
    data_emissao DATE,
    data_vencimento DATE,
    status VARCHAR(20) NOT NULL
);