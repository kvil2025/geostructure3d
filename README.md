# 🪨 GeoStructure3D

**Mapeo de Estructuras Geológicas con LiDAR — MVP**

Herramienta web para detección automática de discontinuidades geológicas (fallas, juntas, estratificación) desde nubes de puntos capturadas con LiDAR de iPhone/iPad o fotogrametría de dron.

## ✨ Features

- 📡 **Upload** de nubes de puntos (PLY, LAS, LAZ, PCD, OBJ)
- 🔍 **Detección automática** de planos con RANSAC + DBSCAN
- 📐 **Cálculo de orientaciones**: Dip, Dip Direction, Strike
- 🎨 **Clasificación por familias** (K-means en vectores normales)
- 📊 **Stereonet interactivo** (Schmidt equal-area, SVG)
- 🏔️ **RMR & Q-System** con auto-fill desde análisis
- 🖥️ **Visor 3D** con Three.js y múltiples modos de color
- 🔗 **Cross-highlight**: click en tabla/stereonet → highlight en 3D

## 🚀 Quick Start

### Backend (FastAPI)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start server
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### Frontend (React/Vite)

```bash
cd frontend
npm install
npm run dev
```

La app estará en `http://localhost:5173`. El frontend proxea `/api` al backend en `:8080`.

### Test con datos sintéticos

1. Inicia el backend
2. Inicia el frontend
3. Click en **"🧪 Generate Synthetic Outcrop"**
4. El sistema generará un afloramiento con 3 familias de juntas conocidas

## 📱 Fuentes de Datos

| Fuente | Apps/Herramientas | Formato |
|---|---|---|
| **iPhone/iPad LiDAR** | 3D Scanner App, Polycam, SiteScape | PLY, LAS |
| **Drone** | OpenDroneMap, WebODM | LAS, LAZ |
| **Desktop** | CloudCompare, QGIS | PLY, PCD, OBJ |

## 🧠 Pipeline de Procesamiento

```
1. Load     → Lectura de archivo (laspy/Open3D)
2. Downsample → Voxel downsampling adaptativo
3. Clean    → Remoción de outliers estadísticos
4. Normals  → Estimación con PCA (K-NN)
5. Detect   → RANSAC iterativo para multi-plano
6. Refine   → DBSCAN para separar segmentos
7. Orient   → Dip/Strike/Dip Direction
8. Classify → K-means en vectores normales
9. Stereonet → Proyección Schmidt equal-area
10. RMR/Q   → Clasificación geomecánica
```

## 🏗️ Stack Técnico

- **Backend**: FastAPI + Open3D + laspy + scikit-learn + NumPy/SciPy
- **Frontend**: React + Vite + Three.js + D3.js
- **Design**: GeologgIA brand (dark + red + gold)

## 📋 Endpoints API

| Method | Endpoint | Descripción |
|---|---|---|
| `POST` | `/api/upload` | Subir archivo de nube de puntos |
| `POST` | `/api/process/{session_id}` | Procesar la nube de puntos |
| `GET` | `/api/results/{session_id}` | Obtener resultados de análisis |
| `GET` | `/api/pointcloud/{session_id}` | Obtener datos 3D para visor |
| `POST` | `/api/rmr/{session_id}` | Recalcular RMR con parámetros |
| `POST` | `/api/generate-synthetic` | Generar datos sintéticos de prueba |

---

**Desarrollado por** Tecknologia · **Diseñado por** Geologgia Ltda.
