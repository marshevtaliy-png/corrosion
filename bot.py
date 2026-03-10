import telebot
import joblib
import pandas as pd
import numpy as np
from telebot import types
import time
import os

# ТВОЙ ТОКЕН (уже вставлен)
TOKEN = '8297819856:AAEl5izaeogag_JRDtnzUP8hfKmWc-IueRA'

# Загружаем модель
print("🔄 Загрузка модели...")
try:
    model = joblib.load('rbf_corrosion_model.pkl')
    scaler_X = joblib.load('scaler_X.pkl')
    scaler_Y = joblib.load('scaler_Y.pkl')
    print("✅ Модель загружена!")
except Exception as e:
    print(f"❌ Ошибка: {e}")
    exit()

bot = telebot.TeleBot(TOKEN)
user_data = {}

@bot.message_handler(commands=['start'])
def start_message(message):
    user_id = message.chat.id
    user_data[user_id] = {}
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton('📊 Начать расчет')
    btn2 = types.KeyboardButton('ℹ️ О боте')
    btn3 = types.KeyboardButton('📋 Примеры')
    markup.add(btn1, btn2, btn3)
    
    bot.send_message(
        user_id,
        "👋 *Добро пожаловать!*

Я бот для прогноза коррозии трубопроводов.
Нажми *'📊 Начать расчет'*",
        parse_mode='Markdown',
        reply_markup=markup
    )

@bot.message_handler(func=lambda message: message.text == 'ℹ️ О боте')
def about(message):
    bot.send_message(
        message.chat.id,
        "🤖 *О боте:*
• Нейросеть RBF
• Точность: 98%
• 7 параметров",
        parse_mode='Markdown'
    )

@bot.message_handler(func=lambda message: message.text == '📋 Примеры')
def examples(message):
    bot.send_message(
        message.chat.id,
        "📋 *Примеры:*
1. Норма: 80,0.1,0.8,25,7.5,3,10
2. Опасно: 18,0.9,4,115,5.7,15,29
3. Критично: 9,1.8,6.5,200,4.8,19,38",
        parse_mode='Markdown'
    )

@bot.message_handler(func=lambda message: message.text == '📊 Начать расчет')
def start_calc(message):
    user_id = message.chat.id
    user_data[user_id] = {'step': 1}
    bot.send_message(user_id, "Шаг 1 из 7: Введите удельное сопротивление (5-100 Ом·м)")

@bot.message_handler(func=lambda message: True)
def handle_input(message):
    user_id = message.chat.id
    
    if user_id not in user_data:
        bot.send_message(user_id, "Нажми /start")
        return
    
    step = user_data[user_id]['step']
    
    try:
        value = float(message.text.replace(',', '.'))
    except:
        bot.send_message(user_id, "❌ Введите число!")
        return
    
    # Шаг 1
    if step == 1:
        if 5 <= value <= 100:
            user_data[user_id]['rho'] = value
            user_data[user_id]['step'] = 2
            bot.send_message(user_id, "Шаг 2 из 7: Введите плотность тока (0-2.5 А/м²)")
        else:
            bot.send_message(user_id, "❌ От 5 до 100")
    
    # Шаг 2
    elif step == 2:
        if 0 <= value <= 2.5:
            user_data[user_id]['j'] = value
            user_data[user_id]['step'] = 3
            bot.send_message(user_id, "Шаг 3 из 7: Введите глубину дефекта (0-8 мм)")
        else:
            bot.send_message(user_id, "❌ От 0 до 2.5")
    
    # Шаг 3
    elif step == 3:
        if 0 <= value <= 8:
            user_data[user_id]['d'] = value
            user_data[user_id]['step'] = 4
            bot.send_message(user_id, "Шаг 4 из 7: Введите длину дефекта (20-250 мм)")
        else:
            bot.send_message(user_id, "❌ От 0 до 8")
    
    # Шаг 4
    elif step == 4:
        if 20 <= value <= 250:
            user_data[user_id]['L'] = value
            user_data[user_id]['step'] = 5
            bot.send_message(user_id, "Шаг 5 из 7: Введите pH грунта (4-8)")
        else:
            bot.send_message(user_id, "❌ От 20 до 250")
    
    # Шаг 5
    elif step == 5:
        if 4 <= value <= 8:
            user_data[user_id]['ph'] = value
            user_data[user_id]['step'] = 6
            bot.send_message(user_id, "Шаг 6 из 7: Введите температуру (0-25°C)")
        else:
            bot.send_message(user_id, "❌ От 4 до 8")
    
    # Шаг 6
    elif step == 6:
        if 0 <= value <= 25:
            user_data[user_id]['t'] = value
            user_data[user_id]['step'] = 7
            bot.send_message(user_id, "Шаг 7 из 7: Введите влажность (5-45%)")
        else:
            bot.send_message(user_id, "❌ От 0 до 25")
    
    # Шаг 7 - расчет
    elif step == 7:
        if 5 <= value <= 45:
            user_data[user_id]['w'] = value
            
            input_data = pd.DataFrame({
                'ρ (Ом·м)': [user_data[user_id]['rho']],
                'J (А/м²)': [user_data[user_id]['j']],
                'd (мм)': [user_data[user_id]['d']],
                'L (мм)': [user_data[user_id]['L']],
                'pH': [user_data[user_id]['ph']],
                'T (°C)': [user_data[user_id]['t']],
                'W (%)': [user_data[user_id]['w']]
            })
            
            input_scaled = scaler_X.transform(input_data)
            pred_scaled = model.predict(input_scaled)
            pred = scaler_Y.inverse_transform(pred_scaled)
            
            prob = pred[0][0]
            speed = pred[0][1]
            life = pred[0][2]
            
            result = f"📊 *РЕЗУЛЬТАТЫ*\n"
            result += f"Вероятность: {prob*100:.1f}%\n"
            result += f"Скорость: {speed:.3f} мм/год\n"
            result += f"Ресурс: {life:.1f} лет\n\n"
            
            if prob > 0.8:
                result += "🔴 *КРИТИЧЕСКИ! Срочный ремонт!*"
            elif prob > 0.5:
                result += "🟠 *ОПАСНО! Плановый ремонт*"
            elif prob > 0.2:
                result += "🟡 *СРЕДНИЙ РИСК. Наблюдение*"
            else:
                result += "🟢 *НОРМА*"
            
            bot.send_message(user_id, result, parse_mode='Markdown')
            del user_data[user_id]
            
            markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
            markup.add(types.KeyboardButton('📊 Начать расчет'))
            bot.send_message(user_id, "Еще расчет?", reply_markup=markup)
        else:
            bot.send_message(user_id, "❌ От 5 до 45")

print("🚀 Бот запускается...")
bot.polling(none_stop=True)
