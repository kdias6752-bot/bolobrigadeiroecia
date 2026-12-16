# Contexto do projeto — Bolo Brigadeiro & Cia

Este documento é um handoff para a IA que vai revisar o projeto e organizar as pendências necessárias para concluí-lo. Leia-o junto com o código atual; se algo divergir, o código e os testes são a fonte do comportamento implementado.

## Objetivo

Construir uma vitrine mobile-first e um fluxo simples de encomendas para a confeitaria Bolo Brigadeiro & Cia. A referência visual de organização foi [Confeitaria Dama](https://confeitariadama.com.br/), mas o conteúdo, as fotos e as regras comerciais devem ser próprios da confeitaria. Não copiar textos, imagens ou identidade da referência.

O foco desta revisão é separar o que falta para uma primeira versão confiável, especialmente o mapeamento de fotos individuais por produto. A proprietária pretende usar outra IA para organizar as imagens produto a produto; não adivinhe correspondências nem substitua imagens sem evidência.

## Estado atual

- Aplicação Flask com catálogo, kits, formulário de encomenda, estimativa, link de WhatsApp, capacidade por dia e painel administrativo.
- SQLite inicializado/migrado pela aplicação; dados de catálogo são semeados idempotentemente.
- Catálogo: 106 produtos e 2 kits. São 68 itens do cardápio em PDF mais 38 produtos de Natal que já existiam.
- Dez recortes JPEG do PDF estão em `static/img/catalogo/`. Algumas imagens são reutilizadas em produtos diferentes; o mapeamento ainda é provisório.
- A página inicial e `/encomenda` foram verificadas em viewport móvel de 375 px sem rolagem horizontal.
- A suíte vigente tinha 15 testes aprovados: `python -m unittest discover -s tests -v`.
- O documento [README.md](README.md) contém instruções locais e observações para publicação.
- GitHub: repositório público criado em <https://github.com/kdias6752-bot/bolobrigadeiroecia>. O commit local inicial `712a4c6` ainda não foi enviado; a autenticação Git foi bloqueada pelo ambiente não interativo. Não afirmar que o código já está no GitHub até verificar o repositório remoto.

## Arquivos para começar

- `app.py`: fábrica Flask, rotas públicas e administrativas, regras de pedidos, migrações SQLite, CSRF e métricas.
- `dados_iniciais.py`: catálogo, preços em centavos, categorias, unidades, mínimos, fotos provisórias e semeadura.
- `templates/index.html`: vitrine, categorias, produtos, kits, destaques e contatos.
- `templates/encomenda.html` e `templates/encomenda_sucesso.html`: formulário e confirmação.
- `templates/admin.html` e `templates/admin_login.html`: painel e login da confeitaria.
- `static/img/catalogo/`: recortes locais usados atualmente.
- `tests/test_app.py`: testes do comportamento esperado, catálogo e migração.
- `README.md`: configuração e avisos comerciais/operacionais.

## Funcionalidades implementadas

1. Home com catálogo vindo do SQLite, navegação por categorias, produtos em destaque, kits, informações comerciais e links de contato.
2. Formulário de encomenda com dados do cliente/evento, seleção de produtos/kits, quantidades e observações.
3. Estimativa baseada nos preços atuais, sinal sugerido de 50% e mensagem pronta para WhatsApp após salvar o pedido.
4. Regras de unidade/quantidade: produtos por kg aceitam frações; doces por cento e produtos unitários seguem unidades próprias; há mínimo por categoria para doces gourmet.
5. Agenda com capacidade padrão de 3 encomendas/dia, bloqueio de datas e sugestão de outra data quando cheia.
6. Painel autenticado para acompanhar pedidos e atualizar estados, pagamento de sinal e agenda.
7. Migração de esquemas antigos preservando dados e importação idempotente do catálogo.

As tabelas centrais incluem `products`, `kits`, `orders`, `order_items`, `agenda` e `daily_metrics` (nomes SQL atuais em inglês). Confira o esquema diretamente em `app.py` antes de propor alterações.

## Regras e informações que ainda precisam de confirmação

Estes valores estão implementados como padrão/informação recebida, mas não devem ser tratados como política comercial definitivamente aprovada:

- Antecedência mínima de 3 dias para encomendas personalizadas.
- Capacidade de 3 encomendas por dia.
- Sinal de 50% após confirmação; é apenas uma sugestão, não há cobrança automática.
- Horários, disponibilidade e detalhes de entrega/frete.
- Tamanhos/pesos e rendimento dos itens do catálogo de Natal para os quais o cardápio não informa esses dados.
- Preços, descrições, sabores e composição dos kits: confirmar com a Bete antes da publicação comercial.

Não invente valores ausentes nem publique a chave/identificador Pix. O número de WhatsApp é o contato comercial informado no material e aparece na vitrine; ele pode ser substituído pela variável `WHATSAPP_NUMBER`.

## Pendências para decompor e priorizar

Peça à IA revisora que transforme os pontos abaixo em tarefas pequenas, com prioridade, dependências, critério verificável de aceite e indicação do que depende da proprietária:

### A. Fotos produto a produto — prioridade visual

- Montar uma relação produto → arquivo de imagem com validação visual, sem assumir que um recorte de categoria representa todos os produtos.
- Preservar os arquivos originais e não sobrescrever fotos sem necessidade.
- Não usar fotos encontradas na internet nem material da referência visual.
- Após a seleção, verificar nomes/caminhos, existência dos arquivos, texto alternativo, consistência entre home/formulário e visualização em desktop/celular.
- Manter produtos sem correspondência confirmada com imagem neutra/sem imagem, em vez de atribuir uma foto errada.
- Atualizar testes para validar caminhos reais e evitar que uma imagem removida quebre a vitrine.

### B. Revisão do catálogo

- Conferir nomes, categorias, preços, descrições, unidade, mínimo e incremento contra o PDF original e confirmações da Bete.
- Distinguir itens que são preço por kg, cento, unidade e kit.
- Identificar campos ausentes (ex.: tamanho/peso) e listar perguntas para a proprietária; não preencher por inferência.
- Confirmar quais dos itens de Natal ainda devem ficar visíveis fora da época.

### C. Regras de encomenda e experiência

- Confirmar prazo mínimo, capacidade diária, sinal, disponibilidade e condições de entrega.
- Testar validação de datas, limites por categoria, soma/estimativa e mensagem de WhatsApp em casos válidos e inválidos.
- Verificar acessibilidade básica, navegação por teclado, clareza das unidades e uso móvel.

### D. Preparação para produção (não confundir com publicação do código)

- Escolher provedor que suporte Flask e armazenamento SQLite persistente; confirmar backup e persistência das imagens.
- Desativar debug, configurar `SECRET_KEY` persistente, hash de senha administrativo, HTTPS/cookies seguros e processo WSGI.
- Revisar fluxo de recuperação/alteração de senha e configuração operacional do painel.
- Fazer deploy de teste e validar pedido ponta a ponta antes de trocar o link da bio.
- Depois do lançamento, acompanhar por 30 dias visitas, pedidos, conversões, recusas por capacidade e trabalho manual; visitas não equivalem a pessoas únicas.

## Privacidade e segurança ao trabalhar/publicar

- **Nunca versionar `confeitaria.sqlite3` nem outro banco local.** O banco local contém dados de pedido/métricas. `*.sqlite3` está ignorado por `.gitignore`.
- Não publicar `.env`, chaves, tokens, senha, hash administrativo ou credenciais. Arquivos `.env.*` também estão ignorados; `.env.example` pode ser usado somente com valores fictícios.
- O repositório foi escolhido como público; considerar todo arquivo versionado acessível a qualquer pessoa.
- Não incluir PDF original, dados de clientes, chave Pix, dumps, logs ou cache.
- Manter o seed idempotente e não apagar nem sobrescrever dados existentes sem pedido explícito.
- Não executar alterações no banco local do usuário para facilitar revisão; use os testes e bancos temporários.

## Rodar e validar localmente (Windows / PowerShell)

```powershell
python -m pip install -r requirements.txt
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
$env:WHATSAPP_NUMBER = "55DDDNUMERO"
python criar_hash_senha.py
$env:ADMIN_PASSWORD_HASH = "COLE_O_HASH_GERADO"
flask --app app run --debug
```

Em outro terminal:

```powershell
python -m unittest discover -s tests -v
```

Não reutilize senha/hash da aplicação de produção em testes. O modo `--debug` é apenas local.

## Pedido para a IA revisora

1. Faça uma leitura do estado real do repositório e dos testes antes de sugerir mudanças.
2. Entregue um backlog priorizado em: bloqueadores para avaliação visual, bloqueadores comerciais, prontidão de produção e melhorias opcionais.
3. Para cada tarefa, inclua arquivos/rotas afetados, motivo, dependências, critério de aceite/teste e informação que precisa ser confirmada pela Bete.
4. Separe fatos confirmados de hipóteses; não altere preços, fotos ou regras comerciais por conta própria.
5. Evite uma reescrita geral. Proponha mudanças pequenas e compatíveis com SQLite, os dados já existentes e os testes.
6. Aponte riscos concretos com evidência no código; não trate esta lista de contexto como substituta de uma revisão independente.
