import json
import re
import os
import pandas as pd
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from db import create_tables, add_client, add_captain

# التوكن من متغير البيئة
BOT_TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)

# تحميل الأحياء من الإكسل
excel_path = "neighborhoods.xlsx"
neighborhoods = {
    "الرياض": pd.read_excel(excel_path, sheet_name="الرياض")["المنطقة"].dropna().tolist(),
    "جدة": pd.read_excel(excel_path, sheet_name="جدة")["المنطقة"].dropna().tolist()
}

# حالات المستخدمين مؤقتة
user_states = {}

def valid_phone(phone):
    return re.fullmatch(r"05\d{8}", phone)

def valid_name(name):
    return len(name.strip().split()) >= 3

# ----------- Handlers -----------

async def send_role_buttons(message):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🚕 عميل", callback_data="role_client"))
    kb.add(InlineKeyboardButton("🧑‍✈️ كابتن", callback_data="role_captain"))
    await message.answer("مرحبًا! اختر نوع المستخدم:", reply_markup=kb)

@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    user_states[message.from_user.id] = {"step": "role"}
    await send_role_buttons(message)

@dp.callback_query_handler(lambda c: c.data.startswith("role_"))
async def choose_role(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    role = callback_query.data.split("_")[1]
    user_states[user_id] = {"role": role, "step": "subscription"}
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("يومي", callback_data="sub_يومي"))
    kb.add(InlineKeyboardButton("شهري", callback_data="sub_شهري"))
    if role == "captain":
        kb.add(InlineKeyboardButton("كليهما", callback_data="sub_كليهما"))
    await bot.send_message(user_id, "اختر نوع الاشتراك:", reply_markup=kb)

@dp.callback_query_handler(lambda c: c.data.startswith("sub_"))
async def process_subscription(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    subscription = callback_query.data.split("_", 1)[1]
    user_states[user_id]["subscription"] = subscription
    user_states[user_id]["step"] = "name"
    await bot.send_message(user_id, "اكتب اسمك الثلاثي:")

@dp.callback_query_handler(lambda c: c.data.startswith("city_"))
async def process_city(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    city = callback_query.data.split("_", 1)[1]
    user_states[user_id]["city"] = city
    user_states[user_id]["step"] = "neighborhood"
    kb = InlineKeyboardMarkup()
    for n in neighborhoods[city][:10]:
        kb.add(InlineKeyboardButton(n, callback_data=f"neigh_{n}"))
    await bot.send_message(user_id, "اختر الحي:", reply_markup=kb)

# باقي callback handlers تظل مثل ما هي لكن بدل json نستخدم db.py

@dp.message_handler()
async def handle_all_messages(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_states:
        return await start(message)

    state = user_states[user_id]
    step = state.get("step")
    role = state.get("role")

    if message.text == "🔙 إلغاء":
        del user_states[user_id]
        return await start(message)

    if step == "name":
        if not valid_name(message.text):
            return await message.reply("الرجاء إدخال الاسم الثلاثي بشكل صحيح.")
        state["name"] = message.text
        state["step"] = "phone"
        return await message.answer("اكتب رقم جوالك (يبدأ بـ 05 ومكون من 10 أرقام):")

    elif step == "phone":
        if not valid_phone(message.text):
            return await message.reply("رقم الجوال غير صحيح.")
        state["phone"] = message.text
        state["step"] = "city"
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("الرياض", callback_data="city_الرياض"))
        kb.add(InlineKeyboardButton("جدة", callback_data="city_جدة"))
        return await message.answer("اختر مدينتك:", reply_markup=kb)

    elif role == "captain" and step == "car_type":
        state["car_type"] = message.text
        state["step"] = "plate_number"
        return await message.answer("اكتب رقم لوحة السيارة:")

    elif role == "captain" and step == "plate_number":
        state["plate_number"] = message.text
        state["username"] = message.from_user.username or ""
        state["user_id"] = user_id
        state["step"] = "confirm"

    if state.get("step") == "confirm":
        if role == "captain":
            # حفظ في قاعدة البيانات PostgreSQL
            import asyncio
            asyncio.create_task(add_captain(
                user_id,
                state["name"],
                state["phone"],
                state["city"],
                state.get("neighborhoods", []),
                state["car_type"],
                state["plate_number"],
                state["username"]
            ))
            await message.answer("تم تسجيلك ككابتن بنجاح ✅")
            del user_states[user_id]
        else:
            await message.answer("يرجى اختيار كابتن من القائمة.")
if __name__ == "__main__":
    import asyncio
    from aiogram import executor

    async def on_startup():
        await create_tables()
        print("تم إنشاء الجداول ✅")

    loop = asyncio.get_event_loop()
    loop.run_until_complete(on_startup())
    executor.start_polling(dp)
