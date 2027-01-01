# Grupo Papelaria: robô de disparo de material escolar

Irmão do Bolso Feliz, com o mesmo motor: busca na Shopee (afiliados), filtra e pontua, escreve a frase com a IA e
publica no WhatsApp pela UAZAPI. Só publica **papelaria**, com foco no que a criança leva para o colégio.
O código partiu do Visão de Ofertas, que já é a versão de um nicho só.

**Ligado desde 30/12/2026** no grupo Papelaria Encantada. Para pausar, troque `"modo"` para `"teste"` no `settings.json`.

## O que muda em relação ao Bolso Feliz

- **34 categorias em rodízio** (`apps/api/rodizio.py`), da lista de material do Fundamental 1 e 2 mais os extras (marca-texto pastel, post-it, estojos, canetas coloridas, fichários).
  Lápis de cor, lápis de escrever, borracha, régua, kits de caneta e mochilas saem mais vezes; cadernos, uns 1 em cada 10.
  Categoria sem produto aprovado é pulada por 2 horas.
- **Categoria da vez** (`REGRAS` no mesmo arquivo): na vez da mochila só sai mochila, na vez do kit só sai kit.
- **Filtro de nome** (`settings.json`):
  - `nome_deve_conter`: o produto precisa ter um destes termos.
  - `nome_nao_pode_conter`: barra lápis de olho, régua de energia, caneta touch, cola quente etc.
  - `exige_junto`: termos ambíguos só valem com complemento (mochila precisa ser escolar, infantil...).
  - Agenda e planner de ano vencido são barrados sozinhos.
- **Ritmo:** até 7 mensagens por hora, com uns 8 minutos entre um produto e outro, das 9h às 22h. Ajuste em `data/ritmo.json`.
- **Produtos:** R$ 8 a R$ 500, nota mínima 4,7, 100 vendas ou mais, comissão de 10% ou mais e de pelo menos R$ 3 por venda (R$ 1,50 em papelaria fofa, estojo box e canetas de ponta dupla) (`comissao_minima` e `comissao_minima_reais` em `data/ritmo.json`).
- **Menor preço primeiro** (`priorizar_menor_preco`): em cada categoria sai o produto mais barato entre os aprovados.
  Nota, vendas, desconto e comissão só decidem entre produtos da mesma faixa de R$ 5.
- **Mochilas** têm regra própria (`KIT_MOCHILA` e `AJUSTES_MOCHILA` em `rodizio.py`): kit com rodinhas, lancheira e estojo,
  de R$ 150 a R$ 500, sem priorizar o mais barato; mínimo de 10 vendas.
- **Repetição:** 30 dias sem repetir; se faltar produto inédito, pode repetir um enviado há mais de 72 horas.
- **Assinatura:** `BRAND` em `apps/api/modules/copywriter/writer.py`.

## Segredos (Settings → Secrets and variables → Actions)

| Nome | Valor |
| --- | --- |
| `SHOPEE_APP_ID` / `SHOPEE_APP_SECRET` | app de afiliado da Shopee (pode ser o mesmo do Bolso Feliz) |
| `UAZAPI_URL` | Server URL do painel da UAZAPI |
| `UAZAPI_INSTANCE_TOKEN` | token da instância (o número que vai publicar) |
| `WHATSAPP_GROUP_ID` | ID do grupo de papelaria (termina em `@g.us`) |
| `GROQ_API_KEY` | opcional: IA grátis da Groq para a frase de abertura |

## Ligar

1. Crie os segredos.
2. Em **Actions → Papelaria → Run workflow**, rode `whats-status`, `whats-grupos` (mostra o ID do grupo) e `testar`
   (monta uma mensagem e mostra, sem enviar).
3. Troque `"modo"` para `"automatico"` no `settings.json`.
4. Rode **Actions → Plantao → Run workflow** uma vez. Ele se reagenda sozinho.

Para pausar, volte `"modo"` para `"teste"`.

## Testar no computador

```
cd apps/api
pip install -r requirements.txt
python papelaria.py testar
```
