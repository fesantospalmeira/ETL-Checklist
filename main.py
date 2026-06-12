from modules.MakeRequisitions import RequisitionsWithId, RequisitionsWithList, MakeRequisitions
from modules.DataSave import DataSave
from urllib.parse import quote_plus
import os
from dotenv import load_dotenv
from sqlalchemy import  text
from modules.utils import (
    create_connection,
    return_list_field,
    setup_logger,
    send_log_to_email
)
from datetime import datetime
from loguru import logger
import datetime
import pandas as pd
load_dotenv()

def main():
    setup_logger()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    #Dimensões
    #Endpoint: Unidades
    units_req = MakeRequisitions('v1/units')
    df_detalhes_unidades = units_req.make_req()
    
    save_detail_units = DataSave('jappa_dim_unit',df_detalhes_unidades)
    save_detail_units.save_pipeline()
    
    #Endpoint: Usuários
    users_req = MakeRequisitions('v1/users')
    df_users = users_req.make_req()
    
    save_users = DataSave('jappa_dim_users',df_users)
    save_users.save_pipeline()
    
    #Endpoint: Checklists
    checklist_req = MakeRequisitions('v1/checklists') 
    df_checklists  = checklist_req.make_req()
    
    save_checklists = DataSave('jappa_dim_checklist',df_checklists)
    save_checklists.save_pipeline()

    #Endpoint: Itens
    items_req = MakeRequisitions('v1/items') 
    df_items  = items_req.make_req()
    
    save_items = DataSave('jappa_dim_items',df_items)
    save_items.save_pipeline()

    #Endpoint: Categories
    categories_req = MakeRequisitions('v1/categories') 
    df_categories  = categories_req.make_req()
    
    save_categories = DataSave('jappa_dim_categories',df_categories)
    save_categories.save_pipeline()

    #Fatos
    #Extraindo last_sync_datetime
    odbc_params = quote_plus(
            f"DRIVER={{{os.getenv('DRIVER')}}};"
            f"SERVER={os.getenv('DB_SERVER')};"
            f"DATABASE={os.getenv('DB_DATABASE')};"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"  
        )
    engine = create_connection(odbc_params)
    
    query = text("SELECT MAX(last_sync_datetime) FROM jappa_util_last_sync_datetime")
    try:
        with engine.connect() as connection:
            last_sync_datetime = connection.scalar(query)
        
        filter_type = 'updatedAt[gte]'
        #Endpoint: Checklist Aplicado
        app_check_req = MakeRequisitions('v1/evaluations') 
        df_evaluations  = app_check_req.make_req_with_filter(filter_type,last_sync_datetime)
        if df_evaluations.empty:
            logger.info('Nada para atualizar em df_evaluations.')
        else: 
            save_evaluations = DataSave('jappa_fact_applied_checklist',df_evaluations)
            save_evaluations.update_pipeline('evaluationId')
        
        #Endpoint: Respostas
        list_ids = return_list_field(engine,'jappa_fact_applied_checklist','evaluationId','updatedAt',last_sync_datetime)
        if not list_ids:
            logger.info('Nada para atualizar em df_answers.')
        else: 
            logger.info(f'Quantidade de respostas a serem atualizadas:{len(list_ids)}')
            answers_req = RequisitionsWithList('v3/evaluations',list_ids,'results')
            
            df_answers = answers_req.make_req_with_id_and_filter(filter_type,last_sync_datetime)
            save_answers = DataSave('jappa_fact_answers',df_answers)
            save_answers.update_pipeline('evaluationId')
        
        #Endpoint: Planos de Ação
        action_plan_req = MakeRequisitions('v1/action-plans') 
        df_action_plan  = action_plan_req.make_req_with_filter(filter_type,last_sync_datetime)
        if df_action_plan.empty:
            logger.info('Nada para atualizar em df_action_plan.')
        else: 
            save_action_plan = DataSave('jappa_fact_actions_plan',df_action_plan)
            save_action_plan.update_pipeline('actionPlanId')
        
        #Endpoint: Agendamentos
        schedules_req = MakeRequisitions('v1/schedules') 
        df_schedules  = schedules_req.make_req_with_filter(filter_type,last_sync_datetime)
        if df_schedules.empty:
            logger.info('Nada para atualizar em df_schedules.')
        else: 
            save_schedules = DataSave('jappa_fact_schedules',df_schedules)
            save_schedules.update_pipeline('scheduleId')
            
        #Salvando last_sync_datetime     
        utc_now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
        df_sync = pd.DataFrame([utc_now],columns=['last_sync_datetime'])
        save_sync = DataSave('jappa_util_last_sync_datetime',df_sync)
        save_sync.update_pipeline('last_sync_datetime')
    except Exception as e:
        logger.error(f"❌ Ocorreu um erro ao atualizar tabelas fato': {e}")
        

    caminho_do_log = f"logs/etl_checklist_{today}.log"
    send_log_to_email(caminho_do_log)


if __name__ == '__main__':
    main()