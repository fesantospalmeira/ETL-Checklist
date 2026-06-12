from sqlalchemy import create_engine, text

class ChecklistFacilAPIError(Exception):
    """Exceção customizada para encapsular os erros da API."""
    
    def __init__(self, status_code, message, details=None):
        self.status_code = status_code
        self.message = message
        self.details = details
        
        # A message final que vai aparecer no log/console
        super().__init__(f"[{status_code}] {message} | details: {details}")


def api_return_treatment(status_code: int, details_response: str | dict = None):
    """
    Analisa o status code da API e levanta a exceção correspondente se houver erro.
    Se for sucesso (200, 201), a função não faz nada e o fluxo continua normalmente.
    """
    
    if status_code in (200, 201):
        return True

    erros_mapeados = {
        400: "Erro ao processar a requisição.",
        401: "Falha de autenticação, verifique sua Chave de API.",
        403: "Falha de autorização, verifique as permissões do usuário ou plano da empresa.",
        404: "O recurso não foi encontrado. Verifique se o endpoint ou o identificador está correto.",
        422: "Algum parâmetro obrigatório não foi informado, ou os parâmetros estão incorretos.",
        429: "A requisição ultrapassa o limite de utilização permitido da API (Rate Limit).",
        519: "Serviço indisponível, tente sua requisição novamente em alguns instantes (janela de manutenção)."
    }

    if 500 <= status_code <= 599 and status_code != 519:
        mensagem_5xx = (
            "Erro interno na API, tente sua requisição novamente em alguns instantes. "
            "Caso o erro persista, entre em contato com o suporte@checklistfacil.com."
        )
        raise ChecklistFacilAPIError(status_code, mensagem_5xx, details_response)

    if status_code in erros_mapeados:
        raise ChecklistFacilAPIError(status_code, erros_mapeados[status_code], details_response)
    
    raise ChecklistFacilAPIError(status_code, "Erro desconhecido retornado pela API.", details_response)


def create_connection(odbc_params: any) -> any:
    """ Cria a string de conexão com o banco de dados """
    connection_string = f"mssql+pyodbc:///?odbc_connect={odbc_params}"
    try:
        engine = create_engine(connection_string)
        return engine
    except Exception as e:
        print(f"❌ Ocorreu um erro ao criar a conexão com o banco de dados: {e}")
        return None

def return_list_field(engine: any, table_name: str, field_name: str,filter_field:None,filter_value:None) -> list:
    """ 
    Conecta ao banco e retorna todos os valores de uma coluna específica em formato de lista.
    """
    if engine is None:
        print("❌ Engine inválido ou não conectado.")
        return []
    if filter_field and filter_value:

        if isinstance(filter_value, str) and len(filter_value) >= 10:
            data_formatada = filter_value[:10]
        else:
            data_formatada = filter_value 
            
    if filter_field:
        query = text(f"SELECT DISTINCT {field_name} FROM {table_name} WHERE CAST({filter_field} AS DATE) >= '{data_formatada}'")
    else:
        query = text(f"SELECT DISTINCT {field_name} FROM {table_name}")
    try:
        with engine.connect() as connection:
            resultados = connection.scalars(query).all()
            return list(resultados)
            
    except Exception as e:
        print(f"❌ Ocorreu um erro ao consultar o campo '{field_name}': {e}")
        return []
        
    