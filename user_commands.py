import datetime
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardButton, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, extract
from database import get_db
from models import Expense
from technical_commands import check_date, correct_date, check_numbers, correct_list

user_router = Router()


class DeleteExpenses(StatesGroup):
    waiting_for_expense_delete = State()


class WaitingDate(StatesGroup):
    waiting_for_date = State()


@user_router.message(CommandStart())
async def cmd_start(message: Message):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text='Удалить расходы', callback_data='expense_delete'),
        InlineKeyboardButton(text='Посмотреть расходы за день', callback_data='expense_today'),
        InlineKeyboardButton(text='Посмотреть расходы за месяц', callback_data='expense_month'),
    )
    builder.adjust(1)

    await message.answer('Приветствую. Здесь ты можешь записывать свои расходы.\nСписок допустимых команд:',
                         reply_markup=builder.as_markup())


@user_router.callback_query(F.data == 'expense_delete')
async def expense_waiting_date(callback: CallbackQuery, state: FSMContext):

    await state.set_state(WaitingDate.waiting_for_date)
    await callback.message.edit_text('Укажите дату в формате год-месяц-день:')


@user_router.message(WaitingDate.waiting_for_date, F.text)
async def await_number_of_expenses(message: Message, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text='Удалить расходы', callback_data='expense_delete'),
        InlineKeyboardButton(text='Посмотреть расходы за день', callback_data='expense_today'),
        InlineKeyboardButton(text='Посмотреть расходы за месяц', callback_data='expense_month'),
    )
    builder.adjust(1)

    await state.clear()

    if await check_date(message.text):
        text = await correct_date(message.text)
    else:
        await message.answer('Дата введена некорректно.',
                             reply_markup=builder.as_markup())
        return

    try:
        date_search = datetime.date(*text)

    except TypeError:
        await  message.answer('Дата введена некорректно.',
                              reply_markup=builder.as_markup())
        return

    await state.set_state(DeleteExpenses.waiting_for_expense_delete)


    async with get_db() as db:
        id_expenses = (await db.scalars(select(Expense).where(Expense.date==date_search, Expense.user_id == message.from_user.id))).all()

    lst_expenses = []
    for mess in id_expenses:
        lst_expenses.append(f'{mess.id}. {mess.summa} {mess.description}')

    await message.answer('\n'.join(lst_expenses))
    await message.answer('Введи номер расхода, который хочешь удалить. Если расходов несколько, перечисли их номера через запятую:')


@user_router.message(DeleteExpenses.waiting_for_expense_delete, F.text)
async def delete_expenses(message: Message, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text='Удалить расходы', callback_data='expense_delete'),
        InlineKeyboardButton(text='Посмотреть расходы за день', callback_data='expense_today'),
        InlineKeyboardButton(text='Посмотреть расходы за месяц', callback_data='expense_month'),
    )
    builder.adjust(1)

    await state.clear()

    if await check_numbers(message.text):
        text = await correct_list(message.text)
    else:
        await message.answer('Число(а) введены некорректно.',
                             reply_markup=builder.as_markup())
        return

    for num in text:
        async with get_db() as db:
            expense = (await db.scalars(select(Expense).where(Expense.id==int(num), Expense.user_id == message.from_user.id))).first()

            if expense is None:
                await message.answer('Номер введен некорректно.',
                                     reply_markup=builder.as_markup())
                return

            else:
                await db.delete(expense)
                await db.commit()
    if len(text) > 1:
        await message.answer(f'Расходы {text} удалены.',
                             reply_markup=builder.as_markup())
    else:
        await message.answer(f'Расход номер {text} удален.',
                             reply_markup=builder.as_markup())


@user_router.callback_query(F.data=='expense_today')
async def get_expenses_today(callback: CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text='Удалить расходы', callback_data='expense_delete'),
        InlineKeyboardButton(text='Посмотреть расходы за месяц', callback_data='expense_month'),
    )
    builder.adjust(1)

    await callback.answer()

    now = datetime.date.today()
    year = datetime.date.today().year

    async with get_db() as db:
        expenses = (await db.scalars(select(Expense).where(
            extract('year', Expense.date) == year,
            Expense.date==now,
            Expense.user_id == callback.from_user.id))
        ).all()

    lst_expenses = []
    for mess in expenses:
        lst_expenses.append(f'{mess.id}. {mess.summa} {mess.description}')

    if len(lst_expenses) == 0:
        await callback.message.edit_text('За сегодня трат не найдено.',
                                         reply_markup=builder.as_markup())
    else:
        await callback.message.edit_text(f'Расходы за сегодня:\n'+'\n'.join(lst_expenses),
                                     reply_markup=builder.as_markup())


@user_router.callback_query(F.data == 'expense_month')
async def get_expense_month(callback: CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text='Удалить расходы', callback_data='expense_delete'),
        InlineKeyboardButton(text='Посмотреть расходы за день', callback_data='expense_today'),
    )
    builder.adjust(1)

    month = datetime.date.today().month
    year = datetime.date.today().year

    async with get_db() as db:
        res = (await db.scalars(select(Expense.summa).where(
            extract('year', Expense.date) == year,
            extract('month', Expense.date)==month,
            Expense.user_id == callback.from_user.id))
        ).all()


    await callback.message.edit_text(f'Итого за текущий месяц:\n{sum(res)}',
                                     reply_markup=builder.as_markup())


@user_router.message()
async def adding_expense(message: Message):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text='Удалить расходы', callback_data='expense_delete'),
        InlineKeyboardButton(text='Посмотреть расходы за день', callback_data='expense_today'),
        InlineKeyboardButton(text='Посмотреть расходы за месяц', callback_data='expense_month'),
    )
    builder.adjust(1)

    text = message.text.split()

    try:
        summa = int(text[0])
    except ValueError:
        await message.answer('Трата введена некорректно.')
        return

    description = ' '.join(text[1:])
    now = datetime.date.today()

    async with get_db() as db:
        new_expense = Expense(user_id = message.from_user.id ,summa=summa, description=description,date=now)

        db.add(new_expense)
        await db.commit()

    await message.answer('Добавлен новый расход.',
                         reply_markup=builder.as_markup())