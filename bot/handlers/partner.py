"""/partner command and partner program handlers"""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot.config import config
from bot.services.partner_service import (
    create_partner,
    create_withdrawal_request,
    get_partner_by_user_id,
    get_partner_referrals,
)
from bot.services.subscription_service import get_user_by_telegram_id
from bot.utils.database import get_session

router = Router()


class WithdrawalStates(StatesGroup):
    """FSM states for withdrawal flow"""
    waiting_for_amount = State()
    waiting_for_payment_details = State()


@router.message(Command("partner"))
async def partner_command(message: Message) -> None:
    """
    Handle /partner command - display partner dashboard or registration.
    """
    user = message.from_user
    if not user:
        return
    
    try:
        async with get_session() as session:
            db_user = await get_user_by_telegram_id(session, user.id)
            if not db_user:
                await message.answer("Сначала используйте /start")
                return
            
            partner = await get_partner_by_user_id(session, db_user.id)
            
            if not partner:
                # Not a partner yet, show registration
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="💼 Стать партнёром",
                            callback_data="partner:register"
                        )
                    ]
                ])
                
                await message.answer(
                    "🤝 Партнёрская программа\n\n"
                    "Приглашайте друзей и зарабатывайте 20% с каждой их подписки!\n\n"
                    "📊 Преимущества:\n"
                    "• Пассивный доход с каждого рефе��ала\n"
                    "• Моментальное начисление комиссии\n"
                    "• Вывод средств в любое время\n"
                    "• Уникальная реферальная ссылка\n\n"
                    "Нажмите кнопку ниже, чтобы присоединиться!",
                    reply_markup=keyboard
                )
            else:
                # Show partner dashboard
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🔗 Моя ссылка",
                            callback_data="partner:link"
                        ),
                        InlineKeyboardButton(
                            text="💰 Заработок",
                            callback_data="partner:earnings"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            text="💸 Вывести средства",
                            callback_data="partner:withdraw"
                        )
                    ]
                ])
                
                await message.answer(
                    f"💼 Панель партнёра\n\n"
                    f"💵 Доступно к выводу: {partner.available_balance_rub} руб\n"
                    f"📊 Всего заработано: {partner.total_earned_rub} руб\n"
                    f"👥 Всего рефералов: {partner.total_referrals}\n\n"
                    f"Ваш реферальный код: `{partner.referral_code}`",
                    reply_markup=keyboard,
                    parse_mode="Markdown"
                )
    
    except Exception as e:
        print(f"Error in partner_command: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data == "partner:register")
async def partner_register(callback: CallbackQuery) -> None:
    """Register new partner"""
    if not callback.from_user:
        return
    
    try:
        async with get_session() as session:
            db_user = await get_user_by_telegram_id(session, callback.from_user.id)
            if not db_user:
                await callback.answer("Ошибка: пользователь не найден", show_alert=True)
                return
            
            # Check if already a partner
            existing = await get_partner_by_user_id(session, db_user.id)
            if existing:
                await callback.answer("Вы уже партнёр!", show_alert=True)
                return
            
            # Create partner
            partner = await create_partner(session, db_user.id)
            
            # Generate referral URL
            bot_username = (await callback.message.bot.me()).username
            referral_url = f"https://t.me/{bot_username}?start={partner.referral_code}"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🔗 Поделиться ссылкой",
                        url=f"https://t.me/share/url?url={referral_url}&text=Присоединяйся!"
                    )
                ]
            ])
            
            await callback.message.edit_text(
                f"✅ Поздравляем! Вы стали партнёром!\n\n"
                f"Ваша реферальная ссылка:\n{referral_url}\n\n"
                f"Делитесь ей и получайте 20% с каждой подписки!",
                reply_markup=keyboard
            )
            await callback.answer()
    
    except Exception as e:
        print(f"Error in partner_register: {e}")
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "partner:link")
async def partner_link(callback: CallbackQuery) -> None:
    """Show referral link"""
    if not callback.from_user:
        return
    
    try:
        async with get_session() as session:
            db_user = await get_user_by_telegram_id(session, callback.from_user.id)
            if not db_user:
                return
            
            partner = await get_partner_by_user_id(session, db_user.id)
            if not partner:
                await callback.answer("Вы не партнёр", show_alert=True)
                return
            
            # Generate referral URL
            bot_username = (await callback.message.bot.me()).username
            referral_url = f"https://t.me/{bot_username}?start={partner.referral_code}"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🔗 Поделиться",
                        url=f"https://t.me/share/url?url={referral_url}&text=Присоединяйся!"
                    )
                ]
            ])
            
            await callback.message.edit_text(
                f"🔗 Ваша реферальная ссылка:\n\n"
                f"{referral_url}\n\n"
                f"Код: `{partner.referral_code}`\n\n"
                f"Делитесь ссылкой с друзьями и зарабатывайте!",
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            await callback.answer()
    
    except Exception as e:
        print(f"Error in partner_link: {e}")
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "partner:earnings")
async def partner_earnings(callback: CallbackQuery) -> None:
    """Show earnings history"""
    if not callback.from_user:
        return
    
    try:
        async with get_session() as session:
            db_user = await get_user_by_telegram_id(session, callback.from_user.id)
            if not db_user:
                return
            
            partner = await get_partner_by_user_id(session, db_user.id)
            if not partner:
                await callback.answer("Вы не партнёр", show_alert=True)
                return
            
            # Get referrals
            referrals = await get_partner_referrals(session, partner.id)
            
            if not referrals:
                text = "📊 У вас пока нет рефералов"
            else:
                text = f"📊 История заработка\n\n"
                text += f"Всего рефералов: {len(referrals)}\n"
                text += f"Всего заработано: {partner.total_earned_rub} руб\n\n"
                text += "Последние 10 рефералов:\n"
                
                for ref in referrals[:10]:
                    date = ref.created_at.strftime("%d.%m.%Y")
                    text += f"• {date} - {ref.commission_rub} руб\n"
            
            await callback.message.edit_text(text)
            await callback.answer()
    
    except Exception as e:
        print(f"Error in partner_earnings: {e}")
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "partner:withdraw")
async def partner_withdraw_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Start withdrawal flow"""
    if not callback.from_user:
        return
    
    try:
        async with get_session() as session:
            db_user = await get_user_by_telegram_id(session, callback.from_user.id)
            if not db_user:
                return
            
            partner = await get_partner_by_user_id(session, db_user.id)
            if not partner:
                await callback.answer("Вы не партнёр", show_alert=True)
                return
            
            if partner.available_balance_rub <= 0:
                await callback.answer("Недостаточно средств для вывода", show_alert=True)
                return
            
            await state.update_data(partner_id=partner.id)
            await state.set_state(WithdrawalStates.waiting_for_amount)
            
            await callback.message.edit_text(
                f"💸 Вывод средств\n\n"
                f"Доступно: {partner.available_balance_rub} руб\n\n"
                f"Введите сумму для вывода:"
            )
            await callback.answer()
    
    except Exception as e:
        print(f"Error in partner_withdraw_start: {e}")
        await callback.answer("Произошла ошибка", show_alert=True)


@router.message(WithdrawalStates.waiting_for_amount)
async def partner_withdraw_amount(message: Message, state: FSMContext) -> None:
    """Process withdrawal amount"""
    try:
        amount = int(message.text or "0")
        
        if amount <= 0:
            await message.answer("Некорректная сумма. Попробуйте еще раз:")
            return
        
        await state.update_data(amount=amount)
        await state.set_state(WithdrawalStates.waiting_for_payment_details)
        
        await message.answer(
            f"Сумма к выводу: {amount} руб\n\n"
            "Введите реквизиты для выплаты:\n"
            "(номер карты, криптокошелек, и т.д.)"
        )
    
    except ValueError:
        await message.answer("Некорректная сумма. Введите число:")


@router.message(WithdrawalStates.waiting_for_payment_details)
async def partner_withdraw_details(message: Message, state: FSMContext) -> None:
    """Process payment details and create withdrawal request"""
    payment_details = message.text or ""
    
    if len(payment_details) < 10:
        await message.answer("Слишком короткие реквизиты. Введите полные данные:")
        return
    
    try:
        data = await state.get_data()
        amount = data.get("amount")
        partner_id = data.get("partner_id")
        
        async with get_session() as session:
            # Create withdrawal request
            withdrawal = await create_withdrawal_request(
                session, partner_id, amount, payment_details
            )
            
            await message.answer(
                f"✅ Заявка на вывод создана!\n\n"
                f"Сумма: {amount} руб\n"
                f"Номер заявки: #{withdrawal.id}\n\n"
                "Ваша заявка будет обработана в течение 24-48 часов."
            )
        
        await state.clear()
    
    except ValueError as e:
        await message.answer(f"Ошибка: {e}")
        await state.clear()
    except Exception as e:
        print(f"Error in partner_withdraw_details: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")
        await state.clear()

