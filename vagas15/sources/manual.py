from __future__ import annotations

from ..filters import Config
from .base import Source


class ManualSource(Source):
    """Fonte sem vitrine raspável: entrega o link direto com os filtros prontos."""

    kind = "manual"
    reason = ""

    def fetch(self, session, cfg: Config):
        return self.result([], status="manual", detail=self.reason, raw_count=0)


class SenacSource(ManualSource):
    name = "senac"
    label = "Senac PR"
    link = "https://www.pr.senac.br/aprendizagem/quero-ser-aprendiz"
    description = "Aprendizagem comercial do Senac PR."
    reason = (
        "Instituição de aprendizagem: não publica vitrine de vagas por cidade. "
        "A inscrição do candidato é pelo 'Quero ser Aprendiz'; as vagas chegam pelas empresas parceiras."
    )


class SenaiSource(ManualSource):
    name = "senai"
    label = "SENAI"
    link = "https://www.senai.portaldaindustria.com.br/para-voce/voce-jovem-aprendiz"
    description = "Programa Jovem Aprendiz do SENAI."
    reason = (
        "O SENAI forma aprendizes para empresas parceiras e não mantém uma vitrine única de vagas. "
        "O link abre o programa nacional; para turmas do Paraná, veja também o Senai PR no link do IEL."
    )


class InstitutoTibagiSource(ManualSource):
    name = "tibagi"
    label = "Instituto Tibagi"
    link = "https://institutotibagi.org.br/sobre.php"
    description = "Programa de aprendizagem do Instituto Tibagi."
    reason = (
        "O Instituto Tibagi atende principalmente Curitiba e região e divulga o cadastro pelo site/WhatsApp. "
        "Não há vitrine pública por cidade; use o link para conhecer o programa e se cadastrar."
    )


class FundacaoMudesSource(ManualSource):
    name = "mudes"
    label = "Fundação Mudes"
    link = "https://mudes.org.br/"
    description = "Programa Jovem Aprendiz da Fundação Mudes."
    reason = (
        "A Fundação Mudes atua principalmente no Rio de Janeiro. O cadastro e as vagas ficam na "
        "plataforma própria; abra o link e procure 'Jovem Aprendiz'."
    )


class InstitutoJoaoBittarSource(ManualSource):
    name = "joaobittar"
    label = "Instituto João Bittar"
    link = "https://www.institutojoaobittar.edu.br/jovem-aprendiz/"
    description = "Programa Jovem Aprendiz do Instituto João Bittar."
    reason = (
        "O Instituto João Bittar atua em Uberlândia/MG e regiões. O link abre a página do programa, "
        "com o cadastro do candidato e as orientações de inscrição."
    )


class AgenciaTrabalhadorSource(ManualSource):
    name = "agenciapr"
    label = "Agência do Trabalhador PR"
    link = (
        "https://www.trabalho.pr.gov.br/servicos/Trabalho/Vagas/"
        "Procurar-vagas-de-emprego-na-Agencia-do-Trabalhador-xv3Kb5N1"
    )
    description = "Vagas da Agência do Trabalhador do Paraná."
    reason = (
        "O serviço estadual exige navegador e não expõe uma API pública simples. "
        "Abra o link e filtre por Ponta Grossa; a unidade local também atende presencialmente."
    )


class SineSource(ManualSource):
    name = "sine"
    label = "SINE"
    link = "https://www.gov.br/pt-br/servicos/buscar-emprego-no-sistema-nacional-de-emprego-sine"
    description = "Sistema Nacional de Emprego (SINE)."
    reason = (
        "O SINE concentra o atendimento pelo Emprega Brasil, aplicativo Carteira Digital e postos locais. "
        "O link explica como buscar vagas e agendar atendimento na Agência do Trabalhador."
    )


class EmpregaBrasilSource(ManualSource):
    name = "empregabrasil"
    label = "Emprega Brasil"
    link = "https://empregabrasil.mte.gov.br/"
    description = "Portal do governo federal (SINE / Agência do Trabalhador)."
    reason = (
        "O portal bloqueou a conexão TLS automatizada. Acesse pelo navegador e procure a "
        "Agência do Trabalhador de Ponta Grossa (vagas do SINE e Carteira de Trabalho Digital)."
    )


class LinkedinSource(ManualSource):
    name = "linkedin"
    label = "LinkedIn"
    link = (
        "https://www.linkedin.com/jobs/search/?keywords=jovem%20aprendiz"
        "&location=Ponta%20Grossa%2C%20Paran%C3%A1%2C%20Brasil&f_TPR=r2592000"
    )
    description = "LinkedIn Vagas (filtro: jovem aprendiz, Ponta Grossa, últimos 30 dias)."
    reason = (
        "O LinkedIn exige login para mostrar resultados de busca (authwall). "
        "O link já abre a busca filtrada; veja também as vagas públicas das empresas."
    )


class IndeedSource(ManualSource):
    name = "indeed"
    label = "Indeed"
    link = "https://br.indeed.com/jobs?q=jovem+aprendiz&l=Ponta+Grossa%2C+PR&fromage=30"
    description = "Indeed (filtro: jovem aprendiz, Ponta Grossa, últimos 30 dias)."
    reason = (
        "O Indeed bloqueia acesso automatizado com Cloudflare (inclusive navegador headless). "
        "Abra o link no navegador para ver as vagas."
    )


class JoobleSource(ManualSource):
    name = "jooble"
    label = "Jooble"
    link = "https://br.jooble.org/vagas-de-emprego/jovem-aprendiz/Ponta%20Grossa"
    description = "Jooble (filtro: jovem aprendiz, Ponta Grossa)."
    reason = (
        "O Jooble responde 403 para requisições automatizadas. O link abre a busca de jovem aprendiz "
        "em Ponta Grossa no navegador."
    )


class GlassdoorSource(ManualSource):
    name = "glassdoor"
    label = "Glassdoor"
    link = "https://www.glassdoor.com.br/Job/jovem-aprendiz-vagas-SRCH_KO0,13.htm"
    description = "Glassdoor (busca por jovem aprendiz)."
    reason = (
        "O Glassdoor bloqueia a coleta automatizada. Abra o link e ajuste a localização para "
        "Ponta Grossa, PR."
    )


class PanvelSource(ManualSource):
    name = "panvel"
    label = "Panvel (varejo)"
    link = "https://lojaspanvel.gupy.io/"
    description = "Página de carreiras da Panvel, rede de farmácias do Sul."
    reason = (
        "A Panvel usa a Gupy; a fonte Gupy já vasculha o portal, mas o link direto permite conferir "
        "as vagas de aprendiz e de loja por cidade."
    )


class VarejoPontaGrossaSource(ManualSource):
    name = "varejo"
    label = "Varejo em Ponta Grossa"
    link = "https://portal.gupy.io/job-search/term=jovem%20aprendiz"
    description = "Atalho para vagas de aprendiz em redes de varejo da região."
    reason = (
        "Supermercados, farmácias e lojas de Ponta Grossa publicam em portais próprios (Gupy, ATS) "
        "e muitas vezes não aparecem nas buscas por cidade. Confira também Condor, Muffato, Panvel e Lojas MM."
    )
