import re
import requests
import logging
from flask import Flask, request, jsonify
from config import ERROR_DEAL_ID, NEW_DEAL_ID, NP_API_TOKEN_1, NP_API_TOKEN_2, NP_API_TOKEN_3, RESULT_WORK_STATUS_FIELD, SUCCES_DEAL_ID, TTH_ID_FIELD, BITRIX_WEBHOOK_URL, FLASK_HOST, FLASK_PORT
from nw_post_controller import NovaPoshtaAPI

# Налаштування Flask
app = Flask(__name__)

# Налаштування логування
def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    error_logger = logging.getLogger('error_logger')
    error_logger.setLevel(logging.ERROR)
    fh_error = logging.FileHandler('error.log', encoding='utf-8')
    fh_error.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    error_logger.addHandler(fh_error)
    
    phone_logger = logging.getLogger('phone_logger')
    fh_phone = logging.FileHandler('sent.log', encoding='utf-8')
    fh_phone.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
    phone_logger.addHandler(fh_phone)
    
    return error_logger, phone_logger

error_logger, phone_logger = setup_logging()

# Загальна функція для запитів до Bitrix24 API
def bitrix_api_request(method: str, params: dict) -> dict:
    url = f'{BITRIX_WEBHOOK_URL}{method}'
    try:
        response = requests.post(url, json=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        error_logger.error(f'Error in Bitrix24 API request {method}: {e}')
        return {}

# Отримання списку елементів за ID
def get_list_element_by_id(id: str) -> dict:
    return bitrix_api_request('lists.element.get.json', {'IBLOCK_TYPE_ID': 'lists', 'IBLOCK_ID': id})

# Отримання даних контакту за ID
def get_contact_data_by_id(contact_id: str) -> dict:
    return bitrix_api_request('crm.contact.get.json', {'id': contact_id})

# Виділення номера телефону з даних контакту
def extract_contact(contact_data: dict) -> str:
    try:
        phone_numbers = contact_data.get('PHONE', [])
        if phone_numbers:
            return phone_numbers[0].get('VALUE', "")
        logging.info('Телефон не знайдено у контакті.')
    except Exception as e:
        error_logger.error(f'Error in extract_contact: {e}')
    return ""

# Отримання даних угоди за ID
def get_deal_data_by_id(deal_id: str) -> dict:
    return bitrix_api_request('crm.deal.get.json', {'id': deal_id})

# Отримання стадій категорії угоди за ID
def get_deal_category_stage_by_id(cat_id: int) -> dict:
    return bitrix_api_request('crm.dealcategory.stage.list', {'id': cat_id})

# Оновлення статусу угоди за ID
def update_deal_status_by_id(deal_id: str, status_text: str, stage_id: str, tth_number="") -> dict:
    return bitrix_api_request('crm.deal.update.json', {
        "id": deal_id,
        "fields": {
            RESULT_WORK_STATUS_FIELD: status_text,
            TTH_ID_FIELD:tth_number,
            'STAGE_ID': stage_id
        },
        "params": {"REGISTER_SONET_EVENT": "Y"}
    })

# Обробник вебхука Bitrix24
@app.route('/updateLeadNovaPoshta', methods=['POST'])
def webhook():
    try:
        data = request.form.to_dict(flat=True)

        
        event_type = data.get('event')
        
        if event_type == 'ONCRMDEALADD':
            deal_id = data.get('data[FIELDS][ID]')
            logging.info(f'Received event {event_type} for deal ID: {deal_id}')
            
            if deal_id:
                deal_data = get_deal_data_by_id(deal_id)
                stage_id = deal_data.get("result", {}).get("STAGE_ID")
                
                if stage_id == NEW_DEAL_ID:
                    contact_id = deal_data.get('result', {}).get("CONTACT_ID")
                    title = deal_data.get('result', {}).get("TITLE")

                    NP_TOKEN = ""

                    if "Створено ттн острожков" in title:
                        NP_TOKEN = NP_API_TOKEN_1
                    elif "Створено ттн федоран" in title:
                        NP_TOKEN = NP_API_TOKEN_2
                    elif "Створено ттн лебідь" in title:
                        NP_TOKEN = NP_API_TOKEN_3
                    else:
                        return

                    contact_data = get_contact_data_by_id(contact_id).get('result', {})
                    
                    rec_phone = extract_contact(contact_data)
                    rec_city_ref = deal_data.get('result', {}).get('UF_CRM_1731514770')
                    rec_address_ref = deal_data.get('result', {}).get('UF_CRM_1731250396')
                    
                    np_api = NovaPoshtaAPI(NP_TOKEN, logger=error_logger)
                    
                    invoice_result = np_api.create_invoice_handler(
                        contact_data.get("NAME"), contact_data.get("SECOND_NAME"),
                        contact_data.get("LAST_NAME"), rec_phone, rec_city_ref, rec_address_ref
                    )
                    
                    if invoice_result:
                        doc_number = invoice_result[0].get("IntDocNumber", "")
                        status_text = f"Успішно створено накладну №{doc_number}"
                        tth_number = doc_number
                    else:
                        status_text = "Не вдалося зареєструвати накладну!"
                    update_deal_status_by_id(deal_id, status_text, SUCCES_DEAL_ID, tth_number)
                    
    except Exception as e:
        error_logger.error(f'Error processing webhook: {e}')
        status_text = str(e)

        if "No free cell" in status_text:
            status_text = "[No free cell] В вибраному поштоматі/відділенні не достатньо місця. Накладну не вдалося зареєструвати!"

        update_deal_status_by_id(deal_id, status_text, ERROR_DEAL_ID)
        return jsonify({"status": "error", "message": str(e)}), 500

    return jsonify({"status": "success"}), 200

if __name__ == '__main__':
    app.run(host=FLASK_HOST, port=FLASK_PORT)

def test():
    deal_id = None
    status_txt = None

    try:        
        hd_data = get_deal_data_by_id("134738")
        hd_data = hd_data.get('result', {})

        deal_id = hd_data.get("ID", None)
        contact_id = hd_data.get("CONTACT_ID", None)
        contact_data = get_contact_data_by_id(contact_id)
        contact_data = contact_data['result']

        rec_first_name = contact_data.get("NAME", None)
        rec_middle_name = contact_data.get("SECOND_NAME", None)
        rec_last_name = contact_data.get("LAST_NAME", None)
        rec_phone = extract_contact(contact_data)

        rec_city_ref = hd_data.get('UF_CRM_1731514770', None)
        rec_address_ref = hd_data.get('UF_CRM_1731250396', None)
        
        api_key = NP_API_TOKEN_1
        np_api = NovaPoshtaAPI(api_key)
        invoice_result = np_api.create_invoice_handler(
            rec_first_name, rec_middle_name, rec_last_name, rec_phone, 
            rec_city_ref, rec_address_ref)
        if invoice_result and len(invoice_result)>0:
            s = invoice_result[0]
            doc = s.get("IntDocNumber", None)
            
            status_txt = f"Успішно створено накладну №{doc}"
        else:
            status_txt = f"Накладну не вдалося зареєструвати!"
            
    except Exception as e:
        status_txt = f"Помилка: {e}"
        error_logger.error(f'Error in [test]: {e}')

    update_deal_status_by_id(deal_id, status_txt, ERROR_DEAL_ID)

