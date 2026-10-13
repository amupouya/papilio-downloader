import asyncio
from contextlib import suppress

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.interfaces import ITipRequests
from downloader_contracts.tips import TipCheckout, TipReceipt

TERMS = (
    "⭐ حمایت داوطلبانه از پاپیلیو\n\n"
    "مبلغ را خودت انتخاب می‌کنی؛ پرداخت با Telegram Stars انجام می‌شود. "
    "این حمایت سهمیه، اولویت دانلود یا اشتراک ایجاد نمی‌کند "
    "و تضمین دانلود همهٔ لینک‌ها نیست.\n\n"
    "برای مشکل پرداخت یا درخواست بازپرداخت، /paysupport را "
    "همراه توضیح بفرست. درخواستت ثبت و برای بررسی نگهداری می‌شود؛ "
    "بازپرداخت خودکار نیست. مسئول رسیدگی پاپیلیو است، "
    "نه پشتیبانی تلگرام."
)


class TipInput(StatesGroup):
    amount = State()


class TipUpdates:
    def __init__(self, requests: ITipRequests, enabled: bool):
        self.requests, self.enabled = requests, enabled
        self.router = Router(name="voluntary-stars")
        self.router.message.filter(F.chat.type == "private")
        self.router.message.register(self.start, Command("support"))
        self.router.message.register(self.terms, Command("terms"))
        self.router.message.register(self.support, Command("paysupport"))
        self.router.message.register(
            self.receipt, F.successful_payment | F.refunded_payment
        )
        self.router.message.register(
            self.amount, TipInput.amount, F.text, ~F.text.startswith("/")
        )
        self.router.callback_query.register(
            self.agree,
            F.data.startswith("tip:agree:"),
            F.message.chat.type == "private",
        )
        self.router.callback_query.register(
            self.start_callback,
            F.data == "menu:support",
            F.message.chat.type == "private",
        )
        self.router.pre_checkout_query.register(self.checkout)

    async def start_callback(self, callback: CallbackQuery, state: FSMContext):
        await callback.answer()
        if isinstance(callback.message, Message):
            await self.start(callback.message, state)

    async def start(self, message: Message, state: FSMContext):
        await state.clear()
        if not self.enabled:
            await message.answer(
                (
                    "⭐ حمایت با Stars در حال آماده‌سازی است. هنوز "
                    "پرداخت فعال نیست."
                )
            )
            return
        prompt = await message.answer(
            TERMS
            + (
                "\n\nاز ۱ تا ۱۰٬۰۰۰ ستاره؛ مبلغ دلخواهت را در "
                "پاسخ به همین پیام بنویس."
            ),
            reply_markup=ForceReply(selective=True),
        )
        await state.set_state(TipInput.amount)
        await state.set_data({"prompt_id": prompt.message_id})

    async def terms(self, message: Message):
        await message.answer(TERMS)

    async def amount(self, message: Message, state: FSMContext):
        data = await state.get_data()
        if (
            not message.reply_to_message
            or message.reply_to_message.message_id != data.get("prompt_id")
        ):
            await message.answer(
                (
                    "مبلغ را در پاسخ به آخرین پیام حمایت بنویس؛ برای "
                    "برگشت /start را بزن."
                )
            )
            return
        try:
            amount = int(message.text or "")
            if not 1 <= amount <= 10000:
                raise ValueError
        except ValueError:
            await message.answer("یک عدد صحیح از ۱ تا ۱۰٬۰۰۰ بفرست ⭐")
            return
        if message.from_user is None:
            return
        await state.clear()
        await message.answer(
            TERMS
            + (
                f"\n\nحمایت انتخابی تو: {amount:,} ⭐\nبا ادامه، "
                "شرایط بالا را می‌پذیری."
            ),
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text=f"می‌پذیرم · حمایت {amount:,} ⭐",
                            callback_data=f"tip:agree:{amount}:{message.from_user.id}:{message.message_id}",
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            text="🦋 برگشت به خانه", callback_data="menu:home"
                        )
                    ],
                ]
            ),
        )

    async def agree(self, callback: CallbackQuery):
        if (
            not self.enabled
            or not isinstance(callback.message, Message)
            or callback.bot is None
        ):
            await callback.answer("پرداخت هنوز فعال نیست.", show_alert=True)
            return
        try:
            _, _, amount, owner, message_id = (callback.data or "").split(":")
            if (
                int(owner) != callback.from_user.id
                or not 1 <= int(amount) <= 10000
            ):
                raise ValueError
        except ValueError:
            await callback.answer(
                "این درخواست برای حساب تو نیست.", show_alert=True
            )
            return
        await callback.answer()
        try:
            order = await self.requests.create(
                callback.from_user.id, f"tip:{message_id}", int(amount)
            )
            if order.state != "pending":
                await callback.message.answer(
                    (
                        "این درخواست قبلاً پرداخت شده؛ برای حمایت تازه "
                        "/support را بزن."
                    )
                )
                return
            await callback.bot.send_invoice(
                chat_id=callback.from_user.id,
                title="حمایت از پاپیلیو 🦋",
                description=(
                    "حمایت داوطلبانه؛ بدون تغییر سهمیه یا اشتراک. "
                    "پشتیبانی پرداخت: /paysupport"
                ),
                payload=f"tip:v1:{order.id}",
                provider_token="",
                currency="XTR",
                prices=[
                    LabeledPrice(label="حمایت داوطلبانه", amount=order.amount)
                ],
                start_parameter=f"tip-{order.id}",
            )
        except DownloadRequestFailed:
            await callback.message.answer(
                "فعلاً ساخت درخواست پرداخت ممکن نیست؛ کمی بعد دوباره تلاش کن."
            )

    async def checkout(self, query: PreCheckoutQuery):
        try:
            if not self.enabled:
                raise ValueError
            async with asyncio.timeout(7):
                if query.currency != "XTR":
                    raise ValueError
                await self.requests.check(
                    TipCheckout(
                        query_id=query.id,
                        owner_id=query.from_user.id,
                        payload=query.invoice_payload,
                        amount=query.total_amount,
                        currency="XTR",
                    )
                )
        except (ValueError, DownloadRequestFailed, TimeoutError):
            await query.answer(
                ok=False,
                error_message=(
                    "این درخواست معتبر نیست یا سرویس موقتاً در دسترس "
                    "نیست. لطفاً از /support درخواست تازه بساز."
                ),
            )
            return
        await query.answer(ok=True)

    async def receipt(self, message: Message):
        payment = message.successful_payment or message.refunded_payment
        if (
            payment is None
            or message.from_user is None
            or payment.currency != "XTR"
            or not payment.invoice_payload.startswith("tip:v1:")
        ):
            return
        # Telegram provides the receipt; reconciliation retries DB capture.
        # never sends another invoice or automatically charges/refunds users.
        with suppress(DownloadRequestFailed):
            await self.requests.capture(
                TipReceipt(
                    owner_id=message.from_user.id,
                    payload=payment.invoice_payload,
                    amount=payment.total_amount,
                    currency="XTR",
                    charge_id=payment.telegram_payment_charge_id,
                    refunded=message.refunded_payment is not None,
                )
            )

    async def support(self, message: Message, state: FSMContext):
        await state.clear()
        text = (message.text or "").partition(" ")[2].strip()
        if not text:
            await message.answer(
                (
                    "💬 پشتیبانی پرداخت\nتوضیح مشکل را بعد از دستور "
                    "بفرست:\n/paysupport توضیح مشکل\n\nشناسهٔ رسید و "
                    "زمان پرداخت کمک می‌کند؛ رمز، شماره کارت یا کد "
                    "ورود نفرست."
                )
            )
            return
        if len(text) > 2000 or message.from_user is None:
            await message.answer("توضیح را کوتاه‌تر از ۲۰۰۰ حرف بفرست.")
            return
        try:
            await self.requests.support(message.from_user.id, text)
            await message.answer(
                (
                    "💬 درخواستت ثبت شد و برای بررسی نگهداری می‌شود. "
                    "بازپرداخت در این مرحله خودکار نیست."
                )
            )
        except DownloadRequestFailed:
            await message.answer("ثبت درخواست ممکن نشد؛ کمی بعد دوباره بفرست.")
