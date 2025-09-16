
import random
import string

def generate_random_username(length: int = 5) -> str:
    """Generate a random username of a given length."""
    letters = string.ascii_letters
    return ''.join(random.choice(letters) for i in range(length))
