# IronSquad Agents — Core

**Language / Idioma:** [English](README.md) · [Português (BR)](README.pt-BR.md) · [Español](README.es.md)

Plataforma open core que opera um time de tecnologia formado por agentes de IA,
organizados em **squads**. Os agentes recebem pedidos por chat e email, atuam na
infraestrutura de nuvem somente por meio de políticas e aprovação humana e mantêm
uma trilha de auditoria completa de tudo o que fazem.

## Squads

| Squad | Finalidade |
|---|---|
| Orchestrator | Recebe pedidos, coordena as squads e responde a quem pediu |
| Access | VPN, usuários de banco de dados e acessos IAM |
| AWS-Ops | Restarts, deploys, DNS e parâmetros |
| Observability | Monitoramento de saúde e alertas (somente leitura) |
| FinOps | Acompanhamento de custos, relatórios e oportunidades de economia |
| DevSecOps | Vulnerabilidades, segredos expostos e conformidade de configurações |
| Executor | Único componente com permissões na nuvem; executa as tarefas aprovadas |

## Princípios

- **O cliente não precisa de repositório.** O produto é distribuído como imagens de
  container versionadas e um chart Helm. As configurações de instalação ficam em um
  único arquivo; as regras de negócio (aprovadores, políticas, contas, recursos
  protegidos, níveis de autonomia) são dados no banco do produto, gerenciados pela
  API de administração.
- **Todo pedido exige uma política e uma aprovação.** Tipos de pedido desconhecidos são negados (falha fechada).
- **Monitores nunca decidem sozinhos.** Eles analisam e pedem uma decisão.
- **Sem credenciais fixas.** Cada carga de trabalho usa identidade própria; somente o executor assume papéis nas contas de destino.

## Estrutura

```
core/        orchestrator, executor, motor de aprovação, auditoria, conectores, API de administração
squads/      um pacote por squad (interface de extensão)
config/      arquivo de configuração de instalação de exemplo
migrations/  esquema do banco (aplicado automaticamente na inicialização)
deploy/helm/ chart Helm
docs/        documentação e ADRs (docs/en, docs/pt-BR, docs/es)
```

## Mantenedor

O IronSquad Agents é criado, desenvolvido e mantido pela **[CorExpert](https://www.corexpert.com.br)**.

## Licença

Apache License 2.0 — veja [LICENSE](LICENSE). Contribuições exigem a assinatura do
[Acordo de Licença de Contribuidor](CLA.pt-BR.md).
