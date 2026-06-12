-- ============================================================
-- Script 02: Triggers para sincronização automática de usuários
-- Conceito: triggers para manter integridade referencial entre
-- tabelas CONSTRUCTORS/DRIVERS e USERS
-- ============================================================

-- -----------------------------------------------------------------
-- Trigger para CONSTRUCTORS: cria/atualiza usuário ao inserir/editar
-- escuderia. Impede duplicação de login.
-- -----------------------------------------------------------------

CREATE OR REPLACE FUNCTION fn_sync_constructor_user()
RETURNS TRIGGER AS $$
DECLARE
    v_login    VARCHAR(255);
    v_pw_hash  VARCHAR(255);
BEGIN
    v_login   := NEW.constructor_ref || '_c';
    -- Senha = hash SHA-256 do constructor_ref
    v_pw_hash := encode(digest(NEW.constructor_ref, 'sha256'), 'hex');

    IF TG_OP = 'INSERT' THEN
        -- Verifica se já existe outro usuário com esse login
        IF EXISTS (SELECT 1 FROM users WHERE login = v_login) THEN
            RAISE EXCEPTION
                'Login "%" já existe em USERS. Inserção cancelada.', v_login;
        END IF;

        INSERT INTO users (login, password, tipo, id_original)
        VALUES (v_login, v_pw_hash, 'Escuderia', NEW.id);

    ELSIF TG_OP = 'UPDATE' THEN
        -- Atualiza login e senha se o constructor_ref mudou
        UPDATE users
           SET login      = v_login,
               password   = v_pw_hash
         WHERE id_original = OLD.id
           AND tipo        = 'Escuderia';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS tr_constructor_user_sync ON constructors;

CREATE TRIGGER tr_constructor_user_sync
AFTER INSERT OR UPDATE ON constructors
FOR EACH ROW EXECUTE FUNCTION fn_sync_constructor_user();


-- -----------------------------------------------------------------
-- Trigger para DRIVERS: cria/atualiza usuário ao inserir/editar
-- piloto. Impede duplicação de login.
-- -----------------------------------------------------------------

CREATE OR REPLACE FUNCTION fn_sync_driver_user()
RETURNS TRIGGER AS $$
DECLARE
    v_login    VARCHAR(255);
    v_pw_hash  VARCHAR(255);
BEGIN
    v_login   := NEW.driver_ref || '_d';
    v_pw_hash := encode(digest(NEW.driver_ref, 'sha256'), 'hex');

    IF TG_OP = 'INSERT' THEN
        IF EXISTS (SELECT 1 FROM users WHERE login = v_login) THEN
            RAISE EXCEPTION
                'Login "%" já existe em USERS. Inserção cancelada.', v_login;
        END IF;

        INSERT INTO users (login, password, tipo, id_original)
        VALUES (v_login, v_pw_hash, 'Piloto', NEW.id);

    ELSIF TG_OP = 'UPDATE' THEN
        UPDATE users
           SET login      = v_login,
               password   = v_pw_hash
         WHERE id_original = OLD.id
           AND tipo        = 'Piloto';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS tr_driver_user_sync ON drivers;

CREATE TRIGGER tr_driver_user_sync
AFTER INSERT OR UPDATE ON drivers
FOR EACH ROW EXECUTE FUNCTION fn_sync_driver_user();


-- -----------------------------------------------------------------
-- Popula USERS com todos os construtores e pilotos já cadastrados
-- Executa INSERT em cada tabela para disparar os triggers acima
-- -----------------------------------------------------------------

-- Popula escuderias (dispara tr_constructor_user_sync para cada linha)
DO $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN SELECT id, constructor_ref FROM constructors LOOP
        -- Verifica se já existe antes de tentar inserir
        IF NOT EXISTS (
            SELECT 1 FROM users
             WHERE login = r.constructor_ref || '_c'
        ) THEN
            INSERT INTO users (login, password, tipo, id_original)
            VALUES (
                r.constructor_ref || '_c',
                encode(digest(r.constructor_ref, 'sha256'), 'hex'),
                'Escuderia',
                r.id
            );
        END IF;
    END LOOP;
END;
$$;

-- Popula pilotos
DO $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN SELECT id, driver_ref FROM drivers LOOP
        IF NOT EXISTS (
            SELECT 1 FROM users
             WHERE login = r.driver_ref || '_d'
        ) THEN
            INSERT INTO users (login, password, tipo, id_original)
            VALUES (
                r.driver_ref || '_d',
                encode(digest(r.driver_ref, 'sha256'), 'hex'),
                'Piloto',
                r.id
            );
        END IF;
    END LOOP;
END;
$$;
