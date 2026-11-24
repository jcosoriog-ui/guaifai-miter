# Mapa de calidad WiFi (dBm, velocidad, latencia)

Recorres la casa con el teléfono y la app dibuja un mapa de calor por red/AP.

## Qué mide y de dónde sale cada dato

| Dato | Cómo se obtiene |
|---|---|
| Descarga, subida, latencia, jitter | La app, contra `server.py` en tu red local (mide el WiFi, no tu internet) |
| Posición | Podómetro + brújula del teléfono (estima a la deriva) y toques en el mapa para corregir |
| **dBm / BSSID / canal** | **No lo da el navegador.** Hay que enviarlo desde fuera (ver abajo) o escribirlo a mano |

### Por qué el dBm no sale solo
Ningún navegador expone el RSSI (la API de Network Information solo da categorías gruesas). En iOS, Apple indica que no hay una API general para leer la intensidad de señal WiFi en tiempo real ([foro de desarrolladores de Apple](https://developer.apple.com/forums/thread/835163)). La excepción es la acción **«Obtener detalles de red»** de Atajos (iOS 17+), que devuelve nombre de red, BSSID, RSSI, ruido, canal y velocidad de transmisión ([Matthew Cassinelli](https://matthewcassinelli.com/shortcuts/get-network-details)). No pude probar esa acción desde este entorno.

## Uso

1. En un computador **con cable** al router: `python3 wifimap/server.py` (necesita `openssl`).
2. En el teléfono (conectado al WiFi a medir) abre la dirección `https://IP:8443/` que imprime. Acepta el aviso del certificado: es autofirmado, y HTTPS es obligatorio para los sensores.
3. «Activar sensores», calibra «arriba» del plano, toca el mapa donde estás y pulsa «Medir aquí» (o activa «auto cada N pasos»).
4. Para cada AP: conéctate a esa red/AP y recorre la casa. Cambia de red en el selector (o se crea sola si llega BSSID).
5. Exporta CSV/JSON desde «Datos».

## Cómo enviar el dBm

La app lee `/api/latest` y usa el valor si tiene menos de 30 s. Se alimenta con `http://IP:8080/api/rssi?rssi=-61&ssid=X&bssid=Y&ch=36&tx=866`.

- **Android (automático):** instala Termux + Termux:API y deja corriendo
  `while true; do j=$(termux-wifi-connectioninfo); curl -s "http://IP:8080/api/rssi?rssi=$(echo "$j"|jq .rssi)&ssid=$(echo "$j"|jq -r .ssid)&bssid=$(echo "$j"|jq -r .bssid)"; sleep 1; done`
  (conviene probar que `termux-wifi-connectioninfo` devuelva esos campos en tu teléfono; no lo verifiqué).
- **iPhone (semiautomático):** crea un Atajo «Obtener detalles de red» (Wi-Fi) → «Obtener contenido de URL» a la dirección de arriba con RSSI/BSSID/Nombre. Ejecútalo y vuelve a Safari en menos de 30 s antes de «Medir aquí». Un Atajo no corre en segundo plano mientras usas Safari.
- **Sin nada de lo anterior:** escribe el dBm a mano en el campo antes de medir.

## Limitaciones
- La posición por pasos deriva (brújula interior imprecisa, pasos mal contados): toca el mapa para reanclar y ajusta «Paso m».
- Las velocidades dependen también del servidor (cable/Gigabit) y del teléfono.
- Se mide la red a la que está conectado el teléfono; para comparar APs hay que reconectar a cada uno (roaming automático puede cambiar de AP sin avisar; el BSSID lo delata si lo recibes).
