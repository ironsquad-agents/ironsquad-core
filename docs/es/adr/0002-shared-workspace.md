# ADR 0002 — Espacio compartido configurable para los agentes

## Contexto
Los agentes necesitan un lugar común para memorias (Markdown), documentos
compartidos, archivos de configuración de las squads y notas de traspaso de
trabajo. El piloto usó un bucket de almacenamiento de objetos, pero un repositorio
Git (u otro almacenamiento) también serviría. El producto no puede imponer uno solo.

## Decisión
El espacio compartido es un **backend configurable**, elegido en el archivo de instalación:

| Backend | El historial proviene de | Uso típico |
|---|---|---|
| `s3` (y compatibles: MinIO, R2) | versionado del bucket (obligatorio) | instalaciones en AWS |
| `gcs` / `azure_blob` | versionado de objetos (obligatorio) | instalaciones en GCP / Azure |
| `git` | historial de commits; cada escritura es un commit con la identidad de la squad | equipos que quieren revisión y diffs |
| `filesystem` | ninguno (solo desarrollo y pruebas) | desarrollo local |

Todas las squads usan la misma interfaz: `read`, `write`, `list`, `history`. Los
backends deben ofrecer historial (quién escribió qué y cuándo) y nunca pueden
permitir que un agente borre contenido de forma definitiva.

### Estructura estándar (igual en todos los backends)
```
common/              solo el orchestrator escribe; todos leen
  docs/  config/
squads/<squad>/      solo la propia squad escribe; todos leen
  memory/            memorias de los agentes (.md)
  notes/             notas de trabajo e informes
handoffs/<task-id>/  artefactos ligados a una tarea (escritos por las squads de la tarea)
```
El executor solo lee.

### Comunicación entre agentes
- **La fuente de verdad de la comunicación es el tablero de tareas** (base de datos
  + cola): los agentes se comunican solo creando subtareas, así que toda interacción
  queda ordenada, aprobada cuando corresponde y auditada.
- El espacio compartido guarda **contenido**, no mensajes: memorias, documentos,
  informes y artefactos referenciados por una tarea (`handoffs/<task-id>/`).
- El almacenamiento de objetos y Git no se usan como cola de mensajes (no
  garantizan orden ni entrega atómica).

### Reglas
- Ningún secreto en el espacio compartido (el CI y la escritura hacen escaneo).
- Los permisos de escritura por carpeta los garantiza el control de acceso del
  propio backend (policy del bucket / permisos del repositorio), no solo la aplicación.

## Consecuencias
- El cliente elige el backend en `config.yaml`; cambiar de backend es copiar la
  estructura y cambiar la configuración.
- El backend `git` puede exigir pull request para `common/`, dando revisión humana a
  la configuración compartida.
