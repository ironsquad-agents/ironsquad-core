# IronSquad Agents — Core

**Language / Idioma:** [English](README.md) · [Português (BR)](README.pt-BR.md) · [Español](README.es.md)

Plataforma open core que opera un equipo de tecnología formado por agentes de IA,
organizados en **squads**. Los agentes reciben solicitudes por chat y correo
electrónico, actúan sobre la infraestructura en la nube solo mediante políticas y
aprobación humana, y mantienen un registro de auditoría completo de todo lo que hacen.

## Squads

| Squad | Propósito |
|---|---|
| Orchestrator | Recibe solicitudes, coordina las squads y responde a quien solicitó |
| Access | VPN, usuarios de base de datos y accesos IAM |
| AWS-Ops | Reinicios, despliegues, DNS y parámetros |
| Observability | Monitoreo de salud y alertas (solo lectura) |
| FinOps | Seguimiento de costos, informes y oportunidades de ahorro |
| DevSecOps | Vulnerabilidades, secretos expuestos y cumplimiento de configuraciones |
| Executor | Único componente con permisos en la nube; ejecuta las tareas aprobadas |

## Principios

- **El cliente no necesita repositorio.** El producto se distribuye como imágenes de
  contenedor versionadas y un chart de Helm. La configuración de instalación vive en
  un único archivo; las reglas de negocio (aprobadores, políticas, cuentas, recursos
  protegidos, niveles de autonomía) son datos en la base del producto, gestionados
  por la API de administración.
- **Toda solicitud requiere una política y una aprobación.** Los tipos de solicitud desconocidos se rechazan (falla cerrada).
- **Los monitores nunca deciden por sí solos.** Analizan y solicitan una decisión.
- **Sin credenciales fijas.** Cada carga de trabajo usa su propia identidad; solo el executor asume roles en las cuentas de destino.

## Estructura

```
core/        orchestrator, executor, motor de aprobación, auditoría, conectores, API de administración
squads/      un paquete por squad (interfaz de extensión)
config/      archivo de configuración de instalación de ejemplo
migrations/  esquema de la base de datos (se aplica automáticamente al iniciar)
deploy/helm/ chart de Helm
docs/        documentación y ADRs (docs/en, docs/pt-BR, docs/es)
```

## Mantenedor

IronSquad Agents es creado, desarrollado y mantenido por **[CorExpert](https://www.corexpert.com.br)**.

## Licencia

Apache License 2.0 — ver [LICENSE](LICENSE). Las contribuciones requieren firmar el
[Acuerdo de Licencia de Contribuidor](CLA.es.md).
