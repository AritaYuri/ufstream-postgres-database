
CREATE EXTENSION IF NOT EXISTS plpython3u;

CREATE OR REPLACE FUNCTION teste_python()
RETURNS text AS $$
    return "PL/Python funcionando!"
$$ LANGUAGE plpython3u;

CREATE OR REPLACE FUNCTION teste_plpgsql()
RETURNS text AS $$
BEGIN
    RETURN 'PL/pgSQL funcionando!';
END;
$$ LANGUAGE plpgsql;

CREATE TABLE plano (
    id_plano SERIAL PRIMARY KEY, 
    nome_plano VARCHAR(50) NOT NULL, 
    valor NUMERIC(10, 2) NOT NULL, 
    limite_telas INTEGER NOT NULL CHECK (limite_telas > 0) 
);

CREATE TABLE artista (
    id_artista SERIAL PRIMARY KEY, 
    nome VARCHAR(150) NOT NULL, 
    nacionalidade VARCHAR(50) 
);

CREATE TABLE usuario (
    id_usuario SERIAL PRIMARY KEY, 
    email VARCHAR(100) NOT NULL UNIQUE, 
    senha VARCHAR(255) NOT NULL,
    cpf CHAR(11) NOT NULL UNIQUE, 
    status_conta VARCHAR(20) DEFAULT 'Ativo', 
    id_plano INTEGER NOT NULL REFERENCES plano(id_plano) 
);

CREATE TABLE perfil (
    id_perfil SERIAL PRIMARY KEY, 
    id_usuario INTEGER NOT NULL REFERENCES usuario(id_usuario) ON DELETE CASCADE, 
    nome_perfil VARCHAR(50) NOT NULL,
    classificacao_maxima INTEGER DEFAULT 18, 
    idioma_padrao VARCHAR(10) DEFAULT 'PT-BR' 
);

CREATE TABLE conteudo (
    id_conteudo SERIAL PRIMARY KEY, 
    titulo VARCHAR(150) NOT NULL, 
    sinopse TEXT, 
    ano_lancamento INTEGER NOT NULL, 
    classificacao_indicativa INTEGER NOT NULL, 
    tipo_conteudo CHAR(1) NOT NULL CHECK (tipo_conteudo IN ('F', 'S'))
);

CREATE TABLE filme (
    id_conteudo INTEGER PRIMARY KEY REFERENCES conteudo(id_conteudo) ON DELETE CASCADE, 
    duracao_minutos INTEGER NOT NULL CHECK (duracao_minutos > 0), 
    diretor VARCHAR(100) 
);

CREATE TABLE serie (
    id_conteudo INTEGER PRIMARY KEY REFERENCES conteudo(id_conteudo) ON DELETE CASCADE, 
    qtd_temporadas INTEGER NOT NULL DEFAULT 1, 
    status_finalizado BOOLEAN DEFAULT FALSE 
);

CREATE TABLE episodio (
    id_serie INTEGER NOT NULL REFERENCES serie(id_conteudo) ON DELETE CASCADE, 
    numero_temporada INTEGER NOT NULL, 
    numero_episodio INTEGER NOT NULL, 
    titulo_episodio VARCHAR(150) NOT NULL, 
    PRIMARY KEY (id_serie, numero_temporada, numero_episodio) 
);

CREATE TABLE participacao (
    id_conteudo INTEGER NOT NULL REFERENCES conteudo(id_conteudo) ON DELETE CASCADE,
    id_artista INTEGER NOT NULL REFERENCES artista(id_artista) ON DELETE CASCADE, 
    papel_funcao VARCHAR(50) NOT NULL, 
    PRIMARY KEY (id_conteudo, id_artista) 
);

CREATE TABLE historico (
    id_historico SERIAL PRIMARY KEY, 
    id_perfil INTEGER NOT NULL REFERENCES perfil(id_perfil) ON DELETE CASCADE, 
    id_conteudo INTEGER NOT NULL REFERENCES conteudo(id_conteudo) ON DELETE CASCADE,
    ultimo_ponto_segundos INTEGER DEFAULT 0, 
    data_visualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
    concluido BOOLEAN DEFAULT FALSE 
);

CREATE TABLE avaliacao (
    id_avaliacao SERIAL PRIMARY KEY, 
    id_historico INTEGER NOT NULL UNIQUE REFERENCES historico(id_historico) ON DELETE CASCADE, 
    nota INTEGER NOT NULL CHECK (nota >= 1 AND nota <= 5), 
    comentario TEXT 
);

CREATE OR REPLACE VIEW vw_catalogo_detalhado AS
SELECT
    c.id_conteudo,
    c.titulo,
    c.ano_lancamento,
    c.classificacao_indicativa,
    CASE
        WHEN c.tipo_conteudo = 'F' THEN 'Filme'
        WHEN c.tipo_conteudo = 'S' THEN 'Série'
    END AS tipo,
    COALESCE(f.duracao_minutos::text || ' min', s.qtd_temporadas::text || ' Temp.') AS metricas_exibicao,
    f.diretor
FROM conteudo c
LEFT JOIN filme f ON c.id_conteudo = f.id_conteudo
LEFT JOIN serie s ON c.id_conteudo = s.id_conteudo;

CREATE OR REPLACE VIEW vw_dashboard_engajamento AS
SELECT
    c.titulo,
    COUNT(DISTINCT h.id_perfil) AS total_espectadores_unicos,
    ROUND(AVG(a.nota), 2) AS media_satisfacao,
    SUM(CASE WHEN h.concluido = TRUE THEN 1 ELSE 0 END) AS total_conclusoes
FROM conteudo c
LEFT JOIN historico h ON c.id_conteudo = h.id_conteudo
LEFT JOIN avaliacao a ON h.id_historico = a.id_historico
GROUP BY c.id_conteudo, c.titulo; 

CREATE INDEX idx_conteudo_titulo ON conteudo(titulo); 
CREATE INDEX idx_historico_perfil ON historico(id_perfil); 
CREATE INDEX idx_conteudo_tipo ON conteudo(tipo_conteudo); 