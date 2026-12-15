# Vagas 15 — Jovem Aprendiz em Ponta Grossa + home office

Ferramenta de linha de comando que varre as entidades de aprendizagem, os sites de
emprego e os portais das empresas que você pediu, filtra **vagas de Jovem Aprendiz
para 15 anos** em **Ponta Grossa/PR ou home office** e gera um relatório pronto
para abrir no navegador.

> **Importante:** aos 15 anos a única contratação permitida é como **Jovem Aprendiz**
> (Lei 10.097/2000, 14 a 24 anos, com escola e curso de formação). Estágio exige
> 16 anos e trabalho comum exige 16+ (sem atividades insalubres/noturnas).
> O relatório mostra vagas de aprendiz e sinaliza “confirmar idade” quando o anúncio
> não informa a faixa etária.

## Site público

O site está publicado no GitHub Pages e pode ser aberto por qualquer pessoa:

**https://m100-rose.github.io/vagas15/**

Ele mostra as últimas vagas encontradas, com busca e filtros, e continua no ar mesmo
com o computador desligado. A atualização automática roda no seu PC às **01:00,
12:00 e 18:00** e publica o resultado no endereço acima. Se o PC estiver desligado
no horário, o site permanece com a última atualização até a próxima execução.

- Repositório do projeto: **https://github.com/M100-ROSE/vagas15**
- Para publicar manualmente depois de uma busca: `publicar_agora.bat`
- O site público é estático: não tem o botão “Atualizar agora” nem a barra ao vivo
  do site local; quem visita só precisa abrir o link.

Se quiser que a atualização aconteça **sem depender do seu PC**, existe um workflow
pronto em `docs/github-actions-publicar-site.yml`. Ele precisa ser ativado no GitHub
e o token precisa da permissão `workflow` (veja a seção de deploy no fim do README).

## O que ele coleta

| Grupo | Fonte | Como | Situação |
|---|---|---|---|
| Entidades de Aprendizagem | **CIEE/PR** | API da vitrine de vagas (`tipoVaga=APRENDIZ`) | ✅ coleta (hoje: 0 em PG/PR) |
| Entidades de Aprendizagem | **ESPRO** | Vitrine pública (ATS HunterHero) | ✅ coleta |
| Entidades de Aprendizagem | **IEL / Emprega Indústria** | API pública (jovem aprendiz, PR, cidade filtrada) | ✅ coleta (hoje: 0 em PG) |
| Entidades de Aprendizagem | **Nube** | Busca pública (retorna muito; filtro local) | ✅ coleta |
| Entidades de Aprendizagem | **ISBET** | API pública do Paraná | ✅ coleta |
| Entidades de Aprendizagem | **Renapsi** | Portal Pandapé (anúncios recentes) | ✅ coleta |
| Entidades de Aprendizagem | **GERAR** | Página filtrada Aprendiz + Ponta Grossa | ✅ coleta |
| Entidades de Aprendizagem | **Companhia de Estágios** | Vitrine de Jovem Aprendiz | ✅ coleta |
| Entidades de Aprendizagem | **Senac PR** | Página “Quero ser Aprendiz” | 🔗 acesso direto (não publica vitrine) |
| Entidades de Aprendizagem | **SENAI** | Programa Jovem Aprendiz | 🔗 acesso direto (não publica vitrine única) |
| Entidades de Aprendizagem | **Instituto Tibagi** | Site do programa | 🔗 acesso direto (Curitiba/região) |
| Entidades de Aprendizagem | **Fundação Mudes** | Plataforma própria (RJ) | 🔗 acesso direto |
| Entidades de Aprendizagem | **Instituto João Bittar** | Página do programa (Uberlândia) | 🔗 acesso direto |
| Entidades de Aprendizagem | **Agência do Trabalhador PR** | Serviço estadual de vagas | 🔗 acesso direto (exige navegador) |
| Entidades de Aprendizagem | **SINE** | Portal Gov.br | 🔗 acesso direto (via Emprega Brasil/app) |
| Entidades de Aprendizagem | **Emprega Brasil** | Portal do governo / SINE | 🔗 acesso direto (TLS bloqueado para automação) |
| Sites de Emprego | **Gupy** | API do portal (Ponta Grossa + remotas) | ✅ coleta |
| Sites de Emprego | **Indeed** | Cloudflare | 🔗 acesso direto (bloqueia robô) |
| Sites de Emprego | **InfoJobs** | HTML da página de PG + filtro home office | ✅ coleta |
| Sites de Emprego | **Vagas.com** | Buscas nacionais por palavra-chave, filtradas por região | ✅ coleta |
| Sites de Emprego | **LinkedIn** | Authwall | 🔗 acesso direto (exige login) |
| Sites de Emprego | **Catho** | Busca de Jovem Aprendiz em Ponta Grossa | ✅ coleta |
| Sites de Emprego | **Trabalha Brasil** | Vagas de PG (2 páginas) | ✅ coleta |
| Sites de Emprego | **Empregare** | Busca por palavra-chave (1ª página) | ✅ coleta |
| Sites de Emprego | **BNE** | Vagas de PG (primeiras páginas) | ✅ coleta |
| Sites de Emprego | **Jooble** | 403 para automação | 🔗 acesso direto |
| Sites de Emprego | **Glassdoor** | Bloqueio anti-robô | 🔗 acesso direto |
| Portais de Empresas | **Grupo Muffato** | API interna do portal Recrut.ai | ✅ coleta |
| Portais de Empresas | **Condor / Grupo Zonta** | API pública do Portal de Talentos Senior | ✅ coleta |
| Portais de Empresas | **Lojas MM** | JSON Inertia embutido em `/vagas` | ✅ coleta |
| Portais de Empresas | **Daju** | ATS Abler via Playwright + Chrome | ✅ coleta |
| Portais de Empresas | **Panvel / varejo PG** | Gupy (Panvel) + atalho de varejo | ✅ coleta via Gupy |

As fontes marcadas como **acesso direto** não puderam ser raspadas (login, Cloudflare
ou ausência de vitrine pública). O relatório entrega o link já com os filtros prontos
para você abrir no navegador. A Daju usa o Chrome instalado na máquina; sem navegador
(ou com `--sem-navegador`) ela também vira acesso direto.

### Palavras-chave das buscas

Por padrão, as buscas usam: **Jovem Aprendiz, Aprendiz Administrativo, Aprendiz de
Comércio, Aprendiz Industrial, Adolescente Aprendiz e Primeiro Emprego** (troque com
`--palavras`). “Primeiro Emprego” é buscado, mas **não** libera vaga sozinho: o filtro
continua exigindo a palavra *aprendiz* no anúncio — aos 15 anos, só o Jovem Aprendiz é
permitido. Vagas que pedem 16/17/18+ anos continuam removidas (visíveis com
`--incluir-restritas`).

## Instalação

Requisitos: Python 3.10+ (testado no 3.14) e, para a Daju, Google Chrome instalado.

```powershell
cd C:\Users\seu-usuario\Desktop\vagas15

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

# Opcional: só é necessário se você NÃO tiver o Chrome instalado.
# O código tenta `channel="chrome"` e depois o Chromium do Playwright.
# playwright install chromium
```

## Uso

```powershell
# busca completa (Ponta Grossa + home office)
python main.py

# já abre o relatório no navegador
python main.py --abrir
```

No Windows também dá para **dar dois cliques em `rodar.bat`**: ele usa o `.venv`
(se existir), roda a busca completa e abre o relatório.

Outros exemplos:

```powershell
# só algumas fontes
python main.py --fontes gupy,ciee,infojobs,vagas,daju

# outras palavras-chave de busca (separadas por vírgula)
python main.py --palavras "Jovem Aprendiz,Aprendiz Administrativo,Primeiro Emprego"

# sem vagas remotas
python main.py --sem-home-office

# incluir cidades num raio de ~100 km (Carambeí, Castro, Telêmaco Borba etc.)
python main.py --proximas

# mostrar também vagas que pedem 16/17/18+ anos (para você saber o que existe)
python main.py --incluir-restritas

# não abrir navegador (Daju vira link)
python main.py --sem-navegador

# listar as fontes e os nomes usados em --fontes
python main.py --listar-fontes
```

### Saída

Tudo é gravado em `saida/`:

| Arquivo | Conteúdo |
|---|---|
| `vagas.html` | relatório visual, com busca, filtro por fonte e “só home office” |
| `vagas.csv` | planilha (separador `;`, UTF-8 com BOM, abre no Excel) |
| `vagas.json` | dados completos + status de cada fonte + removidas por idade |

O relatório traz:

- cards com cargo, empresa, local, salário (quando publicado), data e link direto;
- selos de **home office**, **banco de talentos**, **confirmar idade** e
  **ensino médio completo**;
- seção “Fontes consultadas” com o que foi coletado, o que está sem vagas e o que
  só pode ser acessado pelo navegador;
- lista recolhível das vagas removidas pelo filtro de idade (16/17/18+);
- atalhos de cadastro no CIEE, Senac, ESPRO e Emprega Brasil.
## Site local + atualização automática

O projeto inclui um site que serve o relatório mais recente e um agendador do
Windows que refaz a busca **todo dia às 01:00, 12:00 e 18:00**:

| Endereço | Para quê |
|---|---|
| `http://localhost:8787` | abrir no próprio computador |
| `http://192.168.1.8:8787` | abrir no celular/outro PC na mesma rede Wi-Fi |

O site tem uma barra fixa no topo com a quantidade de vagas, quantas são home
office, a hora da última atualização e a próxima execução. Ela é atualizada
sozinha; quando chega uma geração nova, a página recarrega. O botão **Atualizar
agora** dispara uma busca na hora (liberado apenas para a rede local).

Também ficam disponíveis:

- `http://localhost:8787/vagas.csv` — baixar a planilha;
- `http://localhost:8787/vagas.json` — baixar os dados completos;
- `http://localhost:8787/api/status` — status em JSON (usado pela barra ao vivo);
- `http://localhost:8787/api/vagas` — vagas + fontes em JSON.

### Instalar as tarefas do Windows (uma vez)

```powershell
cd C:\Users\seu-usuario\Desktop\vagas15
powershell -ExecutionPolicy Bypass -File instalar_agendamento.ps1
```

O instalador cria duas tarefas para o usuário atual:

| Tarefa | Quando roda | O que faz |
|---|---|---|
| `Vagas15 - Atualizar` | todo dia às **01:00**, **12:00** e **18:00** | roda `atualizar.py` sem janela e regrava `saida/` |
| `Vagas15 - Site` | **ao fazer login** | sobe o site na porta **8787** (e já é iniciado agora) |

As tarefas usam `StartWhenAvailable`: se o PC estiver desligado no horário, a
execução perdida roda quando ele voltar. Como as tarefas são do tipo
*interativo*, elas precisam do usuário logado (não rodam com a sessão fechada).

Para remover as tarefas e parar o site:

```powershell
powershell -ExecutionPolicy Bypass -File desinstalar_agendamento.ps1
```

### Comandos manuais

```powershell
# abrir o site agora (e abrir o navegador)
.\iniciar_site.bat

# rodar uma busca agora e atualizar o site
.\atualizar_agora.bat
```

O servidor também busca na primeira vez que sobe sem dados, ou se os dados
tiverem mais de 6 horas. Durante uma atualização, o site continua no ar com a
última versão: os arquivos são gravados de forma atômica e há uma trava em
`saida/.atualizando.lock` para o agendador e o site não rodarem ao mesmo tempo.

### Logs e diagnóstico

| Arquivo | Conteúdo |
|---|---|
| `logs/atualizacao.log` | cada execução agendada, com data, total de vagas e erros |
| `logs/servidor.log` | início do site, requisições e falhas de atualização |

Se o site não abrir: confira se a tarefa `Vagas15 - Site` está em execução
(`Get-ScheduledTask -TaskName "Vagas15*"`) e veja `logs/servidor.log`. Se o
celular não abrir, libere o Python no firewall do Windows para redes privadas e
confirme que está na mesma Wi-Fi. Feche outros programas que estejam usando a
porta 8787.

> O site é **local/rede doméstica**, não é publicado na internet. Para acessar
> fora de casa seria necessário um servidor público ou um túnel (Cloudflare
> Tunnel, ngrok etc.), com as devidas proteções de acesso.

## Como o filtro funciona

1. **Aprendiz:** o título ou a descrição precisa falar em `aprendiz`,
   `jovem aprendiz`, `menor aprendiz` ou `aprendizagem`.
2. **Local:** cidade igual a Ponta Grossa (ou cidades próximas com `--proximas`)
   **ou** vaga marcada como remota/home office. “Híbrido” não conta como home office.
3. **Idade:** procura padrões como `14 a 24 anos`, `a partir de 18 anos`,
   `maiores de 18`, `18+`, `entre 16 e 22`, `ter 18 anos`. Se a idade mínima for
   **maior que 15**, a vaga é removida (e listada no relatório). Se o anúncio não
   informar idade, a vaga entra com o selo **confirmar idade** — confira antes.
4. **Banco de talentos:** vagas de cadastro futuro (ex.: Lojas MM 2027/2028) entram
   marcadas, porque não são contratação imediata.
5. **Deduplicação:** mesmo cargo + empresa + cidade em fontes diferentes vira um
   card só, com a nota “Também publicado em: …”.

## Testes

```powershell
python -m unittest discover -s tests -v
```

Os testes cobrem o filtro de idade (faixas, mínimos, “X anos de mercado” não é
idade), as palavras de aprendiz e as regras de local/home office.

## Estrutura do projeto

```text
vagas15/
├─ main.py                 # atalho: python main.py
├─ rodar.bat               # dois cliques: roda e abre o relatório
├─ servidor.py             # site Flask (porta 8787) + APIs + barra ao vivo
├─ atualizar.py            # execução agendada, sem janela, com log
├─ publicar_site.py        # publica a última geração no GitHub Pages
├─ atualizar_agora.bat     # busca manual e atualiza o site local
├─ publicar_agora.bat      # publica a última geração no site público
├─ iniciar_site.bat        # sobe o site local e abre o navegador
├─ instalar_agendamento.ps1    # cria as tarefas 01:00/12:00/18:00 + login
├─ desinstalar_agendamento.ps1 # remove as tarefas e para o site
├─ docs/
│  └─ github-actions-publicar-site.yml  # workflow opcional para a nuvem
├─ requirements.txt
├─ vagas15/
│  ├─ cli.py               # argumentos e saída no terminal
│  ├─ runner.py            # orquestra fontes, filtros, dedupe e ordenação
│  ├─ filters.py           # idade, local, home office, palavras de aprendiz
│  ├─ update.py            # run + gravação com trava de concorrência
│  ├─ models.py            # modelo Job + normalização de texto/datas
│  ├─ http.py              # sessão requests com retry e encoding
│  ├─ report.py            # HTML, CSV e JSON (gravação atômica)
│  └─ sources/
│     ├─ gupy.py           # API do portal Gupy (inclui Panvel)
│     ├─ ciee.py           # API da vitrine do CIEE
│     ├─ espro.py          # vitrine pública do ESPRO (HunterHero)
│     ├─ iel.py            # API do IEL / Emprega Indústria
│     ├─ nube.py           # busca pública do Nube
│     ├─ isbet.py          # API pública do ISBET (PR)
│     ├─ gerar.py          # página filtrada do GERAR
│     ├─ companhia.py      # vitrine da Companhia de Estágios
│     ├─ renapsi.py        # portal Pandapé da Renapsi
│     ├─ infojobs.py       # HTML da página de Ponta Grossa + home office
│     ├─ vagascom.py       # buscas nacionais do Vagas.com
│     ├─ catho.py          # busca de Jovem Aprendiz do Catho (PG)
│     ├─ trabalhabrasil.py # vagas de PG do Trabalha Brasil
│     ├─ empregare.py      # busca do Empregare
│     ├─ bne.py            # vagas de PG do BNE
│     ├─ muffato.py        # API do Recrut.ai
│     ├─ condor.py         # API pública do Portal Senior do Condor
│     ├─ lojasmm.py        # JSON Inertia das Lojas MM
│     ├─ daju.py           # ATS Abler via Playwright
│     └─ manual.py         # Senac, SENAI, Tibagi, Mudes, Bittar, SINE, Indeed, LinkedIn, Jooble, Glassdoor, Panvel
├─ tests/
│  └─ test_filters.py      # testes de idade, local e palavras-chave
├─ logs/                   # atualizacao.log e servidor.log (fora do git)
└─ saida/                  # gerado na execução (fora do git)
```

## Candidatura assistida + aviso de vaga nova no WhatsApp

Toda atualização compara as vagas com a geração anterior: o que não estava lá ganha o
selo **vaga nova** no relatório e pode te avisar no WhatsApp.

### 1) Configure seu arquivo privado (só no seu PC)

```powershell
Copy-Item privado.exemplo.json privado.json
notepad privado.json   # nome, e-mail, telefone, cidade e caminho do currículo PDF
```

O `privado.json`, o currículo e o perfil do navegador ficam no **`.gitignore`** —
nunca vão para o GitHub público. Não precisa colocar CPF/documentos.

### 2) Aviso no WhatsApp (gratuito, via CallMeBot)

1. No WhatsApp, adicione o número do CallMeBot (mostrado em callmebot.com) e envie
   `I allow callmebot to send me messages`;
2. Eles respondem com a sua chave; coloque `whatsapp_telefone` (com DDD, só números,
   ex.: `5542999999999`) e `whatsapp_apikey` no `privado.json`;
3. Pronto: a cada atualização (01:00/12:00/18:00 ou busca manual), vaga nova = mensagem
   no seu WhatsApp. Sem configurar, o aviso simplesmente não é enviado.

### 3) Se candidatar com o formulário preenchido

```powershell
python candidatar.py --indice 3            # 3ª vaga da lista atual
python candidatar.py --titulo "Panvel"     # por trecho do título/empresa
python candidatar.py --link "https://..."  # endereço direto
```

Ele abre a vaga no Chrome (perfil próprio em `navegador_perfil/` — faça login na
Gupy/Catho uma vez e fica salvo), tenta preencher nome/e-mail/telefone/cidade e anexa
seu PDF. **Ele nunca clica em enviar**: você confere e envia pelo botão do site.
Depois do login, aperte Enter na janela do script para ele preencher de novo.

> Limite honesto: cada site tem seu fluxo (conta, testes, CAPTCHA). Por isso o envio é
> assistido, com você revisando — automação total violaria os termos de vários sites e
> poderia bloquear sua conta.

## Limitações e manutenção

- Os sites mudam. Se uma fonte começar a devolver 0 ou erro, rode
  `python main.py --fontes <nome>` e confira o detalhe no terminal/HTML.
- **CIEE:** a API é nacional; hoje não há vagas de aprendiz no Paraná. O detalhe no
  relatório mostra o total do Brasil, o total do PR e o total da cidade.
- **InfoJobs:** a busca por palavra-chave + cidade é ignorada pelo site; o coletor lê
  a página de Ponta Grossa e a página de home office e filtra por título.
- **Vagas.com:** a busca é nacional; o filtro de cidade/home office é feito localmente.
- **Muffato:** a API wildcard do Recrut.ai devolve todas as vagas; o filtro é local.
- **Daju:** a API do Abler exige um token anti-robô (`x-proxy-guard-token`) gerado por
  JavaScript. O Playwright carrega a página, captura o token e busca a lista. Se o
  Chrome não estiver disponível, a fonte vira acesso direto.
- **Indeed/LinkedIn/Jooble/Glassdoor:** bloqueiam automação (Cloudflare/authwall/403);
  não há coleta confiável sem login/API oficial. Os links abrem a busca filtrada.
- **Senac/SENAI/Tibagi/Mudes/Bittar/SINE/Agência PR/Emprega Brasil:** são canais de
  cadastro/encaminhamento, não vitrines públicas por cidade. Os links levam ao cadastro
  ou ao serviço correto.
- **Nube:** a busca pública devolve milhares de resultados de uma vez; o filtro de
  aprendiz/cidade/idade é feito localmente. **IEL:** a API limita `per_page` a 50.
  **Empregare:** só a primeira página da busca é lida (a paginação responde 404).
  **Condor:** a API do Senior casa por tokens (ex.: “Aprendiz de Comércio” volta muita
  coisa); o filtro de aprendiz no título é local. **Renapsi:** só os anúncios mais
  recentes do portal são lidos; use o link para buscar por cidade.
- Home office para 15 anos é raro e muitas empresas exigem residência em outro estado;
  confira no anúncio se há restrição de localidade.
- Use com responsabilidade: os dados são públicos, mas respeite os termos de uso de
  cada site e não faça requisições em massa. O script já usa pausas e uma requisição
  por página.

## Atualização na nuvem (opcional)

Hoje a publicação no GitHub Pages é feita pelo seu PC, junto com as tarefas das
01:00, 12:00 e 18:00. Para atualizar mesmo com o computador desligado, use o
workflow pronto em `docs/github-actions-publicar-site.yml`:

1. Autorize o GitHub CLI a criar workflows:
   ```powershell
   gh auth refresh -s workflow
   ```
2. Copie o workflow para o lugar certo e envie:
   ```powershell
   New-Item -ItemType Directory -Force .github\workflows | Out-Null
   Copy-Item docs\github-actions-publicar-site.yml .github\workflows\publicar-site.yml
   git add .github\workflows\publicar-site.yml
   git commit -m "ci: atualiza o site pela nuvem"
   git push
   ```
3. No GitHub, abra **Settings → Pages** e confirme que a origem é
   **GitHub Actions** (o workflow já publica o site).

Com isso, o GitHub roda a busca nos horários agendados (UTC: 04:00, 15:00 e 21:00,
equivalentes a 01:00, 12:00 e 18:00 em Brasília) e publica sozinho. O horário do
GitHub pode atrasar alguns minutos em períodos de fila.

## Aviso

Projeto independente, sem vínculo com CIEE, Senac, ESPRO, Gupy, Indeed, LinkedIn,
InfoJobs, Vagas.com, Grupo Muffato, Lojas MM ou Daju. As vagas mudam a qualquer
momento: o relatório é um ponto de partida, não uma garantia de contratação.
