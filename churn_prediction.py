import psycopg2
import psycopg2.extras
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report


DB_CONFIG = {
    "dbname":   "UFStream",
    "user":     "postgres",
    "password": "postgres",
    "host":     "localhost",
    "port":     5432,
}

def conectar():
    return psycopg2.connect(**DB_CONFIG)


QUERY_FEATURES = """
SELECT
    u.id_usuario,
    p.valor                                   AS valor_plano,
    p.limite_telas                            AS limite_telas,
    u.status_conta                            AS status_conta,
    COUNT(DISTINCT pf.id_perfil)              AS qtd_perfis,
    COUNT(DISTINCT h.id_historico)            AS qtd_visualizacoes,
    COALESCE(SUM(CASE WHEN h.concluido THEN 1 ELSE 0 END), 0) AS qtd_concluidos,
    COUNT(DISTINCT a.id_avaliacao)            AS qtd_avaliacoes,
    COALESCE(AVG(a.nota), 0)                  AS media_notas,
    COALESCE(
        EXTRACT(DAY FROM (CURRENT_TIMESTAMP - MAX(h.data_visualizacao))),
        9999
    )                                         AS dias_inativo
FROM usuario u
JOIN plano p          ON u.id_plano    = p.id_plano
LEFT JOIN perfil pf   ON u.id_usuario  = pf.id_usuario
LEFT JOIN historico h ON pf.id_perfil  = h.id_perfil
LEFT JOIN avaliacao a ON h.id_historico = a.id_historico
GROUP BY u.id_usuario, p.valor, p.limite_telas, u.status_conta;
"""

FEATURES = [
    "valor_plano", "limite_telas", "qtd_perfis", "qtd_visualizacoes",
    "qtd_concluidos", "qtd_avaliacoes", "media_notas", "dias_inativo",
    "taxa_conclusao",
]

def preparar(df):
    df["churn"] = df["status_conta"].apply(
        lambda s: 0 if str(s).strip().lower() == "ativo" else 1
    )
    df["taxa_conclusao"] = np.where(
        df["qtd_visualizacoes"] > 0,
        df["qtd_concluidos"] / df["qtd_visualizacoes"],
        0.0
    )
    X = df[FEATURES].astype(float)
    y = df["churn"].astype(int)
    return df, X, y

def treinar(X, y):
    if y.nunique() < 2:
        raise SystemExit(
            "Base sem variacao de classes (apenas contas ativas). "
            "Popule o banco com contas canceladas/inativas antes de treinar."
        )
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    modelo = RandomForestClassifier(
        n_estimators=200, max_depth=8,
        class_weight="balanced", random_state=42
    )
    modelo.fit(X_train, y_train)

    y_pred = modelo.predict(X_test)
    print("=== AVALIACAO DO MODELO ===")
    print("Acuracia:", round(accuracy_score(y_test, y_pred), 3))
    print("\nMatriz de Confusao [[TN, FP], [FN, TP]]:")
    print(confusion_matrix(y_test, y_pred))
    print("\nRelatorio de Classificacao:")
    print(classification_report(y_test, y_pred, zero_division=0))
    return modelo

def persistir(conn, df, modelo):
    # Probabilidade de churn (classe 1) para TODOS os usuarios.
    df["score_churn"] = modelo.predict_proba(df[FEATURES].astype(float))[:, 1]
    df["classificacao_risco"] = pd.cut(
        df["score_churn"],
        bins=[-0.01, 0.40, 0.70, 1.01],
        labels=["Baixo", "Medio", "Alto"]
    )

    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS predicao_churn (
            id_usuario          INTEGER PRIMARY KEY
                                REFERENCES usuario(id_usuario) ON DELETE CASCADE,
            score_churn         NUMERIC(5,4) NOT NULL,
            classificacao_risco VARCHAR(10)  NOT NULL,
            data_predicao       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    registros = [
        (int(r.id_usuario), float(r.score_churn), str(r.classificacao_risco))
        for r in df.itertuples(index=False)
    ]
    # Upsert: reexecucoes do modelo atualizam as predicoes existentes.
    psycopg2.extras.execute_values(
        cur,
        """
        INSERT INTO predicao_churn (id_usuario, score_churn, classificacao_risco)
        VALUES %s
        ON CONFLICT (id_usuario) DO UPDATE
            SET score_churn         = EXCLUDED.score_churn,
                classificacao_risco = EXCLUDED.classificacao_risco,
                data_predicao       = CURRENT_TIMESTAMP;
        """,
        registros
    )
    conn.commit()
    cur.close()
    print(f"\n{len(registros)} predicoes persistidas na tabela predicao_churn.")

def main():
    conn = conectar()
    try:
        df = pd.read_sql(QUERY_FEATURES, conn)
        if df.empty:
            raise SystemExit("Nenhum usuario encontrado. Popule o banco primeiro.")
        df, X, y = preparar(df)
        modelo = treinar(X, y)
        print("\n=== IMPORTANCIA DOS ATRIBUTOS ===")
        importancias = sorted(
            zip(FEATURES, modelo.feature_importances_),
            key=lambda t: t[1], reverse=True
        )
        for nome, imp in importancias:
            print(f"  {nome:18s} {imp:.3f}")
        persistir(conn, df, modelo)
    finally:
        conn.close()
if __name__ == "__main__":
    main()
