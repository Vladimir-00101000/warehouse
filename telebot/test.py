from google_table import GoogleClient

from utils import get_config

config = get_config('telebot/config.json')
google_client = GoogleClient(config)
google_client.fill_google_table([['wfw'], ['gjhb']])
info_from_GT = google_client.get_info_from_google_table()
google_client.put_tracking_data_cdek()
print(info_from_GT)