from modules.MakeRequisitions import RequisitionsWithId, RequisitionsWithList, MakeRequisitions
from modules.DataSave import DataSave
from urllib.parse import quote_plus
import os
from dotenv import load_dotenv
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
    #Dimensões
    setup_logger()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    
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
    
    #Endpoint: Checklist Aplicado
    app_check_req = MakeRequisitions('v1/evaluations') 
    df_evaluations  = app_check_req.make_req()
    
    save_evaluations = DataSave('jappa_fact_applied_checklist',df_evaluations)
    save_evaluations.save_pipeline()
    
    #Endpoint: Respostas
    odbc_params = quote_plus(
            f"DRIVER={{{os.getenv('DRIVER')}}};"
            f"SERVER={os.getenv('DB_SERVER')};"
            f"DATABASE={os.getenv('DB_DATABASE')};"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"  
        )
    engine = create_connection(odbc_params)
    list_ids = return_list_field(engine,'jappa_fact_applied_checklist','evaluationId',None,None)
    logger.info(f'Quantidade de respostas a serem atualizadas:{len(list_ids)}')
    answers_req = RequisitionsWithList('v3/evaluations',list_ids,'results')
    df_answers = answers_req.make_req()
    
    save_answers = DataSave('jappa_fact_answers',df_answers)
    save_answers.save_pipeline()
    
    #Endpoint: Planos de Ação
    action_plan_req = MakeRequisitions('v1/action-plans') 
    df_action_plan  = action_plan_req.make_req()
    
    save_action_plan = DataSave('jappa_fact_actions_plan',df_action_plan)
    save_action_plan.save_pipeline()
    
    #Endpoint: Agendamentos
    schedules_req = MakeRequisitions('v1/schedules') 
    df_schedules  = schedules_req.make_req()
    
    save_schedules = DataSave('jappa_fact_schedules',df_schedules)
    save_schedules.save_pipeline()
    
    #Salvando last_sync_datetime
    utc_now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    # list_executions = return_list_field()
    df_sync = pd.DataFrame([utc_now],columns=['last_sync_datetime'])
    save_sync = DataSave('jappa_util_last_sync_datetime',df_sync)
    save_sync.update_pipeline('last_sync_datetime')
    
    caminho_do_log = f"logs/etl_checklist_{today}.log"
    send_log_to_email(caminho_do_log)


if __name__ == '__main__':
    main()