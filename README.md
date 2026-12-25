# guaifai-miter · mapa de calidad WiFi

Recorres la casa con el iPhone y la app dibuja un mapa de calor por red y por AP: señal (dBm), velocidad y latencia. No necesita computador ni servidor propio.

**App:** https://jcosoriog-ui.github.io/guaifai-miter/

## Preparar el Atajo (una vez)

Safari no puede leer el dBm. El Atajo lo lee con «Obtener detalles de red» (iOS 17 o posterior) y lo copia. Los nombres pueden variar según la versión de iOS.

1. En Atajos, crea uno nuevo llamado «WiFi dBm».
2. Añade «Obtener detalles de red» tres veces, siempre con Wi‑Fi: una con **RSSI**, otra con **BSSID** y otra con **Nombre de la red**.
3. Añade «Texto» con esta línea, cambiando cada `[…]` por su variable. `[Fecha actual]` debe incluir los segundos:
   `wifimap;rssi=[RSSI];bssid=[BSSID];ssid=[Nombre de la red];t=[Fecha actual]`
4. Añade «Copiar al portapapeles».
5. Ajustes → Accesibilidad → Tocar → Tocar atrás → Tocar tres veces → «WiFi dBm».

La hora permite a la app rechazar una lectura ya usada.

## Preparar los pisos (una vez)

1. Escanea cada piso con una app de planos (por ejemplo OpenPlan3D, requiere LiDAR) y exporta un PNG. También sirve un dibujo.
2. Elige el piso en «Estoy en» y carga la imagen en «Plano del Piso…».
3. «Fijar escala con 2 puntos»: toca los extremos de una pared y escribe su largo en metros. O escribe el ancho total de la imagen.
4. «Marcar escalera» en cada piso y «Marcar AP» para la red elegida.

Al cambiar de piso, el punto salta a la escalera y hay que calibrar otra vez (botón 2). «Ver ambos pisos» los muestra con la misma escala de colores.

## Medir

1. Conéctate a la red que quieres medir y abre la app en Safari.
2. Botón 1: activa los sensores. Botón 2: mira hacia «arriba» del plano y calibra. Hay que repetirlo cada vez que se recarga la página.
3. Toca el mapa donde estás y camina.
4. En cada punto: quieto, tres toques atrás, «Medir aquí» y acepta «Pegar».
5. Repite con cada red.

- **Medir aquí** gasta hasta unos 25 MB. **Solo señal** guarda el dBm sin prueba de velocidad. **Solo velocidad** no necesita el Atajo. Cada medición con señal necesita tres toques nuevos.
- El modo automático mide velocidad, pero no dBm: Safari exige un toque para pegar.
- También puedes escribir el dBm a mano.
- Las mediciones y el plano se guardan solo en ese navegador. Exporta el JSON para conservarlos o verlos en el iPad (Datos → importar).

## Limitaciones

- La velocidad se mide contra `speed.cloudflare.com`, así que incluye tu conexión a internet. Dos AP más rápidos que tu plan se verán iguales; compáralos por dBm.
- Cloudflare recibe las peticiones de la prueba de velocidad, y con ellas tu IP. No recibe el plano, las posiciones ni el dBm.
- La posición se estima con pasos y giroscopio, y se desvía con el tiempo. Toca el mapa para corregirla. Las caminatas de menos de 3 pasos no se cuentan.
- Solo se mide el AP al que está conectado el teléfono, que puede tardar en cambiar a otro más cercano.
