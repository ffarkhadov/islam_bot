"""Main menu navigation handlers"""

from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession

from bot.services.subscription_service import get_user_by_telegram_id, get_all_active_tariffs
from bot.models.enums import SubscriptionStatus
from bot.utils.database import get_session
from bot.config import config


router = Router()


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Generate main menu reply keyboard"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Тарифы"), KeyboardButton(text="Моя подписка")],
            [KeyboardButton(text="Помощь"), KeyboardButton(text="Партнёрка")]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard


@router.message(F.text == "Главное меню")
@router.message(Command("menu"))
async def main_menu_handler(message: Message):
    """Display main navigation menu"""
    await message.answer(
        "Выберите раздел:",
        reply_markup=get_main_menu_keyboard()
    )


@router.message(F.text == "Моя подписка")
async def my_subscription_handler(message: Message):
    """Display user's current subscription status"""
    async with get_session() as session:
        user = await get_user_by_telegram_id(session, message.from_user.id)
        
        if not user:
            await message.answer(
                "❌ Пользователь не найден. Отправьте /start для регистрации."
            )
            return
        
        if user.status == SubscriptionStatus.ACTIVE and user.subscription_end_at:
            # Active subscription
            end_date_str = user.subscription_end_at.strftime('%d.%m.%Y')
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="Войти в канал",
                    url=f"https://t.me/{config.private_channel_id.lstrip('@').lstrip('-100')}"
                )]
            ])
            
            await message.answer(
                f"✅ Подписка активна до {end_date_str}\n\n"
                "Доступные сообщества:",
                reply_markup=keyboard
            )
        
        elif user.status in [SubscriptionStatus.EXPIRED, SubscriptionStatus.GRACE_PERIOD]:
            # Expired or grace period
            if user.subscription_end_at:
                end_date_str = user.subscription_end_at.strftime('%d.%m.%Y')
                status_text = f"❌ Подписка истекла {end_date_str}\n\n"
            else:
                status_text = "❌ Подписка неактивна\n\n"
            
            status_text += "Продлите подписку, чтобы продолжить доступ к эксклюзивным материалам."
            
            # Show pricing options
            tariffs = await get_all_active_tariffs(session)
            
            keyboard_buttons = []
            for tariff in tariffs:
                keyboard_buttons.append([
                    InlineKeyboardButton(
                        text=tariff.name,
                        callback_data=f"buy:tariff:{tariff.duration_months}"
                    )
                ])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
            
            await message.answer(status_text, reply_markup=keyboard)
        
        else:  # Guest status
            await message.answer(
                "У вас пока нет активной подписки.\n\n"
                "Оформите подписку, чтобы получить доступ к эксклюзивным материалам!",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="Посмотреть тарифы", callback_data="show:pricing")]
                ])
            )


@router.message(F.text == "Помощь")
async def help_handler(message: Message):
    """Display FAQ and support information"""
    help_text = (
        "❓ Помощь и поддержка\n\n"
        "**Часто задаваемые вопросы:**\n\n"
        "**Q: Как оплатить подписку?**\n"
        "A: Нажмите 'Тарифы', выберите подходящий план и следуйте инструкциям.\n\n"
        "**Q: Как получить доступ к каналу?**\n"
        "A: После успешной оплаты вы автоматически получите ссылку-приглашение.\n\n"
        "**Q: Что делать, если оплата не прошла?**\n"
        "A: Проверьте данные карты и попробуйте снова. Если проблема сохраняется, свяжитесь с поддержкой.\n\n"
        "**Q: Как отменить подписку?**\n"
        "A: Просто не продлевайте её - подписка автоматически истечёт в указанный срок.\n\n"
        "**Q: Есть ли возврат средств?**\n"
        "A: Условия возврата описаны в оферте.\n\n"
        "**Нужна помощь?**\n"
        "Свяжитесь с нашей поддержкой: @support_username"
    )
    
    await message.answer(help_text, parse_mode="Markdown")


@router.message(F.text == "Тарифы")
@router.callback_query(F.data == "show:pricing")
async def pricing_handler(event):
    """Display pricing options"""
    # Handle both message and callback query
    if hasattr(event, 'message'):
        # It's a callback query
        message = event.message
        is_callback = True
    else:
        # It's a message
        message = event
        is_callback = False
    
    async with get_session() as session:
        tariffs = await get_all_active_tariffs(session)
        
        keyboard_buttons = []
        for tariff in tariffs:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=tariff.name,
                    callback_data=f"buy:tariff:{tariff.duration_months}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        text = (
            "💰 Доступные тарифы\n\n"
            "Выберите подходящий план подписки:"
        )
        
        if is_callback:
            await message.edit_text(text, reply_markup=keyboard)
            await event.answer()
        else:
            await message.answer(text, reply_markup=keyboard)


@router.message(F.text == "Партнёрка")
async def partner_menu_redirect(message: Message):
    """Redirect to partner command"""
    await message.answer(
        "Переход в раздел партнёрской программы...\n\n"
        "Используйте команду /partner для доступа к партнёрскому кабинету."
    )

