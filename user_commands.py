from datetime import datetime, date
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardButton, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, extract
from database import get_db
from models import Expense
from technical_commands import check_date, correct_date


user_router = Router()


class AddingExpenses(StatesGroup):
    waiting_for_expense = State()


class DeleteExpenses(StatesGroup):
    waiting_for_expense_delete = State()


class WaitingDate(StatesGroup):
    waiting_for_date = State()


class WaitingDateForSearch(StatesGroup):
    waiting_date_for_search = State()


class WaitingMonth(StatesGroup):
    waiting_month = State()


@user_router.message(CommandStart())
async def cmd_start(message: Message):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text='Удалить расходы', callback_data='expense_delete'),
        InlineKeyboardButton(text='Посмотреть расходы за день', callback_data='expense_today'),
        InlineKeyboardButton(text='Посмотреть расходы за месяц', callback_data='expense_month'),
    )
    builder.adjust(1)

    await message.answer('Приветствую. Бот создан для запсиси своих расходов.\nСписок допустимых команд:',
                         reply_markup=builder.as_markup())


@user_router.callback_query(F.data == 'expense_delete')
async def expense_waiting_date(callback: CallbackQuery, state: FSMContext):

    await state.set_state(WaitingDate.waiting_for_date)
    await callback.message.edit_text('Укажите дату в формате год-месяц-день:')


@user_router.message(WaitingDate.waiting_for_date, F.text)
async def await_number_of_expenses(message: Message, state: FSMContext):

    await state.clear()

    if await check_date(message.text):
        text = await correct_date(message.text)
    else:
        await message.answer('Дата введена некорректно.')
        return

    await state.set_state(DeleteExpenses.waiting_for_expense_delete)

    date_search = date(*text)

    async with get_db() as db:
        id_expenses = (await db.scalars(select(Expense).where(Expense.date==date_search))).all()

    lst_expenses = []
    for mess in id_expenses:
        lst_expenses.append(f'{mess.id}. {mess.summa} {mess.description}')

    await message.answer('\n'.join(lst_expenses))
    await message.answer('Введите номер(а) расхода(ов), которые желаете удалить через запятую:')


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

    if await check_date(message.text):
        text = await correct_date(message.text)
    else:
        await message.answer('Число(а) введены некорректно.')
        return

    for num in text:
        async with get_db() as db:
            expense = (await db.scalars(select(Expense).where(Expense.id==int(num)))).first()

            await db.delete(expense)
            await db.commit()
    if len(text) > 1:
        await message.answer(f'Расходы {text} удалены.')
    else:
        await message.answer(f'Расход номер {int(text)} удален.')

    await message.answer('Меню действий:',
                         reply_markup=builder.as_markup())


@user_router.callback_query(F.data=='expense_today')
async def await_date(callback: CallbackQuery, state: FSMContext):

    await state.set_state(WaitingDateForSearch.waiting_date_for_search)
    await callback.message.edit_text('Введите дату в формате год-месяц-день:')


@user_router.message(WaitingDateForSearch.waiting_date_for_search, F.text)
async def get_expenses(message: Message, state: FSMContext):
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
        await message.answer('Дата введена некорректно')
        return

    date_search = date(*text)

    async with get_db() as db:
        expenses = (await db.scalars(select(Expense).where(Expense.date==date_search, Expense.user_id == message.from_user.id))).all()

    lst_expenses = []
    for mess in expenses:
        lst_expenses.append(f'{mess.id}. {mess.summa} {mess.description}')

    await message.answer(f'Расходы за {message.text}:\n'+'\n'.join(lst_expenses))
    await message.answer('Меню действий:',
                         reply_markup=builder.as_markup())


@user_router.callback_query(F.data=='expense_month')
async def await_month(callback: CallbackQuery, state: FSMContext):
    await state.set_state(WaitingMonth.waiting_month)
    await callback.message.edit_text('Введите номер месяца:')


@user_router.message(WaitingMonth.waiting_month, F.text)
async def get_expense_month(message: Message, state: FSMContext):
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
        await message.answer('Дата введена некорректно.')
        return

    text = int(*text)

    if text > 12:
        await message.answer('В году всего 12 месяцев.')
        return

    async with get_db() as db:
        search_month = (await db.scalars(select(Expense).where(extract('month', Expense.date)==text))).all()

    lst_month = []
    for dates in search_month:
        lst_month.append(f'{dates.id}. {dates.sum} {dates.description}')

    await message.answer(f'Ваши расходы за {text} месяц:\n' + '\n'.join(lst_month))
    await message.answer('Меню действий:',
                         reply_markup=builder.as_markup())

@user_router.message()
async def adding_expense(message: Message):

    text = message.text.split()
    summa = int(text[0])
    description = ' '.join(text[1:])
    now = datetime.now()

    async with get_db() as db:
        new_expense = Expense(user_id = message.from_user.id ,summa=summa, description=description,date=now.date())

        db.add(new_expense)
        await db.commit()

    await message.answer('Добавлен новый расход.')