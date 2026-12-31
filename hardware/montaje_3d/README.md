# Modelo 3D del montaje completo

- `DR-ANT_montaje.step`: para Fusion, SolidWorks o FreeCAD. Lo genera `montaje_3d.py` (necesita `cadquery`). No incluye el dron.
- `vista_montaje.png` y `rotulos.json`: render con Blender 5.3 (Cycles). Los usa `sim/final_5g5/figura_montaje.py` para la figura 1 de la propuesta.
- `pantallas.py`: dibuja la pantalla del receptor. Es ilustrativa, no un resultado. El video del otro portátil sale de la misma escena.

```powershell
python pantallas.py
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P render_montaje.py -- 1 90   # final
python ..\..\sim\final_5g5\figura_montaje.py
```

`-- 0.5 24` hace una prueba rápida (`previa.png`).

La antena usa sus medidas. Los demás equipos tienen medidas típicas y no reproducen una marca. Mesa de 3 m. Vistos desde la antena, los routers quedan separados 50°, porque las simulaciones suponen al menos 40°.

**Hélice, ventilador y dron.** La hélice en su jaula es el blanco de la demostración. El ventilador es una prueba de falsas alarmas: gira, pero no debe dar alarma. El dron real, sujeto a la mesa, es para las pruebas en el laboratorio.
