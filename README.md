# 🎥 Sistema de Visión + Dashboard en Tiempo Real

Este proyecto permite capturar video desde una cámara local, procesarlo con OpenCV/MediaPipe y mostrarlo en una página web junto con una dashboard con información en tiempo real.

---

## 🚀 Características

* 📷 Captura de cámara en tiempo real
* 🧠 Procesamiento con visión computacional
* 🖥️ Dashboard con datos del sistema de visión
* 🎯 Separación clara:

  * Video limpio (sin texto)
  * Dashboard con toda la información
* ⚙️ Configuración por variables de entorno
* 🐳 Soporte para Docker (entorno Linux recomendado)

---

## 📦 Requisitos

* Python 3.10 o superior
* pip
* (Opcional) Docker Desktop

---

## ⚡ Instalación y ejecución (modo local)

### 1. Clonar el repositorio

```bash
git clone TU_URL_DEL_REPO
cd camara_web
```

---

### 2. Crear entorno virtual

```bash
python -m venv venv
venv\Scripts\activate
```

---

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

---

### 4. Configurar variables de entorno

Copia el archivo de ejemplo:

```bash
copy .env.example .env
```

---

### 5. Ejecutar la aplicación

```bash
python app.py
```

---

### 6. Abrir en navegador

```text
http://127.0.0.1:8000
```

---

## 📷 Nota sobre la cámara

* En modo local (`python app.py`), la aplicación usa la **cámara del dispositivo donde se ejecuta**.
* Cada usuario verá **su propia cámara** al ejecutar el proyecto en su PC.

---

## 🐳 Uso con Docker

```bash
docker compose up --build
```

Luego abrir:

```text
http://127.0.0.1:8000
```

### ⚠️ Importante

* En Windows: Docker **no tiene acceso directo a la webcam**
* En Linux / VPS / Raspberry Pi: la cámara **sí puede funcionar con Docker**

---

## ⚙️ Variables de entorno

Ejemplo en `.env`:

```env
FLASK_HOST=0.0.0.0
FLASK_PORT=8000
FLASK_DEBUG=false

CAMERA_INDEX=0
FRAME_WIDTH=960
FRAME_HEIGHT=540

JPEG_QUALITY=80
TARGET_FPS=30

SHOW_OVERLAY_TEXT=false
```

---

## 🧠 Arquitectura

```text
Backend (Flask + OpenCV)
   ├── /video → stream de cámara
   ├── /vision_status → datos JSON
   ↓
Frontend (HTML + JS)
   ├── video limpio
   └── dashboard con datos
```

---

## 📊 Dashboard

La dashboard muestra:

* FPS
* estado del sistema
* gestos detectados
* modo de operación
* datos de IA
* métricas del navegador

---

## 🎯 Objetivo del proyecto

Preparar un sistema listo para:

* despliegue en VPS
* integración con streaming remoto
* conexión con IA
* visualización desde múltiples dispositivos

---

## ⚠️ Notas importantes

* No subir carpetas como:

  * `venv/`
  * `__pycache__/`
  * `.env`
* Usar siempre `.env.example` como referencia
* Mantener dependencias actualizadas

---

## 🚀 Próximos pasos

* Streaming remoto (PC → VPS)
* WebSocket en tiempo real
* Integración completa con IA
* Despliegue en Ubuntu Server / Raspberry Pi

---

## 👨‍💻 Autor

Proyecto desarrollado como sistema de visión interactivo para experimentación y despliegue futuro en entorno distribuido.

---

## 💡 Uso recomendado

```text
Para probar cámara → python app.py
Para probar contenedor → docker compose up
```

---

🔥 Proyecto en desarrollo activo
