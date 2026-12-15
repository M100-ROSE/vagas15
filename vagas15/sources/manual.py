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


class EsproSource(ManualSource):
    name = "espro"
    label = "ESPRO"
    link = "https://app.hunterhero.io/ats/site/espro/candidates/registration"
    description = "Banco de talentos do ESPRO."
    reason = (
        "O site não tem lista pública de vagas: redireciona para o cadastro no banco de talentos. "
        "Crie a conta para concorrer às vagas de aprendiz."
    )


class EmpregaBrasilSource(ManualSource):
    name = "empregabrasil"
    label = "Portal Emprega Brasil"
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
