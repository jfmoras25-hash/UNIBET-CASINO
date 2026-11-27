# UNIBET · Feria EXIS

UNIBET es un casino virtual de escritorio con fichas simuladas. El proyecto académico se presenta en la feria EXIS y aplica programación orientada a objetos para separar la interfaz, las mesas de juego, los perfiles y los servicios de audio.

## Qué incluye

- Ruleta europea, Blackjack, tragamonedas y Penales.
- Registro y recuperación de perfiles, fichas virtuales, historial de ruleta y ranking por saldo máximo.
- Bono diario, rescate de fichas y minijuego de memoria.
- Luna, la anfitriona virtual, con retratos, instrucciones y voz local en Windows.
- Música de registro y ambiente, pistas configurables por acontecimientos y efectos de juego, con controles de volumen independientes.

## Tecnologías

| Tecnología | Uso en UNIBET |
| --- | --- |
| Python 3.12.10, Tkinter y POO | Ventana de escritorio y clases para juegos, componentes, servicios y perfiles. |
| Pillow | Carga y ajuste de retratos, cartas y símbolos. |
| pyttsx3, comtypes y pywin32 | Voz local de Luna mediante Microsoft SAPI en Windows. |
| VLC de escritorio y python-vlc | Reproducción de música local. |
| winsound | Efectos WAV con el módulo incluido en Python para Windows. |
| JSON | Persistencia local de perfiles y ranking. |

## Requisitos previos

- Windows 10 u 11. La versión se verificó en Windows 11 con Python de 64 bits.
- Python **3.12.10 de 64 bits** con Tcl/Tk incluido en el instalador. [Descarga oficial de Python 3.12.10](https://www.python.org/downloads/release/python-31210/).
- VLC **de escritorio** de 64 bits para la música. `python-vlc` es la interfaz de Python y VLC se instala por separado. Las mesas siguen disponibles si falta VLC. [Descarga oficial de VLC](https://www.videolan.org/vlc/).
- Visual Studio Code con la extensión Python de Microsoft para ejecutar desde el editor. [Selección de intérprete en VS Code](https://code.visualstudio.com/docs/python/environments#_select-and-activate-an-environment).

## Instalación y ejecución

1. En GitHub, abre **Code → Download ZIP** y extrae todo el archivo.
2. En Visual Studio Code, abre **Archivo → Abrir carpeta** y elige `unibet`, la carpeta que contiene `main.py` y `requirements.txt`. Si esos archivos quedaron en la raíz del ZIP extraído, abre esa raíz.
3. Pulsa `Ctrl+Shift+P`, ejecuta **Python: Select Interpreter** y elige **Python 3.12.10**. Abre una terminal nueva dentro de la carpeta del proyecto.
4. Confirma la versión y comprueba que `pip` pertenece al mismo intérprete.

   ```powershell
   python --version
   python -c "import sys; print(sys.executable)"
   python -m pip --version
   ```

5. Desde esa terminal, instala las dependencias y ejecuta el programa.

   ```powershell
   python -m pip install -r requirements.txt
   python main.py
   ```

También puedes abrir `main.py` y pulsar **Run Python File**. Para aislar las dependencias del proyecto o usar el lanzador de Python si `python` apunta a otra instalación, crea un entorno local y selecciónalo en VS Code.

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Solución de problemas

| Síntoma | Qué comprobar |
| --- | --- |
| Windows no encuentra `python` o abre Microsoft Store | Prueba `py -0p` para listar instalaciones y `py -3.12 --version` para comprobar la versión. Si falta Python 3.12.10, usa el instalador oficial y vuelve a abrir VS Code. |
| `No module named ...` | Ejecuta `python -m pip install -r requirements.txt` con el intérprete que ejecuta `main.py`. `python -m pip show Pillow pyttsx3 python-vlc` muestra las versiones y su ubicación. |
| Aviso «Pillow no disponible» | Instala las dependencias en el intérprete activo y prueba `python -c "from PIL import Image, ImageTk"`. Tkinter puede cargar los PNG cuando Pillow falta. |
| Falta Tkinter o el programa no abre una ventana | Ejecuta `python -m tkinter`. Si falla, comprueba que la instalación de Python incluya Tcl/Tk. |
| VLC o `libvlc.dll` ausentes | Instala VLC de escritorio de la misma arquitectura que Python y conserva su carpeta `plugins`. Si utilizas VLC portátil, establece `$env:UNIBET_VLC_DIR` en esa terminal a la carpeta que contiene `libvlc.dll` y `plugins` antes de ejecutar. |
| Luna aparece, pero su voz no se escucha | Revisa **Audio y volumen**, la salida de audio de Windows y la consola. Usa una voz de escritorio SAPI en español, por ejemplo Microsoft Sabina Desktop, y comprueba que `pyttsx3`, `comtypes` y `pywin32` estén instalados en el intérprete activo. El diálogo también aparece en pantalla. |
| Funciona en la terminal, pero falla **Run Python File** | Selecciona de nuevo el intérprete en VS Code, abre una terminal nueva y compara `sys.executable`. Ejecuta `main.py` desde la extensión Python. |

## Salón y audio

Elige **Crear perfil y entrar** para un nombre nuevo o **Recuperar perfil** para continuar con tus fichas. Los nombres se comparan sin distinguir mayúsculas y sin contar espacios al principio o al final. La bienvenida hablada se activa al entrar al salón. Al entrar a cada mesa, Luna explica lo esencial una vez. **Reglas** abre el texto completo y **Repetir** vuelve a leer la frase. **Detener** cancela la frase actual. En ruleta, Luna anuncia el número, color y paridad de cada giro. El cero se anuncia como verde. Las indicaciones de tragamonedas y penales aparecen como texto. En Blackjack, Luna habla al resolver la mano o al ofrecer doblar cuando la opción está habilitada. En **Audio y volumen** se ajustan la música, los efectos y la voz por separado. El botón **Música** también permite silenciarla. En una ventana de registro pequeña, Luna queda debajo del formulario.

Al cambiar de mesa, apostar o accionar un botón, Luna descarta los diálogos anteriores. Si la acción tiene una respuesta, solo queda la más reciente. Tkinter solicita el corte a un hilo de voz, que espera a que Windows confirme la purga antes de iniciar otra frase. Puede oírse un fragmento ya almacenado en el búfer del dispositivo. Para comprobarlo, pulsa **Repetir** y, mientras Luna habla, confirma una apuesta, cambia de mesa o activa **Repetir** varias veces.

La voz comienza al 100 % del motor SAPI y la música al 49 % de VLC. Cuando Luna interviene, VLC aplica el 30 % del nivel de música elegido, aproximadamente 15 con el valor inicial. Al terminar, recupera ese nivel sin reiniciar la pista. En Windows, la voz solicita un búfer de 200 ms y conserva el del dispositivo si este rechaza el cambio.

Las cuatro pistas MP3 de `assets/audio/musica/` son composiciones originales de UNIBET y se usan como ambiente de respaldo. Los efectos WAV están en `assets/audio/efectos/`. Para cambiar un retrato, guarda un PNG RGBA de cuerpo completo, preferiblemente de 1024 × 1536 px, en `assets/imagenes/luna/`. Conserva el nombre correspondiente (`luna_neutral.png`, `luna_feliz.png`, `luna_triste.png` o `luna_saludo.png`). La app recorta únicamente el margen transparente, conserva las proporciones y ajusta la nitidez al reducir la imagen.

## Música por acontecimientos

Coloca archivos instrumentales locales con licencia compatible directamente en estas carpetas de `assets/audio/`. Se admiten MP3, WAV, FLAC, OGG y M4A. El nombre del archivo sin extensión se muestra en **Audio y volumen**.

| Carpeta | Cuándo suena | Cómo probarlo |
| --- | --- | --- |
| `registro/` | Mientras se muestra el formulario. Incluye `llegada_unibet.mp3`, un instrumental original de 124 BPM. | Abre el registro, escribe el nombre y deja acabar la pista. Se repite al terminar y cede al entrar al casino. |
| `entrada/` | Al entrar con un perfil. | Entra con cualquier nombre y deja terminar la pista. |
| `ambiente_jazz/` | Durante la navegación y las rondas normales. | Coloca dos pistas, navega entre mesas y espera a que cambie al terminar la primera. |
| `saldo_bajo/` | Al pasar de 50 fichas o más a menos de 50, o al entrar con un perfil que ya está por debajo. | Con un perfil de prueba y 50 fichas, confirma una apuesta de 10 en ruleta. El aviso solo se vuelve a activar después de recuperar al menos 50. |
| `victorias/` | Al ganar al menos 250 fichas netas en una ronda, descontando la apuesta total. | Prueba un pleno de ruleta con 10 fichas. Si aciertas, la ganancia neta es de 350. |
| `sorpresas/` | Con el jackpot real de tres sietes. | Gira hasta obtener tres sietes. Si la carpeta está vacía, el jackpot usa la pista de victoria cuando esté disponible. |
| `especiales/` | Al ganar con un blackjack natural. | Recibe un as y una carta de valor 10 en el reparto inicial. Si la banca también tiene un natural, es un empate. |

Mientras `ambiente_jazz/` esté vacía, se alternan las cuatro pistas que ya trae el proyecto. Los eventos sin pista se omiten. Cambiar de pantalla dentro del casino no reinicia la música. VLC usa un único reproductor para registro, ambiente y acontecimientos.

Para la entrada, el estilo previsto es Eurodance o disco house. Para los otros acontecimientos, puedes usar disco dramático para el saldo bajo, funky house o hip-hop instrumental para la sorpresa, dance de celebración para la victoria y jazz de salón para el momento elegante. El ambiente usa jazz suave.

La prioridad es sorpresa, victoria, entrada, saldo bajo y momento elegante. Un evento de mayor prioridad puede interrumpir al anterior. Se conserva como máximo un evento pendiente y se descarta un aviso pendiente de saldo bajo si el saldo se recupera. Tras el último evento se vuelve al ambiente. Cada pista de evento se reproduce una sola vez. Al silenciar, se detiene la pista y se descartan los eventos pendientes. Al activar, vuelve la música de la pantalla actual.

## Juegos y fichas

| Mesa | Controles y pagos |
| --- | --- |
| Ruleta europea | Selecciona una ficha de 10, 25, 50, 100 o 500. Coloca varias en las casillas y confirma para cobrarlas en un solo giro. Clic derecho o Supr retira la última ficha de una casilla. **Deshacer ficha** retira la última de la jugada y **Cancelar jugada** elimina todas las fichas pendientes. También puedes enfocar el tablero con Tab y apostar con las flechas y Espacio. |
| Tragamonedas | Elige el importe y gira los tres rodillos. Una pareja devuelve ×2, un trío ×5 y tres sietes ×10. Al terminar se muestran los símbolos, la combinación, la ganancia neta, el cobro y el saldo. |
| Blackjack | Se baraja un mazo de 52 cartas por ronda. Los ases valen 1 u 11. La banca pide hasta 16 y se planta al llegar a 17 o más, incluso con un as que cuenta como 11. Empatar devuelve la apuesta. Una victoria normal paga 1 a 1 y el natural 3 a 2. Doblar con las dos cartas iniciales añade una apuesta igual y concede una sola carta. |
| Penales | Abre una ronda y ejecuta cinco tiros con los botones o sobre las seis dianas. Tres goles devuelven ×2, cuatro ×3 y cinco ×5, incluyendo la apuesta. Con menos de tres se pierde la apuesta. La tarjeta final muestra goles, ganancia neta, apuesta, multiplicador, cobro y saldo. |

En Penales, apuntar al centro de la diana mejora la precisión. Los botones usan precisión intermedia. Con un clic centrado y sin repetir zona, las probabilidades de atajada, tiro fuera y gol son 44 %, 1 % y 55 % en una esquina baja, 44 %, 2 % y 54 % en una esquina alta y 48 %, 1 % y 51 % en el centro. Cuanto más cerca del borde se haga clic, la atajada y el tiro fuera suben hasta 2,5 puntos porcentuales cada uno. Repetir zona suma otros 5 puntos a la atajada. El arquero reacciona antes de cada tiro según estas probabilidades. Con los multiplicadores restaurados, alternar esquinas bajas con puntería perfecta da una probabilidad de premio cercana al 59 % y favorece al jugador a largo plazo.

En ruleta, cada pleno, incluido el cero, paga 35 a 1 y devuelve la apuesta ganadora. Las apuestas simples (mitad, color y paridad) pagan 1 a 1 y las docenas pagan 2 a 1, más devolución. El cero solo gana como pleno. Los cobros se calculan por casilla y se suman. El saldo se descuenta al confirmar; el historial conserva los últimos diez giros por perfil.

La rueda crece con la ventana. Con suficiente ancho, el resultado, el tablero y los controles quedan juntos a su derecha. En la vista compacta, el tablero queda debajo y se puede llegar a los controles desplazándose. Al detenerse la bola, Luna anuncia el mismo resultado que muestra la tarjeta. El cero aparece en verde y sin paridad, mitad o docena.

Blackjack amplía el tapete y las cartas, y muestra la apuesta y el saldo junto al mazo. La tarjeta de cada mano distingue el pago neto del cobro total. En el salón, las tarjetas ilustradas conservan los cuatro accesos y Luna pasa debajo en la vista compacta.

Los demás juegos permiten apostar 50, 100, 250 o 500 fichas. Salir con una ronda pendiente requiere confirmación y deja el importe apostado descontado.

## Datos y privacidad

Cada perfil nuevo empieza con 1.000 fichas. El bono diario entrega 250 una vez por fecha local. Con menos de 50 fichas puedes solicitar el rescate único de 300 o ganar 100 en el minijuego de memoria. Desde 10 fichas todavía puedes jugar ruleta. El ranking se ordena por el saldo máximo alcanzado.

El proyecto se distribuye sin jugadores registrados y el ranking empieza vacío. `datos/iniciales/jugador.json` contiene `{}` y `datos/iniciales/ranking.json` contiene `[]`. Estas plantillas documentan el formato inicial. El programa arranca aunque aún falten los archivos de uso.

Al jugar, `datos/jugador.json` guarda nombres, fichas, bonos, rescates e historial de ruleta. `datos/ranking.json` guarda los nombres y saldos máximos del ranking, calculados a partir de los perfiles. Los resultados de una ronda se reflejan en el saldo, y la ruleta conserva hasta diez números por perfil. Estos archivos se escriben localmente y `.gitignore` los excluye junto con archivos temporales y respaldos. Las plantillas vacías sí se incluyen en el repositorio.

## Organización

| Ubicación | Contenido |
| --- | --- |
| `main.py`, `config.py` | Arranque, paleta y constantes de los juegos. |
| `core/` | Ventana, navegación, rondas, perfiles y persistencia. |
| `componentes/` | Barra de fichas, Luna, botones, desplazamiento y ajustes de audio. |
| `pantallas/` | Acceso, menú, juegos, ranking y rescate. |
| `servicios/` | Imágenes, voz en un hilo, música y efectos. |
| `assets/` | Imágenes de Luna, cartas, símbolos, pistas y efectos. |
| `datos/iniciales/` | Plantillas JSON vacías para la distribución. |
| `requirements.txt`, `.gitignore` | Dependencias verificadas y exclusiones para Git. |
| `tests/` | Pruebas de pagos, fichas, perfiles JSON y prioridades musicales. |

```powershell
python -m unittest discover -s tests -v
```

## Agregar una mesa

1. Crea una clase derivada de `Juego` en `pantallas/` y pásale el título y las reglas que leerá Luna.
2. Añade el tablero a `self.mesa` y las acciones a `self.controles`.
3. Llama a `self.comenzar()` para fijar y descontar la apuesta. Si devuelve falso, detén la acción. Programa las animaciones con `after()`.
4. Cierra la ronda con `self.terminar(pago, mensaje, emocion, sonido)`. Pasa el total a acreditar, o cero para una derrota.
5. Registra la clase en `core/app.py` y su tarjeta en `pantallas/menu.py`. Prueba una victoria, una derrota y saldo insuficiente.
