import requests
import json
from typing import Optional, Tuple
from datetime import datetime
import logging

from config import INVOICE_DESC, SENDER_ADDRES_REF, SENDER_CITY_REF

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class NovaPoshtaAPIError(Exception):
    """Виняток для помилок, що виникають при роботі з API Нової Пошти."""
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message

class NovaPoshtaAPI:
    BASE_URL = "https://api.novaposhta.ua/v2.0/json/"
    
    def __init__(self, api_key: str, logger: Optional[logging.Logger] = None):
        """
        Ініціалізує екземпляр класу NovaPoshtaAPI.
        
        :param api_key: Ваш API-ключ Нової Пошти.
        """
        self.api_key = api_key
        self.logger = logger or logging.getLogger(__name__)  # Якщо логгер не переданий, використовуємо стандартний
    
    def get_cn_property(self, is_sender: bool):
        return "Sender" if is_sender else "Recipient"

    def _create_payload(self, model_name: str, called_method: str, method_properties: Optional[dict] = None) -> dict:
        """
        Створює тіло запиту для API.
        
        :param model_name: Назва моделі (наприклад, 'Address', 'TrackingDocument').
        :param called_method: Викликаний метод (наприклад, 'getWarehouses', 'getDocumentStatus').
        :param method_properties: Параметри методу у вигляді словника.
        :return: Тіло запиту у вигляді словника.
        """
        return {
            "apiKey": self.api_key,
            "modelName": model_name,
            "calledMethod": called_method,
            "methodProperties": method_properties or {}
        }
    
    def _send_request(self, payload: dict) -> dict:
        try:
            response = requests.post(self.BASE_URL, json=payload)
            response.raise_for_status()
            data = response.json()
            
            # print("response", data)

            if not data.get("success"):
                error_message = data.get("errors", "Невідома помилка")
                raise Exception(f"API помилка: {error_message}")
            
            return data["data"]
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Помилка з'єднання: {e}")
            raise ConnectionError(f"Помилка з'єднання: {e}")
        
        except Exception as e:
            self.logger.error(f"Помилка виконання запиту: {e}")
            raise RuntimeError(f"Помилка виконання запиту: {e}")
        
    def get_warehouses(self, city_ref: str) -> Tuple[Optional[dict], int, str]:
        """
        Отримує список відділень у місті.
        
        :param city_ref: Референс міста у системі Нової Пошти.
        :return: Кортеж із списку відділень, коду статусу і повідомлення.
        """
        payload = self._create_payload(
            model_name="Address",
            called_method="getWarehouses",
            method_properties={"CityRef": city_ref, "Limit": "5"}
        )
        return self._send_request(payload)
    
    def track_document(self, document_number: str) -> Tuple[Optional[dict], int, str]:
        """
        Відстежує статус доставки документа (накладної).
        
        :param document_number: Номер накладної.
        :return: Кортеж із статусом документа, коду статусу і повідомлення.
        """
        payload = self._create_payload(
            model_name="TrackingDocument",
            called_method="getStatusDocuments",
            method_properties={"Documents": [{"DocumentNumber": document_number}]}
        )
        return self._send_request(payload)
    
    def create_counterparty(self, first_name: str, middle_name: str, last_name: str, phone: str, is_sender: bool) -> Tuple[Optional[str], int, str]:
        payload = self._create_payload(
            model_name="CounterpartyGeneral",
            called_method="save",
            method_properties={
                "FirstName": first_name,
                "MiddleName": middle_name,
                "LastName": last_name,
                "Phone": phone,
                "CounterpartyType": "PrivatePerson",
                "CounterpartyProperty": self.get_cn_property(is_sender)
            }
        )
        return self._send_request(payload)
    
    def get_counterpartys_list(self, is_sender: bool, page: int = 1) -> Tuple[Optional[str], int, str]:
        payload = self._create_payload(
            model_name="Counterparty",
            called_method="getCounterparties",
            method_properties={
                "CounterpartyProperty": self.get_cn_property(is_sender)
            }
        )
        return self._send_request(payload)
    
    def get_counterparty_contacts(self, ref:str) -> Tuple[Optional[str], int, str]:
        payload = self._create_payload(
            model_name="Counterparty",
            called_method="getCounterpartyContactPersons",
            method_properties={
                "Ref":ref
            }
        )
        return self._send_request(payload)

    def get_counterparty_datas(self, is_sender: bool = True):
        """
        Отримує інформацію про контрагента і його контактів.

        :return: Повертає ізібрану інформацію про відповідального контерагента.
        """
        senders_counterpartys_list = self.get_counterpartys_list(is_sender)
        if len(senders_counterpartys_list)>0:
            select_sender = senders_counterpartys_list[0]
            sender_ref = select_sender["Ref"]
            sender_contacts = self.get_counterparty_contacts(sender_ref)
            if len(sender_contacts)>0:
                select_sender_contact = sender_contacts[0]
                select_sender_contact["CounterpartyRef"] = sender_ref
                return select_sender_contact
        
        return None
    
    def create_invoice(self, sender_ref: str, recipient_ref: str, city_sender_ref: str, city_recipient_ref: str,
                       sender_warehouse_ref: str, recipient_warehouse_ref: str,
                       cost: float, weight: float, volume_general: float,
                       description: str, sender_phone: str, recipient_phone: str, 
                       sender_contact_ref: str, recipient_contact_ref: str) -> Tuple[Optional[dict], int, str]:
        """
        Створює нову накладну для відправлення.
        
        :return: Повертає інформації про створену накладну.
        """
        payload = self._create_payload(
            model_name="InternetDocument",
            called_method="save",
            method_properties={
                "PayerType": "Recipient",
                "PaymentMethod": "Cash",
                "DateTime": datetime.now().strftime("%d.%m.%Y"),
                "CargoType": "Parcel",
                "VolumeGeneral": volume_general,
                "Weight": weight,
                "ServiceType": "WarehouseWarehouse",
                "SeatsAmount": "1",
                "Description": description,
                "Cost": cost,
                "CitySender": city_sender_ref,
                "CityRecipient": city_recipient_ref,
                "Sender": sender_ref,
                "Recipient": recipient_ref,
                "SenderAddress": sender_warehouse_ref,
                "RecipientAddress": recipient_warehouse_ref,
                "ContactSender": sender_contact_ref,
                "ContactRecipient": recipient_contact_ref,
                "SendersPhone": sender_phone,
                "RecipientsPhone": recipient_phone,
                "OptionsSeat" : [
                    {
                        "volumetricVolume":"1",
                        "volumetricWidth":"20",
                        "volumetricLength":"23",
                        "volumetricHeight":"10",
                        "weight":"1"
                    }
                ],
            }
        )
        return self._send_request(payload)

    def create_template_invoice(self, 
                                sender_contact_data:dict, 
                                recipient_ref:str, city_recipient_ref:str, recipient_warehouse_ref:str, recipient_phone:str, recipient_contact_ref:str ):
        
        response = self.create_invoice(
            sender_ref=sender_contact_data.get("CounterpartyRef", None),
            recipient_ref=recipient_ref,
            city_sender_ref=SENDER_CITY_REF,
            city_recipient_ref=city_recipient_ref,
            sender_warehouse_ref=SENDER_ADDRES_REF,
            recipient_warehouse_ref=recipient_warehouse_ref,

            cost=13320.0,
            weight=1.0,
            volume_general=0.25,
            description=INVOICE_DESC,
            
            sender_phone=sender_contact_data.get("Phones", None),
            recipient_phone=recipient_phone,
            sender_contact_ref=sender_contact_data.get("Ref", None),
            recipient_contact_ref=recipient_contact_ref
        )
        logging.info(f"Результат створення накладної: {response}")
        return response

    def create_invoice_handler(self, rec_first_name:str, rec_middle_name:str, rec_last_name:str, rec_phone:str, rec_city_ref:str, rec_address_ref:str):
        
        sender_contact_data = self.get_counterparty_datas(True)
        rec_counterparty = self.create_counterparty(first_name=rec_first_name, middle_name=rec_middle_name, last_name=rec_last_name, phone=rec_phone, is_sender=False)
    
        rec_counterparty_ref = rec_counterparty[0].get('Ref', None)
        rec_counterparty_contacts = rec_counterparty[0].get("ContactPerson", {}).get('data', [])
        rec_contact = rec_counterparty_contacts[0] if len(rec_counterparty_contacts)>0 else None
        rec_contact_ref = rec_contact.get('Ref', None)

        responce = self.create_template_invoice(
            sender_contact_data=sender_contact_data, recipient_ref=rec_counterparty_ref, 
            city_recipient_ref=rec_city_ref, recipient_warehouse_ref=rec_address_ref,
            recipient_phone=rec_phone, recipient_contact_ref=rec_contact_ref
        )

        return responce



    