"""Payment callback handlers"""

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from bot.models.enums import PaymentMethod
from bot.services.payment_service import create_payment_order_lava
from bot.services.subscription_service import get_tariff_by_id
from bot.utils.database import get_session

router = Router()


@router.callback_query(F.data.startswith("buy:tariff:"))
async def select_tariff(callback: CallbackQuery) -> None:
    """
    Handle tariff selection, display payment method options.
    
    Callback data format: buy:tariff:{duration_months}
    """
    if not callback.data or not callback.message:
        return
    
    try:
        # Parse duration from callback data
        duration_str = callback.data.split(":")[-1]
        duration_months = int(duration_str)
        
        # Get tariff by duration
        async with get_session() as session:
            from sqlalchemy import select
            from bot.models import Tariff
            
            result = await session.execute(
                select(Tariff).where(Tariff.duration_months == duration_months)
            )
            tariff = result.scalar_one_or_none()
        
        if not tariff:
            await callback.answer("Тариф не найден", show_alert=True)
            return
        
        # Build payment method keyboard
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💳 Картой (рекуррент)",
                    callback_data=f"payment:card:{tariff.id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="₿ Криптой (разовый)",
                    callback_data=f"payment:crypto:{tariff.id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❓ Задать вопрос",
                    url="https://t.me/support_username"
                ),
                InlineKeyboardButton(
                    text="📄 Оферта",
                    url="https://domain.com/offer.pdf"
                )
            ]
        ])
        
        await callback.message.edit_text(
            text=f"Вы выбрали: {tariff.name}\n\nВыберите способ оплаты:",
            reply_markup=keyboard
        )
        await callback.answer()
        
    except Exception as e:
        print(f"Error in select_tariff: {e}")
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("payment:card:"))
async def payment_card(callback: CallbackQuery) -> None:
    """
    Handle card payment selection.
    
    Creates lava.top payment order for card (recurring) payment.
    Callback data format: payment:card:{tariff_id}
    """
    if not callback.data or not callback.message or not callback.from_user:
        return
    
    try:
        # Parse tariff_id from callback data
        tariff_id_str = callback.data.split(":")[-1]
        tariff_id = int(tariff_id_str)
        
        # Get tariff
        async with get_session() as session:
            tariff = await get_tariff_by_id(session, tariff_id)
        
        if not tariff:
            await callback.answer("Тариф не найден", show_alert=True)
            return
        
        # Create payment order
        payment_data = await create_payment_order_lava(
            user_id=callback.from_user.id,
            tariff=tariff,
            payment_method=PaymentMethod.CARD,
            referral_code=None  # TODO: Get from session/FSM
        )
        
        # Send payment link
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💳 Перейти к оплате",
                    url=payment_data["payment_url"]
                )
            ]
        ])
        
        await callback.message.edit_text(
            text=(
                f"Оплата тарифа: {tariff.name}\n"
                f"Сумма: {tariff.price_rub} руб\n\n"
                "Нажмите кнопку ниже для оплаты картой.\n"
                "После успешной оплаты вы автоматически получите доступ к каналу."
            ),
            reply_markup=keyboard
        )
        await callback.answer()
        
    except Exception as e:
        print(f"Error in payment_card: {e}")
        await callback.answer("Произошла ошибка при создании заказа", show_alert=True)


@router.callback_query(F.data.startswith("payment:crypto:"))
async def payment_crypto(callback: CallbackQuery) -> None:
    """
    Handle crypto payment selection.
    
    Creates lava.top payment order for crypto (one-time) payment.
    Callback data format: payment:crypto:{tariff_id}
    """
    if not callback.data or not callback.message or not callback.from_user:
        return
    
    try:
        # Parse tariff_id from callback data
        tariff_id_str = callback.data.split(":")[-1]
        tariff_id = int(tariff_id_str)
        
        # Get tariff
        async with get_session() as session:
            tariff = await get_tariff_by_id(session, tariff_id)
        
        if not tariff:
            await callback.answer("Тариф не найден", show_alert=True)
            return
        
        # Create payment order
        payment_data = await create_payment_order_lava(
            user_id=callback.from_user.id,
            tariff=tariff,
            payment_method=PaymentMethod.CRYPTO,
            referral_code=None  # TODO: Get from session/FSM
        )
        
        # Send payment link
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="₿ Перейти к оплате",
                    url=payment_data["payment_url"]
                )
            ]
        ])
        
        await callback.message.edit_text(
            text=(
                f"Оплата тарифа: {tariff.name}\n"
                f"Сумма: {tariff.price_rub} руб\n\n"
                "Нажмите кнопку ниже для оплаты криптовалютой.\n"
                "После успешной оплаты вы автоматически получите доступ к каналу."
            ),
            reply_markup=keyboard
        )
        await callback.answer()
        
    except Exception as e:
        print(f"Error in payment_crypto: {e}")
        await callback.answer("Произошла ошибка при создании заказа", show_alert=True)

