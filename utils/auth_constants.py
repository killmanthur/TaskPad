import hashlib

# Master password hardcoded. Hash SHA-256 de 'q1w2e3r45t'.
# Permite reset de senha de qualquer usuário via "Esqueci minha senha".
# ATENÇÃO: decompilação revela essa constante. Para trocar a master
# password, edite a string abaixo e gere novo hash com:
#   python -c "import hashlib;print(hashlib.sha256(b'NOVA').hexdigest())"
_MASTER_PLAIN = "q1w2e3r45t"
MASTER_HASH = hashlib.sha256(_MASTER_PLAIN.encode("utf-8")).hexdigest()


def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


def validar_master(senha: str) -> bool:
    return hash_senha(senha) == MASTER_HASH
