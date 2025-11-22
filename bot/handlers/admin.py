"""Admin panel handlers for statistics, broadcasts, activations, and withdrawals"""

from datetime import datetime
from typing import Optional

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from bot.services import admin_service
from bot.services.notification_service import send_notification
from bot.models.broadcast import BroadcastSegment
from bot.models.partner import Partner
from bot.models.withdrawal import PartnerWithdrawal
from bot.utils.database import get_session


# FSM States for admin flows
class AdminStates(StatesGroup):
    waiting_broadcast_message = State()
    waiting_broadcast_timing = State()
    waiting_schedule_time = State()
    waiting_activation_count = State()
    waiting_rejection_reason = State()


router = Router()


def get_admin_main_keyboard() -> InlineKeyboardMarkup:
    """Generate admin main menu keyboard"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin:stats")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin:broadcast")],
        [InlineKeyboardButton(text="🎁 Выдать подписку", callback_data="admin:activation")],
        [InlineKeyboardButton(text="💰 Заявки на вывод", callback_data="admin:withdrawals")]
    ])
    return keyboard


@router.message(Command("admin"))
async def admin_command_handler(message: Message):
    """
    Handler for /admin command.
    Shows admin panel (authorization checked by middleware).
    """
    await message.answer(
        "🔐 Панель администратора\n\nВыберите действие:",
        reply_markup=get_admin_main_keyboard()
    )


@router.callback_query(F.data == "admin:menu")
async def admin_menu_callback(callback: CallbackQuery, state: FSMContext):
    """Return to admin main menu and clear FSM state"""
    await state.clear()
    await callback.message.edit_text(
        "🔐 Панель администратора\n\nВыберите действие:",
        reply_markup=get_admin_main_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "admin:stats")
async def admin_statistics(callback: CallbackQuery):
    """Display bot statistics"""
    async with get_session() as session:
        stats = await admin_service.get_bot_statistics(session)
    
    text = (
        f"📊 Статистика бота\n\n"
        f"👥 Пользователи:\n"
        f"- Всего: {stats['total_users']}\n"
        f"- Активных подписчиков: {stats['active_count']}\n"
        f"- Истёкших: {stats['expired_count']}\n"
        f"- Гостей (не платили): {stats['guest_count']}\n\n"
        f"💰 Финансы:\n"
        f"- Общий доход: {stats['total_revenue_rub']} руб\n"
        f"- Доход за месяц: {stats['monthly_revenue_rub']} руб\n"
        f"- Средний чек: {stats['avg_payment_rub']} руб\n\n"
        f"🤝 Партнёры:\n"
        f"- Всего партнёров: {stats['partner_count']}\n"
        f"- Активных рефералов: {stats['referral_count']}\n"
        f"- Выплачено комиссий: {stats['total_commissions_rub']} руб\n\n"
        f"Обновлено: {stats['timestamp']}"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Обновить", callback_data="admin:stats")],
        [InlineKeyboardButton(text="Назад", callback_data="admin:menu")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "admin:broadcast")
async def admin_broadcast_start(callback: CallbackQuery):
    """Start broadcast creation flow"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Всем", callback_data="admin:broadcast:segment:all")],
        [InlineKeyboardButton(text="Подписчикам", callback_data="admin:broadcast:segment:active_subscribers")],
        [InlineKeyboardButton(text="Исключая подписчиков", callback_data="admin:broadcast:segment:non_subscribers")],
        [InlineKeyboardButton(text="Просрочившим", callback_data="admin:broadcast:segment:expired_only")],
        [InlineKeyboardButton(text="Не платившим", callback_data="admin:broadcast:segment:never_paid")],
        [InlineKeyboardButton(text="Отмена", callback_data="admin:menu")]
    ])
    
    await callback.message.edit_text(
        "📢 Создание рассылки\n\nВыберите сегмент пользователей:",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:broadcast:segment:"))
async def admin_broadcast_segment_select(callback: CallbackQuery, state: FSMContext):
    """Select broadcast segment and request message"""
    segment_value = callback.data.split(":")[-1]
    
    segment_names = {
        "all": "Всем",
        "active_subscribers": "Подписчикам",
        "non_subscribers": "Исключая подписчиков",
        "expired_only": "Просрочившим",
        "never_paid": "Не платившим"
    }
    
    segment_name = segment_names.get(segment_value, segment_value)
    
    # Store segment in FSM
    await state.update_data(segment=segment_value, segment_name=segment_name)
    await state.set_state(AdminStates.waiting_broadcast_message)
    
    await callback.message.answer(
        f"Выбран сегмент: {segment_name}\n\n"
        "Отправьте сообщение для рассылки (текст, фото, видео, или текст с медиа).\n\n"
        "Отправьте /cancel для отмены."
    )
    await callback.answer()


@router.message(AdminStates.waiting_broadcast_message)
async def admin_broadcast_message(message: Message, state: FSMContext):
    """Receive broadcast message content"""
    data = await state.get_data()
    segment = data.get('segment')
    segment_name = data.get('segment_name')
    
    # Extract message content
    message_text = message.text or message.caption
    media_file_id = None
    
    if message.photo:
        media_file_id = message.photo[-1].file_id
    elif message.video:
        media_file_id = message.video.file_id
    
    # Get approximate recipient count
    async with get_session() as session:
        segment_enum = BroadcastSegment(segment)
        users = await admin_service.get_users_by_segment(session, segment_enum)
        recipient_count = len(users)
    
    # Store message content
    await state.update_data(
        message_text=message_text,
        media_file_id=media_file_id,
        recipient_count=recipient_count
    )
    await state.set_state(AdminStates.waiting_broadcast_timing)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Отправить сейчас", callback_data="admin:broadcast:send:now")],
        [InlineKeyboardButton(text="Запланировать", callback_data="admin:broadcast:schedule")],
        [InlineKeyboardButton(text="Отмена", callback_data="admin:menu")]
    ])
    
    await message.answer(
        f"Предпросмотр рассылки:\n\n"
        f"Сегмент: {segment_name}\n"
        f"Получателей: ~{recipient_count}\n\n"
        f"Когда отправить?",
        reply_markup=keyboard
    )


@router.callback_query(F.data == "admin:broadcast:send:now", AdminStates.waiting_broadcast_timing)
async def admin_broadcast_send_now(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Send broadcast immediately"""
    data = await state.get_data()
    segment = data.get('segment')
    message_text = data.get('message_text')
    media_file_id = data.get('media_file_id')
    
    # Create broadcast record
    async with get_session() as session:
        segment_enum = BroadcastSegment(segment)
        broadcast = await admin_service.create_broadcast(
            session=session,
            admin_id=callback.from_user.id,
            message_text=message_text,
            media_file_id=media_file_id,
            segment=segment_enum,
            scheduled_time=None
        )
        broadcast_id = broadcast.id
    
    await callback.message.edit_text(
        f"✅ Рассылка запущена!\n\n"
        f"Отправка сообщений...",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Вернуться в меню", callback_data="admin:menu")]
        ])
    )
    await callback.answer()
    
    # Send broadcast in background
    async with get_session() as session:
        result = await admin_service.send_broadcast_messages(bot, session, broadcast_id)
    
    # Notify admin of completion
    await callback.message.answer(
        f"✅ Рассылка завершена!\n\n"
        f"Отправлено: {result['sent']}\n"
        f"Ошибок: {result['failed']}\n"
        f"Всего: {result['total']}"
    )
    
    await state.clear()


@router.callback_query(F.data == "admin:broadcast:schedule", AdminStates.waiting_broadcast_timing)
async def admin_broadcast_schedule(callback: CallbackQuery, state: FSMContext):
    """Request schedule time for broadcast"""
    await state.set_state(AdminStates.waiting_schedule_time)
    
    await callback.message.answer(
        "📅 Планирование рассылки\n\n"
        "Введите дату и время отправки в формате:\n"
        "ДД.ММ.ГГГГ ЧЧ:ММ\n\n"
        "Например: 25.12.2025 15:30"
    )
    await callback.answer()


@router.message(AdminStates.waiting_schedule_time)
async def admin_broadcast_schedule_time(message: Message, state: FSMContext):
    """Parse and confirm scheduled broadcast time"""
    data = await state.get_data()
    
    try:
        # Parse datetime
        scheduled_time = datetime.strptime(message.text.strip(), "%d.%m.%Y %H:%M")
        
        # Validate future time
        if scheduled_time <= datetime.now():
            await message.answer("Время должно быть в будущем")
            return
        
        # Create scheduled broadcast
        segment = data.get('segment')
        message_text = data.get('message_text')
        media_file_id = data.get('media_file_id')
        segment_name = data.get('segment_name')
        recipient_count = data.get('recipient_count')
        
        async with get_session() as session:
            segment_enum = BroadcastSegment(segment)
            await admin_service.create_broadcast(
                session=session,
                admin_id=message.from_user.id,
                message_text=message_text,
                media_file_id=media_file_id,
                segment=segment_enum,
                scheduled_time=scheduled_time
            )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Вернуться в меню", callback_data="admin:menu")]
        ])
        
        await message.answer(
            f"✅ Рассылка запланирована!\n\n"
            f"Сегмент: {segment_name}\n"
            f"Время отправки: {scheduled_time.strftime('%d.%m.%Y %H:%M')}\n"
            f"Получателей: ~{recipient_count}",
            reply_markup=keyboard
        )
        
        await state.clear()
        
    except ValueError:
        await message.answer("Неверный формат. Используйте: ДД.ММ.ГГГГ ЧЧ:ММ")


@router.callback_query(F.data == "admin:activation")
async def admin_activation_create(callback: CallbackQuery):
    """Start activation link creation"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1 месяц", callback_data="admin:activation:duration:1")],
        [InlineKeyboardButton(text="6 месяцев", callback_data="admin:activation:duration:6")],
        [InlineKeyboardButton(text="12 месяцев", callback_data="admin:activation:duration:12")],
        [InlineKeyboardButton(text="Отмена", callback_data="admin:menu")]
    ])
    
    await callback.message.edit_text(
        "🎁 Создание активационной ссылки\n\nВыберите срок подписки:",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:activation:duration:"))
async def admin_activation_duration(callback: CallbackQuery, state: FSMContext):
    """Request number of activations"""
    duration_months = int(callback.data.split(":")[-1])
    
    await state.update_data(duration_months=duration_months)
    await state.set_state(AdminStates.waiting_activation_count)
    
    await callback.message.answer(
        f"Срок: {duration_months} месяц(ев)\n\n"
        "Введите количество активаций (сколько раз можно использовать ссылку):"
    )
    await callback.answer()


@router.message(AdminStates.waiting_activation_count)
async def admin_activation_count(message: Message, state: FSMContext, bot: Bot):
    """Generate activation link"""
    data = await state.get_data()
    duration_months = data.get('duration_months')
    
    try:
        max_activations = int(message.text.strip())
        
        if max_activations <= 0 or max_activations > 1000:
            await message.answer("Количество должно быть от 1 до 1000")
            return
        
        # Create activation link
        async with get_session() as session:
            activation_link = await admin_service.create_activation_link(
                session=session,
                admin_id=message.from_user.id,
                duration_months=duration_months,
                max_activations=max_activations
            )
        
        # Get bot username
        bot_user = await bot.get_me()
        activation_url = f"https://t.me/{bot_user.username}?start=activation_{activation_link.code}"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Вернуться в меню", callback_data="admin:menu")]
        ])
        
        await message.answer(
            f"✅ Активационная ссылка создана!\n\n"
            f"Ссылка: {activation_url}\n\n"
            f"Параметры:\n"
            f"- Срок: {duration_months} месяц(ев)\n"
            f"- Активаций: {max_activations}\n"
            f"- Использовано: 0\n\n"
            f"Скопируйте ссылку и отправьте пользователям.",
            reply_markup=keyboard
        )
        
        await state.clear()
        
    except ValueError:
        await message.answer("Введите число (количество активаций)")


@router.callback_query(F.data == "admin:withdrawals")
async def admin_withdrawals_list(callback: CallbackQuery):
    """Display pending withdrawal requests"""
    async with get_session() as session:
        withdrawals = await admin_service.get_pending_withdrawals(session)
        
        # Get partner info for each withdrawal
        keyboard_buttons = []
        
        for withdrawal in withdrawals:
            # Get partner
            partner = await session.get(Partner, withdrawal.partner_id)
            username = f"@{partner.user.username}" if partner.user.username else f"ID{partner.user_id}"
            
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=f"#{withdrawal.id}: {username} - {withdrawal.amount_rub} руб",
                    callback_data=f"admin:withdrawal:{withdrawal.id}"
                )
            ])
        
        keyboard_buttons.append([InlineKeyboardButton(text="Обновить", callback_data="admin:withdrawals")])
        keyboard_buttons.append([InlineKeyboardButton(text="Назад", callback_data="admin:menu")])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        text = f"💰 Заявки на вывод средств\n\nНовых заявок: {len(withdrawals)}"
        
        if not withdrawals:
            text += "\n\nНет новых заявок"
        
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()


@router.callback_query(F.data.regexp(r"^admin:withdrawal:\d+$"))
async def admin_withdrawal_review(callback: CallbackQuery):
    """Review specific withdrawal request"""
    withdrawal_id = int(callback.data.split(":")[-1])
    
    async with get_session() as session:
        withdrawal = await session.get(PartnerWithdrawal, withdrawal_id)
        
        if not withdrawal:
            await callback.answer("Заявка не найдена", show_alert=True)
            return
        
        partner = await session.get(Partner, withdrawal.partner_id)
        username = f"@{partner.user.username}" if partner.user.username else f"ID{partner.user_id}"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Одобрить", callback_data=f"admin:withdrawal:{withdrawal_id}:approve"),
                InlineKeyboardButton(text="❌ Отклонить", callback_data=f"admin:withdrawal:{withdrawal_id}:reject")
            ],
            [InlineKeyboardButton(text="Назад к списку", callback_data="admin:withdrawals")]
        ])
        
        await callback.message.edit_text(
            f"Заявка #{withdrawal_id}\n\n"
            f"Партнёр: {username}\n"
            f"Сумма: {withdrawal.amount_rub} руб\n"
            f"Реквизиты: {withdrawal.payment_details}\n"
            f"Баланс партнёра: {partner.available_balance_rub} руб\n"
            f"Дата заявки: {withdrawal.created_at.strftime('%d.%m.%Y %H:%M')}",
            reply_markup=keyboard
        )
        await callback.answer()


@router.callback_query(F.data.regexp(r"^admin:withdrawal:\d+:approve$"))
async def admin_withdrawal_approve(callback: CallbackQuery, bot: Bot):
    """Approve withdrawal request"""
    withdrawal_id = int(callback.data.split(":")[-2])
    
    async with get_session() as session:
        success = await admin_service.approve_withdrawal(
            session=session,
            withdrawal_id=withdrawal_id,
            admin_id=callback.from_user.id
        )
        
        if success:
            # Get withdrawal and partner for notification
            withdrawal = await session.get(PartnerWithdrawal, withdrawal_id)
            partner = await session.get(Partner, withdrawal.partner_id)
            
            # Notify partner
            await send_notification(
                bot=bot,
                user_telegram_id=partner.user.telegram_id,
                text=f"✅ Ваша заявка на вывод {withdrawal.amount_rub} руб одобрена.\n\n"
                     "Средства будут переведены в течение 24 часов."
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Вернуться к списку", callback_data="admin:withdrawals")]
            ])
            
            await callback.message.edit_text(
                f"✅ Заявка #{withdrawal_id} одобрена\n\nПартнёр будет уведомлен.",
                reply_markup=keyboard
            )
        else:
            await callback.answer("Ошибка: недостаточно средств или заявка уже обработана", show_alert=True)


@router.callback_query(F.data.regexp(r"^admin:withdrawal:\d+:reject$"))
async def admin_withdrawal_reject(callback: CallbackQuery, state: FSMContext):
    """Request rejection reason"""
    withdrawal_id = int(callback.data.split(":")[-2])
    
    await state.update_data(withdrawal_id=withdrawal_id)
    await state.set_state(AdminStates.waiting_rejection_reason)
    
    await callback.message.answer(
        f"Отклонение заявки #{withdrawal_id}\n\n"
        "Введите причину отклонения (будет отправлена партнёру):"
    )
    await callback.answer()


@router.message(AdminStates.waiting_rejection_reason)
async def admin_withdrawal_reject_reason(message: Message, state: FSMContext, bot: Bot):
    """Reject withdrawal with reason"""
    data = await state.get_data()
    withdrawal_id = data.get('withdrawal_id')
    reason = message.text.strip()
    
    async with get_session() as session:
        success = await admin_service.reject_withdrawal(
            session=session,
            withdrawal_id=withdrawal_id,
            admin_id=message.from_user.id,
            reason=reason
        )
        
        if success:
            # Get withdrawal and partner for notification
            withdrawal = await session.get(PartnerWithdrawal, withdrawal_id)
            partner = await session.get(Partner, withdrawal.partner_id)
            
            # Notify partner
            await send_notification(
                bot=bot,
                user_telegram_id=partner.user.telegram_id,
                text=f"❌ Ваша заявка на вывод {withdrawal.amount_rub} руб отклонена.\n\n"
                     f"Причина: {reason}\n\n"
                     "Средства возвращены на баланс."
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Вернуться к списку", callback_data="admin:withdrawals")]
            ])
            
            await message.answer(
                f"❌ Заявка #{withdrawal_id} отклонена\n\nПартнёр будет уведомлен.",
                reply_markup=keyboard
            )
        else:
            await message.answer("Ошибка: заявка уже обработана")
    
    await state.clear()


@router.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    """Cancel current FSM flow"""
    await state.clear()
    await message.answer("Операция отменена")

