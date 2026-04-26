# JTEC Store — Backend API

Backend Django REST Framework para o e-commerce JTEC Store.

## Stack
- Python 3.12 · Django 6 · Django REST Framework 3.17
- drf-spectacular (Swagger/ReDoc)
- django-cors-headers
- SQLite (dev) → PostgreSQL (prod)

## Setup rápido

```bash
# 1. Criar e ativar venv
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Configurar variáveis de ambiente
cp .env.example .env
# Edite .env com sua chave PIX e SECRET_KEY

# 4. Aplicar migrações
python manage.py migrate

# 5. Popular produtos
python manage.py seed_products

# 6. Criar superuser (admin)
python manage.py createsuperuser

# 7. Rodar servidor
python manage.py runserver
```

## Endpoints

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/api/health/` | Health check |
| POST | `/api/orders/create/` | Criar pedido + gerar PIX |
| POST | `/api/orders/{number}/confirm/` | Confirmar pagamento |
| GET | `/api/orders/{number}/?email=` | Detalhes do pedido |
| GET | `/api/products/` | Listar produtos |
| GET | `/api/products/{slug}/` | Detalhes do produto |
| GET | `/api/docs/` | **Swagger UI** |
| GET | `/api/redoc/` | ReDoc |
| GET | `/api/schema/` | OpenAPI JSON |
| GET | `/admin/` | Django Admin |

## Documentação interativa

Acesse **http://localhost:8000/api/docs/** para o Swagger UI completo.

## Segurança implementada

- `SECRET_KEY` obrigatório via `.env` (falha explícita se ausente)
- Rate limiting: 30 req/min global, **5 req/min** para criação de pedido
- CORS restrito aos origins do `.env`
- Valores totais calculados no **backend** (nunca confia no cliente)
- `google_id` nunca retornado em endpoints públicos
- Validação estrita de `order_number` (regex `JTEC-[A-F0-9]{8}`) contra injeção
- Acesso ao detalhe do pedido exige e-mail do cliente como autenticação mínima
- Headers de segurança: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`
- Em produção: HSTS, SSL redirect, cookies seguros ativados automaticamente

## Fluxo de compra

```
Frontend                          Backend
   │                                 │
   ├─ POST /api/orders/create/ ──────►│ Valida dados
   │                                 │ Calcula total no servidor
   │                                 │ Gera PIX EMV BR Code
   │                                 │ Salva Order + OrderItems
   │◄─ { order_number, pix_payload } ─┤
   │                                 │
   │  [usuário paga via app bancário]│
   │                                 │
   ├─ POST /api/orders/{n}/confirm/ ─►│ Marca como PAID
   │◄─ { message, paid_at } ─────────┤
```

## Admin

Acesse **http://localhost:8000/admin/** com:
- Usuário: `admin`
- Senha: `jtec@admin2026`

> Troque a senha após o primeiro acesso.
