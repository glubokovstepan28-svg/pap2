print("=" * 50)
print("🚀 БОТ ДЛЯ РАСПИСАНИЯ ОКЭИ")
print("=" * 50)

import sys
import time

# Проверяем библиотеки
try:
    import requests
    from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
    from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
    import re
    from datetime import datetime
    print("✅ Все библиотеки установлены!")
except ImportError as e:
    print(f"❌ Ошибка: {e}")
    input("Нажмите Enter для выхода...")
    sys.exit()

# 🔑 ВАШ ТОКЕН БОТА
BOT_TOKEN = "7766978761:AAHR5XOnp8-RCJ3NiEPpvHRN9orvCJ1Vbkk"

class ScheduleParser:
    def __init__(self):
        self.url = "https://oksei.ru/studentu/raspisanie_uchebnykh_zanyatij?group=2%D0%B01"
        self.days_mapping = {
            0: 'Понедельник', 1: 'Вторник', 2: 'Среда',
            3: 'Четверг', 4: 'Пятница', 5: 'Суббота', 6: 'Воскресенье'
        }
        # Расписание звонков
        self.bells_schedule = {
            'Понедельник': {
                1: ('8:30', '10:00'),
                2: ('10:10', '11:40'),
                3: ('12:00', '13:30'),
                4: ('13:45', '15:55'),
                5: ('16:05', '17:35'),
                6: ('17:40', '19:10')
            },
            'Будни': {
                1: ('8:30', '10:00'),
                2: ('10:10', '11:40'),
                3: ('12:00', '13:30'),
                4: ('14:00', '15:30'),
                5: ('15:40', '17:10'),
                6: ('17:15', '18:45')
            }
        }
    
    def get_today_time_range(self):
        """Получает время начала первой и окончания последней пары на сегодня"""
        try:
            response = requests.get(self.url, timeout=15, verify=False)
            response.encoding = 'utf-8'
            
            if response.status_code == 200:
                return self.parse_today_time_range(response.text)
            else:
                return f"❌ Ошибка доступа: {response.status_code}"
                
        except Exception as e:
            return f"❌ Ошибка: {str(e)}"
    
    def get_week_time_ranges(self):
        """Получает время начала и окончания пар на всю неделю"""
        try:
            response = requests.get(self.url, timeout=15, verify=False)
            response.encoding = 'utf-8'
            
            if response.status_code == 200:
                return self.parse_week_time_ranges(response.text)
            else:
                return f"❌ Ошибка доступа: {response.status_code}"
                
        except Exception as e:
            return f"❌ Ошибка: {str(e)}"
    
    def parse_today_time_range(self, html_content):
        """Парсит время начала и окончания на сегодня"""
        try:
            today_weekday = datetime.now().weekday()
            today_russian = self.days_mapping[today_weekday]
            
            if today_weekday == 6:
                return "🎉 Сегодня воскресенье - выходной!"
            
            today_date = datetime.now().strftime("%d.%m.%Y")
            
            # Ищем таблицу
            table_match = re.search(r'<table[^>]*>(.*?)</table>', html_content, re.DOTALL)
            if not table_match:
                return "❌ Таблица не найдена"
            
            table_content = table_match.group(1)
            rows = re.findall(r'<tr[^>]*>(.*?)</tr>', table_content, re.DOTALL)
            
            for row in rows[1:]:  # Пропускаем заголовок
                cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.DOTALL)
                
                if len(cells) >= 2:
                    day = self.clean_html(cells[0])
                    
                    if day.lower() == today_russian.lower():
                        subjects_html = cells[1]
                        pairs = self.extract_pair_numbers(subjects_html)
                        
                        if pairs:
                            first_pair = min(pairs)
                            last_pair = max(pairs)
                            
                            # Получаем время для пар
                            if today_russian == 'Понедельник':
                                start_time, _ = self.bells_schedule['Понедельник'][first_pair]
                                _, end_time = self.bells_schedule['Понедельник'][last_pair]
                            else:
                                start_time, _ = self.bells_schedule['Будни'][first_pair]
                                _, end_time = self.bells_schedule['Будни'][last_pair]
                            
                            return (f"⏰ СЕГОДНЯ ({today_date})\n"
                                   f"📅 {today_russian}\n"
                                   f"════════════════\n\n"
                                   f"🟢 Начало: {start_time}\n"
                                   f"🔴 Конец: {end_time}\n\n"
                                   f"📊 Пар сегодня: {len(pairs)}\n"
                                   f"🕐 Обновлено: {datetime.now().strftime('%H:%M')}")
                        else:
                            return f"🎉 Сегодня ({today_russian}) нет занятий!"
            
            return f"🎉 Сегодня ({today_russian}) нет занятий!"
            
        except Exception as e:
            return f"❌ Ошибка: {str(e)}"
    
    def parse_week_time_ranges(self, html_content):
        """Парсит время начала и окончания на всю неделю"""
        try:
            # Ищем таблицу
            table_match = re.search(r'<table[^>]*>(.*?)</table>', html_content, re.DOTALL)
            if not table_match:
                return "❌ Таблица не найдена"
            
            table_content = table_match.group(1)
            rows = re.findall(r'<tr[^>]*>(.*?)</tr>', table_content, re.DOTALL)
            
            schedule_text = "⏰ ВРЕМЯ ЗАНЯТИЙ НА НЕДЕЛЮ\n══════════════════════\n\n"
            
            for row in rows[1:]:  # Пропускаем заголовок
                cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.DOTALL)
                
                if len(cells) >= 2:
                    day = self.clean_html(cells[0])
                    subjects_html = cells[1]
                    
                    pairs = self.extract_pair_numbers(subjects_html)
                    
                    if pairs:
                        first_pair = min(pairs)
                        last_pair = max(pairs)
                        
                        # Определяем расписание для дня
                        if day.lower() == 'понедельник':
                            start_time, _ = self.bells_schedule['Понедельник'][first_pair]
                            _, end_time = self.bells_schedule['Понедельник'][last_pair]
                        else:
                            start_time, _ = self.bells_schedule['Будни'][first_pair]
                            _, end_time = self.bells_schedule['Будни'][last_pair]
                        
                        schedule_text += f"📅 {day.upper()}\n"
                        schedule_text += f"🟢 {start_time} - 🔴 {end_time}\n"
                        schedule_text += f"📊 Пар: {len(pairs)}\n"
                        schedule_text += "────────────────\n"
                    else:
                        schedule_text += f"📅 {day.upper()}\n"
                        schedule_text += "🎉 Нет занятий\n"
                        schedule_text += "────────────────\n"
            
            schedule_text += f"\n🕐 Обновлено: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
            return schedule_text
            
        except Exception as e:
            return f"❌ Ошибка парсинга: {str(e)}"
    
    def extract_pair_numbers(self, html_content):
        """Извлекает номера пар из HTML"""
        try:
            # Очищаем HTML теги
            clean_text = self.clean_html(html_content)
            
            # Ищем номера пар (формат "1.", "2.", и т.д.)
            pairs = re.findall(r'(\d+)\.', clean_text)
            
            # Преобразуем в числа и убираем дубликаты
            pair_numbers = list(set(int(pair) for pair in pairs))
            
            return pair_numbers
            
        except Exception as e:
            return []
    
    def clean_html(self, text):
        """Очищает HTML теги и сущности"""
        # Удаляем HTML теги
        text = re.sub(r'<[^>]+>', '', text)
        # Заменяем HTML сущности
        text = text.replace('&nbsp;', ' ').replace('&amp;', '&')
        # Убираем лишние пробелы и переносы
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

def get_main_keyboard():
    """Клавиатура с подсказкой под сообщением"""
    keyboard = [
        [KeyboardButton("⏰ Сегодня"), KeyboardButton("📅 Неделя")],
        [KeyboardButton("🔔 Звонки"), KeyboardButton("🆘 Помощь")]
    ]
    return ReplyKeyboardMarkup(
        keyboard, 
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )

parser = ScheduleParser()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    keyboard = get_main_keyboard()
    
    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        "Я показываю время начала и окончания занятий.\n\n"
        "📋 Используй кнопки ниже:\n"
        "⏰ Сегодня - Во сколько начинаем и заканчиваем\n"
        "📅 Неделя - Расписание на неделю\n"
        "🔔 Звонки - Полное расписание звонков\n\n"
        "⚡ Данные с официального сайта ОКЭИ",
        reply_markup=keyboard
    )

async def week_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды недели"""
    await update.message.reply_text("⏳ Загружаю время занятий на неделю...")
    
    schedule_data = parser.get_week_time_ranges()
    await update.message.reply_text(schedule_data, reply_markup=get_main_keyboard())

async def today_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды сегодня"""
    await update.message.reply_text("⏳ Загружаю время на сегодня...")
    
    schedule_data = parser.get_today_time_range()
    await update.message.reply_text(schedule_data, reply_markup=get_main_keyboard())

async def bells_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик кнопки звонков"""
    bells_schedule = """
🔔 РАСПИСАНИЕ ЗВОНКОВ ОКЭИ

📅 ПОНЕДЕЛЬНИК:
1 пара: 8:30 - 10:00
2 пара: 10:10 - 11:40  
3 пара: 12:00 - 13:30
4 пара: 13:45 - 15:55
5 пара: 16:05 - 17:35
6 пара: 17:40 - 19:10

📅 ОСТАЛЬНЫЕ ДНИ:
1 пара: 8:30 - 10:00
2 пара: 10:10 - 11:40  
3 пара: 12:00 - 13:30
4 пара: 14:00 - 15:30
5 пара: 15:40 - 17:10
6 пара: 17:15 - 18:45
    """
    await update.message.reply_text(bells_schedule, reply_markup=get_main_keyboard())

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """
📖 **ПОМОЩЬ:**

⏰ Сегодня - Во сколько начинаем и заканчиваем сегодня
📅 Неделя - Время занятий на всю неделю
🔔 Звонки - Полное расписание всех пар

ℹ️ Показываю только время начала первой пары и окончания последней
Группа: 2а1 ОКЭИ
    """
    await update.message.reply_text(help_text, reply_markup=get_main_keyboard())

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений (кнопок)"""
    text = update.message.text
    
    if text == "⏰ Сегодня":
        await today_command(update, context)
    elif text == "📅 Неделя":
        await week_command(update, context)
    elif text == "🔔 Звонки":
        await bells_command(update, context)
    elif text == "🆘 Помощь":
        await help_command(update, context)
    else:
        await update.message.reply_text(
            "Используйте кнопки ниже:\n"
            "⏰ Сегодня - время на сегодня\n"
            "📅 Неделя - на всю неделю",
            reply_markup=get_main_keyboard()
        )

def main():
    """Основная функция"""
    try:
        print("🔄 Запускаю бота...")
        time.sleep(1)
        
        application = Application.builder().token(BOT_TOKEN).build()
        
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("week", week_command))
        application.add_handler(CommandHandler("today", today_command))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        
        print("✅ Бот успешно запущен!")
        print("📱 Напишите боту в Telegram команду /start")
        print("⏹️ Для остановки нажмите Ctrl+C")
        print("-" * 50)
        
        application.run_polling()
        
    except Exception as e:
        print(f"❌ Ошибка при запуске: {e}")
        input("Нажмите Enter для выхода...")

if __name__ == "__main__":
    main()