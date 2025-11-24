from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import asyncio
import concurrent.futures
import os
import sys
from database import init_db, get_draws_count, get_moscow_time, add_user, get_users_count, get_last_draws
from parser import SimpleParser
from model import rapido_model
import logging

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Токен из переменных окружения (безопасно!)
BOT_TOKEN = os.environ.get('BOT_TOKEN', 'ВАШ_ТОКЕН_ЗДЕСЬ')

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    # Добавляем пользователя
    add_user(user.id, user.username, user.first_name, user.last_name)
    
    # Создаем кнопки
    keyboard = [
        [InlineKeyboardButton("🔄 Обновить данные", callback_data="update_data")],
        [InlineKeyboardButton("🧠 Обучить модель", callback_data="train_model")],
        [InlineKeyboardButton("🎯 Сгенерировать прогноз", callback_data="generate_predictions")],
        [InlineKeyboardButton("📊 Статистика", callback_data="show_stats")],
        [InlineKeyboardButton("📋 Последние тиражи", callback_data="show_last_draws")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_html(
        f"👋 Привет, {user.mention_html()}!\n"
        f"🤖 Я - умный бот для анализа Rapido\n"
        f"⏰ Время: {get_moscow_time().strftime('%H:%M:%S')}\n"
        f"📊 Тиражей: {get_draws_count()}\n"
        f"👥 Пользователей: {get_users_count()}\n\n"
        f"Выберите действие:",
        reply_markup=reply_markup
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "update_data":
        await update_data(query)
    elif query.data == "train_model":
        await train_model(query)
    elif query.data == "generate_predictions":
        await generate_predictions(query)
    elif query.data == "show_stats":
        await show_stats(query)
    elif query.data == "show_last_draws":
        await show_last_draws(query)

async def update_data(query):
    await query.edit_message_text("🔄 Обновляю данные... (~10 секунд)")
    
    try:
        # Запускаем парсинг в отдельном потоке
        def run_parser():
            parser = SimpleParser()
            try:
                return parser.update_database()
            finally:
                parser.close()
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_parser)
            saved_count = future.result(timeout=30)
        
        await query.edit_message_text(
            f"✅ Данные обновлены!\n"
            f"💾 Сохранено тиражей: {saved_count}\n"
            f"📊 Всего в базе: {get_draws_count()}\n"
            f"⏰ Время: {get_moscow_time().strftime('%H:%M:%S')}"
        )
        
    except Exception as e:
        await query.edit_message_text(f"❌ Ошибка: {str(e)}")

async def train_model(query):
    await query.edit_message_text("🧠 Обучаю модель...")
    
    try:
        success = rapido_model.train()
        
        if success:
            await query.edit_message_text(
                f"✅ Модель обучена!\n"
                f"🔥 Горячих чисел: {len(rapido_model.hot_numbers)}\n"
                f"❄️ Холодных чисел: {len(rapido_model.cold_numbers)}\n"
                f"⏰ Время: {get_moscow_time().strftime('%H:%M:%S')}"
            )
        else:
            await query.edit_message_text("❌ Не удалось обучить модель")
            
    except Exception as e:
        await query.edit_message_text(f"❌ Ошибка: {str(e)}")

async def generate_predictions(query):
    await query.edit_message_text("🎯 Генерирую прогнозы...")
    
    try:
        if not rapido_model.is_trained:
            await query.edit_message_text(
                "⚠️ Сначала обучите модель!\n"
                "Нажмите кнопку '🧠 Обучить модель'"
            )
            return
        
        predictions = rapido_model.generate_predictions(10)
        
        if not predictions:
            await query.edit_message_text("❌ Не удалось сгенерировать прогнозы")
            return
        
        message = "🔮 *ТОП-10 ПРОГНОЗОВ:*\n\n"
        
        for pred in predictions:
            nums = ' '.join(f'{n:2d}' for n in pred['main_numbers'])
            message += (
                f"*#{pred['id']:2d}:* `{nums}` + {pred['add_number']}\n"
                f"   Уверенность: {pred['confidence']}% | Горячих: {pred['hot_count']}\n\n"
            )
        
        message += f"⏰ {get_moscow_time().strftime('%H:%M:%S')}"
        
        await query.edit_message_text(message, parse_mode='Markdown')
        
    except Exception as e:
        await query.edit_message_text(f"❌ Ошибка: {str(e)}")

async def show_stats(query):
    try:
        message = (
            f"📊 *СТАТИСТИКА СИСТЕМЫ:*\n\n"
            f"🎯 Тиражей в базе: {get_draws_count()}\n"
            f"👥 Пользователей: {get_users_count()}\n"
            f"🧠 Модель: {'✅ Обучена' if rapido_model.is_trained else '❌ Не обучена'}\n"
        )
        
        if rapido_model.is_trained:
            message += (
                f"🔥 Горячих чисел: {len(rapido_model.hot_numbers)}\n"
                f"❄️ Холодных чисел: {len(rapido_model.cold_numbers)}\n"
            )
        
        message += f"\n⏰ {get_moscow_time().strftime('%H:%M:%S')}"
        
        await query.edit_message_text(message, parse_mode='Markdown')
        
    except Exception as e:
        await query.edit_message_text(f"❌ Ошибка: {str(e)}")

async def show_last_draws(query):
    try:
        draws = get_last_draws(5)
        
        if draws.empty:
            await query.edit_message_text("📭 В базе нет тиражей")
            return
        
        message = "📋 *ПОСЛЕДНИЕ ТИРАЖИ:*\n\n"
        
        for _, draw in draws.iterrows():
            message += (
                f"*Тираж №{draw['draw_number']}*\n"
                f"📅 {draw['draw_date']}\n"
                f"🔢 {draw['numbers']} + {draw['additional_number']}\n\n"
            )
        
        await query.edit_message_text(message, parse_mode='Markdown')
        
    except Exception as e:
        await query.edit_message_text(f"❌ Ошибка: {str(e)}")

def main():
    # Инициализируем базу
    init_db()
    
    # Проверяем токен
    if BOT_TOKEN == "ВАШ_ТОКЕН_ЗДЕСЬ":
        print("❌ ОШИБКА: Не установлен BOT_TOKEN")
        print("📝 Инструкция:")
        print("1. Создайте бота через @BotFather")
        print("2. Получите токен")
        print("3. В Heroku добавьте переменную BOT_TOKEN с вашим токеном")
        return
    
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler))
    
    # Запускаем бота
    print("=" * 50)
    print("🤖 RAPIDO BOT ЗАПУЩЕН В ОБЛАКЕ!")
    print(f"⏰ Время: {get_moscow_time().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📊 Тиражей: {get_draws_count()}")
    print("📍 Хостинг: Heroku")
    print("=" * 50)
    
    application.run_polling()

if __name__ == "__main__":
    main()
