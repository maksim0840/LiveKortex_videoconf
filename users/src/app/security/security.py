import asyncio

from pwdlib import PasswordHash

# Получаем рекомендуемый алгоритм хэширования (Argon2)
_password_hasher = PasswordHash.recommended()

# Фиктивный пароль, нужен для проверки пароля несуществующего аккаунта - проверка производиться всегда
# по задержке ответа сервера пользователь не сможет определить, существует аккаунт или нет (она всегда одинаковая)
_dummy_password_hash = _password_hasher.hash("dummy-password-for-missing-accounts")


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_password_hasher.hash, password)


async def verify_password(password: str, password_hash: str | None) -> bool:
    result = await asyncio.to_thread(
        _password_hasher.verify,
        password,
        password_hash if password_hash is not None else _dummy_password_hash,
    )
    return password_hash is not None and result
