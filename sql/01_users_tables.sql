-- ============================================================
-- Script 01: Tabelas de Usuários e Auditoria
-- Conceitos: controle de acesso, autenticação, auditoria
-- ============================================================

-- Habilita a extensão pgcrypto para funções de hash (SHA-256)
-- Conceito: uso de criptografia para proteção de senhas
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Tabela USERS: armazena os usuários do sistema
-- Conceito: controle de acesso e autenticação
-- A senha é armazenada como hash SHA-256 (nunca em texto puro)
DROP TABLE IF EXISTS users_log;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    userid      SERIAL PRIMARY KEY,
    login       VARCHAR(255) NOT NULL UNIQUE,
    -- Senha armazenada como SHA-256 hex para evitar texto puro
    password    VARCHAR(255) NOT NULL,
    tipo        VARCHAR(20)  NOT NULL CHECK (tipo IN ('Admin', 'Escuderia', 'Piloto')),
    -- id_original: referência ao id do piloto ou escuderia na tabela de origem
    -- NULL para o administrador
    id_original INTEGER
);

-- Tabela USERS_LOG: auditoria de acessos ao sistema
-- Conceito: auditoria e rastreabilidade de ações
CREATE TABLE users_log (
    id        SERIAL PRIMARY KEY,
    userid    INTEGER NOT NULL REFERENCES users(userid),
    action    VARCHAR(20) NOT NULL CHECK (action IN ('LOGIN', 'LOGOUT')),
    timestamp TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Índice para buscas rápidas por login (autenticação)
-- Conceito: índice para otimizar consulta frequente de autenticação
CREATE INDEX IF NOT EXISTS idx_users_login ON users(login);

-- Índice para buscas no log por usuário
CREATE INDEX IF NOT EXISTS idx_users_log_userid ON users_log(userid);

-- Inserção do usuário administrador
-- Senha 'admin' armazenada como SHA-256
INSERT INTO users (login, password, tipo, id_original)
VALUES (
    'admin',
    encode(digest('admin', 'sha256'), 'hex'),
    'Admin',
    NULL
);
