import streamlit as st
import pandas as pd
import csv
import io

st.set_page_config(page_title="Processamento de Planilha", layout="wide")


def processar_planilha(df):
    # 1. Usar apenas as 3 primeiras colunas, independente dos nomes originais
    df = df.iloc[:, :3].copy()
    df.columns = ['nome', 'doc_cpf', 'cto_email']

    # 2. Remover linhas completamente vazias
    df.dropna(how='all', inplace=True)

    # 3. Limpar e formatar CPF (apenas números, 11 dígitos com zeros à esquerda)
    df['doc_cpf'] = (
        df['doc_cpf']
        .astype(str)
        .str.replace(r"[^\d]", "", regex=True)
        .str.strip()
        .str.zfill(11)
    )

    # 4. Limpar espaços extras nos nomes
    df['nome'] = df['nome'].astype(str).str.strip()

    # 5. Extrair firstname (primeira palavra) e lastname (última palavra)
    #    Para nomes com uma única palavra, firstname == lastname
    partes = df['nome'].str.split()
    df['firstname'] = partes.str[0].fillna('')
    df['lastname']  = partes.str[-1].fillna('')

    # 6. Limpar e-mail
    df['cto_email'] = df['cto_email'].astype(str).str.strip().str.lower()

    # 7. Montar DataFrame final
    df_final = pd.DataFrame({
        'username':  df['doc_cpf'],
        'password':  df['doc_cpf'],
        'firstname': df['firstname'],
        'lastname':  df['lastname'],
        'email':     df['cto_email'],
    })

    return df_final


def validar_dados(df):
    """Retorna lista de avisos sobre dados suspeitos."""
    avisos = []

    cpfs_invalidos = df[df['username'].str.len() != 11]
    if not cpfs_invalidos.empty:
        avisos.append(f"⚠️ {len(cpfs_invalidos)} linha(s) com CPF fora de 11 dígitos.")

    emails_invalidos = df[~df['email'].str.contains(r'@', na=False)]
    if not emails_invalidos.empty:
        avisos.append(f"⚠️ {len(emails_invalidos)} linha(s) com e-mail aparentemente inválido.")

    duplicados = df[df['username'].duplicated(keep=False)]
    if not duplicados.empty:
        avisos.append(f"⚠️ {len(duplicados)} linha(s) com CPF duplicado.")

    return avisos


# ── Interface ──────────────────────────────────────────────────────────────────

st.title("Processamento de Planilha")
st.markdown("Converte uma planilha CSV com **nome, CPF e e-mail** para o formato de importação.")

st.info("""
**Formato esperado da planilha (3 colunas):**

| nome | doc_cpf | cto_email |
|------|---------|-----------|
| João Silva | 123.456.789-00 | joao@email.com |
""")

uploaded_file = st.file_uploader("Faça o upload da planilha (CSV)", type=["csv"])

if uploaded_file is not None:
    # Pré-visualização do arquivo original
    try:
        df_raw = pd.read_csv(uploaded_file, sep=None, engine="python")
        uploaded_file.seek(0)  # Resetar cursor após leitura

        with st.expander("👁️ Pré-visualizar arquivo original"):
            st.dataframe(df_raw.head(10), use_container_width=True)
            st.caption(f"{len(df_raw)} linhas encontradas.")
    except Exception as e:
        st.error(f"Erro ao ler o arquivo: {e}")
        st.stop()

    if st.button("⚙️ Processar Planilha", type="primary"):
        try:
            uploaded_file.seek(0)
            df = pd.read_csv(uploaded_file, sep=None, engine="python", dtype=str)
            df_processado = processar_planilha(df)

            # Validações
            avisos = validar_dados(df_processado)
            for aviso in avisos:
                st.warning(aviso)

            st.subheader(f"Resultado — {len(df_processado)} linha(s)")
            st.dataframe(df_processado, use_container_width=True)

            # Exportar CSV preservando zeros à esquerda (campos entre aspas)
            csv_data = df_processado.to_csv(
                index=False,
                sep=';',
                quoting=csv.QUOTE_NONNUMERIC,
                encoding='utf-8-sig'  # BOM para abrir corretamente no Excel
            )

            st.download_button(
                label="⬇️ Baixar CSV processado",
                data=csv_data,
                file_name="planilha_processada.csv",
                mime="text/csv",
            )

        except Exception as e:
            st.error(f"Erro ao processar a planilha: {e}")
else:
    st.caption("Aguardando upload do arquivo CSV...")
