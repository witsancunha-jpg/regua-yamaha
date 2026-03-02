import sqlite3
import os
from datetime import datetime

# =====================================================
# CAMINHO ABSOLUTO — garante que o banco seja sempre
# encontrado independente de onde o app é executado
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "regua.db")


def get_connection():
    """
    Retorna conexão com o banco usando caminho absoluto.
    check_same_thread=False necessário para Streamlit.
    """
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")   # Evita bloqueios de escrita
    conn.execute("PRAGMA foreign_keys=ON")    # Ativa integridade referencial
    return conn


def criar_tabelas():
    """
    Cria as tabelas se ainda não existirem.
    Seguro para chamar múltiplas vezes (IF NOT EXISTS).
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        nome       TEXT    NOT NULL,
        email      TEXT    UNIQUE NOT NULL,
        senha_hash TEXT    NOT NULL,
        criado_em  TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS analises (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id      INTEGER NOT NULL,
        tipo         TEXT,
        nota_final   REAL,
        data_analise TEXT,
        dados_json   TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    conn.commit()
    conn.close()


def verificar_banco():
    """
    Debug: imprime o caminho do banco e confirma que as tabelas existem.
    Útil para diagnóstico no terminal.
    """
    print(f"[DB] Banco localizado em: {DB_PATH}")
    print(f"[DB] Arquivo existe: {os.path.exists(DB_PATH)}")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tabelas = cursor.fetchall()
    conn.close()

    print(f"[DB] Tabelas: {[t[0] for t in tabelas]}")