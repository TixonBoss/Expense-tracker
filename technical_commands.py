async def check_date(string):
    try:
        [int(num) for num in string.split('-')]
        return True

    except ValueError:
        return False


async def correct_date(string):
    return [int(num) for num in string.split('-')]


async def check_numbers(list_numbers):
    try:
        [int(num) for num in list_numbers.split(',')]
        return True

    except ValueError:
        return False


async def correct_list(list_number):
    return [int(num) for num in list_number.split(',')]