import os
import tempfile
import uuid

import streamlit as st

from banco import carregar_itens, carregar_notas, criar_tabelas, gravar_nota
from ler_nota import NotaInvalida, conferir, ler_nota

# titulo da página
st.title("Leitor de NF-e")


# Explique para o cliente a finalidade e os ganhos do sistema.
st.write("""
O sistema ajuda você a conferir se os totais da nota estão corretos, evitar o
lançamento duplicado de uma mesma nota e acompanhar os gastos por fornecedor,
mês e produto.
""")

# tabelas
# Na demo online (MODO_DEMO=1), cada visitante ganha um banco só dele,
# que some quando ele fecha a página. No computador da empresa, usa o notas.db de sempre.
if os.getenv("MODO_DEMO") == "1":
    if "banco" not in st.session_state:
        nome = f"notas_{uuid.uuid4().hex}.db"
        st.session_state.banco = os.path.join(tempfile.gettempdir(), nome)
    DB_PATH = st.session_state.banco
    st.caption("🔒 Modo demonstração: as notas que você enviar ficam visíveis só para você.")
else:
    DB_PATH = "notas.db"
criar_tabelas(DB_PATH)

# Campo de upload de arquivo XML
arquivos = st.file_uploader(
    "Escolha os arquivos XML", type="xml", accept_multiple_files=True
)

# Para cada arquivo enviado, faça a leitura da nota e tente gravar no banco de dados.
for file in arquivos:
    # Ler a nota fiscal do arquivo XML
    try:
        nota_info = ler_nota(file)
    except NotaInvalida as erro:
        st.error(f"Não foi possível ler {file.name}: {erro}")
        continue

    # Conferência dos totais
    problemas = conferir(nota_info)
    if problemas:
        st.warning(
            f"Nota {nota_info['numero']}: os totais não batem. " + " | ".join(problemas)
        )
    else:
        st.caption(f"✔ Nota {nota_info['numero']}: totais conferidos.")

    # Tentar gravar a nota no banco de dados
    sucesso = gravar_nota(DB_PATH, nota_info)

    # Exibir mensagem de sucesso ou erro
    if sucesso:
        st.success(f"Nota {nota_info['numero']} gravada com sucesso!")
    else:
        st.info(
            f"Nota {nota_info['numero']} do fornecedor {nota_info['fornecedor']} já existe no banco de dados."
        )

# Carrega as tabelas do banco (já com as notas que acabaram de ser enviadas)
notas_df = carregar_notas(DB_PATH)
itens_df = carregar_itens(DB_PATH)
itens_df = itens_df.groupby("nome_produto")["quantidade"].sum().reset_index()
itens_df = itens_df.sort_values(by="quantidade", ascending=False)

# Se o banco estiver vazio, mostra um aviso e para a página aqui
if notas_df.empty:
    st.info(
        "Nenhuma nota no banco ainda. Envie os arquivos XML acima para ver o painel."
    )
    st.stop()

# --- 5.4 Indicadores ---
st.subheader("Resumo das notas")
col1, col2, col3, col4 = st.columns(4)

col1.metric("Total gasto", f"R$ {notas_df['valor_nota'].sum():.2f}")
col2.metric("Notas", len(notas_df))
col3.metric("Fornecedores", notas_df["fornecedor"].nunique())
col4.metric("Média por nota", f"R$ {notas_df['valor_nota'].mean():.2f}")

# --- 5.5 Gráficos ---

# Gasto por fornecedor
st.subheader("Gasto por fornecedor")
gasto_fornecedor = notas_df.groupby("fornecedor")["valor_nota"].sum()
gasto_fornecedor = gasto_fornecedor.sort_values(ascending=False)
st.bar_chart(gasto_fornecedor)

# Gasto por mês
st.subheader("Gasto por mês")
gasto_mes = notas_df.groupby(notas_df["data_emissao"].str[:7])["valor_nota"].sum()
gasto_mes = gasto_mes.sort_index()
st.subheader("Produtos mais comprados")
st.bar_chart(itens_df.set_index("nome_produto"), sort=False)

# --- 5.6 Tabelas ---
st.subheader("Notas no banco")
st.dataframe(notas_df)
