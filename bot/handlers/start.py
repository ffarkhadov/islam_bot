"""/start command handler"""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot.config import config
from bot.services.subscription_service import create_or_get_user, get_all_active_tariffs
from bot.utils.database import get_session

router = Router()


@router.message(CommandStart())
async def start_command(message: Message) -> None:
    """
    Handle /start command with optional referral code.
    
    Format: /start [partner_code]
    
    Creates user if not exists, displays welcome video and pricing options.
    """
    user = message.from_user
    if not user:
        return
    
    # Extract referral code from deep link parameter
    referral_code = None
    if message.text and len(message.text.split()) > 1:
        referral_code = message.text.split()[1]
    
    try:
        # Create or get user
        async with get_session() as session:
            await create_or_get_user(
                session, user.id, user.username
            )
            
            # Get active tariffs
            tariffs = await get_all_active_tariffs(session)
        
        # Build pricing keyboard
        keyboard_buttons = []
        for tariff in tariffs:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=tariff.name,
                    callback_data=f"buy:tariff:{tariff.duration_months}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        # Send welcome message
        welcome_text = """
🎯 Добро пожаловать в бот подписок!

Этот бот управляет доступом к закрытому каналу "Я иду от $100 к миллиарду по Исламу — без харама, открыто".

📊 Выберите тариф подписки:
"""
        
        # Send with video if configured
        if config.welcome_video_file_id:
            await message.answer_video(
                video=config.welcome_video_file_id,
                caption=welcome_text,
                reply_markup=keyboard
            )
        else:
            await message.answer(
                text=welcome_text,
                reply_markup=keyboard
            )
        
        # Store referral code in FSM state for later attribution
        if referral_code:
            from aiogram.fsm.context import FSMContext
            # Note: state would need to be passed as parameter
            # For now, we log it - full FSM integration needed
            print(f"Referral code detected: {referral_code} for user {user.id}")
        
    except Exception as e:
        # Error handling
        print(f"Error in start_command: {e}")
        await message.answer(
            "Произошла ошибка. Попробуйте позже или свяжитесь с поддержкой."
        )

