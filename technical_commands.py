async def check_date(string):
    try:
        [int(num) for num in string.split('-')]
        return True

    except ValueError:
        return False


async def correct_date(string):
    return [int(num) for num in string.split('-')]