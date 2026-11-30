# Borrador de post para LinkedIn

(Completá los links y, si querés, sumá una captura de la página.)

---

Armé un proyecto para dejar de abrir la web del banco cada vez que quiero saber a cuánto está el dólar 💵

Es un monitor de la cotización del dólar billete del Banco Nación que se actualiza solo y está publicado como página abierta para cualquiera:

🔗 https://TU_USUARIO.github.io/bna-cotizacion/

Qué hace:
• Un scraper en Python toma la cotización cada 30 minutos en horario bancario
• Guarda el historial de billete y divisa, con gráfico de evolución
• Pensado para contabilidad: cotización por fecha (si fue feriado, trae la del último día hábil), conversor USD → pesos, cierres de mes con promedios y descarga en CSV listo para Excel
• Cuesta $0: GitHub Actions corre el proceso y GitHub Pages sirve la página

Lo que más me gustó de resolverlo:
✔ Pasé de Selenium a requests + BeautifulSoup: más liviano y más estable para correr en la nube
✔ Tests con pytest y manejo de errores para detectar si el banco cambia su página
✔ Sin servidor ni base de datos: el historial es un JSON versionado en el propio repo

Vengo del mundo de los datos (logística y RRHH) y estudio Desarrollo de Software en UADE. Este proyecto me sirvió para practicar automatización, ingeniería de datos y despliegue de punta a punta.

El código es abierto, por si te sirve o querés sugerir mejoras 👇
https://github.com/TU_USUARIO/bna-cotizacion

#Python #DataEngineering #Automatización #GitHubActions #WebScraping #Argentina
