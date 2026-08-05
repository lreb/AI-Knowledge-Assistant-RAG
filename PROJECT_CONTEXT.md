# AI Knowledge Assistant (Local RAG + Agent)

## Objetivo del proyecto

Desarrollar un asistente de inteligencia artificial local que sea capaz de:

* Indexar documentos técnicos almacenados en una carpeta local.
* Buscar información relevante dentro de miles de páginas de manuales PDF.
* Responder preguntas utilizando el contenido de los documentos.
* Citar las fuentes (documento, sección y página).
* Complementar las respuestas con búsquedas en Internet cuando sea necesario.
* Servir como un asistente técnico para diagnóstico, resolución de problemas y consulta de documentación.

El sistema estará diseñado principalmente para documentación técnica (manuales automotrices Toyota, EWD, Repair Manuals, TSB, documentación de software, SQL, AWS, Angular, .NET, etc.).

---

# Visión de la arquitectura

```text
                    Internet
                        │
              ┌─────────┴─────────┐
              │                   │
        DuckDuckGo/Tavily     Sitios oficiales
              │                   │
              └─────────┬─────────┘
                        │
                 AI Agent (LangGraph)
                        │
        ┌───────────────┼────────────────┐
        │               │                │
        │          Vector Database       │
        │               │                │
        │         Manuales PDF           │
        │         EWD Toyota             │
        │         Repair Manuals         │
        │         TSB                    │
        │         Diagramas              │
        │         Código fuente          │
        │         Notas personales       │
        │
        ▼
      Local LLM (Ollama)
        Qwen3 / Gemma
```

---

# Objetivos funcionales

## Fase 1

* Indexar automáticamente documentos PDF.
* Responder preguntas usando únicamente documentos locales.
* Citar fuentes.

## Fase 2

* Soporte para Word, Excel y Markdown.
* OCR para PDFs escaneados.
* Reindexación automática.

## Fase 3

* Agente con herramientas.
* Búsqueda web.
* Comparación entre documentación local y resultados de Internet.

## Fase 4

* Memoria de conversaciones.
* Historial de diagnósticos.
* Aprendizaje basado en notas del usuario.

---

# Tecnologías principales

## LLM local

### Ollama

**Propósito**

Ejecutar modelos de lenguaje completamente local.

**Ventajas**

* Sin costo.
* Privacidad total.
* Fácil administración de modelos.
* Compatible con API OpenAI.

**Instalación**

```bash
ollama serve
ollama pull qwen3:8b
```

**Modelo recomendado**

| Modelo              | Uso                  |
| ------------------- | -------------------- |
| Qwen3:4B            | Rápido               |
| **Qwen3:8B**        | Balance ideal        |
| Gemma3:12B          | Mayor razonamiento   |
| DeepSeek R1 Distill | Diagnóstico complejo |

---

# Framework RAG

## LlamaIndex

**Propósito**

Construcción de sistemas de recuperación documental.

**Razones**

* Excelente soporte para PDFs.
* Integración nativa con ChromaDB.
* Manejo de metadatos.
* Citación de fuentes.
* Indexación incremental.

**Paquete**

```bash
pip install llama-index
```

---

# Orquestación de agentes

## LangGraph

**Propósito**

Crear agentes que puedan tomar decisiones y utilizar herramientas.

**Capacidades**

* Buscar documentos.
* Buscar Internet.
* Combinar resultados.
* Elegir estrategias de respuesta.
* Ejecutar flujos de diagnóstico.

**Paquete**

```bash
pip install langgraph
```

---

# Base vectorial

## ChromaDB

**Propósito**

Almacenar embeddings de documentos.

**Razones**

* Open source.
* Persistencia local.
* Muy rápida.
* No requiere servidor.
* Fácil integración con LlamaIndex.

**Paquete**

```bash
pip install chromadb
```

**Estructura**

```text
/chroma_db
    collections/
    embeddings/
    metadata/
```

---

# Modelo de embeddings

## nomic-embed-text

**Propósito**

Convertir texto en vectores semánticos.

**Razones**

* Excelente calidad.
* Funciona localmente con Ollama.
* Muy bueno para documentación técnica.

**Instalación**

```bash
ollama pull nomic-embed-text
```

---

# Procesamiento de documentos

## PyMuPDF

**Propósito**

Extracción de texto y páginas de PDF.

**Paquete**

```bash
pip install pymupdf
```

---

## Docling

**Propósito**

Extracción estructurada de documentos.

**Capacidades**

* PDF
* Word
* PowerPoint
* Tablas
* Encabezados
* Estructura del documento

**Paquete**

```bash
pip install docling
```

---

# OCR

## Tesseract OCR

**Propósito**

Leer PDFs escaneados.

**Uso**

```text
PDF escaneado
        ↓
OCR
        ↓
Texto
        ↓
Embeddings
        ↓
ChromaDB
```

**Paquete Python**

```bash
pip install pytesseract
```

---

# Búsqueda web

## DuckDuckGo Search

**Propósito**

Búsqueda gratuita sin API.

**Paquete**

```bash
pip install duckduckgo-search
```

---

## Tavily (opcional)

Mejor calidad para agentes.

---

# Interfaz de usuario

## Open WebUI

**Propósito**

Interfaz web para conversar con el asistente.

**Ventajas**

* Open source.
* Compatible con Ollama.
* Soporte RAG.
* Gestión de documentos.
* Historial.

**Instalación**

Docker o Python.

---

# Lenguaje del proyecto

## Python 3.12+

**Razones**

* Ecosistema IA.
* LlamaIndex.
* LangGraph.
* ChromaDB.
* OCR.
* Automatización.

---

# Estructura del proyecto

```text
ai-knowledge-assistant/

│
├── README.md
├── requirements.txt
├── .env
│
├── knowledge/
│   ├── Toyota/
│   ├── Corolla/
│   ├── Tacoma/
│   ├── Camry/
│   ├── SQL/
│   ├── DotNet/
│   ├── Angular/
│   ├── AWS/
│   └── Notes/
│
├── data/
│   ├── chroma_db/
│   ├── cache/
│   └── logs/
│
├── src/
│   ├── ingestion/
│   ├── indexing/
│   ├── retrieval/
│   ├── agents/
│   ├── websearch/
│   ├── ui/
│   ├── utils/
│   └── config/
│
├── tests/
│
└── scripts/
```

---

# Componentes del sistema

## 1. Ingestion Service

Responsabilidad

* Detectar archivos nuevos.
* Leer PDFs.
* Extraer texto.
* Obtener metadatos.

Entrada

```text
knowledge/**/*.pdf
```

Salida

```json
{
  "file": "Repair Manual.pdf",
  "page": 421,
  "section": "Vehicle Speed Sensor",
  "text": "..."
}
```

---

## 2. Indexing Service

Responsabilidad

* Dividir documentos en chunks.
* Crear embeddings.
* Guardar en ChromaDB.

Configuración inicial

```python
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
```

---

## 3. Retrieval Engine

Responsabilidad

* Buscar documentos relevantes.
* Ranking semántico.
* Devolver contexto.

Ejemplo

Pregunta

> Tacoma P0500 VSS ECM recibe 0

Recupera

* Repair Manual p.421
* EWD p.198
* TSB VSS
* Combination Meter

---

## 4. AI Agent

Responsabilidad

Decidir qué herramientas utilizar.

Flujo

```text
Pregunta

↓

Buscar documentos

↓

¿Suficiente información?

↓

Sí → Responder

↓

No

↓

Buscar Internet

↓

Combinar resultados

↓

Responder
```

---

## 5. Citation Engine

Cada respuesta debe incluir referencias.

Ejemplo

```text
Según el Repair Manual de Tacoma 2012,
el circuito VSS hacia el ECM pasa por el
Combination Meter.

Fuentes

- Repair Manual.pdf (p.421)
- EWD.pdf (p.198)
```

---

# Flujo completo

## Indexación

```text
Nuevo PDF

↓

PyMuPDF / Docling

↓

Texto

↓

Chunking

↓

Embeddings

↓

ChromaDB
```

## Consulta

```text
Usuario pregunta

↓

Embedding de la pregunta

↓

ChromaDB

↓

Top 5 documentos

↓

LLM

↓

Respuesta con citas
```

---

# Roadmap de desarrollo

## MVP

* Ollama
* Qwen3:8B
* ChromaDB
* LlamaIndex
* Indexación PDF
* Consulta local

## Versión 1.0

* OCR
* Word
* Excel
* Reindexación automática

## Versión 2.0

* LangGraph
* Búsqueda web
* Herramientas
* Agente

## Versión 3.0

* Memoria
* Historial
* Dashboard
* API REST

---

# Requisitos de hardware

## Equipo actual

Lenovo ThinkPad L16

* Ryzen 5 Pro
* 32 GB RAM
* SSD NVMe

Suficiente para

* Qwen3:8B
* ChromaDB
* LlamaIndex
* OCR
* Miles de documentos

---

# Dependencias principales

```text
ollama
llama-index
langgraph
chromadb
pymupdf
docling
pytesseract
duckduckgo-search
watchdog
python-dotenv
fastapi
uvicorn
```

---

# Meta del proyecto

Construir un asistente técnico local que combine:

* Conocimiento propio.
* Manuales oficiales.
* Documentación técnica.
* Búsqueda inteligente.
* Razonamiento de un LLM.
* Capacidades de un agente.

El objetivo final es reducir significativamente el tiempo necesario para encontrar información técnica y generar diagnósticos precisos basados en documentación y evidencia.
