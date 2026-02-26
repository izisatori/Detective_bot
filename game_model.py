
from enum import Enum, auto
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import *

class GameState(Enum):
    START = auto()
    WAITING_FOR_BUTTON = auto()
    WAITING_FOR_INPUT = auto()
    SHOW_RESULT = auto()

class DetectiveBotApp:
    def __init__(self, token):
        self.bot = Bot(token=token)
        self.dp = Dispatcher()
        self.user_state = {}
        self.user_message_id = {}
        self.register_handlers()
        self.hints_count = 6

    def register_handlers(self):
        self.dp.message.register(self.on_start, CommandStart())
        self.dp.message.register(self.on_text)
        self.dp.callback_query.register(self.on_main_menu_click, F.data.in_({"arrest", "hints", "help", "back:main"}))
        self.dp.callback_query.register(self.on_hints_click, F.data.startswith("hint:"))
        self.dp.callback_query.register(self.on_hints_click, F.data.in_({"back:hint"}))

    def create_main_menu_buttons(self):
        kb = InlineKeyboardBuilder()
        kb.button(text = ARREST_BUTTON_TEXT, callback_data = "arrest")
        kb.button(text = HINTS_BUTTON_TEXT, callback_data = "hints")
        kb.button(text = HELP_BUTTON_TEXT, callback_data = "help")
        kb.adjust(1)
        return kb.as_markup()

    def create_hints_menu_buttons(self):
        hints = HINTS
        kb = InlineKeyboardBuilder()
        for i in range(len(hints)):
            kb.button(text = f"{hints[i+1][0]}", callback_data = f"hint:{i}")
        kb.button(text = BACK_BUTTON_TEXT, callback_data = "back:main")
        kb.adjust(2)
        return kb.as_markup()

    def create_back_button(self, sourse):
        kb = InlineKeyboardBuilder()
        kb.button(text = BACK_BUTTON_TEXT, callback_data = f"back:{sourse}")
        kb.adjust(1)
        return kb.as_markup()

    def check_name_murderer(self, message_text):
        message_text = message_text.lower()
        if message_text == MURDERER:
            return True
        else:
            return False

    async def on_start(self, message: Message):
        user_id = message.from_user.id
        self.user_state[user_id] = GameState.WAITING_FOR_BUTTON
        await message.answer(WELCOME_MESSAGE_TEXT, reply_markup = self.create_main_menu_buttons())

    async def on_text(self, message: Message):
        user_id = message.from_user.id

        if self.user_state.get(user_id) != GameState.WAITING_FOR_INPUT:
            return
        if not message.text:
            return

        response = self.check_name_murderer(message.text)
        if response:
            if self.user_message_id.get(user_id):
                await self.bot.edit_message_reply_markup(chat_id = message.chat.id,
                                                         message_id = self.user_message_id.get(user_id), reply_markup = None)
            await message.answer(VICTORY_MESSAGE_TEXT, reply_markup = self.create_back_button("main"), parse_mode = "Markdown")
        else:
            if self.user_message_id.get(user_id):
                await self.bot.edit_message_text(text = LOSS_MESSAGE_TEXT, chat_id = message.chat.id,
                                                 message_id = self.user_message_id.get(user_id), reply_markup = None)
            sent = await message.answer(LOSS_MESSAGE_TEXT, reply_markup = self.create_back_button("main"))
            self.user_message_id[user_id] = sent.message_id

    async def on_main_menu_click(self, query: CallbackQuery):
        user_id = query.from_user.id
        if query.data == "arrest":
            self.user_state[user_id] = GameState.WAITING_FOR_INPUT
            sent = await query.message.edit_text(REQUEST_NAME_MURDERER_TEXT, reply_markup = self.create_back_button("main"))
            self.user_message_id[user_id] = sent.message_id
        elif query.data == "hints":
            self.user_state[user_id] = GameState.WAITING_FOR_BUTTON
            await query.message.edit_text(HELP_BUTTON_TEXT, reply_markup = self.create_hints_menu_buttons())
        elif query.data == "help":
            self.user_state[user_id] = GameState.WAITING_FOR_BUTTON
            await query.message.edit_text(f"{HELP_MESSAGE_TEXT} - {ADMIN_LINK}",
                                          reply_markup = self.create_back_button("main"))
        elif query.data == "back:main":
            await query.message.edit_text(WELCOME_MESSAGE_TEXT, reply_markup = self.create_main_menu_buttons())
        await query.answer()

    async def on_hints_click(self, query: CallbackQuery):
        hints = HINTS
        user_id = query.from_user.id
        self.user_state[user_id] = GameState.WAITING_FOR_BUTTON
        if query.data.startswith("hint:"):
            hint_id = int(query.data.split(":")[1])
            await query.message.edit_text(f"{hints[hint_id+1][1]}", reply_markup = self.create_back_button("hint"))
        elif query.data == "back:hint":
            await query.message.edit_text(HELP_BUTTON_TEXT, reply_markup = self.create_hints_menu_buttons())
        await query.answer()

    async def run(self):
        await self.bot.delete_webhook(drop_pending_updates = True)
        await self.dp.start_polling(self.bot)


if __name__ == "__main__":
    app = DetectiveBotApp(BOT_TOKEN)
    asyncio.run(app.run())