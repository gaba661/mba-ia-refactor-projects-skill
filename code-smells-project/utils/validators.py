"""Validação de entrada por recurso (compartilhada entre criação e atualização)."""
from utils.constants import (
    CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN, STATUS_VALIDOS,
)
from utils.errors import ValidationError


def _eh_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _para_id(valor):
    """Aceita inteiro ou string numérica; devolve None se inválido."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, str) and valor.strip().isdigit():
        return int(valor)
    return None


def validar_produto(dados, completo=True):
    """completo=True (criação) também aplica tamanho do nome e lista de categorias."""
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    for campo, mensagem in (("nome", "Nome é obrigatório"),
                            ("preco", "Preço é obrigatório"),
                            ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    if not isinstance(descricao, str):
        raise ValidationError("Descrição deve ser texto")
    if not _eh_numero(preco):
        raise ValidationError("Preço deve ser numérico")
    if not _eh_numero(estoque):
        raise ValidationError("Estoque deve ser numérico")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if completo:
        if len(nome) < NOME_PRODUTO_MIN:
            raise ValidationError("Nome muito curto")
        if len(nome) > NOME_PRODUTO_MAX:
            raise ValidationError("Nome muito longo")
        if categoria not in CATEGORIAS_VALIDAS:
            raise ValidationError("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))
    elif not isinstance(categoria, str):
        raise ValidationError("Categoria deve ser texto")

    return {"nome": nome, "descricao": descricao, "preco": preco,
            "estoque": estoque, "categoria": categoria}


def validar_busca(args):
    filtros = {"termo": args.get("q", ""), "categoria": args.get("categoria", None),
               "preco_min": args.get("preco_min", None), "preco_max": args.get("preco_max", None)}
    for campo in ("preco_min", "preco_max"):
        if filtros[campo]:
            try:
                filtros[campo] = float(filtros[campo])
            except ValueError:
                raise ValidationError("Parâmetro " + campo + " inválido")
    return filtros


def validar_usuario(dados):
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not all(isinstance(v, str) for v in (nome, email, senha)):
        raise ValidationError("Nome, email e senha devem ser texto")
    return {"nome": nome, "email": email, "senha": senha}


def validar_login(dados):
    dados = dados if isinstance(dados, dict) else {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha or not isinstance(email, str) or not isinstance(senha, str):
        raise ValidationError("Email e senha são obrigatórios")
    return email, senha


def validar_pedido(dados):
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    usuario_id = _para_id(usuario_id)
    if usuario_id is None:
        raise ValidationError("Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens do pedido inválidos")

    itens_validos = []
    for item in itens:
        produto_id = _para_id(item.get("produto_id")) if isinstance(item, dict) else None
        quantidade = item.get("quantidade") if isinstance(item, dict) else None
        if produto_id is None or not isinstance(quantidade, int) or isinstance(quantidade, bool) \
                or quantidade <= 0:
            raise ValidationError(
                "Item inválido: produto_id e quantidade (inteiro maior que zero) são obrigatórios")
        itens_validos.append({"produto_id": produto_id, "quantidade": quantidade})
    return usuario_id, itens_validos


def validar_status(dados):
    dados = dados if isinstance(dados, dict) else {}
    novo_status = dados.get("status", "")
    if not isinstance(novo_status, str) or novo_status not in STATUS_VALIDOS:
        raise ValidationError("Status inválido")
    return novo_status


def validar_query_admin(dados):
    dados = dados if isinstance(dados, dict) else {}
    query = dados.get("sql", "")
    if not query:
        raise ValidationError("Query não informada")
    if not isinstance(query, str):
        raise ValidationError("Query inválida")
    if not query.strip().upper().startswith("SELECT"):
        raise ValidationError("Apenas consultas SELECT são permitidas")
    return query
