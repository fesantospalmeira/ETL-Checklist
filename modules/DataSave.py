from modules.utils import create_connection
from urllib.parse import quote_plus
import os
import pandas as pd
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

class DataSave:
    def __init__(self, table_name: str, df: pd.DataFrame):
        odbc_params = quote_plus(
            f"DRIVER={{{os.getenv('DRIVER')}}};"
            f"SERVER={os.getenv('DB_SERVER')};"
            f"DATABASE={os.getenv('DB_DATABASE')};"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"  
        )
        self._engine = create_connection(odbc_params)
        self.table = table_name
        self.data = df

    def save_pipeline(self):
        """Método orquestrador: verifica se tem campos aninhados antes de salvar a tabela principal."""
        if any('.' in col for col in self.data.columns):
            logger.info("Campos aninhados detectados. Criando tabelas de-para...")
            self._process_de_para()
        
        self.create_or_replace_table()
    
    def update_pipeline(self,field_id:str):
        self._upsert_table(self.table,self.data,field_id)
        

    def _process_de_para(self):
        """Identifica objetos aninhados, cria as tabelas dimensionais/fatos e limpa o DataFrame principal."""
        
        nested_cols = [c for c in self.data.columns if '.' in c]
        
        prefixes = set(col.split('.')[0] for col in nested_cols)

        for prefix in prefixes:
            cols_prefix = [c for c in nested_cols if c.startswith(f"{prefix}.")]

            id_col = next((c for c in cols_prefix if c.lower().endswith('.id')), None)

            if not id_col:
                logger.warning(f"⚠️ Aviso: Sem ID para o grupo '{prefix}'. Mantendo na tabela principal e trocando '.' por '_'.")
                
                rename_dict = {col: col.replace('.', '_') for col in cols_prefix}
                
                self.data.rename(columns=rename_dict, inplace=True)
                
                continue

            df_dp = self.data[cols_prefix].copy()

            df_dp.dropna(subset=[id_col], inplace=True)
            df_dp.drop_duplicates(subset=[id_col], keep='last', inplace=True)

           
            df_dp.columns = [c.split('.', 1)[1] for c in df_dp.columns]

            
            renamed_id_col = id_col.split('.', 1)[1]


            if "evaluation" in prefix.lower():
                table_dp_name = f"jappa_fact_{prefix}"
                df_dp = df_dp[[renamed_id_col]]
            else:
                table_dp_name = f"jappa_dim_{prefix}"

            self._upsert_table(table_dp_name, df_dp, key_column=renamed_id_col)

            cols_to_drop = [c for c in cols_prefix if c != id_col]
            self.data.drop(columns=cols_to_drop, inplace=True)

            self.data.rename(columns={id_col: f"{prefix}_id"}, inplace=True)
            
    def _upsert_table(self, table_name: str, df_new: pd.DataFrame, key_column: str):
            """Realiza o Upsert preservando dados antigos caso os novos venham vazios (NULL/NaN)."""
            
            try:
            
                df_existing = pd.read_sql(f"SELECT * FROM {table_name}", con=self._engine)
                
                
                df_existing.set_index(key_column, inplace=True)
                df_new_indexed = df_new.set_index(key_column)
                
                df_final = df_new_indexed.combine_first(df_existing)
                
                df_final.reset_index(inplace=True)
                
            except Exception:
                df_final = df_new

            try:
                df_final.to_sql(name=table_name, con=self._engine, if_exists="replace", index=False)
                logger.success(f"Tabela de-para '{table_name}' atualizada! ({len(df_final)} registros totais)")
            except Exception as e:
                logger.error(f"Erro ao tentar salvar a tabela de-para {table_name}: {e}")

    def create_or_replace_table(self):
        
        try:
            self.data.to_sql(name=self.table, con=self._engine, if_exists="replace", index=False, chunksize=1000)
            logger.success(f'Sucesso! {len(self.data)} registros inseridos na tabela principal: {self.table}')
        except Exception as e:
            logger.error(f'Erro ao tentar salvar dados de {self.table}: {e}')