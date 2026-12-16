---
spec_format_version: 1
projeto: encontros-tech
date_created: 2026-12-15
last_updated: 2026-12-15
---

# Especificação da pipeline — encontros-tech

> Contrato da pipeline de CI/CD do projeto, neutro de plataforma. Criado e mantido pela skill
> `especificar-pipeline`; implementado a partir dele (ex.: `pipeline-github-actions`).
> Descreve **política** (o quê e sob qual regra), nunca **mecanismo** (sintaxe, actions, runners).
> Termos com significado fixo: ver o glossário da skill.
> Item que não se aplica recebe "Não definido — <motivo>"; nenhuma seção é omitida.

---

## 1. Visão geral

Valida toda proposta de mudança e, a cada mudança na branch principal, publica no Docker Hub uma
imagem identificada pelo commit e a implanta automaticamente no cluster DOKS (nyc1). Projeto
didático (ver `docs/trd.md`): um único ambiente, economia como restrição.

| Pipeline | Eventos de disparo | O que entrega |
|---|---|---|
| CI da aplicação | proposta de mudança; mudança na branch principal | código validado; na branch principal, imagem publicada com a tag do commit |
| Deploy | conclusão bem-sucedida do CI na branch principal; manual, informando um commit já publicado (rollback) | a versão do commit rodando no cluster e respondendo no IP público |

---

## 2. Estágios e dependências

| Pipeline | Estágio | Entrega | Depende de | Roda em |
|---|---|---|---|---|
| CI | validar | lint do código Python, testes unitários, análise estática do Dockerfile e validação dos manifests de `k8s/` aprovados | — | todos os eventos |
| CI | empacotar | imagem de contêiner construída a partir do Dockerfile | validar | todos os eventos (em proposta de mudança, só para provar que o build funciona; nada é publicado) |
| CI | publicar | imagem `docker.io/fabricioveronez/encontros-tech:<sha-do-commit>` no registry | empacotar | só mudança na branch principal |
| Deploy | implantar | manifests de `k8s/` aplicados no namespace `encontros-tech`, com a imagem do commit; rollout concluído | publicar (ou, no disparo manual, imagem do commit informado já existente no registry) | conclusão do CI na branch principal; manual |
| Deploy | verificar | aplicação respondendo no IP público do Load Balancer com a versão nova | implantar | sempre que implantar rodar |

A imagem é construída **uma vez** no CI; o deploy usa exatamente esse artefato, sem rebuild.

```mermaid
flowchart LR
  validar --> empacotar --> publicar --> implantar --> verificar
  manual([disparo manual<br/>commit já publicado]) --> implantar
```

---

## 3. Gates

| ID | Antes de | Critério | Se falhar | Bypass |
|---|---|---|---|---|
| GATE-001 | empacotar | todos os testes unitários do projeto passam | pipeline para; nada é construído nem publicado | nenhum |
| GATE-002 | empacotar | código Python passa no linter adotado pelo projeto, sem erros | pipeline para; nada é publicado | nenhum |
| GATE-003 | empacotar | Dockerfile passa na análise estática sem erros; manifests de `k8s/` são válidos contra o esquema da versão do cluster (Kubernetes 1.37) | pipeline para; nada é publicado nem implantado | nenhum |
| GATE-004 | verificar | rollout concluído com todas as réplicas desejadas (pelo menos uma) prontas, disponíveis e na versão nova, dentro de um prazo definido pela implementação | deploy falha; a estratégia de atualização mantém a versão anterior servindo (nenhuma réplica antiga sai antes da nova ficar pronta) | nenhum |

---

## 4. Ambientes e promoção

| Ordem | Ambiente | Destino | Como recebe a versão | Aprovação humana |
|---|---|---|---|---|
| 1 | único (didático) | cluster DOKS 1.37, região nyc1, namespace `encontros-tech` | automático após o CI na branch principal | não |

Não há promoção entre ambientes: existe um só (TRD).

**Rollback:** manual — disparar o Deploy informando o commit de uma versão anterior, cuja imagem já
existe no registry. Não há rebuild nem reversão de commit.

---

## 5. Identidade e acessos

| ID | Quem/qual estágio | Acessa | Nível mínimo | Tipo de credencial |
|---|---|---|---|---|
| SEC-001 | todos | repositório do projeto | leitura | identidade própria da pipeline |
| SEC-002 | publicar | Docker Hub, repositório `fabricioveronez/encontros-tech` | leitura e escrita de imagens | estática — token de acesso da conta pessoal, permissão Read & Write; em conta pessoal o token vale para todos os repositórios da conta e não pode ser restrito a um só (docs Docker, *Access token reference*, consultado em 2026-12-15) |
| SEC-003 | empacotar; implantar | Docker Hub (download das imagens base e do builder; consulta da tag a implantar) | leitura pública | a mesma credencial de SEC-002, usada para autenticar **todo** acesso ao Docker Hub, inclusive o download do builder e a consulta da tag no Deploy: o limite anônimo é de 100 downloads a cada 6 h por IP e IPs de execução de CI são compartilhados (TRD; docs Docker). Acesso anônimo foi a causa das falhas 429/401 de 2026-12-16 |
| SEC-004 | implantar | cluster DOKS (namespace `encontros-tech`) | aplicar os manifests da aplicação e acompanhar o rollout | estática — kubeconfig do cluster, gravado pelo usuário no cofre de segredos do ambiente (decisão de 2026-12-15, no lugar do token de API da DigitalOcean). O conteúdo é de responsabilidade do usuário; se for o kubeconfig emitido pela DigitalOcean, ele tem validade (7 dias por padrão) e carrega as permissões do usuário no time (acesso ao cluster inteiro). Rotação e renovação são manuais |

A pipeline **não** acessa o banco nem lê ou cria as credenciais dele: o Secret
`encontros-tech-secrets` (`DATABASE_URL`, `SECRET_KEY`) é criado no provisionamento, fora da
pipeline (TRD, ADR 002).

**Segredos:** o token de SEC-002 e o kubeconfig de SEC-004 ficam no cofre de segredos da plataforma de CI
(o kubeconfig, restrito ao ambiente) e nunca aparecem em log, artefato ou imagem.

---

## 6. Restrições operacionais

| Dimensão | Restrição |
|---|---|
| Tempo máximo | sem limite rígido |
| Orçamento de execução | limitado (projeto didático); não rodar em mudança que toque só documentação |
| Concorrência | execução nova de CI na mesma branch cancela a anterior; um deploy por vez no cluster, e um deploy em andamento nunca é cancelado |
| Onde executa | sem restrição — o endpoint do cluster é público e a pipeline não acessa o banco |
| Retenção de artefatos | a pipeline não apaga imagens do registry; as imagens por commit ficam disponíveis para rollback |

---

## 7. Critério de entrega

| ID | Pipeline | Critério verificável | Como verificar |
|---|---|---|---|
| REQ-001 | CI | imagem `docker.io/fabricioveronez/encontros-tech:<sha-do-commit>` existe no Docker Hub | consultar o registry pela tag |
| REQ-002 | Deploy | o Deployment `encontros-tech` roda a imagem do commit com todas as réplicas desejadas prontas, atualizadas e disponíveis | consultar o Deployment no cluster e comparar os contadores de status com `spec.replicas` |
| REQ-003 | Deploy | o IP público do Load Balancer responde HTTP 200 em `/` e em `/api/events/` | requisição HTTP ao IP do Service `encontros-tech` |

---

## Pendências

- [premissa] Rollback por disparo manual do Deploy informando um commit anterior — se o rollback
  for outro (ex.: só manual fora da pipeline), muda a Seção 4 e o disparo manual da Seção 1.
- [premissa] Regras de concorrência da Seção 6 — se deploys puderem ser cancelados, o cluster pode
  ficar com rollout pela metade.
- SEC-004 com kubeconfig estático: se ele vencer, o Deploy falha até o secret ser regravado.
