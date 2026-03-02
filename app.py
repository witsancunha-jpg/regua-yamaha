import streamlit as st
import os
import base64
import secrets
import pandas as pd

from modules.analise import extrair_conversa_whatsapp, analisar_conversa_ia
from modules.metricas import calcular_metricas
from modules.audio import transcrever_audio_ia

from database.db import criar_tabelas
from database.models import (
    criar_usuario,
    autenticar_usuario,
    salvar_analise,
    buscar_historico,
    atualizar_usuario,
    buscar_usuario_por_email,
)

# ── BANCO ──────────────────────────────────────────────────────
criar_tabelas()

# ── CONFIG ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="Régua Yamaha Pro",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="collapsed",
)

# ── SESSION STATE ──────────────────────────────────────────────
for k, v in {
    "user":        None,
    "page":        "home",
    "modo_login":  "entrar",   # entrar | cadastrar | esqueci | nova_senha
    "reset_email": None,
    "reset_token": None,
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── HELPERS ────────────────────────────────────────────────────
def inicial(nome: str) -> str:
    return nome.strip()[0].upper() if nome.strip() else "U"

def ir(page: str):
    """Navega para uma página SEM recarregar — preserva session_state."""
    st.session_state.page = page
    st.rerun()

# ── LOGO ───────────────────────────────────────────────────────
def logo_html() -> str:
    path = os.path.join("assets", "logo_yamaha.png")
    if os.path.exists(path):
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        return f'<img src="data:image/png;base64,{b64}" class="nav-logo-img" alt="Yamaha">'
    return '<span class="nav-logo-txt">YAMAHA</span>'

LOGO = logo_html()

# ══════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════
# Carrega CSS do arquivo separado (evita problemas de encoding no st.markdown)
with open(os.path.join(os.path.dirname(__file__), "style.css"), "r", encoding="utf-8") as _f:
    _css = _f.read()
st.markdown(f"<style>{_css}</style>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# NAVBAR — renderizada ANTES de qualquer lógica de página
# ══════════════════════════════════════════════════════════════

def render_navbar():
    user = st.session_state.user
    page = st.session_state.page

    if user:
        av   = inicial(user["nome"])
        nome = user["nome"]
        pg   = page

        # Navbar: apenas HTML visual (pointer-events:none nos labels)
        # Os botões clicáveis ficam ABAIXO no fluxo normal do Streamlit,
        # mas visualmente DENTRO da navbar via CSS sticky/fixed no container
        st.markdown(f"""
        <div class="yam-nav" id="yam-nav-bar">
          <div class="nav-logo-wrap">
            {LOGO}
            <span class="nav-logo-sub">Régua Pro</span>
          </div>
          <div class="yam-nav-menu" id="nav-menu-labels">
            <span class="nav-label {'active' if pg=='home' else ''}">Início</span>
            <span class="nav-label {'active' if pg=='free' else ''}">Free</span>
            <span class="nav-label {'active' if pg=='premium' else ''}">Premium</span>
            <span class="nav-label {'active' if pg=='historico' else ''}">Histórico</span>
            <span class="nav-label {'active' if pg=='perfil' else ''}">Perfil</span>
          </div>
          <div class="nav-right">
            <div style="display:flex;align-items:center;gap:10px;">
              <div class="nav-avatar">{av}</div>
              <div>
                <div class="nav-username">{nome}</div>
                <span class="nav-role">Vendedor</span>
              </div>
            </div>
            <div class="nav-divider"></div>
            <span class="nav-label nav-sair-label">Sair →</span>
          </div>
        </div>
        <div class="nav-spacer"></div>
        """, unsafe_allow_html=True)

       

    else:
        st.markdown(f"""
        <div class="yam-nav">
          <div class="nav-logo-wrap">
            {LOGO}
            <span class="nav-logo-sub">Régua Pro</span>
          </div>
          <span style="font-size:11px;font-weight:700;letter-spacing:1px;color:#888!important;">
            Plataforma de Qualidade de Atendimento
          </span>
        </div>
        <div class="nav-spacer"></div>
        """, unsafe_allow_html=True)

render_navbar()


# ══════════════════════════════════════════════════════════════
# LOGIN / CADASTRO / ESQUECI SENHA
# ══════════════════════════════════════════════════════════════

if not st.session_state.user:

    st.markdown('<div class="login-outer">', unsafe_allow_html=True)
    _, col, _ = st.columns([1, 1.05, 1])

    with col:
        st.markdown("""
        <div class="login-card">
          <div class="login-eyebrow">⬤ Yamaha Motor</div>
          <div class="login-title">Régua Pro</div>
          <div class="login-bar"></div>
          <div class="login-sub">Ferramenta oficial de qualidade de atendimento.</div>
        </div>
        """, unsafe_allow_html=True)

        modo = st.session_state.modo_login

        # ── abas topo ──────────────────────────────
        if modo in ("entrar", "cadastrar"):
            t1, t2 = st.columns(2)
            with t1:
                # Ativo = vermelho, inativo = borda preta
                cls_in = "btn-active" if modo == "entrar" else ""
                st.markdown(f'<div class="{cls_in}">', unsafe_allow_html=True)
                if st.button("Entrar",      key="t_in",  use_container_width=True):
                    st.session_state.modo_login = "entrar"; st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)
            with t2:
                cls_reg = "btn-active" if modo == "cadastrar" else ""
                st.markdown(f'<div class="{cls_reg}">', unsafe_allow_html=True)
                if st.button("Criar conta", key="t_reg", use_container_width=True):
                    st.session_state.modo_login = "cadastrar"; st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

        # ══ ENTRAR ══════════════════════════════════
        if modo == "entrar":
            email_l = st.text_input("E-mail", key="l_em")
            senha_l = st.text_input("Senha",  key="l_pw", type="password")

            b1, b2 = st.columns([3, 2])
            with b1:
                entrar = st.button("Entrar", key="btn_in", use_container_width=True)
            with b2:
                if st.button("Esqueci a senha", key="btn_fgt"):
                    st.session_state.modo_login = "esqueci"; st.rerun()

            if entrar:
                u = autenticar_usuario(email_l, senha_l)
                if u:
                    st.session_state.user = {"id": u[0], "nome": u[1], "email": email_l.strip().lower()}
                    st.session_state.page = "home"
                    st.session_state.modo_login = "entrar"
                    st.rerun()
                else:
                    st.error("E-mail ou senha inválidos.")

        # ══ CADASTRAR ═══════════════════════════════
        elif modo == "cadastrar":
            nome_c  = st.text_input("Nome completo",  key="c_nm")
            email_c = st.text_input("E-mail",         key="c_em")
            senha_c = st.text_input("Senha",          key="c_pw",  type="password")
            conf_c  = st.text_input("Confirmar senha",key="c_cf",  type="password")
            if st.button("Criar conta", key="btn_reg", use_container_width=True):
                if not nome_c or not email_c or not senha_c:
                    st.error("Preencha todos os campos.")
                elif senha_c != conf_c:
                    st.error("As senhas não coincidem.")
                elif len(senha_c) < 6:
                    st.error("Senha deve ter mínimo 6 caracteres.")
                else:
                    try:
                        criar_usuario(nome_c, email_c, senha_c)
                        st.success("Conta criada! Faça login.")
                        st.session_state.modo_login = "entrar"
                    except Exception:
                        st.error("E-mail já cadastrado.")

        # ══ ESQUECI A SENHA ══════════════════════════
        elif modo == "esqueci":
            st.markdown("""
            <div style="margin-bottom:14px;">
              <div style="font-size:11px;font-weight:800;letter-spacing:2px;text-transform:uppercase;
                          color:#E60012!important;margin-bottom:6px;">Recuperar Senha</div>
              <div style="font-size:13px;color:#555!important;line-height:1.6;">
                Informe seu e-mail. Um código de 6 dígitos será gerado para você redefinir a senha.
              </div>
            </div>
            """, unsafe_allow_html=True)

            email_r = st.text_input("E-mail cadastrado", key="r_em")
            b3, b4 = st.columns([3, 2])
            with b3:
                if st.button("Gerar código", key="btn_gen", use_container_width=True):
                    u = buscar_usuario_por_email(email_r)
                    if not u:
                        st.error("E-mail não encontrado.")
                    else:
                        token = secrets.token_hex(3).upper()   # 6 chars hex, ex: "F3A29C"
                        st.session_state.reset_email = email_r.strip().lower()
                        st.session_state.reset_token = token
                        st.session_state.modo_login  = "nova_senha"
                        st.rerun()
            with b4:
                if st.button("Voltar", key="btn_bk1"):
                    st.session_state.modo_login = "entrar"; st.rerun()

        # ══ NOVA SENHA (com código) ══════════════════
        elif modo == "nova_senha":
            token_certo = st.session_state.reset_token

            # Exibe o código gerado em destaque (em produção seria enviado por e-mail/SMS)
            st.markdown(f"""
            <div style="background:#FFF8E6;border-left:4px solid #E60012;padding:14px 18px;margin-bottom:16px;">
              <div style="font-size:10px;font-weight:800;letter-spacing:2px;text-transform:uppercase;
                          color:#8C5A00!important;margin-bottom:4px;">Código de verificação</div>
              <div style="font-size:28px;font-weight:900;letter-spacing:6px;color:#111!important;">
                {token_certo}
              </div>
              <div style="font-size:11px;color:#888!important;margin-top:4px;">
                Anote este código e use-o abaixo para redefinir sua senha.
              </div>
            </div>
            """, unsafe_allow_html=True)

            codigo  = st.text_input("Digite o código", key="ns_cod", placeholder="Ex: F3A29C").strip().upper()
            nova_s  = st.text_input("Nova senha",       key="ns_pw",  type="password")
            conf_s  = st.text_input("Confirmar",        key="ns_cf",  type="password")

            b5, b6 = st.columns([3, 2])
            with b5:
                if st.button("Redefinir senha", key="btn_ns", use_container_width=True):
                    if codigo != token_certo:
                        st.error("Código incorreto.")
                    elif not nova_s or nova_s != conf_s:
                        st.error("Senhas não coincidem.")
                    elif len(nova_s) < 6:
                        st.error("Mínimo 6 caracteres.")
                    else:
                        u = buscar_usuario_por_email(st.session_state.reset_email)
                        if u:
                            atualizar_usuario(u[0], senha=nova_s)
                            st.session_state.reset_email = None
                            st.session_state.reset_token = None
                            st.session_state.modo_login  = "entrar"
                            st.success("Senha redefinida! Faça login.")
                            st.rerun()
                        else:
                            st.error("Usuário não encontrado.")
            with b6:
                if st.button("Cancelar", key="btn_ns_bk"):
                    st.session_state.modo_login = "entrar"; st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ══════════════════════════════════════════════════════════════
# LOGADO — variáveis globais
# ══════════════════════════════════════════════════════════════
uid   = st.session_state.user["id"]
uname = st.session_state.user["nome"]
uemail= st.session_state.user.get("email", "")
page  = st.session_state.page

# ── BOTÃO GLOBAL VOLTAR ──────────────────────────────
def botao_voltar():
    if st.session_state.page != "home":
        st.markdown("<div style='margin-top:28px'></div>", unsafe_allow_html=True)
        if st.button("← Voltar para o Início", key=f"back_{st.session_state.page}"):
            ir("home")
        st.markdown("<div style='margin-bottom:10px'></div>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# HOME
# ══════════════════════════════════════════════════════════════
if page == "home":

    st.markdown(f"""
    <div class="hero">
      <div class="hero-img"></div>
      <div class="hero-accent"></div>
      <div class="hero-panel">
        <div class="hero-badge">Ferramenta Oficial</div>
        <h1>Régua de<br><em>Qualidade</em></h1>
        <div class="hero-bar"></div>
        <p class="hero-sub">
          Olá, <strong>{uname}</strong>! Analise conversas e áudios com inteligência
          artificial para elevar o padrão de atendimento Yamaha.
        </p>
        <span class="hero-cta">Comece pela análise <span class="hero-arrow">↓</span></span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="sec-eyebrow" style="margin-top:48px;">Acesso rápido</div>
    <div class="sec-title">O que deseja fazer?</div>
    <div class="sec-bar"></div>
    """, unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4, gap="large")
    cards = [
        ("💬", "Análise FREE",    "Métricas automáticas de conversa WhatsApp sem IA.",          "free",     c1),
        ("🤖", "Análise Premium", "IA analisa texto e áudio com diagnóstico completo.",          "premium",  c2),
        ("📈", "Histórico",       "Acompanhe sua evolução de notas ao longo do tempo.",          "historico",c3),
        ("⚙️",  "Meu Perfil",     "Edite nome, e-mail, senha e configure sua conta.",            "perfil",   c4),
    ]
    for icon, title, desc, dest, col in cards:
        with col:
            st.markdown(f"""
            <div class="home-card">
              <span class="home-card-icon">{icon}</span>
              <div class="home-card-title">{title}</div>
              <div class="home-card-desc">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button("Acessar →", key=f"hc_{dest}"):
                ir(dest)


# ══════════════════════════════════════════════════════════════
# FREE
# ══════════════════════════════════════════════════════════════
elif page == "free":

    st.markdown("""
    <div class="sec-eyebrow" style="margin-top:40px;">Análise de Conversa</div>
    <div class="sec-title">Análise FREE</div>
    <div class="sec-bar"></div>
    """, unsafe_allow_html=True)

    botao_voltar()

    uploaded = st.file_uploader("Conversa exportada do WhatsApp (.txt)", type=["txt"])
    nome_v   = st.text_input("Seu nome EXATO no WhatsApp")


    if uploaded and nome_v:
        texto = uploaded.read().decode("utf-8")
        conversa, v_msgs, c_msgs = extrair_conversa_whatsapp(texto, nome_v)

        if conversa:
            res = calcular_metricas(v_msgs, c_msgs)
            if res:
                tot   = len(v_msgs) + len(c_msgs)
                tv    = len(v_msgs); tc = len(c_msgs)
                pc    = res["percentual_cliente"]; pv = 100 - pc
                med   = sum(len(m.split()) for m in v_msgs)/tv if tv else 0
                curtas= sum(1 for m in v_msgs if len(m.split()) <= 2)
                tperg = res["perguntas"]/tv if tv else 0
                nota  = res["nota_final"]

                st.markdown("---")
                st.markdown("**📊 Volume**")
                ca,cb,cc = st.columns(3)
                ca.metric("Total",tot); cb.metric("Vendedor",tv); cc.metric("Cliente",tc)

                st.markdown("**🎙️ Fala**")
                cd,ce = st.columns(2)
                cd.metric("Cliente (%)", f"{pc:.1f}%"); ce.metric("Vendedor (%)", f"{pv:.1f}%")
                st.progress(pc/100)
                if 40<=pc<=60: st.success("Equilíbrio ideal.")
                else: st.warning("Desequilíbrio na condução.")

                st.markdown("**🧠 Qualidade**")
                cf,cg,ch,ci = st.columns(4)
                cf.metric("Perguntas",res["perguntas"]); cg.metric("Taxa/Msg",f"{tperg:.2f}")
                ch.metric("Dor",res["dor"]); ci.metric("Resp.Curtas",curtas)

                st.markdown("**📝 Profundidade**")
                st.metric("Média palavras/msg",f"{med:.1f}")
                if med<5: st.warning("Respostas muito curtas.")
                elif med<12: st.info("Moderadas.")
                else: st.success("Boa profundidade.")

                st.markdown("**🏁 Fechamento**")
                st.metric("Tentativas",res["fechamento"])

                st.markdown("**🎯 Nota Final**")
                st.progress(nota/100)
                if nota>=85:   st.success(f"Alta performance — {nota:.1f}/100"); diag="Condução estratégica, equilíbrio e foco em conversão."
                elif nota>=70: st.warning(f"Boa performance — {nota:.1f}/100");  diag="Boa estrutura, mas melhore aprofundamento e fechamento."
                else:          st.error(f"Abaixo do padrão — {nota:.1f}/100");  diag="Falta condução estratégica e investigação de necessidades."
                st.markdown(f"**📌 Diagnóstico:** {diag}")
                salvar_analise(uid,"free",nota,res)



# ══════════════════════════════════════════════════════════════
# PREMIUM
# ══════════════════════════════════════════════════════════════
elif page == "premium":

    st.markdown("""
    <div class="sec-eyebrow" style="margin-top:40px;">Análise com Inteligência Artificial</div>
    <div class="sec-title">Análise Premium</div>
    <div class="sec-bar"></div>
    """, unsafe_allow_html=True)

    botao_voltar()

    up_txt   = st.file_uploader("Conversa WhatsApp (.txt)", type=["txt"], key="p_txt")
    up_audio = st.file_uploader("Áudio (.mp3/.wav)",        type=["mp3","wav"], key="p_aud")
    nome_p   = st.text_input("Seu nome EXATO no WhatsApp",  key="p_nm")

    if up_txt and nome_p:
        texto_p = up_txt.read().decode("utf-8")
        conv_p, _, _ = extrair_conversa_whatsapp(texto_p, nome_p)
        taudio = ""
        if up_audio:
            with open("temp_audio.mp3","wb") as f: f.write(up_audio.read())
            with st.spinner("Transcrevendo áudio..."): taudio = transcrever_audio_ia("temp_audio.mp3")
            st.success("Áudio transcrito.")
        conv = conv_p + ("\n\n--- ÁUDIO ---\n" + taudio if taudio else "")
        if conv:
            with st.spinner("IA analisando..."):
                try:
                    res = analisar_conversa_ia(conv)
                    if "erro" not in res:
                        st.json(res)
                        salvar_analise(uid,"premium",res.get("nota_final",0),res)
                        st.success("Análise salva.")
                    else: st.error(res["erro"])
                except Exception as e: st.error("Erro OpenAI"); st.write(str(e))


# ══════════════════════════════════════════════════════════════
# HISTÓRICO
# ══════════════════════════════════════════════════════════════
elif page == "historico":

    st.markdown("""
    <div class="sec-eyebrow" style="margin-top:40px;">Desempenho ao longo do tempo</div>
    <div class="sec-title">Histórico de Análises</div>
    <div class="sec-bar"></div>
    """, unsafe_allow_html=True)

    botao_voltar()

    hist = buscar_historico(uid)
    if hist:
        df = pd.DataFrame(hist, columns=["nota","data","tipo"])
        df["data"] = pd.to_datetime(df["data"])
        df = df.sort_values("data")
        h1,h2,h3,h4 = st.columns(4)
        h1.metric("Total",len(df)); h2.metric("Melhor",f"{df['nota'].max():.1f}")
        h3.metric("Média",f"{df['nota'].mean():.1f}"); h4.metric("Última",f"{df['nota'].iloc[-1]:.1f}")
        st.markdown("<div style='height:20px'></div>",unsafe_allow_html=True)
        st.markdown("**📈 Evolução**")
        st.line_chart(df.set_index("data")["nota"])
        tf = st.radio("Filtrar:",["Todos","FREE","PREMIUM"],horizontal=True)
        ds = df.copy()
        if tf!="Todos": ds = ds[ds["tipo"].str.upper()==tf]
        ds.columns=["Nota","Data","Tipo"]
        ds["Data"]=ds["Data"].dt.strftime("%d/%m/%Y %H:%M")
        ds["Tipo"]=ds["Tipo"].str.upper()
        ds["Nota"]=ds["Nota"].round(1)
        st.dataframe(ds,use_container_width=True)
    else:
        st.info("Nenhuma análise registrada ainda.")


# ══════════════════════════════════════════════════════════════
# PERFIL
# ══════════════════════════════════════════════════════════════
elif page == "perfil":

    st.markdown("""
    <div class="sec-eyebrow" style="margin-top:40px;">Configurações da Conta</div>
    <div class="sec-title">Meu Perfil</div>
    <div class="sec-bar"></div>
    """, unsafe_allow_html=True)

    botao_voltar()

    av = inicial(uname)
    st.markdown(f"""
    <div class="profile-card">
      <div class="profile-avatar-big">{av}</div>
      <div class="profile-name">{uname}</div>
      <div class="profile-email">{uemail}</div>
      <div class="profile-badge">Vendedor Yamaha</div>
    </div>
    """, unsafe_allow_html=True)

    tn, te, ts = st.tabs(["✏️  Alterar Nome","📧  Alterar E-mail","🔒  Alterar Senha"])

    with tn:
        st.markdown("<div style='height:12px'></div>",unsafe_allow_html=True)
        nn = st.text_input("Novo nome",value=uname,key="pf_nm")
        if st.button("Salvar nome",key="sv_nm"):
            if not nn.strip(): st.error("Nome vazio.")
            elif nn.strip()==uname: st.info("Sem alterações.")
            else:
                atualizar_usuario(uid,nome=nn.strip())
                st.session_state.user["nome"]=nn.strip()
                st.success(f"Nome atualizado: **{nn.strip()}**"); st.rerun()

    with te:
        st.markdown("<div style='height:12px'></div>",unsafe_allow_html=True)
        ne  = st.text_input("Novo e-mail",   value=uemail,key="pf_e1")
        ne2 = st.text_input("Confirmar",     key="pf_e2")
        if st.button("Salvar e-mail",key="sv_em"):
            if not ne.strip(): st.error("E-mail vazio.")
            elif ne.strip().lower()!=ne2.strip().lower(): st.error("E-mails não coincidem.")
            elif ne.strip().lower()==uemail: st.info("Sem alterações.")
            else:
                try:
                    atualizar_usuario(uid,email=ne.strip().lower())
                    st.session_state.user["email"]=ne.strip().lower()
                    st.success("E-mail atualizado."); st.rerun()
                except: st.error("E-mail já em uso.")

    with ts:
        st.markdown("<div style='height:12px'></div>",unsafe_allow_html=True)
        sa = st.text_input("Senha atual",         type="password",key="pf_s1")
        sn = st.text_input("Nova senha",          type="password",key="pf_s2")
        sc = st.text_input("Confirmar nova senha",type="password",key="pf_s3")
        if st.button("Alterar senha",key="sv_pw"):
            if not sa or not sn or not sc: st.error("Preencha todos.")
            elif sn!=sc: st.error("Senhas não coincidem.")
            elif len(sn)<6: st.error("Mínimo 6 caracteres.")
            elif not autenticar_usuario(uemail,sa): st.error("Senha atual incorreta.")
            else:
                atualizar_usuario(uid,senha=sn)
                st.success("Senha alterada com sucesso.")

    st.markdown("<div style='height:32px'></div>",unsafe_allow_html=True)
    st.markdown("""
    <div style="border:1px solid #FFCCCC;border-left:4px solid #B80018;
                background:#FFF5F5;padding:18px 22px;margin-bottom:14px;">
      <div style="font-size:10px;font-weight:800;letter-spacing:2px;text-transform:uppercase;
                  color:#B80018!important;margin-bottom:6px;">Zona de Perigo</div>
      <div style="font-size:13px;color:#555!important;">Ao sair, a sessão é encerrada. Seus dados ficam salvos.</div>
    </div>
    """, unsafe_allow_html=True)
    col_s,_ = st.columns([1,5])
    with col_s:
        st.markdown('<div class="btn-danger">',unsafe_allow_html=True)
        if st.button("Sair da conta",key="pf_sair"):
            st.session_state.user=None; st.session_state.page="home"; st.rerun()
        st.markdown('</div>',unsafe_allow_html=True)