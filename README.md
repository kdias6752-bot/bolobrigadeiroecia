# Bolo Brigadeiro & Cia

Site Flask responsivo com vitrine, SQLite, solicitação de encomendas, controle de capacidade e painel administrativo.

Para revisão por outra IA, consulte o [contexto do projeto e backlog inicial](CONTEXTO_PARA_IA.md).

## Rodar localmente no Windows

No PowerShell, na pasta do projeto:

```powershell
python -m pip install -r requirements.txt
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
$env:WHATSAPP_NUMBER = "55DDDNUMERO"
python criar_hash_senha.py
```

Copie o hash exibido e configure-o sem salvar a senha em arquivos:

```powershell
$env:ADMIN_PASSWORD_HASH = "COLE_O_HASH_GERADO"
flask --app app run --debug
```

O site usa por padrão o WhatsApp comercial informado no cardápio (11 99188-1498); para alterá-lo, configure `WHATSAPP_NUMBER` com código do país e DDD, somente números. O banco é criado em `confeitaria.sqlite3`; para outro local, configure `DATABASE_PATH`.

## Preparar o cardápio

Os 38 produtos do catálogo de Natal e os 68 itens de bolos, doces e Kits Festa transcritos do PDF (mais 2 kits) são importados idempotentemente na inicialização. Produtos existentes não são removidos nem têm seus preços sobrescritos; as novas colunas da base são adicionadas preservando os registros. O formulário trata preços por quilo, cento e unidade; pesos mínimos e tamanhos aparecem conforme o cardápio.

As fotos em `static/img/catalogo/` foram recortadas das páginas do PDF fornecido. O sinal de reserva exibido segue os 50% informados no cardápio. O código de identificação Pix do documento não é exposto na vitrine. Taxas/condições de entrega não foram incluídas porque o cardápio não as informa; confirme qualquer política comercial com a Bete antes de publicar.

Por padrão, a agenda aceita até 3 encomendas por dia e exige 3 dias de antecedência. O painel pode bloquear datas ou definir outra capacidade. O sinal de 50% é uma orientação para a reserva, não uma cobrança automática.

## Testes

```powershell
python -m unittest discover -s tests -v
```

## Antes de publicar

As fotos atuais foram recortadas do cardápio e algumas aparecem em mais de um produto. O mapeamento de fotos individuais ainda precisa ser revisado antes da publicação comercial definitiva.

O servidor `flask run --debug` é apenas para desenvolvimento. Para produção, configure um servidor WSGI adequado ao provedor escolhido, `SECRET_KEY` persistente, hash de senha, número comercial, HTTPS (`COOKIE_SECURE=1`) e armazenamento persistente para o SQLite e imagens. A publicação e a validação de 30 dias ainda dependem da escolha/configuração do provedor e da confirmação final de preços, fotos e políticas comerciais.

O painel agrega visualizações da página e recusas por capacidade nos últimos 30 dias sem identificar visitantes. Visualizações não são visitantes únicos; tempo economizado e pedidos que precisaram de atendimento manual devem ser anotados pela confeitaria.
