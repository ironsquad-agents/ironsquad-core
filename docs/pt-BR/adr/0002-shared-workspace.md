# ADR 0002 — Espaço compartilhado configurável para os agentes

## Contexto
Os agentes precisam de um local comum para memórias (Markdown), documentos
compartilhados, arquivos de configuração das squads e notas de passagem de
trabalho. O piloto usou um bucket de armazenamento de objetos, mas um repositório
Git (ou outro armazenamento) também serviria. O produto não pode impor um só.

## Decisão
O espaço compartilhado é um **backend configurável**, escolhido no arquivo de instalação:

| Backend | O histórico vem de | Uso típico |
|---|---|---|
| `s3` (e compatíveis: MinIO, R2) | versionamento do bucket (obrigatório) | instalações na AWS |
| `gcs` / `azure_blob` | versionamento de objetos (obrigatório) | instalações no GCP / Azure |
| `git` | histórico de commits; cada gravação é um commit com a identidade da squad | times que querem revisão e diffs |
| `filesystem` | nenhum (só desenvolvimento e testes) | desenvolvimento local |

Todas as squads usam a mesma interface: `read`, `write`, `list`, `history`. Os
backends precisam oferecer histórico (quem gravou o quê e quando) e nunca podem
permitir que um agente apague conteúdo definitivamente.

### Estrutura padrão (igual em todos os backends)
```
common/              só o orchestrator grava; todos leem
  docs/  config/
squads/<squad>/      só a própria squad grava; todos leem
  memory/            memórias dos agentes (.md)
  notes/             notas de trabalho e relatórios
handoffs/<task-id>/  artefatos ligados a uma tarefa (gravados pelas squads da tarefa)
```
O executor só lê.

### Comunicação entre agentes
- **A fonte da verdade da comunicação é o quadro de tarefas** (banco + fila): os
  agentes falam entre si apenas criando subtarefas, então toda interação é
  ordenada, aprovada quando necessário e auditada.
- O espaço compartilhado guarda **conteúdo**, não mensagens: memórias, documentos,
  relatórios e artefatos referenciados por uma tarefa (`handoffs/<task-id>/`).
- Armazenamento de objetos e Git não são usados como fila de mensagens (não
  garantem ordem nem entrega atômica).

### Regras
- Nenhum segredo no espaço compartilhado (o CI e a gravação fazem varredura).
- As permissões de gravação por pasta são garantidas pelo controle de acesso do
  próprio backend (policy do bucket / permissões do repositório), não só pela aplicação.

## Consequências
- O cliente escolhe o backend no `config.yaml`; trocar de backend é copiar a
  estrutura e mudar a configuração.
- O backend `git` pode exigir pull request para `common/`, dando revisão humana à
  configuração compartilhada.
