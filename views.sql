--catalogo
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
    COALESCE (f.duracao_minutos::text || ' min', s.qtd_temporadas::text || '
 Temp.') AS metricas_exibicao, f.diretor 
FROM conteudo c
LEFT JOIN filme f ON c.id_conteudo = f.id_conteudo
LEFT JOIN serie s ON c.id_conteudo = s.id_conteudo;


--engajamento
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

