class BotConfig:
    """Конфигурационный файл бота """

    def __init__(self, config):
        self.api_key = config.get("SECRET_KEY")
        self.postgres_host = config.get("POSTGRES_HOST")
        self.code_buttons_list = config.get("LIST_OF_MENU_BUTTON_CODES")
        self.code_changes_button_list = config.get("LIST_OF_INFORMATION_CHANGE_BUTTON_CODES")
        self.order_chat_id = config.get("ORDER_CHAT_ID")
        self.sample_range_name = config.get("SAMPLE_RANGE_NAME")
        self.sample_range_name_warehouse = config.get("SAMPLE_RANGE_NAME_WAREHOUSE")
        self.sample_spreadsheet_id = config.get("SAMPLE_SPREADSHEET_ID")
        self.sample_range_name_cdek = config.get("SAMPLE_RANGE_NAME_CDEK")
        self.sample_spreadsheet_id_cdek = config.get("SAMPLE_SPREADSHEET_ID_CDEK")
        self.postgres_user = config.get("POSTGRES_USER")
        self.postgres_password = config.get("POSTGRES_PASSWORD")
        self.postgres_db = config.get("POSTGRES_DB")
