#!/usr/bin/env python3
"""
Gera seed_data.sql para o Sistema de Streaming UFStream (Parte 2).
Massa de dados coerente com init.sql, respeitando:
  - FKs e CHECKs
  - trigger de limite de perfis (perfis <= limite_telas)
  - trigger de conclusao automatica (concluido coerente com 90% da duracao)
  - desbalanceamento realista de churn (ativo = alto engajamento)
"""
import random

random.seed(42)  # determinismo: mesma saida sempre

L = []  # linhas de SQL
def w(s=""): L.append(s)

# ----------------------------------------------------------------------
# Catalogos de apoio (nomes realistas em PT-BR)
# ----------------------------------------------------------------------
NOMES = ["Ana","Bruno","Carla","Diego","Elena","Felipe","Gabriela","Hugo",
         "Isabela","Joao","Karina","Lucas","Mariana","Nicolas","Olivia",
         "Pedro","Quesia","Rafael","Sofia","Thiago","Ursula","Vitor",
         "Wesley","Xuxa","Yara","Zeca","Beatriz","Caio","Daniela","Eduardo"]
SOBRENOMES = ["Silva","Souza","Oliveira","Santos","Pereira","Lima","Costa",
              "Almeida","Ferreira","Rodrigues","Gomes","Martins","Araujo","Ribeiro"]
NACIONALIDADES = ["Brasileira","Norte-americana","Britanica","Francesa",
                  "Sul-coreana","Japonesa","Espanhola","Argentina"]
DIRETORES = ["Fernando Meirelles","Kleber Mendonca","Anna Muylaert",
             "Christopher Nolan","Greta Gerwig","Bong Joon-ho","Denis Villeneuve"]
GEN_FILME = ["Cidade Oculta","O Ultimo Verao","Codigo Vermelho","Travessia",
             "Noites de Sao Paulo","A Conspiracao","Eclipse Total","Raizes",
             "O Silencio da Mata","Fronteira","Memorias do Asfalto","Tempestade",
             "Alem do Horizonte","O Pacto","Luz Adormecida","Rota de Fuga",
             "Vento Norte","A Heranca"]
GEN_SERIE = ["Quebrada","Protocolo Zero","Herdeiros","Linha Tenue",
             "A Firma","Sob Pressao","Capital Inicial","Reino Partido"]
COMENTARIOS = ["Excelente, recomendo!","Achei previsivel.","Roteiro impecavel.",
               "Poderia ser mais curto.","Atuacoes brilhantes.","Final decepcionante.",
               "Trilha sonora marcante.","Vou rever com certeza.",None,None]

w("-- ====================================================================")
w("-- SEED DE DADOS DE TESTE - Sistema de Streaming UFStream (Parte 2)")
w("-- Gerado deterministicamente (seed=42). Execute APOS init.sql.")
w("-- Compativel com as triggers da Parte 2 (limite de perfis / conclusao).")
w("-- ====================================================================")
w()
w("BEGIN;")
w()
w("-- Limpeza para permitir reexecucao (ordem segura via CASCADE).")
w("TRUNCATE TABLE avaliacao, historico, participacao, episodio, filme, serie,")
w("              conteudo, perfil, usuario, artista, plano RESTART IDENTITY CASCADE;")
w()

# ----------------------------------------------------------------------
# 1. PLANOS
# ----------------------------------------------------------------------
planos = [(1,"Basico",19.90,1),(2,"Padrao",39.90,2),(3,"Premium",59.90,4)]
w("-- 1. PLANOS ----------------------------------------------------------")
for pid,nome,val,lim in planos:
    w(f"INSERT INTO plano (id_plano,nome_plano,valor,limite_telas) "
      f"VALUES ({pid},'{nome}',{val},{lim});")
plano_limite = {p[0]:p[3] for p in planos}
w()

# ----------------------------------------------------------------------
# 2. ARTISTAS
# ----------------------------------------------------------------------
w("-- 2. ARTISTAS --------------------------------------------------------")
N_ART = 16
artistas = []
for aid in range(1, N_ART+1):
    nome = f"{random.choice(NOMES)} {random.choice(SOBRENOMES)}"
    nac = random.choice(NACIONALIDADES)
    artistas.append(aid)
    w(f"INSERT INTO artista (id_artista,nome,nacionalidade) "
      f"VALUES ({aid},'{nome}','{nac}');")
w()

# ----------------------------------------------------------------------
# 3. CONTEUDO + especializacao (FILME / SERIE) + EPISODIO
# ----------------------------------------------------------------------
w("-- 3. CONTEUDO (FILMES e SERIES) -------------------------------------")
conteudos = []          # (id, tipo)
filme_duracao = {}      # id_conteudo -> duracao_minutos
serie_ids = []
cid = 0

# Filmes
w("-- 3.1 Filmes")
for titulo in GEN_FILME:
    cid += 1
    ano = random.randint(2005, 2025)
    classif = random.choice([10,12,14,16,18])
    w(f"INSERT INTO conteudo (id_conteudo,titulo,sinopse,ano_lancamento,"
      f"classificacao_indicativa,tipo_conteudo) VALUES "
      f"({cid},'{titulo}','Sinopse de {titulo}.',{ano},{classif},'F');")
    dur = random.randint(85, 165)
    filme_duracao[cid] = dur
    diretor = random.choice(DIRETORES)
    w(f"INSERT INTO filme (id_conteudo,duracao_minutos,diretor) "
      f"VALUES ({cid},{dur},'{diretor}');")
    conteudos.append((cid,'F'))
w()

# Series + episodios
w("-- 3.2 Series e Episodios")
for titulo in GEN_SERIE:
    cid += 1
    ano = random.randint(2010, 2025)
    classif = random.choice([12,14,16,18])
    w(f"INSERT INTO conteudo (id_conteudo,titulo,sinopse,ano_lancamento,"
      f"classificacao_indicativa,tipo_conteudo) VALUES "
      f"({cid},'{titulo}','Sinopse da serie {titulo}.',{ano},{classif},'S');")
    temporadas = random.randint(1, 4)
    finalizado = random.choice(["TRUE","FALSE"])
    w(f"INSERT INTO serie (id_conteudo,qtd_temporadas,status_finalizado) "
      f"VALUES ({cid},{temporadas},{finalizado});")
    conteudos.append((cid,'S'))
    serie_ids.append(cid)
    # episodios por temporada
    for temp in range(1, temporadas+1):
        n_ep = random.randint(4, 10)
        for ep in range(1, n_ep+1):
            w(f"INSERT INTO episodio (id_serie,numero_temporada,numero_episodio,"
              f"titulo_episodio) VALUES "
              f"({cid},{temp},{ep},'T{temp}E{ep} - {titulo}');")
w()

# ----------------------------------------------------------------------
# 4. PARTICIPACAO (N:N artista x conteudo)
# ----------------------------------------------------------------------
w("-- 4. PARTICIPACAO (elenco/direcao) ----------------------------------")
PAPEIS = ["Ator Principal","Atriz Principal","Coadjuvante","Diretor","Roteirista"]
part_set = set()
for (c_id,_t) in conteudos:
    elenco = random.sample(artistas, random.randint(2, 5))
    for a_id in elenco:
        if (c_id,a_id) in part_set:
            continue
        part_set.add((c_id,a_id))
        papel = random.choice(PAPEIS)
        w(f"INSERT INTO participacao (id_conteudo,id_artista,papel_funcao) "
          f"VALUES ({c_id},{a_id},'{papel}');")
w()

# ----------------------------------------------------------------------
# 5. USUARIOS  (com mix de churn)  + 6. PERFIS (respeitando limite_telas)
# ----------------------------------------------------------------------
w("-- 5. USUARIOS e 6. PERFIS -------------------------------------------")
N_USERS = 90
# ~65% Ativo, ~35% churn distribuido
status_pool = (["Ativo"]*65 + ["Cancelado"]*18 + ["Inativo"]*10 + ["Suspenso"]*7)

usuarios = []   # (id_usuario, status, id_plano)
perfis = []     # (id_perfil, id_usuario)
uid = 0
pid_perfil = 0
cpf_base = 10000000000

for _ in range(N_USERS):
    uid += 1
    status = status_pool[(uid-1) % len(status_pool)]
    # planos mais caros tendem a reter melhor -> ativos com leve vies a Premium
    if status == "Ativo":
        id_plano = random.choices([1,2,3], weights=[2,3,4])[0]
    else:
        id_plano = random.choices([1,2,3], weights=[5,3,2])[0]
    usuarios.append((uid, status, id_plano))
    nome = random.choice(NOMES).lower()
    email = f"{nome}{uid}@ufstream.com"
    cpf = str(cpf_base + uid)            # 11 digitos, unico
    w(f"INSERT INTO usuario (id_usuario,email,senha,cpf,status_conta,id_plano) "
      f"VALUES ({uid},'{email}','$2b$hash{uid}','{cpf}','{status}',{id_plano});")
    # perfis: 1..limite_telas (sempre respeita a trigger)
    limite = plano_limite[id_plano]
    n_perfis = random.randint(1, limite)
    for k in range(n_perfis):
        pid_perfil += 1
        nome_perfil = "Infantil" if (k==n_perfis-1 and random.random()<0.3) else random.choice(NOMES)
        classif_max = 12 if nome_perfil=="Infantil" else 18
        perfis.append((pid_perfil, uid, status))
        w(f"INSERT INTO perfil (id_perfil,id_usuario,nome_perfil,"
          f"classificacao_maxima,idioma_padrao) VALUES "
          f"({pid_perfil},{uid},'{nome_perfil}',{classif_max},'PT-BR');")
w()

# ----------------------------------------------------------------------
# 7. HISTORICO  (sinal de engajamento) + 8. AVALIACAO
# ----------------------------------------------------------------------
w("-- 7. HISTORICO e 8. AVALIACAO ---------------------------------------")
hist_id = 0
aval_id = 0
todos_conteudos = [c for (c,_t) in conteudos]

for (pid, u_id, status) in perfis:
    # engajamento depende do status (gera o padrao que o modelo de churn aprende)
    if status == "Ativo":
        n_views = random.randint(6, 18)
        dias_atras_max = 25
    elif status == "Suspenso":
        n_views = random.randint(2, 6)
        dias_atras_max = 90
    else:  # Cancelado / Inativo
        n_views = random.randint(0, 3)
        dias_atras_max = 240

    for _ in range(n_views):
        c_id = random.choice(todos_conteudos)
        hist_id += 1
        dias = random.randint(1, dias_atras_max)
        ts = f"CURRENT_TIMESTAMP - INTERVAL '{dias} days'"
        if c_id in filme_duracao:
            dur_seg = filme_duracao[c_id]*60
            # ~55% assistem ate o fim (>=90%), resto para no meio
            if random.random() < 0.55:
                ponto = random.randint(int(dur_seg*0.9), dur_seg)
                concl = "TRUE"
            else:
                ponto = random.randint(60, int(dur_seg*0.85))
                concl = "FALSE"
        else:  # serie: progresso generico
            ponto = random.randint(60, 3000)
            concl = random.choice(["TRUE","FALSE","FALSE"])
        w(f"INSERT INTO historico (id_historico,id_perfil,id_conteudo,"
          f"ultimo_ponto_segundos,data_visualizacao,concluido) VALUES "
          f"({hist_id},{pid},{c_id},{ponto},{ts},{concl});")
        # ~45% das visualizacoes recebem avaliacao (UNIQUE por historico)
        if random.random() < 0.45:
            aval_id += 1
            # ativos avaliam melhor, em media
            if status == "Ativo":
                nota = random.choices([3,4,5],weights=[1,3,4])[0]
            else:
                nota = random.choices([1,2,3,4],weights=[3,3,2,1])[0]
            com = random.choice(COMENTARIOS)
            com_sql = "NULL" if com is None else f"'{com}'"
            w(f"INSERT INTO avaliacao (id_avaliacao,id_historico,nota,comentario) "
              f"VALUES ({aval_id},{hist_id},{nota},{com_sql});")
w()

# ----------------------------------------------------------------------
# 9. Reajuste das sequences (SERIAL) para nao colidir com a aplicacao
# ----------------------------------------------------------------------
w("-- 9. Sincroniza sequences apos cargas com IDs explicitos ------------")
seqs = [("plano","id_plano"),("artista","id_artista"),("conteudo","id_conteudo"),
        ("usuario","id_usuario"),("perfil","id_perfil"),
        ("historico","id_historico"),("avaliacao","id_avaliacao")]
for tab,col in seqs:
    w(f"SELECT setval(pg_get_serial_sequence('{tab}','{col}'), "
      f"COALESCE((SELECT MAX({col}) FROM {tab}),1));")
w()
w("COMMIT;")
w()

# resumo em comentario
w(f"-- RESUMO: {len(planos)} planos | {len(artistas)} artistas | "
  f"{len(conteudos)} conteudos ({len(GEN_FILME)} filmes, {len(serie_ids)} series)")
w(f"-- {N_USERS} usuarios | {len(perfis)} perfis | {hist_id} historicos | {aval_id} avaliacoes")

with open("/home/claude/seed_data.sql","w",encoding="utf-8") as f:
    f.write("\n".join(L)+"\n")

print("seed_data.sql gerado")
print(f"  planos={len(planos)} artistas={len(artistas)} conteudos={len(conteudos)}")
print(f"  usuarios={N_USERS} perfis={len(perfis)} historicos={hist_id} avaliacoes={aval_id}")
