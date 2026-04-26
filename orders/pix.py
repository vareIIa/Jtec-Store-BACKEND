"""
Gerador de PIX BR Code conforme padrão EMV QR Code do Banco Central do Brasil.
Especificação: https://www.bcb.gov.br/content/estabilidadefinanceira/forumpixtestes/
"""
import re
import unicodedata
from decimal import Decimal


# ─── EMV helpers ──────────────────────────────────────────────────────────────

def _field(id_: str, value: str) -> str:
    """Formata um campo EMV: ID (2) + LEN (2, zero-padded) + VALUE."""
    return f"{id_}{len(value):02d}{value}"


def _crc16(data: str) -> str:
    """CRC-16/CCITT-FALSE conforme especificação Bacen (polinômio 0x1021, init 0xFFFF)."""
    crc = 0xFFFF
    for char in data.encode("utf-8"):
        crc ^= char << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return format(crc, "04X")


def _sanitize(text: str, max_len: int) -> str:
    """Remove acentos, caracteres especiais e limita o comprimento."""
    # Normaliza para ASCII (remove acentos)
    normalized = unicodedata.normalize("NFKD", text)
    ascii_str = normalized.encode("ASCII", "ignore").decode("ASCII")
    # Remove caracteres inválidos no EMV (apenas alfanumérico e espaço)
    clean = re.sub(r"[^A-Za-z0-9 ]", "", ascii_str)
    return clean[:max_len].strip()


# ─── Gerador principal ────────────────────────────────────────────────────────

def generate_pix_payload(
    *,
    key: str,
    merchant_name: str,
    merchant_city: str,
    amount: Decimal,
    order_number: str,
    description: str = "JTEC Store",
) -> str:
    """
    Gera o payload PIX (BR Code / EMV QR Code) para pagamento único (dinâmico).

    Args:
        key: Chave PIX do recebedor (e-mail, CPF, CNPJ, telefone, aleatória).
        merchant_name: Nome do beneficiário (máx 25 chars, sem acentos).
        merchant_city: Cidade do beneficiário (máx 15 chars, sem acentos).
        amount: Valor da transação em Decimal (ex: Decimal("149.90")).
        order_number: Identificador do pedido para rastreamento.
        description: Descrição opcional que aparece no app bancário.

    Returns:
        String do payload PIX pronto para encode em QR Code.
    """
    if not key:
        raise ValueError("PIX_KEY não configurada no .env")

    # Sanitiza campos de texto para ASCII puro (requisito EMV)
    name_clean = _sanitize(merchant_name, 25)
    city_clean = _sanitize(merchant_city, 15)
    desc_clean = _sanitize(description, 40)
    # txid: apenas alfanumérico, máx 25 chars (referência da transação)
    txid = re.sub(r"[^A-Za-z0-9]", "", order_number)[:25] or "***"

    # ── Merchant Account Information (tag 26) ────────────────────────────
    mai_gui = _field("00", "br.gov.bcb.pix")
    mai_key = _field("01", key)
    mai_info = _field("02", desc_clean) if desc_clean else ""
    mai_value = mai_gui + mai_key + mai_info
    merchant_account_info = _field("26", mai_value)

    # ── Additional Data Field Template (tag 62) ───────────────────────────
    # Tag 05 = Reference Label (txid visível no comprovante)
    additional_data = _field("62", _field("05", txid))

    # ── Monta payload sem CRC ─────────────────────────────────────────────
    amount_str = f"{amount:.2f}"

    payload_no_crc = (
        _field("00", "01")                    # Payload Format Indicator
        + _field("01", "12")                  # Point of Initiation: 12=dinâmico (único uso)
        + merchant_account_info               # 26: PIX key
        + _field("52", "0000")                # MCC: 0000 = não categorizado
        + _field("53", "986")                 # Transaction Currency: 986 = BRL
        + _field("54", amount_str)            # Transaction Amount
        + _field("58", "BR")                  # Country Code
        + _field("59", name_clean)            # Merchant Name
        + _field("60", city_clean)            # Merchant City
        + additional_data                     # 62: Reference Label
        + "6304"                              # CRC tag + len placeholder
    )

    crc = _crc16(payload_no_crc)
    return payload_no_crc + crc
