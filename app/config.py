import os
import re
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')


@lru_cache
def mongo_uri() -> str:
    return os.getenv('MONGODB_URI', 'mongodb://127.0.0.1:27017')


@lru_cache
def mongo_db_name() -> str:
    name = os.getenv('MONGODB_DB', 'aviacao_nordeste')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,63}', name):
        raise ValueError('MONGODB_DB deve ter até 63 letras, números, hífens ou sublinhados.')
    return name
