import hashlib
import json
import sqlite3
from datetime import datetime
from database.db import get_connection


# ================= HASH SENHA =================

def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.strip().encode()).hexdigest()


# ================= CRIAR USUARIO =================

def criar_usuario(nome: str, email: str, senha: str):
    """
    Cria um novo usuário.
    Lança exceção se o e-mail já estiver cadastrado.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO users (nome, email, senha_hash, criado_em)
            VALUES (?, ?, ?, ?)
        """, (
            nome.strip(),
            email.strip().lower(),
            hash_senha(senha),
            datetime.now().isoformat()
        ))
        conn.commit()
    except sqlite3.IntegrityError:
        raise Exception("email_duplicado")
    finally:
        conn.close()


# ================= AUTENTICAR USUARIO =================

def autenticar_usuario(email: str, senha: str):
    """
    Retorna (id, nome) se as credenciais forem válidas, ou None.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, nome
            FROM users
            WHERE LOWER(email) = ? AND senha_hash = ?
        """, (
            email.strip().lower(),
            hash_senha(senha)
        ))
        return cursor.fetchone()
    finally:
        conn.close()


# ================= ATUALIZAR USUARIO =================

def atualizar_usuario(user_id: int, nome: str = None, email: str = None, senha: str = None):
    """
    Atualiza os campos fornecidos do usuário.
    Apenas os parâmetros passados (não-None) serão atualizados.
    """
    conn = get_connection()
    cursor = conn.cursor()

    try:
        if nome is not None:
            cursor.execute(
                "UPDATE users SET nome = ? WHERE id = ?",
                (nome.strip(), user_id)
            )

        if email is not None:
            # Verifica se o novo e-mail já existe em outro usuário
            cursor.execute(
                "SELECT id FROM users WHERE LOWER(email) = ? AND id != ?",
                (email.strip().lower(), user_id)
            )
            if cursor.fetchone():
                raise Exception("email_em_uso")
            cursor.execute(
                "UPDATE users SET email = ? WHERE id = ?",
                (email.strip().lower(), user_id)
            )

        if senha is not None:
            cursor.execute(
                "UPDATE users SET senha_hash = ? WHERE id = ?",
                (hash_senha(senha), user_id)
            )

        conn.commit()

    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


# ================= SALVAR ANALISE =================

def salvar_analise(user_id: int, tipo: str, nota_final: float, dados: dict):
    """
    Salva o resultado de uma análise vinculada ao usuário.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO analises (user_id, tipo, nota_final, data_analise, dados_json)
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id,
            tipo,
            round(float(nota_final), 2),
            datetime.now().isoformat(),
            json.dumps(dados, ensure_ascii=False)
        ))
        conn.commit()
    finally:
        conn.close()


# ================= BUSCAR HISTORICO =================

def buscar_historico(user_id: int):
    """
    Retorna lista de (nota_final, data_analise, tipo) do mais antigo ao mais recente.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT nota_final, data_analise, tipo
            FROM analises
            WHERE user_id = ?
            ORDER BY data_analise ASC
        """, (user_id,))
        return cursor.fetchall()
    finally:
        conn.close()


# ================= BUSCAR USUARIO POR EMAIL (debug) =================

def buscar_usuario_por_email(email: str):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, nome, email FROM users WHERE LOWER(email) = ?",
            (email.strip().lower(),)
        )
        return cursor.fetchone()
    finally:
        conn.close()