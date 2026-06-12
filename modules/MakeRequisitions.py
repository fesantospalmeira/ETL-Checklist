import pandas as pd
import requests as r
import os
from dotenv import load_dotenv
from urllib.parse import urljoin
from modules.utils import api_return_treatment, ChecklistFacilAPIError
from loguru import logger
load_dotenv()

class MakeRequisitions:
    """Classe criada para realizar as requisições da API de maneira geral."""
    
    base_url = os.getenv('URL')
    
    def __init__(self, endpoint: str):
        self.url = urljoin(self.base_url,endpoint)
        self._data_list = []    
        self.token = {
            "Authorization": f'Bearer {os.getenv('API_TOKEN')}'
        }
    
    def make_req(self) -> pd.DataFrame:
        """Realiza uma requisição do tipo GET e retorna um DataFrame """
        try:
            page = 1
            
            while True:
                params = {
                    "page" : page,
                    "limit" : 1000
                }
                response = r.get(self.url,headers=self.token,params=params)
                api_return_treatment(response.status_code, response.text)
                
                result = response.json()
                
                if not result or "data" not in result:
                    logger.warning("⚠️ Estrutura inesperada ou sem dados. Retornando DataFrame vazio..")
                    break
                
                has_more = result['meta'].get('hasMore', False)
                data = result['data']
                self._data_list.extend(data)
                
                if not has_more:
                    break
                    
                page += 1
                
            df = pd.DataFrame(self._data_list)
            return df
        
            
        except ChecklistFacilAPIError as erro:
            logger.error(f"Ops, a API retornou um erro.")
            logger.error(f"Status: {erro.status_code}")
            logger.error(f"Mensagem amigável: {erro.message}")
            logger.error(f"Detalhes técnicos: {erro.details}")
            return pd.DataFrame()
            
        except r.exceptions.RequestException as erro_rede:
            logger.critical(f"Erro de conexão: Não foi possível alcançar o servidor. {erro_rede}")
            return pd.DataFrame()

    def make_req_with_id(self,id:str,sufix=None) -> any:
        """Realiza uma requisição do tipo GET e retorna um Json """
        try:
            if not sufix:
                url = f"{self.url.rstrip('/')}/{str(id)}"
            else:
                url = f"{self.url.rstrip('/')}/{str(id)}/{str(sufix)}"
            response = r.get(url,headers=self.token)
            api_return_treatment(response.status_code, response.text)
            
            result = response.json()
            
            if not result:
                logger.warning(f"⚠️ Estrutura inesperada ou sem dados para o id {id}. Retornando json vazio..")
            return result
        
            
        except ChecklistFacilAPIError as erro:
            logger.error(f"Ops, a API retornou um erro.")
            logger.error(f"Status: {erro.status_code}")
            logger.error(f"Mensagem amigável: {erro.message}")
            logger.error(f"Detalhes técnicos: {erro.details}")
            return {}
            
        except r.exceptions.RequestException as erro_rede:
            logger.critical(f"Erro de conexão: Não foi possível alcançar o servidor. {erro_rede}")
            return {}
    
    def make_req_with_filter(self,filter_type:str,filter_time:str)-> pd.DataFrame:
        """Realiza uma requisição do tipo GET com parametros personalizados e retorna um DataFrame """
        try:
            
            page = 1
            while True:
                params = {
                    "page" : page,
                    "limit" : 1000,
                    filter_type: filter_time
                }

                response = r.get(self.url,headers=self.token,params=params)
                api_return_treatment(response.status_code, response.text)
                
                result = response.json()
                
                if not result or "data" not in result:
                    logger.warning("⚠️ Estrutura inesperada ou sem dados. Retornando DataFrame vazio..")
                    break
                
                has_more = result['meta'].get('hasMore', False)
                data = result['data']
                self._data_list.extend(data)
                
                if not has_more:
                    break
                    
                page += 1
                
            df = pd.DataFrame(self._data_list)
            return df
        
        except ChecklistFacilAPIError as erro:
            logger.error(f"Ops, a API retornou um erro.")
            logger.error(f"Status: {erro.status_code}")
            logger.error(f"Mensagem amigável: {erro.message}")
            logger.error(f"Detalhes técnicos: {erro.details}")
            return pd.DataFrame()
            
        except r.exceptions.RequestException as erro_rede:
            logger.critical(f"Erro de conexão: Não foi possível alcançar o servidor. {erro_rede}")
            return pd.DataFrame()
        
    def _make_req_with_filter_and_id(self,filter_type:str,filter_time:str,id:list,sufix:str)-> pd.DataFrame:
        """Realiza uma requisição do tipo GET com parametros personalizados e retorna um DataFrame """
        try:
            if not sufix:
                url = f"{self.url.rstrip('/')}/{str(id)}"
            else:
                url = f"{self.url.rstrip('/')}/{str(id)}/{str(sufix)}"
            page = 1
            while True:
                params = {
                    "page" : page,
                    "limit" : 1000,
                    filter_type: filter_time
                }

                response = r.get(url,headers=self.token,params=params)
                api_return_treatment(response.status_code, response.text)
                
                result = response.json()
                if not result or "data" not in result:
                    logger.warning("⚠️ Estrutura inesperada ou sem dados. Retornando DataFrame vazio..")
                    break
                
                has_more = result['meta'].get('hasMore', False)
                data = result['data']
                self._data_list.extend(data)
                
                if not has_more:
                    break
                    
                page += 1
                
            return self._data_list
        
        except ChecklistFacilAPIError as erro:
            logger.error(f"Ops, a API retornou um erro.")
            logger.error(f"Status: {erro.status_code}")
            logger.error(f"Mensagem amigável: {erro.message}")
            logger.error(f"Detalhes técnicos: {erro.details}")
            return []
            
        except r.exceptions.RequestException as erro_rede:
            logger.critical(f"Erro de conexão: Não foi possível alcançar o servidor. {erro_rede}")
            return []
            
class RequisitionsWithId(MakeRequisitions):
    def __init__(self, endpoint:str,id_field:str):
        super().__init__(endpoint)
        self.id_field = id_field
        self._id_list = []
        self._data_id_list = []
    
    def make_req(self,need_main:bool):
        df_main = super().make_req()
        df_details = pd.DataFrame()
        
        if not df_main.empty and self.id_field in df_main.columns:
            self._id_list = df_main[self.id_field].to_list()
            df_details = self._make_req_to_details() 
            
        else:
            logger.warning(f"⚠️ Aviso: DataFrame vazio ou Campo '{self.id_field}' não encontrado.")
        
        if need_main:
            return df_main , df_details
        else:
            return df_details
    
    def _make_req_to_details(self):
        """Recebe uma lista de ids e realiza uma requisição do tipo GET e retorna um DataFrame """
        try:
            for id in self._id_list:
                url_id = f"{self.url.rstrip('/')}/{str(id)}"
                
                response = r.get(url_id,headers=self.token)
                api_return_treatment(response.status_code, response.text)
                
                result = response.json()
                
                if not result:
                    logger.warning(f"⚠️ Estrutura inesperada ou sem dados para o id {id}. Retornando DataFrame vazio..")
                    continue
                
                self._data_id_list.append(result)
                
            df = pd.json_normalize(self._data_id_list)
            return df
            
        except ChecklistFacilAPIError as erro:
            logger.error(f"Ops, a API retornou um erro.")
            logger.error(f"Status: {erro.status_code}")
            logger.error(f"Mensagem amigável: {erro.message}")
            logger.error(f"Detalhes técnicos: {erro.details}")
            return pd.DataFrame()
            
        except r.exceptions.RequestException as erro_rede:
            logger.critical(f"Erro de conexão: Não foi possível alcançar o servidor. {erro_rede}")
            return pd.DataFrame()

class RequisitionsWithList(MakeRequisitions):
    def __init__(self, endpoint:str,list_ids:list,sufix_endpoint:None):
        super().__init__(endpoint)
        self.list_ids = list_ids
        self.sufix_endpoint = sufix_endpoint
    
    def make_req(self):
        df_list = []
        
        for item_id in self.list_ids:
            try:
                logger.info(f"Iniciando requisição de resultado para o id {item_id}.")
                data_json = super().make_req_with_id(item_id,self.sufix_endpoint)
                
                if data_json:
                    if isinstance(data_json,list):
                        df_list.extend(data_json)
                    else:
                        df_list.append(data_json)
                else:
                    logger.warning(f'Sem dados para o id {item_id}')
            except Exception as e:
                logger.error(f"⚠️ Erro ao processar ID {item_id}: {e}")
                continue
        if df_list:
            df_req = pd.json_normalize(df_list)
        else:
            df_req = pd.DataFrame()
            
        return df_req
    
    def make_req_with_id_and_filter(self,filter_type:str ,last_sync_datetime:str):
        df_list = []
        
        for item_id in self.list_ids:
            try:
                logger.info(f"Iniciando requisição de resultado para o id {item_id}.")
                data_json = super()._make_req_with_filter_and_id(filter_type,last_sync_datetime,item_id,self.sufix_endpoint)
                
                if data_json:
                    if isinstance(data_json,list):
                        df_list.extend(data_json)
                    else:
                        df_list.append(data_json)
                
            except Exception as e:
                logger.error(f"⚠️ Erro ao processar ID {item_id}: {e}")
                continue
        if df_list:
            df_req = pd.json_normalize(df_list)
        else:
            df_req = pd.DataFrame()
            
        return df_req