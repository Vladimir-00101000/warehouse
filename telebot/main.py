import telebot
from telebot import types
import logging
import psycopg2
from time import sleep
from google_table import GoogleClient

from utils import get_config, get_exception

logging.basicConfig(level=logging.DEBUG)
logging.getLogger('urllib3').propagate = False
logger = logging.getLogger(__name__)


config = get_config('config.json')
bot = telebot.TeleBot(config.api_key)
try:
    init_connection = psycopg2.connect(
        host=config.postgres_host,
        user=config.postgres_user,
        password=config.postgres_password,
        database=config.postgres_db
    )
    init_connection.autocommit = True
    with init_connection.cursor() as init_cursor:
        init_cursor.execute(
            """CREATE TABLE IF NOT EXISTS products(
                id serial PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                count INT NOT NULL
            );"""
        )
except Exception:
    init_error = get_exception()
    logger.error(init_error)
else:
    init_connection.close()

product_name = None
product_count = 0


def select_table(name='IS NOT NULL', count='IS NOT NULL'):
    result = []
    if name != 'IS NOT NULL':
        name = f"= '{name}'"
    if count != 'IS NOT NULL':
        count = f"= {count}"
    try:
        connection = psycopg2.connect(
            host=config.postgres_host,
            user=config.postgres_user,
            password=config.postgres_password,
            database=config.postgres_db
        )
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT * FROM products
                WHERE name {name} AND count {count};
                """
            )
            result = sorted(cursor.fetchall(), key=lambda x: x[1])
    except Exception:
        error = get_exception()
        logger.error(error)
    else:
        connection.close()
    finally:
        return result


def insert_table(message, name, count):
    try:
        connection = psycopg2.connect(
            host=config.postgres_host,
            user=config.postgres_user,
            password=config.postgres_password,
            database=config.postgres_db
        )
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT * FROM products;
                """
            )
            result = cursor.fetchall()
        for product in result:
            if product[1] == name:
                msg = f'Товар "{name}" уже существует'
                logger.debug(msg=msg)
                bot.send_message(message.chat.id, msg)
                main(message)
                return
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                INSERT INTO products (name, count) VALUES
                ('{name}', {int(count)});
                """
            )
    except Exception:
        error = get_exception()
        logger.error(error)
    else:
        connection.close()


def update_table_count(name, count, sign):
    try:
        connection = psycopg2.connect(
            host=config.postgres_host,
            user=config.postgres_user,
            password=config.postgres_password,
            database=config.postgres_db
        )
        connection.autocommit = True
        with connection.cursor() as cursor:
            if sign == "=":
                cursor.execute(
                    f"""
                    UPDATE products
                    SET count = {count}
                    WHERE name = '{name}';
                    """
                )
            else:
                cursor.execute(
                    f"""
                    UPDATE products
                    SET count = count {sign} {count}
                    WHERE name = '{name}';
                    """
                )
    except Exception:
        error = get_exception()
        logger.error(error)
    else:
        connection.close()


def update_table_name(name, new_name):
    try:
        connection = psycopg2.connect(
            host=config.postgres_host,
            user=config.postgres_user,
            password=config.postgres_password,
            database=config.postgres_db
        )
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                UPDATE products
                SET name = '{new_name}'
                WHERE name = '{name}';
                """
            )
    except Exception:
        error = get_exception()
        logger.error(error)
    else:
        connection.close()


def delete_from(name):
    try:
        connection = psycopg2.connect(
            host=config.postgres_host,
            user=config.postgres_user,
            password=config.postgres_password,
            database=config.postgres_db
        )
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                DELETE FROM products
                WHERE name = '{name}';
                """
            )
    except Exception:
        error = get_exception()
        logger.error(error)
    else:
        connection.close()


@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(
        message.chat.id,
        f'Привет, {message.from_user.first_name} {message.from_user.last_name}!'
    )
    main(message)


@bot.message_handler(commands=['menu'])
def main(message):
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton('Каталог товаров',
                                      callback_data='catalog_prod')
    btn2 = types.InlineKeyboardButton('Создать товар',
                                      callback_data='cr_prod')
    btn3 = types.InlineKeyboardButton('Количество товаров',
                                      callback_data='cu_prod')
    btn4 = types.InlineKeyboardButton('Изменить информацию',
                                      callback_data='up_prod')
    btn5 = types.InlineKeyboardButton('Удалить товар',
                                      callback_data='del_prod')
    btn6 = types.InlineKeyboardButton('Собрать заказ',
                                      callback_data='up_go')
    btn7 = types.InlineKeyboardButton('Обновить GoogleTable',
                                      callback_data='up_GT')
    keyboard.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7)
    bot.send_message(
        message.chat.id,
        'Главное меню:',
        reply_markup=keyboard
    )


@bot.callback_query_handler(
    func=lambda call: call.data in config.code_buttons_list)
def handler(call):
    """

    Обработчик нажатия на кнопки главного меню

    """
    try:
        message = call.message
        products_list = select_table()
        if call.data == 'catalog_prod':
            if len(products_list) == 0:
                msg = 'База продуктов пуста\n'
                logger.debug(msg=msg)
                bot.send_message(message.chat.id, msg)
                main(message)
                return
            catalog_product(message)
        elif call.data == 'cr_prod':
            bot.send_message(
                message.chat.id,
                'Введите название товара'
            )
            bot.register_next_step_handler(message, create_product_name)
        elif call.data == 'cu_prod':
            if len(products_list) == 0:
                msg = 'База продуктов пуста\n'
                logger.debug(msg=msg)
                bot.send_message(message.chat.id, msg)
                main(message)
                return
            products_list = [
                f"{product[1].capitalize()} - {product[2]}" for
                product in products_list]
            bot.send_message(
                message.chat.id,
                f"{'\n'.join(products_list)}\n\nВведите название товара:"
            )
            bot.register_next_step_handler(message, count_product)
        elif call.data == 'up_prod':
            if len(products_list) == 0:
                msg = 'База продуктов пуста\nНечего изменять'
                logger.debug(msg=msg)
                bot.send_message(message.chat.id, msg)
                main(message)
                return
            products_list = [
                f"{product[1].capitalize()} - {product[2]}"
                for product in products_list]
            bot.send_message(
                message.chat.id,
                f"{'\n'.join(products_list)}\n\nВведите название товара:"
            )
            bot.register_next_step_handler(message, update_product_info)
        elif call.data == 'del_prod':
            if len(products_list) == 0:
                msg = 'База продуктов пуста\nНечего удалять'
                logger.debug(msg=msg)
                bot.send_message(message.chat.id, msg)
                main(message)
                return
            products_list = [
                f"{product[1].capitalize()} - {product[2]}"
                for product in products_list]
            bot.send_message(
                message.chat.id,
                f"{'\n'.join(products_list)}\n\nВведите название товара:"
            )
            bot.register_next_step_handler(message, delete_product)
        elif call.data == 'up_go':
            if len(products_list) == 0:
                msg = 'База продуктов пуста\nЗаказ собрать нельзя'
                logger.debug(msg=msg)
                bot.send_message(message.chat.id, msg)
                main(message)
                return
            collect_order(message)
        elif call.data == 'up_GT':
            info = select_table()
            google_client = GoogleClient(config)
            google_client.fill_google_table(info)
    except Exception:
        error = get_exception()
        logger.error(error)


def catalog_product(message):
    """

    Обработка нажатия на кнопку 'Каталог товаров'

    """
    products_list = [f"{product[1].capitalize()} - {product[2]}" for
                     product in select_table()]
    bot.send_message(message.chat.id,
                     f"Каталог товаров:\n\n{'\n'.join(products_list)}")
    main(message)


def create_product_name(message):
    """

    Обработка нажатия на кнопку 'Создать товар' (НАЗВАНИЕ ПРОДУКТА)

    """
    global product_name
    product_name = message.text.strip().lower()
    elem_from_db = select_table(name=product_name)
    if list(elem_from_db):
        msg = f'Товар "{product_name}" уже существует'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    bot.send_message(message.chat.id, 'Введите количество')
    bot.register_next_step_handler(message, create_product_count)


def create_product_count(message):
    """

    Обработка нажатия на кнопку 'Создать товар' (КОЛИЧЕСТВО ПРОДУКТА)

    """
    global product_count
    product_count = message.text.strip()
    if not product_count.isdigit():
        msg = f'Неправильный формат введенный данных - {product_count}'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    insert_table(message, name=product_name, count=product_count)
    if isinstance(product_name, str):
        bot.send_message(message.chat.id,
                         f"Товар успешно добавлен в базу!\n{product_name.capitalize()} - {product_count}")
    main(message)


def count_product(message):
    """

    Обработка нажатия на кнопку 'Количество товаров'

    """
    global product_name
    product_name = message.text.strip().lower()
    elem_from_db = select_table(name=product_name)
    if not elem_from_db:
        msg = f'Товар "{product_name}" не найден в базе'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    bot.send_message(
        message.chat.id,
        f'Количество товара "{product_name.capitalize()}" - {elem_from_db[0][2]}'
    )
    main(message)


def update_product_info(message):
    """

    Обработка нажатия на кнопку 'Изменить информацию о товаре'

    """
    global product_name
    product_name = message.text.strip().lower()
    elem_from_db = select_table(name=product_name)
    if not elem_from_db:
        msg = f'Товара "{product_name}" не существует в базе'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton('Увеличить количество',
                                      callback_data='up_count')
    btn2 = types.InlineKeyboardButton('Уменьшить количество',
                                      callback_data='down_count')
    btn3 = types.InlineKeyboardButton('Изменить количество',
                                      callback_data='update_count')
    btn4 = types.InlineKeyboardButton('Изменить название',
                                      callback_data='update_name')
    keyboard.add(btn1, btn2, btn3, btn4)
    bot.send_message(
        message.chat.id,
        f'{product_name.capitalize()} - {elem_from_db[0][2]}:',
        reply_markup=keyboard
    )


@bot.callback_query_handler(
    func=lambda call: call.data in config.code_changes_button_list)
def handler_changes_info(call):
    """

    Обработчик нажатия на кнопки главного меню

    """
    try:
        message = call.message
        if call.data == 'up_count':
            bot.send_message(
                message.chat.id,
                'Введите число на которое надо увеличить количество:'
            )
            bot.register_next_step_handler(message, up_count)
        elif call.data == 'down_count':
            bot.send_message(
                message.chat.id,
                'Введите число на которое надо уменьшить количество:'
            )
            bot.register_next_step_handler(message, down_count)
        elif call.data == 'update_count':
            bot.send_message(
                message.chat.id,
                'Введите новое количество товаров:'
            )
            bot.register_next_step_handler(message, update_count)
        elif call.data == 'update_name':
            bot.send_message(
                message.chat.id,
                'Введите новое название товара:'
            )
            bot.register_next_step_handler(message, update_name)
    except Exception:
        error = get_exception()
        logger.error(error)


def up_count(message):
    """

    Обработка нажатия на кнопку 'Изменить количество товаров' (УВЕЛИЧЕНИЕ КОЛИЧЕСТВА ТОВАРА)

    """
    global product_count
    global product_count
    product_count = message.text.strip()
    if not product_count.isdigit():
        msg = f'Неправильный формат введенный данных: {product_count}'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    product_count = int(product_count)
    update_table_count(name=product_name, count=product_count, sign='+')
    elem_from_db = select_table(name=product_name)
    if isinstance(product_name, str):
        bot.send_message(
            message.chat.id,
            f'Количество товаров успешно изменено!\n{product_name.capitalize()} - {elem_from_db[0][2]}')
    main(message)


def down_count(message):
    """

    Обработка нажатия на кнопку 'Изменить количество товаров' (УМЕНЬШЕНИЕ КОЛИЧЕСТВА ТОВАРА)

    """
    global product_count
    global product_name
    product_count = message.text.strip()
    if not product_count.isdigit():
        msg = f'Неправильный формат введенный данных: {product_count}'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    product_count = int(product_count)
    update_table_count(name=product_name, count=product_count, sign='-')
    elem_from_db = select_table(name=product_name)
    if isinstance(product_name, str):
        bot.send_message(
            message.chat.id,
            f'Количество товаров успешно изменено!\n{product_name.capitalize()} - {elem_from_db[0][2]}')
    main(message)


def update_count(message):
    """

    Обработка нажатия на кнопку 'Изменить количество товаров' (ИЗМЕНЕНИЕ КОЛИЧЕСТВА ТОВАРА)

    """
    global product_name, product_count
    product_count = message.text.strip()
    if not product_count.isdigit():
        msg = f'Неправильный формат введенный данных: {product_count}'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    update_table_count(name=product_name, count=product_count, sign="=")
    if isinstance(product_name, str):
        bot.send_message(
            message.chat.id,
            f'Информация успешно изменена!\n{product_name.capitalize()} - {product_count}')
    main(message)


def update_name(message):
    """

    Обработка нажатия на кнопку 'Изменить количество товаров' (ИЗМЕНЕНИЕ НАЗВАНИЯ ТОВАРА)

    """
    global product_name
    new_product_name = message.text.strip().lower()
    update_table_name(name=product_name, new_name=new_product_name)
    elem_from_db = select_table(name=new_product_name)
    logger.debug(msg=elem_from_db)
    logger.debug(msg=elem_from_db[0])
    bot.send_message(
        message.chat.id,
        f"Название успешно изменено!\n{elem_from_db[0][1].capitalize()} - {elem_from_db[0][2]}"
    )
    main(message)


def delete_product(message):
    """

    Обработка нажатия на кнопку 'Удалить товар'

    """
    global product_name
    product_name = message.text.strip().lower()
    elem_from_db = select_table(name=product_name)
    if not elem_from_db:
        msg = f'Товара "{product_name}" не существует в базе'
        logger.debug(msg=msg)
        bot.send_message(message.chat.id, msg)
        main(message)
        return
    delete_from(name=product_name)
    bot.send_message(message.chat.id, 'Товар успешно удален!')
    main(message)


class Order:
    order_id = None
    fio = None
    products = None
    delivery = None

    def __init__(self, order):
        self.order_id = order.get('order_id')
        self.fio = order.get('fio')
        products_list = []
        for product in order.get('products').strip().lower().split('+'):
            count = '1'
            prod = product.strip().split('_')
            name = prod[0]
            if len(prod) == 2:
                count = product.strip().split('_')[1]

            products_list.append({'name': name, 'count': count})
        self.products = products_list
        self.delivery = order.get('delivery')


def create_order_text(order):
    text = (f"Новый заказ № {order.order_id}\n"
            f"ФИО: {order.fio}\n"
            f"Доставка: {order.delivery}\n")
    for prod in order.products:
        name, count = prod.values()
        text += f"{name.capitalize()} - {count}\n"
    return text


def checking_ability_order(order):
    for product in order.products:
        elem_from_db = select_table(name=product['name'])
        if not elem_from_db:
            text = (f'Невозможно собрать заказ № {order.order_id}\n'
                    f'Товара "{product['name']}" не существует в базе')
            logger.debug(msg=text)
            return text
        if not product['count'].isdigit():
            text = (f'Невозможно собрать заказ № {order.order_id}\n'
                    f'Неправильный формат введенный данных: {product['count']}')
            logger.debug(msg=text)
            return text
        if int(elem_from_db[0][2]) < int(product['count']):
            text = (f'Невозможно собрать заказ № {order.order_id}\n'
                    f'Запрашиваемое количество товара "{product['name']}"'
                    f'-{product['count']} превышает доступное\n'
                    f'{elem_from_db[0][1]} -'
                    f' {elem_from_db[0][2]}')
            logger.debug(msg=text)
            return text
    return None


def collect_order(message):
    """

    Обработка нажатия на кнопку 'Собрать заказ'

    """
    google_client = GoogleClient(config)
    google_client.get_info_from_google_table()
    if not (google_client.response_data or google_client.response_data_cdek):
        msg = "Новых заказов нет!"
        logger.debug(msg=msg)
        bot.send_message(config.order_chat_id, msg)
        main(message)
        return

    orders_list = [Order(order) for order in google_client.response_data]
    for i, order in enumerate(orders_list):
        if (err_text := checking_ability_order(order)) is None:
            for product in order.products:
                update_table_count(name=product['name'].strip(),
                                   count=int(product['count'].strip()),
                                   sign='-')
                sleep(0.3)
            text = create_order_text(order)
            bot.send_message(config.order_chat_id, text)
            sleep(3.1)
        else:
            for tag in google_client.response_tags:
                if ("order_id" in tag and
                        tag["order_id"] == order.order_id):
                    tag["status"] = "НЕ собирается"
            bot.send_message(message.chat.id, err_text)
            sleep(3.1)
    google_client.put_tracking_data()

    orders_list_cdek = [Order(order)
                        for order in google_client.response_data_cdek]
    for i, order in enumerate(orders_list_cdek):
        if (err_text := checking_ability_order(order)) is None:
            for product in order.products:
                update_table_count(name=product['name'].strip(),
                                   count=int(product['count'].strip()),
                                   sign='-')
                sleep(0.3)
            text = create_order_text(order)
            bot.send_message(config.order_chat_id, text)
            sleep(3.1)
        else:
            for tag in google_client.response_tags_cdek:
                if ("order_id" in tag and
                        tag["order_id"] == order.order_id):
                    tag["status"] = "НЕ собирается"
            bot.send_message(message.chat.id, err_text)
            sleep(3.1)
    google_client.put_tracking_data_cdek()

    bot.send_message(message.chat.id, "Информация отправлена!")
    main(message)


bot.polling(none_stop=True)
