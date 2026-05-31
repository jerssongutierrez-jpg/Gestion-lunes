# Registro de Bugs — ICFES Saber 11 Dashboard

Este archivo documenta bugs reales encontrados en el proyecto, sus causas raíz y las soluciones aplicadas.
Sirve como guía para no repetir los mismos errores en el futuro.

---

## BUG-01 — Gráficas Plotly se superponen al cambiar filtros

**Estado**: Resuelto  
**Fecha**: 2026-05-31  
**Archivo afectado**: `frontend/src/components/charts/PlotlyChart.tsx`

### Síntoma
Al cambiar cualquier filtro en el sidebar, algunas gráficas se superponían visualmente sobre otras secciones de la página.

### Causa raíz
`PlotlyChart` tenía `style={{ width: '100%', height: '100%' }}` junto con la prop `useResizeHandler`. Cuando `useResizeHandler` está activo, Plotly lee la altura del contenedor DOM para dimensionar el SVG. Si el contenedor padre no tiene una altura explícita (solo crece por su contenido), `height: '100%'` resuelve a `0px`. Al re-renderizar por cambio de filtro, Plotly leía esa altura de 0px, colapsaba el SVG a 0 de alto, y el elemento siguiente en el DOM quedaba visualmente encima.

### Solución
Eliminar `height: '100%'` del style del componente. Dejar solo `style={{ width: '100%' }}`. Plotly respeta el `layout.height` (número en px) que cada página pasa como prop, sin depender de la altura CSS del contenedor.

```tsx
// ANTES (bug)
style={{ width: '100%', height: '100%' }}

// DESPUÉS (correcto)
style={{ width: '100%' }}
```

### Regla a recordar
**Nunca combinar `height: '100%'` con `useResizeHandler` en Plotly dentro de contenedores sin altura explícita.** Siempre pasar `layout.height` en px desde el componente padre.

---

## BUG-02 — Tab Modelo: "Maximum update depth exceeded" / bucle infinito de renders

**Estado**: Resuelto  
**Fecha**: 2026-05-31  
**Archivo afectado**: `frontend/src/pages/ModeloProyeccion.tsx`

### Síntoma
Al navegar al tab Modelo y Proyección, la consola de Vite mostraba:
```
The result of getSnapshot should be cached to avoid an infinite loop
Maximum update depth exceeded.
```
El componente nunca terminaba de montar.

### Causa raíz
En `ModeloProyeccion.tsx` se usaba:
```tsx
const params = useFilters((s) => s.toQueryParams())
```
El selector `(s) => s.toQueryParams()` **llama al método dentro del selector**. Zustand evalúa el selector en cada render y compara el resultado anterior con el nuevo usando `Object.is`. Como `toQueryParams()` siempre crea un objeto literal `{}` nuevo (distinto por referencia aunque el contenido sea igual), Zustand detecta "cambió" → dispara re-render → el selector se ejecuta de nuevo → nuevo objeto → re-render… bucle infinito.

Este bug es silencioso cuando se usa `zustand/shallow`, pero explota en React 19 que tiene detección más estricta de `getSnapshot` inestables.

### Solución
La variable `params` solo se necesitaba dentro del callback de `useMutation` (al hacer click en "Entrenar Random Forest"), no durante el render. Se reemplazó el selector por `useFilters.getState()` dentro del `mutationFn`:

```tsx
// ANTES (bug)
const params = useFilters((s) => s.toQueryParams())
const rfMutation = useMutation({
  mutationFn: () => api.post(`/modelo/random-forest?${toSearchParams(params)}`).then(r => r.data)
})

// DESPUÉS (correcto)
const rfMutation = useMutation({
  mutationFn: () => {
    const params = useFilters.getState().toQueryParams()  // lee el store sin suscribirse
    return api.post(`/modelo/random-forest?${toSearchParams(params)}`).then(r => r.data)
  }
})
```

### Regla a recordar
**Nunca llamar métodos que retornan objetos nuevos dentro de selectores de Zustand.** Los selectores deben retornar valores primitivos o usar `useShallow` para objetos. Si el valor solo se necesita en un callback (no en el render), usar `useFilters.getState()` directamente dentro del callback.

---

## BUG-03 — Tab Instituciones: "Error al cargar datos" (HTTP 422)

**Estado**: Resuelto  
**Fecha**: 2026-05-31  
**Archivo afectado**: `backend/routers/instituciones.py`

### Síntoma
El tab de Instituciones mostraba el banner de error "No se pudo conectar con el backend." a pesar de que el backend estaba corriendo y otros tabs funcionaban.

### Causa raíz
El endpoint `GET /api/instituciones/ranking` tenía una restricción de validación FastAPI:
```python
top_n: int = Query(default=20, ge=1, le=200)  # máximo 200
```
El hook `useInstitucionesRanking` en el frontend lo llamaba con `top_n=500`:
```ts
useInstitucionesRanking(500)
```
FastAPI rechazaba la request con `422 Unprocessable Entity`. TanStack Query interpretaba el 422 como error y ponía `rankError = true`, activando el banner de error. El mensaje de error en la UI no mostraba el código HTTP, ocultando la causa real.

### Solución
Subir el límite de validación en el backend:
```python
# ANTES
top_n: int = Query(default=20, ge=1, le=200)

# DESPUÉS
top_n: int = Query(default=20, ge=1, le=1000)
```

### Regla a recordar
**Siempre alinear los límites de validación del backend con los valores máximos que el frontend puede enviar.** Cuando un tab muestra error genérico de conexión y el `/health` responde OK, inspeccionar los códigos HTTP reales de los endpoints individuales (puede ser 422, 400, 404 — no solo 500 o network errors).

---

## BUG-04 — Procesos backend/frontend no persisten en Windows al ejecutar con bash `&`

**Estado**: Resuelto  
**Fecha**: 2026-05-31

### Síntoma
Al iniciar los servidores con bash en background:
```bash
py -m uvicorn backend.main:app --reload --port 8000 &
npm run dev &
```
Los procesos salían inmediatamente con código 0 y los servidores no quedaban corriendo.

### Causa raíz
En Windows, los procesos lanzados con `&` en bash (Git Bash / MSYS2) no persisten como procesos independientes del sistema operativo cuando el shell padre termina. El proceso hijo queda ligado al proceso bash del script.

### Solución
Usar `Start-Process` de PowerShell para lanzar procesos desacoplados con su propia ventana:
```powershell
# Backend
Start-Process -FilePath "py" `
  -ArgumentList "-m", "uvicorn", "backend.main:app", "--reload", "--port", "8000" `
  -WorkingDirectory "C:\ruta\del\proyecto" `
  -WindowStyle Normal

# Frontend
Start-Process -FilePath "cmd.exe" `
  -ArgumentList "/c", "npm run dev" `
  -WorkingDirectory "C:\ruta\del\proyecto\frontend" `
  -WindowStyle Normal
```

### Regla a recordar
**En Windows, siempre usar `Start-Process` para lanzar servidores de desarrollo de forma persistente.** El bash `&` funciona en Linux/macOS pero no garantiza persistencia en Windows.

---

## BUG-05 — Filtro de municipios no se filtraba por departamento seleccionado

**Estado**: Resuelto  
**Fecha**: 2026-05-31  
**Archivos afectados**: `backend/routers/filtros.py`, `frontend/src/components/layout/Sidebar.tsx`, `frontend/src/lib/types.ts`

### Síntoma
Al seleccionar un departamento (ej. Valle del Cauca) en el filtro, el listado de municipios seguía mostrando todos los municipios del país (~1000+), sin filtrar por el departamento elegido.

### Causa raíz
El endpoint `GET /api/filtros/opciones` retornaba `municipalities` como lista plana de todos los municipios, sin información de a qué departamento pertenece cada uno. El frontend no tenía forma de filtrar la lista sin una llamada adicional al backend.

### Solución
**Backend**: agregar campo `municipalities_by_department: dict[str, list[str]]` al response:
```python
dept_muni_rows = conn.execute(
    f"SELECT DISTINCT departamento, municipio FROM '{PARQUET}'"
    " WHERE departamento IS NOT NULL AND municipio IS NOT NULL"
    " ORDER BY departamento, municipio"
).fetchall()

municipalities_by_department = {}
for dept, muni in dept_muni_rows:
    municipalities_by_department.setdefault(dept, []).append(muni)
```

**Frontend Sidebar**: filtrar las opciones del municipio según los departamentos seleccionados:
```tsx
options={
  departments.length > 0
    ? departments.flatMap((d) => opciones.municipalities_by_department[d] ?? [])
    : opciones.municipalities
}
```
Al cambiar departamentos, los municipios seleccionados se limpian automáticamente (ya había `municipalities: []` en el `onChange` de departamento).

### Regla a recordar
**Para filtros en cascada (padre→hijo), incluir el mapa de relación en el endpoint de opciones en vez de hacer una llamada adicional.** Un solo `DISTINCT departamento, municipio` es más eficiente que un endpoint separado por departamento.

---

## BUG-06 — Multi-selección de filtros requería Ctrl+click

**Estado**: Resuelto  
**Fecha**: 2026-05-31  
**Archivo afectado**: `frontend/src/components/layout/Sidebar.tsx`

### Síntoma
Para seleccionar múltiples departamentos, municipios o estratos había que mantener presionado Ctrl mientras se hacía click. Comportamiento no intuitivo — los usuarios no lo descubrían solos.

### Causa raíz
Se usaba `<select multiple>` de HTML nativo. El comportamiento estándar del navegador para selección múltiple en `<select multiple>` requiere Ctrl+click (o Shift+click para rangos). No hay forma de cambiar eso con CSS.

### Solución
Reemplazar `<select multiple>` con una lista de checkboxes estilizados. Cada opción es un `<label>` que envuelve un `<input type="checkbox">` — clic simple selecciona/deselecciona sin teclas modificadoras. Además, el header del filtro muestra "N selec. ×" cuando hay selecciones, permitiendo limpiar ese filtro individual sin tocar los demás.

```tsx
// ANTES
<select multiple value={value} onChange={...}>
  {options.map(opt => <option key={opt}>{opt}</option>)}
</select>

// DESPUÉS
<div className="max-h-28 overflow-y-auto flex flex-col">
  {options.map(opt => (
    <label key={opt} className={checked ? 'bg-cyan/10 text-cyan' : '...'}>
      <input type="checkbox" checked={value.includes(opt)} onChange={() => toggle(opt)} />
      <span>{opt}</span>
    </label>
  ))}
</div>
```

### Regla a recordar
**Nunca usar `<select multiple>` para filtros multi-selección en dashboards.** Siempre usar checkboxes o un componente de multi-select con chips. El `<select multiple>` es técnicamente correcto pero falla en usabilidad.
