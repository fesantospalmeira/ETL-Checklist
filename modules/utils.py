from sqlalchemy import create_engine, text
import sys
import os
import smtplib
from datetime import datetime
from loguru import logger
from email.message import EmailMessage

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
        logger.error(f"❌ Ocorreu um erro ao criar a conexão com o banco de dados: {e}")
        return None

def return_list_field(engine: any, table_name: str, field_name: str,filter_field:None,filter_value:None) -> list:
    """ 
    Conecta ao banco e retorna todos os valores de uma coluna específica em formato de lista.
    """
    if engine is None:
        logger.error("❌ Engine inválido ou não conectado.")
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
    
    print(query)
    try:
        with engine.connect() as connection:
            resultados = connection.scalars(query).all()
            return list(resultados)
            
    except Exception as e:
        logger.error(f"❌ Ocorreu um erro ao consultar o campo '{field_name}': {e}")
        return []
        
def setup_logger():
    """Configura o Loguru para exportar os logs para um arquivo e para o console."""
    logger.remove()

    diretorio_atual = os.path.dirname(os.path.abspath(__file__))
    diretorio_raiz = os.path.dirname(diretorio_atual)
    caminho_log = os.path.join(diretorio_raiz, "logs", "etl_checklist_{time:YYYY-MM-DD}.log")
    
    logger.add(sys.stderr, format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{module}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>")
    logger.add(caminho_log, rotation="10 MB", retention="30 days", level="INFO")
    
    
    
def count_errors_and_warnings(log_file: str) -> tuple[int, int]:
    """
    Conta quantos erros e warnings existem no log gerado pelo Loguru.
    Retorna uma tupla: (num_erros, num_warnings)
    """
    erros = 0
    warnings = 0
    
    if not os.path.exists(log_file):
        logger.warning(f"O arquivo de log {log_file} não existe para contagem.")
        return 0, 0

    with open(log_file, "r", encoding="utf-8") as f:
        for linha in f:
            # O Loguru formata os níveis com barras e espaços, ex: "| ERROR    |"
            if "| ERROR" in linha or "❌" in linha:
                erros += 1
            elif "| WARNING" in linha or "⚠️" in linha:
                warnings += 1
                
    return erros, warnings


def send_log_to_email(log_file: str):
    """
    Envia o arquivo de log por e-mail com um template HTML dinâmico,
    alterando a cor e o status com base na quantidade de erros e warnings.
    """
    if not os.path.exists(log_file):
        logger.error(f"Não foi possível enviar o e-mail: O arquivo {log_file} não existe.")
        return

    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", 465))
    email_user = os.getenv("EMAIL_USER")
    email_password = os.getenv("EMAIL_PASSWORD")
    to_emails = os.getenv("TO_EMAILS", "felipesantos7938@gmail.com").split(",")

    if not email_user or not email_password:
        logger.error("Credenciais de e-mail (EMAIL_USER / EMAIL_PASSWORD) não configuradas no .env.")
        return

    erros, warnings = count_errors_and_warnings(log_file)
    data_atual = datetime.now().strftime("%d/%m/%Y às %H:%M")

    if erros > 0:
        cor_status = "#d9534f" # Vermelho
        texto_status = "Falha / Com Erros"
    elif warnings > 0:
        cor_status = "#f0ad4e" # Laranja
        texto_status = "Atenção / Avisos"
    else:
        cor_status = "#5cb85c" # Verde
        texto_status = "Sucesso Total"

    subject = f"[{texto_status}] Relatório ETL Checklist Fácil - Erros: {erros} | Warnings: {warnings}"

    html_content = f"""
    <html>
      <body style="font-family: Arial, sans-serif; background-color: #f4f4f9; padding: 20px; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 8px rgba(0,0,0,0.1);">
          
          <div style="background-color: {cor_status}; color: white; padding: 20px; text-align: center;">
            <h2 style="margin: 0; font-size: 22px;">📊 Relatório de Execução do ETL</h2>
            <p style="margin: 5px 0 0 0; font-size: 14px;">Pipeline: ETL Checklist Fácil</p>
          </div>
          
          <div style="padding: 30px;">
            <p style="font-size: 16px;">A rotina de sincronização de dados foi finalizada. Abaixo está o resumo da operação:</p>
            
            <table style="width: 100%; border-collapse: collapse; margin-top: 25px; font-size: 15px;">
              <tr>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee;"><strong>Data da Finalização:</strong></td>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee; text-align: right;">{data_atual}</td>
              </tr>
              <tr>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee;"><strong>Status Final:</strong></td>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee; text-align: right;"><strong><span style="color: {cor_status};">{texto_status}</span></strong></td>
              </tr>
              <tr>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee;"><strong>Erros Críticos:</strong></td>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee; text-align: right; color: #d9534f;"><strong>{erros}</strong></td>
              </tr>
              <tr>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee;"><strong>Avisos (Warnings):</strong></td>
                <td style="padding: 12px 0; border-bottom: 1px solid #eee; text-align: right; color: #f0ad4e;"><strong>{warnings}</strong></td>
              </tr>
            </table>
            
            <p style="margin-top: 30px; font-size: 14px; color: #555;">
              O arquivo de log completo (<strong>{os.path.basename(log_file)}</strong>) está anexado a este e-mail para auditoria e debug detalhado.
            </p>
          </div>
          
          <div style="background-color: #f8f9fa; padding: 15px; text-align: center; font-size: 12px; color: #999; border-top: 1px solid #eee;">
            <p style="margin: 0;">Este é um e-mail automático. Porém pode ser respondido.</p>
          </div>
          
        </div>
      </body>
    </html>
    """

    msg = EmailMessage()
    msg["From"] = email_user
    msg["To"] = ", ".join(to_emails)
    msg["Subject"] = subject
    
    msg.set_content("Seu cliente de e-mail não suporta a visualização em HTML. O log está em anexo.") # Fallback de texto
    msg.add_alternative(html_content, subtype='html')

    with open(log_file, "rb") as f:
        file_data = f.read()
        file_name = os.path.basename(log_file)
        msg.add_attachment(file_data, maintype="text", subtype="plain", filename=file_name)

    try:
        with smtplib.SMTP_SSL(smtp_server, smtp_port) as smtp:
            smtp.login(email_user, email_password)
            smtp.send_message(msg)

        logger.success(f"E-mail de log enviado com sucesso para: {', '.join(to_emails)}")

    except Exception as e:
        logger.error(f"Falha crítica ao enviar o log por e-mail: {e}")