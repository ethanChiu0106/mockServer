
import random
import string
from faker import Faker

def generate_random_username(suffix_length: int = 3) -> str:
    """
    Generates a name using Faker ('zh_TW') and appends a random alphanumeric suffix.
    """
    fake = Faker('zh_TW')
    name = fake.name()
    alphanumeric_chars = string.ascii_letters + string.digits
    random_suffix = ''.join(random.choices(alphanumeric_chars, k=suffix_length))
    return f'{name}{random_suffix}'

