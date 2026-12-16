from getpass import getpass

from werkzeug.security import generate_password_hash


password = getpass("Crie a senha do painel (mínimo 12 caracteres): ")
confirmation = getpass("Repita a senha: ")
if len(password) < 12:
    raise SystemExit("A senha precisa ter pelo menos 12 caracteres.")
if password != confirmation:
    raise SystemExit("As senhas não conferem.")

print(generate_password_hash(password))
