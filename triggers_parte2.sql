
--conclusao automatica
CREATE OR REPLACE FUNCTION fn_verificar_conclusao()
RETURNS trigger AS $$
    plano_consulta = plpy.prepare(
        "SELECT duracao_minutos FROM filme WHERE id_conteudo = $1", ["integer"])
    resultado = plpy.execute(plano_consulta, [TD["new"]["id_conteudo"]])
    if resultado.nrows() == 0:
        return None
    duracao_total_seg = resultado[0]["duracao_minutos"] * 60
    ponto_atual = TD["new"]["ultimo_ponto_segundos"] or 0
    if ponto_atual >= duracao_total_seg * 0.9 and not TD["new"]["concluido"]:
        TD["new"]["concluido"] = True
        return "MODIFY"
    return None
$$ LANGUAGE plpython3u;

CREATE TRIGGER trg_verificar_conclusao
BEFORE INSERT OR UPDATE ON historico
FOR EACH ROW EXECUTE FUNCTION fn_verificar_conclusao();



--limite de telas
CREATE OR REPLACE FUNCTION fn_validar_limite_perfis()
RETURNS trigger AS $$
DECLARE v_limite INTEGER; v_qtd_atual INTEGER;
BEGIN
    SELECT pl.limite_telas INTO v_limite
      FROM plano pl JOIN usuario u ON u.id_plano = pl.id_plano
     WHERE u.id_usuario = NEW.id_usuario;
    SELECT COUNT(*) INTO v_qtd_atual FROM perfil WHERE id_usuario = NEW.id_usuario;
    IF v_qtd_atual >= v_limite THEN
        RAISE EXCEPTION 'Limite de telas atingido: o plano permite no maximo % perfis por conta.', v_limite
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validar_limite_perfis
BEFORE INSERT ON perfil
FOR EACH ROW EXECUTE FUNCTION fn_validar_limite_perfis();
