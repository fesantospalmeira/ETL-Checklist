# Integração API Checklist Fácil para SQL Server (ETL)

Este projeto contém um pipeline de dados (ETL) construído em Python para extrair informações da API do **Checklist Fácil**, processar os dados (incluindo o achatamento de estruturas aninhadas em JSON) e carregá-los em um banco de dados **SQL Server**.

O projeto suporta tanto uma carga inicial completa (`FirstCharge.py`) quanto atualizações incrementais baseadas na data da última sincronização (`main.py`).

## 🚀 Arquitetura e Fluxo de Dados

1. **Extração:** Conexão com a API via `requests`, lidando automaticamente com a paginação nativa e tratamento de erros customizados.
2. **Transformação:** Conversão dos retornos JSON para `pandas.DataFrame`. Tratamento dinâmico de campos aninhados (ex: listas dentro do JSON), criando automaticamente tabelas fato/dimensão auxiliares ou achatando as colunas.
3. **Carga:** Conexão via `SQLAlchemy` e `pyodbc` para salvar os dados no SQL Server. Utiliza operações de *Upsert* para não duplicar dados durante as cargas incrementais.

## 🛠️ Tecnologias Utilizadas

* **Python 3.x**
* **Pandas** (Manipulação de dados e normalização de JSON)
* **Requests** (Comunicação HTTP)
* **SQLAlchemy & pyodbc** (Conexão e persistência no SQL Server)
* **python-dotenv** (Gerenciamento de variáveis de ambiente)

