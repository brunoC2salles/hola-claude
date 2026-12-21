# Hola Claude

Abre el modo de voz de claude.ai diciendo "Hola, Claude" o pulsando Ctrl+Shift+Espacio.
Funciona en Windows y Mac. Es una primera versión, todavía sin probar en un equipo real.

## Instalar

En la sección **Releases** del repositorio:

- Windows: `HolaClaude-Windows-Setup.exe`
- Mac con chip Apple: `HolaClaude-Mac-AppleSilicon.zip`
- Mac con Intel: `HolaClaude-Mac-Intel.zip`

En Mac, descomprime y arrastra la app a Aplicaciones. Como no está firmada, hay que
permitirla en Ajustes del Sistema, Privacidad y seguridad. Acepta los permisos de
Micrófono, Accesibilidad, Monitorización de entrada y Grabación de pantalla, y reinicia la app.

Windows puede mostrar un aviso porque el instalador no está firmado.

## Primer uso

1. Inicia sesión en claude.ai en tu navegador predeterminado.
2. En el icono junto al reloj, elige **Calibrar botón de voz**.
3. Pon el ratón sobre el botón del modo de voz y espera al aviso.
4. Aparta el ratón para que la app guarde la imagen del botón.

Usa el navegador en la pantalla principal. Si cambias el tema, el zoom o el diseño
de la web, vuelve a calibrar.

## Privacidad

El reconocimiento de voz (Vosk) se hace en tu ordenador. Las frases que empiezan por
"hola" se guardan en `log.txt` (menú **Abrir carpeta**) para poder ajustar la detección.
