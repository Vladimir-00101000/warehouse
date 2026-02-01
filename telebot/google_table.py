from google.oauth2 import service_account
from googleapiclient.discovery import build
import os
from a1range import A1Range
from datetime import datetime, timedelta


def get_service_sacc():
    scopes = ['https://www.googleapis.com/auth/spreadsheets']
    base_dir = os.path.dirname(os.path.abspath(__file__))
    service_account_service = os.path.join(base_dir, 'credentials.json')
    credentials = service_account.Credentials.from_service_account_file(
        service_account_service, scopes=scopes)
    return build('sheets', 'v4', credentials=credentials)


def get_delivery(row):
    if (len(row) >= 10) and ((('курьер б' in row[9] or 'Курьер б' in row[9] or
                               'Курьер Б' in row[9] or 'курьер Б' in row[9]) and
                              not ('почта' in row[9] or 'Почта' in row[9])) or
                             ('боксбери' in row[9] or 'Боксбери' in row[9])):
        return 'BOX'
    elif (len(row) >= 10) and (
                (('курьер' in row[9] or 'Курьер' in row[9]) and not (
                            'почта' in row[9] or 'Почта' in row[9])) or (
                        'дпд' in row[9] or 'Дпд' in row[9])):
        return 'DPD'
    elif (len(row) >= 10) and (
                    'почта' in row[9] or 'Почта' in row[9]):
        return 'POCH'
    return None


def get_delivery_cdek(row):
    if (len(row) >= 8) and ('курьер' in row[7] or 'СДЭК' in row[7]):
        return 'CDEK'
    return None


class GoogleClient:
    """Клиент для взаимодействия со spectrumdata api"""

    data = None
    response_data = None
    response_tags = None
    response_data_cdek = None
    response_tags_cdek = None
    start = -1
    end = -1
    start_cdek = -1
    end_cdek = -1
    borders = None
    borders_cdek = None
    service = None
    sample_spreadsheet_id = None
    sample_range_name = None
    sample_range_name_warehouse = None

    def __init__(self, cfg):
        self.service = get_service_sacc()
        self.sample_spreadsheet_id = cfg.sample_spreadsheet_id
        self.sample_range_name = cfg.sample_range_name
        self.sample_spreadsheet_id_cdek = cfg.sample_spreadsheet_id_cdek
        self.sample_range_name_cdek = cfg.sample_range_name_cdek
        self.sample_range_name_warehouse = cfg.sample_range_name_warehouse

    def fill_google_table(self, products_info):
        data = [['Наименование товара',	'Количество', '', 'Время обновления :',
                 str(datetime.today() + timedelta(hours=3))[:19]]]
        for product_info in products_info:
            data.append([product_info[1], product_info[2]])
        range_box = A1Range.create_a1range_from_list(
            self.sample_range_name_warehouse, 1, 1, data
        ).format()
        array = {'values': data}
        response = self.service.spreadsheets().values().update(
            spreadsheetId=self.sample_spreadsheet_id,
            range=range_box,
            valueInputOption='USER_ENTERED',
            body=array
        ).execute()

    def get_info_from_google_table(self):
        self.get_borders()
        self.get_borders_cdek()
        self.get_orders()
        self.get_orders_cdek()

    def get_orders(self):
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.sample_spreadsheet_id,
            range=self.borders
        ).execute()
        data = result['values']
        self.response_tags = []
        self.response_data = []
        for i, row in enumerate(data):
            if (((len(row) >= 14 and row[13] != 'Собирается') or len(row) < 14)
                    and len(row) >= 10 and row[0] and row[2] and row[5] and
                    row[9]) and ((delivery := get_delivery(row)) is not None):
                self.response_data.append(
                    {
                        "order_id": row[0],
                        "fio": row[2],
                        "products": row[5],
                        "delivery": delivery
                    }
                )
                self.response_tags.append({"status": 'Собирается',
                                           "order_id": row[0]})
            elif len(row) >= 14:
                self.response_tags.append({"status": row[13],
                                           "order_id": row[0]})
            else:
                self.response_tags.append({"status": ""})

    def get_orders_cdek(self):
        result_cdek = self.service.spreadsheets().values().get(
            spreadsheetId=self.sample_spreadsheet_id_cdek,
            range=self.borders_cdek
        ).execute()
        data_cdek = result_cdek['values']
        self.response_tags_cdek = []
        self.response_data_cdek = []
        for i, row in enumerate(data_cdek):
            if ((((len(row) >= 13 and row[12] != 'Собирается') or len(row) < 13)
                    and len(row) >= 8 and row[0] and row[2] and row[5] and
                    row[7]) and ((delivery_cdek := get_delivery_cdek(row)) is not None)):
                self.response_data_cdek.append(
                    {
                        "order_id": row[0],
                        "fio": row[2],
                        "products": row[5],
                        "delivery": delivery_cdek
                    }
                )
                self.response_tags_cdek.append({"status": 'Собирается',
                                                "order_id": row[0]})
            elif len(row) >= 13:
                self.response_tags_cdek.append({"status": row[12],
                                                "order_id": row[0]})
            else:
                self.response_tags_cdek.append({"status": ""})

    def get_borders(self):
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.sample_spreadsheet_id,
            range=self.sample_range_name
        ).execute()
        data = result['values']
        self.end = len(data)
        for i, row in enumerate(data[::-1]):
            if len(row) >= 13 and 'конец дня' in row[12]:
                self.start = self.end - i + 1
        if self.start == -1 or self.end == -1:
            self.borders = f"'Заказы по регионам'!A{1}:N{1}"
        else:
            self.borders = f"'Заказы по регионам'!A{self.start}:N{self.end}"

    def get_borders_cdek(self):
        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.sample_spreadsheet_id_cdek,
            range=self.sample_range_name_cdek
        ).execute()
        data_cdek = result['values']
        self.end_cdek = len(data_cdek)
        for i, row in enumerate(data_cdek[::-1]):
            if len(row) >= 12 and 'конец дня' in row[11]:
                self.start_cdek = self.end_cdek - i + 1
        if self.start_cdek == -1 or self.end_cdek == -1:
            self.borders_cdek = f"'Заказы по регионам CDEK'!A{1}:N{1}"
        else:
            self.borders_cdek = f"'Заказы по регионам CDEK'!A{self.start_cdek}:N{self.end_cdek}"

    def put_tracking_data(self):
        res_tags = []
        for tag in self.response_tags:
            res_tags.append([tag["status"]])
        self.service = get_service_sacc()
        range_box = A1Range.create_a1range_from_list(
            self.sample_range_name, self.start, 14, res_tags
        ).format()
        array = {'values': res_tags}
        response = self.service.spreadsheets().values().update(
            spreadsheetId=self.sample_spreadsheet_id,
            range=range_box,
            valueInputOption='USER_ENTERED',
            body=array
        ).execute()

    def put_tracking_data_cdek(self):
        res_tags = []
        for tag in self.response_tags_cdek:
            res_tags.append([tag["status"]])
        self.service = get_service_sacc()
        range_box = A1Range.create_a1range_from_list(
            self.sample_range_name_cdek, self.start_cdek, 13, res_tags
        ).format()
        array = {'values': res_tags}
        response = self.service.spreadsheets().values().update(
            spreadsheetId=self.sample_spreadsheet_id_cdek,
            range=range_box,
            valueInputOption='USER_ENTERED',
            body=array
        ).execute()
